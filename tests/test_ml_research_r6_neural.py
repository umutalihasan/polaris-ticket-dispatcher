import unittest
import numpy as np
from src.ml.research_r6_neural import *

class NeuralContractTests(unittest.TestCase):
    def fixture(self):
        truth={}; folds={}; groups={}
        for f in range(3):
            for j in range(90):
                i=f'{f}-{j}'; truth[i]=('1' if j%2 else '3','0',str(j%3)); folds[i]=f; groups[i]=f'{f}-{j//2}'
        return truth,folds,groups
    def test_budget(self):
        self.assertEqual(len(CANDIDATES)*3,OUTER_FITS); self.assertEqual(OUTER_FITS,12)
        self.assertTrue(all(a*b==32 for a,b,_ in ATTEMPTS))
    def test_split_reproducible(self):
        t,f,g=self.fixture(); a=split('EU',0,t,f,g); self.assertEqual(a,split('EU',0,t,f,g))
        tr,iv,ov,_=a; self.assertEqual(set(tr)|set(iv)|set(ov),set(t)); self.assertTrue(.1<len(iv)/(len(tr)+len(iv))<.3)
    def test_group_isolation(self):
        t,f,g=self.fixture(); a,b,c,_=split('EU',0,t,f,g)
        self.assertFalse({g[i] for i in a}&{g[i] for i in b}); self.assertFalse({g[i] for i in a+b}&{g[i] for i in c})
    def test_outer_labels_do_not_select_inner(self):
        t,f,g=self.fixture(); a=split('EU',0,t,f,g); t={i:(x[0],x[1],str((int(x[2])+1)%3)) if f[i]==0 else x for i,x in t.items()}; self.assertEqual(a,split('EU',0,t,f,g))
    def test_missing_inner_class(self):
        t,f,g=self.fixture(); t={i:('1','0','0') for i in t}; self.assertRaises(ValueError,split,'EU',0,t,f,g)
    def test_weights(self):
        y=np.array([0,0,0,1,2]); w=weight_vector(y,3); self.assertAlmostEqual(w[y].mean(),1); self.assertAlmostEqual(w[1]/w[0],3**.75)
    def test_missing_weight_class(self): self.assertRaises(ValueError,weight_vector,[0,0,1],3)
    def test_checkpoint_tie(self):
        m=metrics([0,1,2],[0,1,2],LABELS['EU']); self.assertGreater(selection_key('EU',m,1),selection_key('EU',m,2))
    def test_checkpoint_recall_constraint(self):
        m=metrics([0,0,1,2],[0,1,1,2],LABELS['EU']); r=metrics([0,0,1,2],[0,0,0,0],LABELS['EU']); self.assertGreater(selection_key('EU',r,2),selection_key('EU',m,1))
    def test_serving_gate(self):
        t={'a':('1','0','0'),'b':('3','0','0'),'c':('4','0','1'),'d':('5','0','2'),'e':('6','1','3'),'f':('7','1','3')}; gate={'a':'0','b':'1','c':'0','d':'0','e':'0','f':'1'}; probs={'a':[.8,.1,.1],'b':[.8,.1,.1],'c':[.1,.8,.1],'d':[.1,.1,.8],'e':[.8,.1,.1]}
        r,p=evaluate('EU',t,gate,probs); self.assertEqual(r['oracle_u0']['recall'],1.); self.assertEqual(r['end_to_end_u0']['recall'],.5); self.assertEqual(r['end_to_end_u0']['precision'],.5); self.assertEqual(r['gate_lost_u0'],1); self.assertEqual(p['f'],'3'); self.assertEqual(r['conditional']['n'],6)
        self.assertRaises(ValueError,evaluate,'EU',t,gate,{k:v for k,v in probs.items() if k!='e'})
    def test_bad_serving_probability(self):
        t={'a':('1','0','0'),'b':('3','1','3')}; g={'a':'0','b':'0'}; self.assertRaises(ValueError,evaluate,'EU',t,g,{'a':[1,0,0],'b':[1,1,1]})
    def test_joint_scope(self):
        t={'a':('1','0','0'),'b':('99','1','3')}; self.assertEqual(joint(t,{'a':'1'},{'a':'0','b':'3'}),dict(n=1,correct=1,accuracy=1.))
    def test_metric_zero_class(self):
        r=metrics([0,0],[0,0],LABELS['EU']); self.assertAlmostEqual(r['macro'],1/3); self.assertIsNone(r['per_class'][1]['precision'])
    def test_fit_sequence_with_stub(self):
        # CPU-only controller contract, not a transformer or CUDA test.
        from unittest.mock import patch
        import tempfile
        from pathlib import Path
        from src.ml import research_r6_neural_gpu as gpu
        import sys
        from types import ModuleType
        fake=ModuleType("safetensors.torch"); fake.save_file=lambda state,path:Path(path).write_bytes(b"stub")
        class DummyOpt:
            param_groups=[{'base_lr':2e-5,'lr':2e-5}]
        class DummyModel:
            def __init__(self,*args): self.restored=False; self.epoch=0
            def tokens(self,rows):
                if rows[0]['subject']=='outer':
                    if not self.restored: raise AssertionError('outer accessed early')
                    if any('urgency' in r for r in rows): raise AssertionError('outer label supplied')
                return [[1,2] for _ in rows],0
            def mode(self,training): pass
            def update(self,*args): return 1.,.1
            def predict(self,seq,batch): return np.eye(3,dtype=np.float32)[np.arange(len(seq))%3]
            def state(self): self.epoch+=1; return {'encoder.weight':self.epoch}
            def restore(self,state): self.restored=True
            def resource(self): return {}
        tr=[dict(subject='train',text='',urgency=str(i%3)) for i in range(9)]; iv=[dict(subject='inner',text='',urgency=str(i%3)) for i in range(6)]; ov=[dict(subject='outer',text='') for _ in range(3)]
        with tempfile.TemporaryDirectory() as d,patch.object(gpu,'Model',DummyModel),patch.object(gpu,'optimizer',lambda m:DummyOpt()),patch.dict(sys.modules,{'safetensors.torch':fake}):
            p,res=gpu.fit(Path(d),'S01','EU',LABELS['EU'],tr,iv,ov,(8,4,False),1,Path(d)/'a.safetensors'); self.assertEqual(res['selected_epoch'],1); self.assertEqual(res['optimizer_steps'],3); self.assertEqual(p.shape,(3,3))
