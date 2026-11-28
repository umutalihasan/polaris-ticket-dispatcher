"""Контракты CPU без реальных данных, estimator.fit, Torch и GPU."""
import unittest
import numpy as np
from src.ml.research_r66_d01 import (Budget,CLASSES,counters,probabilities,
    score_stats,all_outputs,public_json_outputs)

class Contracts(unittest.TestCase):
    def test_six_fit_order(self):
        b=Budget()
        for f in (0,1,2):
            for stage in ('encoder','hybrid'): b.record(stage,f)
        self.assertEqual(len(b.attempts),6)
        with self.assertRaises(ValueError): b.record('encoder',0)

    def test_wrong_order_rejected(self):
        for stage,fold in (('hybrid',0),('encoder',1),('extraction',0),('encoder',True)):
            with self.subTest(stage=stage,fold=fold):
                with self.assertRaises(ValueError): Budget().record(stage,fold)

    def test_duplicate_rejected(self):
        b=Budget(); b.record('encoder',0)
        with self.assertRaises(ValueError): b.record('encoder',0)

    def test_epoch_partial_batch_counts(self):
        for rows,per in ((18086,566),(18139,567),(18179,569)):
            for epoch in (1,2,3): counters(epoch,rows,epoch*per,(epoch*per)//16)

    def test_aux_cursor_not_reset_each_epoch(self):
        with self.assertRaises(ValueError): counters(2,18086,1132,35)
        counters(2,18179,1138,71)

    def test_incomplete_epoch_rejected(self):
        with self.assertRaises(ValueError): counters(1,18086,565,35)

    def test_pending_gradient_rejected(self):
        with self.assertRaises(ValueError): counters(1,18086,566,35,pending=True)

    def test_nonzero_draw_cursor_rejected(self):
        with self.assertRaises(ValueError): counters(1,18086,566,35,next_draw=1)

    def test_probability_shape(self):
        self.assertEqual(probabilities(np.full((3,10),.1),3).shape,(3,10))
        with self.assertRaises(ValueError): probabilities(np.full((3,9),1/9),3)

    def test_probability_nonfinite(self):
        a=np.full((3,10),.1); a[0,0]=np.nan
        with self.assertRaises(ValueError): probabilities(a,3)

    def test_probability_sum(self):
        with self.assertRaises(ValueError): probabilities(np.full((3,10),.2),3)

    def test_probability_range(self):
        a=np.full((1,10),.1); a[0,0]=-.1; a[0,1]=.3
        with self.assertRaises(ValueError): probabilities(a,1)

    def test_natural_CE_sum_weight_normalization(self):
        ids=['a','b']; truth={'a':{'category':'1'},'b':{'category':'3'}}
        scores=np.full((2,10),.01); scores[0,0]=.91; scores[1,1]=.91
        a=score_stats(ids,scores,truth,{'1':2.,'3':4.})
        b=score_stats(ids,scores,truth,{'1':4.,'3':8.})
        self.assertAlmostEqual(a['weighted_CE_without_L2'],b['weighted_CE_without_L2'])
        self.assertAlmostEqual(b['W03_objective_CE_per_natural_row'],2*a['W03_objective_CE_per_natural_row'])

    def test_canonical_native_labels(self):
        self.assertEqual(CLASSES,('1','3','4','5','6','7','8','9','11','12'))

    def test_private_scope_never_exported(self):
        names=public_json_outputs()
        self.assertNotIn('fold0/scope.json',names)
        self.assertTrue(names<=all_outputs())
        self.assertTrue(all(n.endswith('.json') for n in names))

    def test_checkpoint_and_predictions_never_exported(self):
        names=public_json_outputs()
        self.assertFalse(any(n.endswith(('.csv','.npy','.npz','.joblib','.safetensors')) for n in names))
        self.assertFalse(any(n.endswith('/state.json') or n.endswith('/receipt.json') for n in names))

    def test_exact_epoch_inventory(self):
        names=all_outputs()
        self.assertIn('fold2/epoch3/training-state.safetensors',names)
        self.assertNotIn('fold2/epoch4/training-state.safetensors',names)
        self.assertEqual(sum(n.endswith('/training-state.safetensors') for n in names),9)

if __name__=='__main__': unittest.main()
