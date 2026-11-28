"""Synthetic S5a/IC-W03 and execution-ticket regression contracts. No real fit or data."""
from copy import deepcopy
import io
import math
import subprocess
from pathlib import Path
import unittest
from unittest.mock import patch,Mock,call

import numpy as np

from src.ml.research_r66_balanced import (
    make_payload,check_payload,audit_parity,array_hash,exposure,schedule,loss_value,Budget,paired,metric,geometry_health,
)
from src.ml.research_r66_balanced_io import read_payload,run_path,worker_contract,pinned_preflight_config
from src.ml.research_r6_neural import selection_key


class BalancedTests(unittest.TestCase):
    def test_legacy_config_pin_resolved_when_absent_from_audit_input_inventory(self):
        runtime='configs/praktikum09-r66-audit.json'; old='configs/praktikum09-r6-preflight.json'
        plan=dict(source_sha256={runtime:'a'*64},input_sha256={})
        cfg=dict(policy='endava-r66-a-plus-audit-v1',preflight_config_sha256='b'*64)
        legacy={'synthetic':'old config'}; history=Mock()
        history.direct.return_value=Path('synthetic-config')
        with patch('src.ml.research_r66_balanced_io.load',side_effect=[cfg,legacy]):
            self.assertEqual(pinned_preflight_config(plan,history),legacy)
        self.assertEqual(history.direct.call_args_list,[call(runtime,'a'*64),call(old,'b'*64)])

    def test_missing_audit_runtime_pin_stops_before_file_access(self):
        history=Mock()
        with self.assertRaisesRegex(ValueError,'source pin missing'):
            pinned_preflight_config(dict(source_sha256={},input_sha256={}),history)
        history.direct.assert_not_called()

    def test_missing_legacy_config_pin_has_no_unverified_fallback(self):
        history=Mock(); runtime='configs/praktikum09-r66-audit.json'
        with patch('src.ml.research_r66_balanced_io.load',return_value=dict(policy='endava-r66-a-plus-audit-v1')):
            with self.assertRaisesRegex(ValueError,'preflight config pin missing'):
                pinned_preflight_config(dict(source_sha256={runtime:'a'*64}),history)
        self.assertEqual(history.direct.call_count,1)

    def test_conflicting_legacy_config_pins_stop_before_loading_legacy_file(self):
        history=Mock(); runtime='configs/praktikum09-r66-audit.json'; old='configs/praktikum09-r6-preflight.json'
        plan=dict(source_sha256={runtime:'a'*64},input_sha256={old:'c'*64})
        cfg=dict(policy='endava-r66-a-plus-audit-v1',preflight_config_sha256='b'*64)
        with patch('src.ml.research_r66_balanced_io.load',return_value=cfg):
            with self.assertRaisesRegex(ValueError,'conflicting pins'): pinned_preflight_config(plan,history)
        self.assertEqual(history.direct.call_count,1)

    def test_legacy_config_hash_mismatch_is_propagated_without_retry(self):
        history=Mock(); runtime='configs/praktikum09-r66-audit.json'
        history.direct.side_effect=[Path('synthetic-runtime'),ValueError('hash mismatch: synthetic legacy config')]
        cfg=dict(policy='endava-r66-a-plus-audit-v1',preflight_config_sha256='b'*64)
        with patch('src.ml.research_r66_balanced_io.load',return_value=cfg):
            with self.assertRaisesRegex(ValueError,'hash mismatch'):
                pinned_preflight_config(dict(source_sha256={runtime:'a'*64}),history)
        self.assertEqual(history.direct.call_count,2)

    def fixture(self):
        labels=['1','1','3','3','3','3','3','3']
        groups=['mixed','rare','mixed','large','large','large','other','other']
        return labels,groups,('1','3')

    def payload(self,seed=90400):
        labels,groups,classes=self.fixture()
        return make_payload(labels,groups,seed,classes)

    def test_importance_corrected_objective_identity_for_nonconstant_losses(self):
        p=self.payload(); losses=np.arange(1,9,dtype=float)**2
        actual=np.dot(p['q'],p['corrected_weights']*losses)
        expected=np.dot(p['base_weights'],losses)/8
        self.assertAlmostEqual(actual,expected)

    def test_loss_uses_row_count_and_not_sum_of_weights(self):
        actual=loss_value([2,4,6],[3,1,2])
        self.assertAlmostEqual(actual,22/3)
        self.assertNotAlmostEqual(actual,22/6)

    def test_partial_effective_batch_denominator(self):
        losses=np.array([2,4,6]); weights=np.array([3,1,2])
        total=sum(float(np.dot(losses[a:a+2],weights[a:a+2]))/3 for a in (0,2))
        self.assertAlmostEqual(total,loss_value(losses,weights))

    def test_exact_three_epoch_draw_budget(self):
        p=self.payload()
        self.assertEqual(p['orders'].shape,(3,8)); self.assertEqual(p['orders'].dtype,np.int64)
        self.assertTrue(((p['orders']>=0)&(p['orders']<8)).all())

    def test_seed_reproducibility_and_local_rng(self):
        a=self.payload(); np.random.seed(42); np.random.random(100); b=self.payload()
        for k in a: np.testing.assert_array_equal(a[k],b[k])
        self.assertFalse(np.array_equal(a['orders'],self.payload(90401)['orders']))

    def test_payload_npz_memory_roundtrip(self):
        p=self.payload(); f=io.BytesIO(); np.savez(f,**p); f.seek(0); restored=read_payload(f)
        self.assertEqual({k:array_hash(v) for k,v in p.items()},{k:array_hash(v) for k,v in restored.items()})

    def test_hash_detects_changed_schedule(self):
        p=self.payload(); before=array_hash(p['orders']); p['orders'][0,0]=(p['orders'][0,0]+1)%8
        self.assertNotEqual(before,array_hash(p['orders']))

    def test_out_of_bounds_draw_stops_before_model_execution(self):
        p=self.payload(); p['orders'][0,0]=8
        with self.assertRaisesRegex(ValueError,'draws contract'): check_payload(p,*self.fixture())

    def test_corrected_weight_corruption_rejected(self):
        p=self.payload(); p['corrected_weights'][0]*=2
        with self.assertRaisesRegex(ValueError,'correction mismatch'): check_payload(p,*self.fixture())

    def test_native_weight_corruption_rejected(self):
        p=self.payload(); p['base_weights'][0]*=2
        with self.assertRaisesRegex(ValueError,'W03 drift'): check_payload(p,*self.fixture())

    def test_changed_sampling_policy_rejected(self):
        p=self.payload(); p['q'][:]=1/8; p['corrected_weights']=p['base_weights']/(8*p['q'])
        with self.assertRaisesRegex(ValueError,'S5a/W03 drift'): check_payload(p,*self.fixture())

    def test_missing_class_rejected(self):
        with self.assertRaisesRegex(ValueError,'missing inner class'): make_payload(['1'],['g'],1,('1','3'))

    def test_exposure_accounts_for_every_draw_without_claiming_new_information(self):
        p=self.payload(); labels,groups,classes=self.fixture(); report=exposure(p,labels,groups,classes)
        self.assertEqual(report['draws'],24); self.assertEqual(sum(r['draws'] for r in report['by_class'].values()),24)
        self.assertLessEqual(report['unique_rows'],8); self.assertLessEqual(report['unique_groups'],4)
        self.assertFalse(report['concentration_is_independent_sample_count'])

    def test_audit_parity_accepts_mass_and_rejects_changed_support(self):
        labels,groups,classes=self.fixture(); p=self.payload(); n=len(labels)
        entry=dict(draws=24,by_class={c:dict(rows=labels.count(c),class_probability=float(p['q'][np.array(labels)==c].sum()),
            objective_mass=dict(importance_corrected_W03=float(p['base_weights'][np.array(labels)==c].sum()/n))) for c in classes})
        audit_parity(p,labels,entry,classes)
        entry['by_class']['1']['rows']=3
        with self.assertRaisesRegex(ValueError,'exposure mismatch'): audit_parity(p,labels,entry,classes)

    def test_optimizer_steps_match_recorded_FT02_budgets(self):
        self.assertEqual([3*math.ceil(n/32) for n in (18086,18139,18179)],[1698,1701,1707])

    def test_scheduler_matches_warmup_and_last_nonzero_step(self):
        self.assertAlmostEqual(schedule(1,1000),.01)
        self.assertAlmostEqual(schedule(100,1000),1)
        self.assertAlmostEqual(schedule(1000,1000),1/900)
        with self.assertRaises(ValueError): schedule(0,1000)

    def test_checkpoint_tie_prefers_earliest_not_historical_epoch_three(self):
        m=dict(macro=.5,weighted=.6)
        self.assertGreater(selection_key('EC',m,1),selection_key('EC',m,3))
        self.assertGreater(selection_key('EC',dict(macro=.51,weighted=.4),3),selection_key('EC',m,1))

    def test_six_fit_ledger_order_and_exhaustion(self):
        b=Budget()
        for f in (0,1,2):
            for stage in ('encoder','hybrid'): b.record(stage,f)
        self.assertEqual(len(b.attempts),6)
        with self.assertRaises(ValueError): b.record('encoder',0)

    def test_hybrid_cannot_precede_encoder_or_skip_fold(self):
        b=Budget()
        with self.assertRaises(ValueError): b.record('hybrid',0)
        b.record('encoder',0)
        with self.assertRaises(ValueError): b.record('encoder',1)

    def test_new_run_path_rejects_foreign_and_closed_locations_before_io(self):
        for name in ('../other','runs/p097r6neural-20261127T143259Z-c788347c','data/final_test.csv'):
            with self.assertRaisesRegex(ValueError,'B run path'): run_path(name)

    def test_worker_requires_matching_claim_and_ticket(self):
        fake=Path('unused_synthetic_run')
        claim=dict(policy='endava-r66-b-s5a-icw03-v1',run='synthetic',plan_sha256='pin')
        plan=dict(source_sha256={'a':'b'})
        ticket=dict(stage='encoder',fold=0,plan_sha256='wrong')
        with patch('src.ml.research_r66_balanced_io.run_path',return_value=fake), \
             patch('src.ml.research_r66_balanced_io.safe',return_value=Path('unused')), \
             patch('src.ml.research_r66_balanced_io.verified',return_value=Path('unused')), \
             patch('src.ml.research_r66_balanced_io.source_hashes',return_value={'a':'b'}), \
             patch('src.ml.research_r66_balanced_io.load',side_effect=[claim,plan,ticket]), \
             patch.object(Path,'exists',return_value=False):
            with self.assertRaisesRegex(ValueError,'worker ticket'): worker_contract('synthetic',0,'encoder')

    def test_timed_out_semantic_process_is_killed_without_retry(self):
        from scripts.run_praktikum09_r66_balanced import child
        with patch('scripts.run_praktikum09_r66_balanced.semantic_python',return_value=Path('synthetic-python')), \
             patch('scripts.run_praktikum09_r66_balanced.subprocess.Popen') as factory:
            proc=factory.return_value; proc.poll.return_value=None
            proc.communicate.side_effect=subprocess.TimeoutExpired('synthetic',1)
            with self.assertRaises(subprocess.TimeoutExpired): child({},['--fit-worker','0'],1)
            proc.kill.assert_called_once(); proc.wait.assert_called_once(); factory.assert_called_once()

    def test_interrupted_semantic_process_is_killed_without_retry(self):
        from scripts.run_praktikum09_r66_balanced import child
        with patch('scripts.run_praktikum09_r66_balanced.semantic_python',return_value=Path('synthetic-python')), \
             patch('scripts.run_praktikum09_r66_balanced.subprocess.Popen') as factory:
            proc=factory.return_value; proc.poll.return_value=None; proc.communicate.side_effect=KeyboardInterrupt
            with self.assertRaises(KeyboardInterrupt): child({},['--fit-worker','0'],900)
            proc.kill.assert_called_once(); factory.assert_called_once()

    def test_paired_errors_keep_original_class_support(self):
        truth={'a':('1','0','0'),'b':('3','0','1')}
        r=paired(truth,['a','b'],{'a':'1','b':'1'},{'a':'3','b':'3'})
        self.assertEqual(r['1']['corrected'],1); self.assertEqual(r['3']['regressed'],1)
        with self.assertRaises(ValueError): paired(truth,['a','b'],{'a':'1'},{'a':'1','b':'3'})

    def test_metric_rejects_incomplete_probabilities(self):
        truth={'a':('1','0','0')}
        with self.assertRaisesRegex(ValueError,'coverage'): metric(truth,['a'],{})
        with self.assertRaisesRegex(ValueError,'probabilities'): metric(truth,['a'],{'a':[.1]*9})

    def test_postfit_geometry_is_bounded_descriptive_readout(self):
        a=np.array([[1,0],[0,1],[1,0]],dtype=np.float32)
        truth={'a':('1','0','0'),'b':('3','0','1'),'c':('1','0','0')}
        r=geometry_health(a,['a','b'],['c'],truth,0)
        self.assertEqual(r['by_class']['1']['top5_any_same'],1)
        self.assertEqual(r['by_class']['1']['margin']['median'],1)
        self.assertFalse(r['new_KNN_classifier'])


if __name__=='__main__': unittest.main()
