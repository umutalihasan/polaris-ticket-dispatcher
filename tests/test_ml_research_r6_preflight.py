import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from src.ml import research_r6_preflight as r


class R6PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.root=Path(self.temp.name)
    def tearDown(self): self.temp.cleanup()
    def file(self,name,text):
        p=self.root/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(text,encoding='utf-8'); return p
    def test_path_block(self):
        for name in ('../data/train.csv','data/validation.csv','data/test.csv','data/final_test.csv','data/holdout.csv','C:/x','data\\train.csv'):
            with self.assertRaises(ValueError): r.safe(self.root,name)
    def test_hash_mismatch(self):
        self.file('data/train.csv','hello')
        with self.assertRaises(ValueError): r.verified(self.root,'data/train.csv','0'*64)
    def test_manifest_tamper(self):
        run='runs/p097-20261126T130859Z-31a840f3'; p=self.file(run+'/registry.json','[]'); m=self.file(run+'/manifest.json',json.dumps({'status':'completed','files':{'registry.json':r.digest(p)}})); pin=r.digest(m)
        self.assertEqual(len(r.manifest(self.root,run,pin)),1); p.write_text('[1]')
        with self.assertRaises(ValueError): r.manifest(self.root,run,pin)
    def test_fold_coverage(self):
        p=self.file('folds.csv','id,fold,group\na,0,x\nb,1,y\nc,2,z\n'); self.assertEqual(r.folds_index(p,{'a','b','c'}),({'a':0,'b':1,'c':2},3))
        p.write_text('id,fold,group\na,0,x\nb,1,x\nc,2,z\n')
        with self.assertRaises(ValueError): r.folds_index(p,{'a','b','c'})
    def fixture(self,header='id,fold,y_true,y_pred,score_0,score_1,score_2',body='a,0,0,0,0.8,0.1,0.1\nb,1,1,2,0.1,0.2,0.7\nc,2,2,2,0.1,0.1,0.8\n'):
        p=self.file('oof.csv',header+'\n'+body)
        candidate={'id':'EU-X','spec':{'task':'EU'},'score_semantics':'raw_probability','metrics':{'labels':['0','1','2'],'confusion_matrix':[[1,0,0],[0,0,1],[0,0,1]]}}
        train={'a':('4','0','0'),'b':('4','0','1'),'c':('4','0','2'),'d':('4','1','3')}; folds={'a':0,'b':1,'c':2,'d':0}
        return p,candidate,train,folds,{'category_labels':['4']}
    def test_score_alignment(self):
        x,_=r.score_inventory(*self.fixture()); self.assertTrue(x['usable_scores']); self.assertEqual(x['scope_rows'],3)
    def test_bad_fold(self):
        with self.assertRaises(ValueError): r.score_inventory(*self.fixture(body='a,1,0,0,0.8,0.1,0.1\nb,1,1,2,0.1,0.2,0.7\nc,2,2,2,0.1,0.1,0.8\n'))
    def test_unknown_scores(self):
        x,_=r.score_inventory(*self.fixture(header='id,fold,y_true,y_pred,a,b,c')); self.assertFalse(x['usable_scores']); self.assertEqual(x['status'],'HARD_LABELS_VERIFIED')
    def test_score_policy_mismatch(self):
        x,_=r.score_inventory(*self.fixture(body='a,0,0,0,0.1,0.8,0.1\nb,1,1,2,0.1,0.2,0.7\nc,2,2,2,0.1,0.1,0.8\n')); self.assertEqual(x['status'],'SCORE_POLICY_REVIEW')
    def test_nonfinite(self):
        with self.assertRaises(ValueError): r.score_inventory(*self.fixture(body='a,0,0,0,nan,0.1,0.1\nb,1,1,2,0.1,0.2,0.7\nc,2,2,2,0.1,0.1,0.8\n'))
    def test_ambiguous_schema(self):
        x,_=r.score_inventory(*self.fixture(header='id,ticket_id,y_true,y_pred,score_0,score_1,score_2')); self.assertEqual(x['status'],'BLOCKED_SCHEMA')
    def test_wrong_truth(self):
        with self.assertRaises(ValueError): r.score_inventory(*self.fixture(body='a,0,1,0,0.8,0.1,0.1\nb,1,1,2,0.1,0.2,0.7\nc,2,2,2,0.1,0.1,0.8\n'))
    def test_policy(self):
        c=json.loads((Path(__file__).resolve().parents[1]/'configs/praktikum09-r6-preflight.json').read_text()); self.assertEqual(c['new_cv_fits'],0); self.assertEqual(len(c['runs']),14); self.assertEqual(len(c['sources']),48); self.assertFalse(c['taxonomy']['primary_codebook_verified'])

    def test_missing_semantics(self):
        args=list(self.fixture()); del args[1]['score_semantics']
        x,_=r.score_inventory(*args); self.assertFalse(x['oracle_scores_usable']); self.assertEqual(x['status'],'SCORE_POLICY_REVIEW')
    def test_invalid_probability(self):
        args=self.fixture(body='a,0,0,0,0.8,0.3,0.1\nb,1,1,2,0.1,0.2,0.7\nc,2,2,2,0.1,0.1,0.8\n')
        with self.assertRaises(ValueError): r.score_inventory(*args)
    def test_negative_margin_valid(self):
        args=list(self.fixture(body='a,0,0,0,-1,-3,-5\nb,1,1,2,-5,-3,-1\nc,2,2,2,-3,-5,-1\n')); args[1]['score_semantics']='raw_margin'
        x,_=r.score_inventory(*args); self.assertTrue(x['oracle_scores_usable']); self.assertEqual(x['score_semantics'],['margin'])
    def test_serving_missing(self):
        x,_=r.score_inventory(*self.fixture(),serving={'a','c','d'})
        self.assertTrue(x['oracle_scores_usable']); self.assertFalse(x['serving_scores_usable']); self.assertEqual(x['serving_missing_score_rows'],1); self.assertIsNone(x['u0_end_to_end']['precision'])
    def test_serving_complete(self):
        args=self.fixture(body='a,0,0,0,0.8,0.1,0.1\nb,1,1,2,0.1,0.2,0.7\nc,2,2,2,0.1,0.1,0.8\nd,0,3,0,0.8,0.1,0.1\n')
        x,_=r.score_inventory(*args,serving={'a','c','d'}); self.assertTrue(x['serving_scores_usable']); self.assertEqual(x['gate_false_positive_verified_score_rows'],1); self.assertEqual(x['u0_end_to_end']['precision'],.5)
    def test_gate_false_negative(self):
        x,_=r.score_inventory(*self.fixture(),serving={'b','c'}); self.assertEqual(x['u0_end_to_end']['recall'],0); self.assertEqual(x['u0_end_to_end']['gate_lost_u0'],1)
    def test_gpu_budget(self):
        m=2**20; self.assertEqual(r.gpu_budget(5130*m,6144*m),4618*m); self.assertEqual(r.gpu_budget(6144*m,6144*m),5120*m)
        with self.assertRaises(ValueError): r.gpu_budget(512*m,6144*m)
    def test_revised_policy(self):
        c=json.loads((Path(__file__).resolve().parents[1]/'configs/praktikum09-r6-preflight.json').read_text()); r.policy(c); c['gpu_cap_mib']=6144
        with self.assertRaises(ValueError): r.policy(c)
    def test_serving_probability_invalid(self):
        args=self.fixture(body='a,0,0,0,0.8,0.1,0.1\nb,1,1,2,0.1,0.2,0.7\nc,2,2,2,0.1,0.1,0.8\nd,0,3,0,1.1,0.1,0.1\n')
        with self.assertRaises(ValueError): r.score_inventory(*args,serving={'a','d'})

    def test_gpu_fallback_isolated(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from scripts import run_praktikum09_r6_preflight as runner
        c=json.loads((Path(__file__).resolve().parents[1]/runner.CONFIG).read_text())
        def reply(i,status):
            return SimpleNamespace(returncode=0,stderr='',stdout='R6_GPU_ATTEMPT_JSON:'+json.dumps({'attempt':c['gpu_attempts'][i],'status':status}))
        with patch.object(runner.sys,'version_info',(3,13,5)), patch.object(runner.subprocess,'run',side_effect=[reply(0,'memory_limit'),reply(1,'synthetic_architecture_smoke_pass')]) as call:
            out=runner.gpu(c,'S01'); self.assertEqual(len(out['attempts']),2); self.assertEqual(call.call_count,2)
            self.assertEqual(call.call_args_list[1].args[0][-1],'1')
    def test_gpu_nonmemory_no_retry(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from scripts import run_praktikum09_r6_preflight as runner
        c=json.loads((Path(__file__).resolve().parents[1]/runner.CONFIG).read_text())
        with patch.object(runner.sys,'version_info',(3,13,5)), patch.object(runner.subprocess,'run',return_value=SimpleNamespace(returncode=1,stderr='error',stdout='')) as call:
            out=runner.gpu(c,'S02'); self.assertEqual(call.call_count,1); self.assertEqual(out['status'],'synthetic_smoke_blocked'); self.assertFalse(out['fallback_exhausted'])
