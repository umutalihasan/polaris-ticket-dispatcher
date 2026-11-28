import unittest
import numpy as np
from src.ml.research_r6_asymmetric import *

class WeightContractTests(unittest.TestCase):
    def test_budget(self):
        self.assertEqual(len(CANDIDATES)*3,OUTER_FITS); self.assertEqual(OUTER_FITS,18); self.assertEqual(RESERVE_FITS,6)
    def test_identity(self):
        np.testing.assert_allclose(normalized_weights(['0','1'],[.5,1.5],{}),[.5,1.5])
    def test_ratio(self):
        w=normalized_weights(['0','1','2'],[1.,1.,1.],{'0':3.}); np.testing.assert_allclose(w,[1.8,.6,.6]); self.assertAlmostEqual(w.mean(),1.)
    def test_fold_base(self):
        w=normalized_weights(['1','3','4','4'],[1.5,1.5,.5,.5],{'1':4.,'3':2.}); self.assertAlmostEqual(w[0]/w[1],2.); self.assertAlmostEqual(w[1]/w[2],6.)
    def test_bad_base(self):
        for w in ([0,2],[float('nan'),1],[1,2],[1]):
            with self.subTest(w=w),self.assertRaises(ValueError): normalized_weights(['0','1'],w,{'0':2.})
    def test_bad_factor(self):
        for f in ({'3':1},{'0':-1},{'0':float('inf')}):
            with self.subTest(f=f),self.assertRaises(ValueError): normalized_weights(['0','1'],[1,1],f)
    def test_masks(self):
        ids=list('abcdefg'); folds=dict(zip(ids,[0,0,1,1,1,2,2])); truth={i:('4','0',str(j%3)) for j,i in enumerate(ids)}; truth['b']=('4','1','3'); t,o,s,y=fold_masks(ids,folds,truth,'EU',0,{'b','c'}); self.assertEqual(t.tolist(),[False,False,True,True,True,True,True]); self.assertEqual(o.tolist(),[True,False,False,False,False,False,False]); self.assertEqual(s.tolist(),[False,True,False,False,False,False,False])
    def test_invalid_identity(self):
        with self.assertRaises(ValueError): fold_masks(['a','a'],{'a':0},{'a':('4','0','0')},'EU',0,set())
    def test_synthetic_fit(self):
        from sklearn.linear_model import LogisticRegression
        X=np.array([[1.,0.],[1.,.1],[0.,1.],[.1,1.],[-1.,0.],[-1.,.1]])
        y=np.array(['0','0','1','1','2','2']); original=LogisticRegression(C=1.,max_iter=1000); model,w=fit_weighted_classifier(original,X,y,np.ones(6),CANDIDATES[3]); self.assertFalse(hasattr(original,'classes_')); self.assertEqual(model.predict_proba(X).shape,(6,3)); self.assertAlmostEqual(w.mean(),1.)
    def test_double_weight(self):
        from sklearn.linear_model import LogisticRegression
        with self.assertRaises(ValueError): fit_weighted_classifier(LogisticRegression(class_weight='balanced'),np.eye(3),np.array(['0','1','2']),np.ones(3),CANDIDATES[3])
if __name__=='__main__': unittest.main()
