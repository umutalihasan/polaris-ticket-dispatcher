import unittest
import numpy as np
from src.ml.research_r6_hybrid import *

class HybridTests(unittest.TestCase):
    def setUp(self):
        self.truth={'a':('1','0','0'),'b':('3','1','3'),'c':('4','0','1'),'d':('0','0','2'),'e':('5','1','3')}
        self.folds={'a':0,'b':0,'c':1,'d':1,'e':2}; self.gate={'a':'1','b':'0','c':'0','d':'0','e':'1'}
    def test_ec_scope(self): self.assertEqual(scopes('EC',0,self.truth,self.folds,self.gate),(['c','e'],['a','b']))
    def test_eu_union(self): self.assertEqual(scopes('EU',0,self.truth,self.folds,self.gate),(['c','d'],['a','b']))
    def test_id_order(self): self.assertNotEqual(id_hash(['a','b']),id_hash(['b','a']))
    def test_budget(self):
        b=Budget()
        for c,*_ in CANDIDATES:
            for f in range(3): b.record(c,f)
        self.assertEqual(len(b.attempts),6)
        with self.assertRaises(ValueError): b.record('R6-H01',0)
    def test_checkpoint(self):
        s={'task':'EC','fold':0}; r={'candidate':'R6-FT02','task':'EC','encoder':'S02','fold':0,'status':'completed','split':s,'training':{'selection_scope':'inner_group_holdout_only'},'checkpoint_sha256':'hash',**{k:False for k in ('validation_read','final_test_read','freeze_authorized','deployable')}}; files={checkpoint_path('R6-H01',0):'hash'}
        self.assertEqual(check_checkpoint('R6-H01',0,r,s,files),'hash')
        for k,v in [('fold',1),('task','EU'),('checkpoint_sha256','bad'),('validation_read',True)]:
            with self.assertRaises(ValueError): check_checkpoint('R6-H01',0,{**r,k:v},s,files)
    def test_bad_candidate(self):
        with self.assertRaises(ValueError): checkpoint_path('R6-FT01',0)
    def test_array(self):
        a=np.zeros((2,768),np.float32); a[1,0]=1; validate_array(a,2)
        for bad in (a.astype(float),a[:,:384],a*2):
            with self.assertRaises(ValueError): validate_array(bad,2)
        a[0,0]=np.nan
        with self.assertRaises(ValueError): validate_array(a,2)
    def test_scores_reordered(self):
        v=dict(classes=['2','0','1'],scores=[[.2,.7,.1]],predictions=['0'],score_semantics='raw_probability'); np.testing.assert_allclose(probabilities(v,'EU',1),[[.7,.1,.2]])
    def test_scores_bad(self):
        v=dict(classes=['0','1','2'],scores=[[.2,.7,.1]],predictions=['1'],score_semantics='raw_probability')
        for k,val in [('scores',[[.2,.8,.1]]),('predictions',['2']),('score_semantics','raw_margin'),('classes',['0','0','2'])]:
            with self.assertRaises(ValueError): probabilities({**v,k:val},'EU',1)
    def test_r4_real_synthetic_fit(self):
        import pandas as pd
        from src.ml import research_r4 as r4
        from threadpoolctl import threadpool_limits
        for _,task,_,anchor in CANDIDATES:
            labels=LABELS[task]; y=np.repeat(labels,4); x=pd.DataFrame({'subject':['service issue class'+k for k in y],'text':['ticket support class'+k for k in y]}); a=np.zeros((len(x),768),np.float32); a[:,0]=1
            s=next(z for z in r4.specs() if z['id']==anchor)
            with threadpool_limits(limits=1): v=r4.fit_hybrid(s,x,y,x,a,a)
            self.assertEqual(probabilities(v,task,len(x)).shape,(len(x),len(labels)))
