"""Synthetic contracts only: no fit, no real dataset, no model loading."""
from copy import deepcopy
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
from src.ml.polaris_artifact_contract import (SPECS,FLAGS,candidate_id,validate_configuration,
    safe_name,counts_match,check_frame,snapshot,check_reload,logloss,apparent_gap,
    accounting,check_attempt,check_run)
from src.ml.polaris_artifact_io import ROOT,configuration,dump,child_event_allowed,export_target

def setUpModule():
    global support,env_patch
    support=tempfile.TemporaryDirectory(prefix='polaris_artifact_contracts_')
    env_patch=patch.dict(os.environ,{'MPLBACKEND':'Agg','MPLCONFIGDIR':str(Path(support.name)/'mplconfig')})
    env_patch.start()

def tearDownModule():
    env_patch.stop(); support.cleanup()

class ArtifactContracts(unittest.TestCase):
    def test_approved_pair_and_budget_cannot_expand(self):
        c=deepcopy(configuration()); c['fit_budget']=3
        with self.assertRaisesRegex(ValueError,'budget/train'): validate_configuration(c)
        c=deepcopy(configuration()); c['specs']['PP']['model']='M00'
        with self.assertRaisesRegex(ValueError,'authorization/spec'): validate_configuration(c)

    def test_only_subject_and_text_enter_factory(self):
        f=pd.DataFrame([dict(id='a',subject='s',text='body',department='d',priority='p')])
        c=dict(train_rows=1,label_counts={'PD':{'d':1},'PP':{'p':1}})
        check_frame(f,c)
        with self.assertRaisesRegex(ValueError,'schema'):
            check_frame(f.assign(operator_decision='d'),c)

    def test_native_support_changes_rejected(self):
        with self.assertRaisesRegex(ValueError,'support'): counts_match(['a','a'],{'a':1,'b':1})

    def test_department_historical_factory_parameters(self):
        from src.ml.optimization import Candidate,pipeline_factory
        m,kwargs,weights=pipeline_factory(Candidate(**SPECS['PD']),np.array(['a','a','b']))
        self.assertEqual(kwargs,{})
        self.assertEqual(m['classifier'].C,3)
        self.assertEqual(m['classifier'].class_weight,'balanced')
        self.assertEqual(m['classifier'].max_iter,500)
        self.assertEqual(m['classifier'].random_state,42)
        self.assertAlmostEqual(sum(weights[y] for y in ['a','a','b'])/3,1.)

    def test_priority_W03_sample_weights_and_SVC_parameters(self):
        from src.ml.optimization import Candidate,pipeline_factory
        y=np.array(['a','a','a','b'])
        m,kwargs,weights=pipeline_factory(Candidate(**SPECS['PP']),y)
        clf=m['classifier']; self.assertEqual(clf.C,1); self.assertEqual(clf.max_iter,5000)
        self.assertEqual(clf.tol,.0001); self.assertEqual(clf.random_state,42)
        self.assertIsNone(clf.class_weight)
        self.assertEqual(set(kwargs),{'classifier__sample_weight'})
        np.testing.assert_array_equal(kwargs['classifier__sample_weight'],[weights[v] for v in y])
        self.assertAlmostEqual(float(np.mean(kwargs['classifier__sample_weight'])),1.)
        self.assertAlmostEqual(weights['b']/weights['a'],3**.75)

    def test_feature_contract_word_char_join_is_unchanged(self):
        from src.ml.optimization import Candidate,pipeline_factory
        m,_,_=pipeline_factory(Candidate(**SPECS['PD']),np.array(['a','b']))
        branches=dict(m['features'].transformer_list)
        word=branches['word'].steps[-1][1]; char=branches['char'].steps[-1][1]
        self.assertEqual(word.ngram_range,(1,2)); self.assertEqual(word.max_features,60000)
        self.assertEqual(char.analyzer,'char_wb'); self.assertEqual(char.ngram_range,(3,5))
        self.assertEqual(char.max_features,100000); self.assertEqual(word.min_df,2)
        self.assertEqual(char.min_df,2)
        self.assertTrue(all(b.steps[0][1].field=='join' and b.steps[0][1].policy=='N00' for b in branches.values()))

    def test_closed_paths_rejected_without_opening_any_file(self):
        self.assertEqual(safe_name('data/train.csv').as_posix(),'data/train.csv')
        for name in ('data/validation.csv','data/holdout.csv','data/external/endava-real/prepared/train.csv',
            '../data/train.csv','runs/x/final_test/predictions.csv'):
            with self.assertRaises(ValueError): safe_name(name)
        with self.assertRaisesRegex(ValueError,'data/runs'): export_target(ROOT/'data/accidental.zip')
        with self.assertRaisesRegex(ValueError,'data/runs'): export_target(ROOT/'runs/accidental.zip')

    def test_probability_order_and_simplex_enforced(self):
        result=snapshot(['a','b'],['b'],[[.2,.8]],'raw_probability_not_calibrated')
        self.assertEqual(result['rows'][0]['confidence'],.8)
        with self.assertRaisesRegex(ValueError,'argmax'): snapshot(['a','b'],['a'],[[.2,.8]],'raw_probability_not_calibrated')
        with self.assertRaisesRegex(ValueError,'probability'): snapshot(['a','b'],['b'],[[.2,1.8]],'raw_probability_not_calibrated')

    def test_margin_confidence_remains_null(self):
        result=snapshot(['a','b'],['a'],[[8.,-5.]],'raw_margin_confidence_null')
        self.assertIsNone(result['rows'][0]['confidence'])
        self.assertEqual(result['rows'][0]['scores'],[8.,-5.])
        with self.assertRaisesRegex(ValueError,'finite'): snapshot(['a','b'],['a'],[[math.inf,0.]],'raw_margin_confidence_null')

    def test_changed_reload_scores_or_predictions_rejected(self):
        before=snapshot(['a','b'],['a'],[[.8,.2]],'raw_probability_not_calibrated')
        check_reload(before,deepcopy(before))
        tiny=deepcopy(before); tiny['rows'][0]['confidence']+=1e-14
        tiny['rows'][0]['scores'][0]+=1e-14
        check_reload(before,tiny)
        changed=deepcopy(before); changed['rows'][0]['scores'][0]=.7
        with self.assertRaisesRegex(ValueError,'serialization'): check_reload(before,changed)

    def test_CE_diagnostic_excludes_regularization_and_uses_weight_sum(self):
        out=logloss(['a','b'],['a','b'],[[.8,.2],[.1,.9]],{'a':2.,'b':1.})
        self.assertAlmostEqual(out['weighted_CE_without_L2'],(-2*math.log(.8)-math.log(.9))/3)
        self.assertFalse(out['optimizer_objective_or_epoch_loss_claimed'])

    def test_train_OOF_gap_never_claims_independent_overfit_proof(self):
        gap=apparent_gap({'macro':1.},{'macro':.99})
        self.assertAlmostEqual(gap['train_minus_historical_OOF_macro'],.01)
        self.assertFalse(gap['overfitting_absence_proven'])
        self.assertFalse(gap['per_epoch_validation_curve_available'])

    def test_partial_fit_accounting_and_budget_cap(self):
        out=accounting(1,2); self.assertEqual(out['cumulative_completed_97_fits'],386)
        self.assertEqual(out['unused_nested_inner_fits'],24)
        for completed,started in ((2,1),(3,3),(0,3)):
            with self.assertRaisesRegex(ValueError,'ledger'): accounting(completed,started)

    def test_attempt_order_and_identity_are_fixed(self):
        plan={'run':'runs/p097polarisart-20261128T000000Z-12345678'}
        a=dict(run=plan['run'],task='PP',ordinal=2,candidate=candidate_id(SPECS['PP']),fit_budget=2,retry_allowed=False)
        check_attempt('PP',a,plan); a['ordinal']=1
        with self.assertRaisesRegex(ValueError,'attempt'): check_attempt('PP',a,plan)

    def test_arbitrary_or_historical_run_reference_rejected(self):
        check_run('runs/p097polarisart-20261128T000000Z-12345678')
        for ref in ('runs/old','runs/p097polarisart-../../x','data/train.csv'):
            with self.assertRaisesRegex(ValueError,'run identity'): check_run(ref)

    def test_exclusive_receipt_preserves_existing_file(self):
        with tempfile.TemporaryDirectory(prefix='polaris_receipt_') as folder:
            p=Path(folder)/'claim.json'; dump(p,{'n':1})
            with self.assertRaises(FileExistsError): dump(p,{'n':2})
            self.assertEqual(json.loads(p.read_text(encoding='utf-8')),{'n':1})

    def test_Windows_and_list_subprocess_event_forms(self):
        exe=str(ROOT/'.venv/Scripts/python.exe'); cmd=[exe,'-B','-m','example']
        approved={tuple(cmd),subprocess.list2cmdline(cmd)}
        self.assertTrue(child_event_allowed((exe,cmd,ROOT,{}),approved))
        self.assertTrue(child_event_allowed((exe,subprocess.list2cmdline(cmd),ROOT,{}),approved))
        self.assertFalse(child_event_allowed((None,cmd,ROOT,{}),approved))
        self.assertFalse(child_event_allowed((exe,cmd,ROOT.parent,{}),approved))
        self.assertFalse(child_event_allowed((exe,cmd+['--extra'],ROOT,{}),approved))

    def test_guard_blocks_unlisted_synthetic_data_and_enumeration(self):
        code=r'''import sys
from pathlib import Path
import src.ml.polaris_artifact_io as io
io.ROOT=Path(sys.argv[1]); io.guard(['data/train.csv'],[],set())
assert (io.ROOT/'data/train.csv').read_text()=='synthetic'
for fn in (lambda:(io.ROOT/'data/validation.csv').read_text(),lambda:list((io.ROOT/'runs').iterdir())):
    try: fn()
    except ValueError: pass
    else: raise AssertionError('guard failed')
'''
        with tempfile.TemporaryDirectory(prefix='polaris_fake_root_') as folder:
            root=Path(folder); (root/'data').mkdir(); (root/'runs').mkdir()
            (root/'data/train.csv').write_text('synthetic')
            (root/'data/validation.csv').write_text('fake_closed_fixture')
            p=subprocess.run([sys.executable,'-B','-c',code,str(root)],cwd=ROOT,capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr)

    def test_runtime_scratch_writes_and_enumeration_are_confined(self):
        code=r'''import sys
from pathlib import Path
import src.ml.polaris_artifact_io as io
io.ROOT=Path(sys.argv[1]); scratch=io.ROOT/'runs/scratch'
io.guard([], [scratch],set(),[scratch])
(scratch/'font-cache.json').write_text('{}')
assert len(list(scratch.iterdir()))==1
try: (io.ROOT/'outside.txt').write_text('blocked')
except ValueError: pass
else: raise AssertionError('outside write allowed')
'''
        with tempfile.TemporaryDirectory(prefix='polaris_fake_scratch_') as folder:
            root=Path(folder); (root/'runs').mkdir(); (root/'runs/scratch').mkdir()
            p=subprocess.run([sys.executable,'-B','-c',code,str(root)],cwd=ROOT,capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr)

if __name__=='__main__': unittest.main(verbosity=2)
