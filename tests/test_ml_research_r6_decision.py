import unittest
import numpy as np
from src.ml.research_r6_decision import (matrix,measures,category_policies,score_key,sweep,curve_rows,binary_ap,baseline_urgency,summarize_curve)

class R6DecisionTests(unittest.TestCase):
    def fixture(self):
        y=np.array([0,0,1,2,3,1,2,0]); scores=np.array([[.4,.5,.1],[.2,.4,.4],[.4,.5,.1],[.1,.2,.7],[.7,.2,.1],[.1,.8,.1],[.1,.4,.5],[.4,.4,.2]])
        old=scores.argmax(1); o=y!=3; s=np.array([True,False,True,True,True,True,False,True]); mask=np.array([True,True,False,True,True,True,True,False]); return y,scores,old,o,s,{'a':(mask,4)}
    def test_sweep_bruteforce_all_families(self):
        y,x,old,o,s,masks=self.fixture()
        for family in ('P01','P02','P03'):
            r=sweep(y,x,old,o,s,masks,family); key=score_key(x,family); rival=x[:,1:].argmax(1)+1
            for j,t in enumerate(r['thresholds']):
                p=np.where((key>=t) if j else np.zeros(len(y),bool),0,rival); cond=np.where(s,p,3); oldcond=np.where(s,old,3)
                np.testing.assert_array_equal(r['oracle_cm'][j],matrix(y[o],p[o],3)); np.testing.assert_array_equal(r['conditional_cm'][j],matrix(y,cond,4))
                self.assertEqual(r['joint']['a'][j],int((masks['a'][0]&(y==cond)).sum())+4)
                self.assertEqual(r['oracle_corrected'][j],int((o&(p==y)&(old!=y)).sum())); self.assertEqual(r['oracle_regressed'][j],int((o&(p!=y)&(old==y)).sum()))
                self.assertEqual(r['conditional_corrected'][j],int(((cond==y)&(oldcond!=y)).sum())); self.assertEqual(r['conditional_regressed'][j],int(((cond!=y)&(oldcond==y)).sum()))
    def test_gate_false_positive_and_negative(self):
        y,x,old,o,s,m=self.fixture(); r=sweep(y,x,old,o,s,m,'P01'); rows=list(curve_rows('a','P01',r,4)); end=rows[-1]
        self.assertEqual(end['e2e_tp'],2); self.assertEqual(end['e2e_fn'],1); self.assertEqual(end['e2e_fp'],4); self.assertEqual(end['oracle_tp'],3)
        self.assertAlmostEqual(end['e2e_fpr'],4/9)
    def test_baseline(self):
        y,x,old,o,s,m=self.fixture(); oc,cc,j=baseline_urgency(y,old,o,s,4,m); self.assertEqual(oc.sum(),7); self.assertEqual(cc.sum(),12); self.assertEqual(j['a'],int((m['a'][0]&(np.where(s,old,3)==y)).sum())+4)
    def test_exact_tied_threshold(self):
        y,x,old,o,s,m=self.fixture(); r=sweep(y,x,old,o,s,m,'P01'); self.assertEqual(len(r['thresholds']),1+len(set(x[:,0]))); self.assertTrue(np.isnan(r['thresholds'][0]))
    def test_relative_endpoints(self):
        x=np.array([[1.,0.,0.],[0.,1.,0.],[.2,.4,.4]]); np.testing.assert_allclose(score_key(x,'P02'),[1,0,1/3]); np.testing.assert_allclose(score_key(x,'P03'),[1,-1,-.2])
    def test_average_precision_ties(self): self.assertAlmostEqual(binary_ap(np.array([.9,.5,.5,.1]),np.array([True,False,True,False])),(1+2/3)/2)
    def test_category_grid_anchor_and_tie(self):
        labels=['1','3','4','5','6','7','8','9','11','12']; y=np.array([0,1,2]); x=np.zeros((3,10)); x[:,:3]=[[.2,.2,.6],[.1,.3,.6],[.2,.2,.6]]; old=x.argmax(1); rows=category_policies(y,x,old,labels); self.assertEqual(len(rows),36); self.assertEqual(rows[0][0]['changed'],0); self.assertTrue(any(row['corrected']>0 for row,_ in rows))
    def test_macro_zero_denominator(self):
        m=measures(np.array([[1,0],[1,0]])); self.assertAlmostEqual(float(m['macro']),1/3); self.assertEqual(m['precision'][1],0)
    def test_infeasible_both_recall(self):
        y,x,old,o,s,m=self.fixture(); r=sweep(y,x,old,o,s,m,'P01'); v=summarize_curve(list(curve_rows('a','P01',r,4))); self.assertEqual(v['recall_feasible'],0); self.assertIsNone(v['best_macro_at_both_recalls'])
    def test_no_positive_prediction(self):
        y,x,old,o,s,m=self.fixture(); r=sweep(y,x,old,o,s,m,'P03'); row=next(curve_rows('a','P03',r,4)); self.assertIsNone(row['oracle_precision']); self.assertIsNone(row['e2e_precision'])
    def test_competitor_tie_deterministic(self):
        y=np.array([2,1]); x=np.array([[.1,.45,.45],[.8,.1,.1]]); old=np.array([2,0]); o=s=np.array([True,True]); r=sweep(y,x,old,o,s,{},'P01'); self.assertEqual(r['oracle_cm'][0,2,2],1); self.assertEqual(r['oracle_cm'][0,1,1],1)
    def test_anchor_ratio_and_gap(self):
        y,x,old,o,s,m=self.fixture(); x=x.copy(); x[-1]=[.39,.41,.2]; old=x.argmax(1); rival=x[:,1:].argmax(1)+1
        for family,threshold in [('P02',.5),('P03',0.)]: np.testing.assert_array_equal(np.where(score_key(x,family)>=threshold,0,rival),old)
