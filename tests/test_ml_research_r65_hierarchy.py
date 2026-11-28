"""Synthetic in-memory checks. No estimator fitting or filesystem datasets."""
import unittest
import numpy as np

from src.ml.research_r65_hierarchy import (
    NODES, Budget, scopes, target, compose, canonical_scores, evaluate_policy, pipeline_contract,
)


class HierarchyTests(unittest.TestCase):
    def fixture(self):
        truth = {}; folds = {}; groups = {}; gate = {}
        for fold in range(3):
            for lab in ('0', '1', '2'):
                i = f'{fold}-{lab}'
                truth[i] = ('4', '0', lab)
                folds[i] = fold; groups[i] = i; gate[i] = '0'
        truth['na'] = ('5','1','3'); folds['na'] = 0; groups['na'] = 'na'; gate['na'] = '0'
        return truth, folds, groups, gate

    def test_node_training_and_serving_scopes(self):
        truth, folds, groups, gate = self.fixture()
        a, ev, y = scopes(NODES[0], 0, truth, folds, groups, gate)
        b, branch_ev, by = scopes(NODES[1], 0, truth, folds, groups, gate)
        self.assertEqual((len(a),len(b),len(ev)), (6,4,4))
        self.assertEqual(ev, branch_ev)
        self.assertIn('na', ev)
        self.assertNotIn('na', a)
        self.assertEqual(set(y), {'0','rest'})
        self.assertEqual(set(by), {'1','2'})
        self.assertTrue(all(folds[i] != 0 for i in a+b))
        self.assertTrue(all(truth[i][2] != '0' for i in b))

    def test_group_leakage_rejected(self):
        truth, folds, groups, gate = self.fixture()
        groups['1-0'] = groups['0-0']
        with self.assertRaisesRegex(ValueError, 'group leakage'):
            scopes(NODES[0], 0, truth, folds, groups, gate)

    def test_native_targets_preserved(self):
        self.assertEqual(target(NODES[0], ('4','0','0')), '0')
        self.assertEqual(target(NODES[0], ('4','0','2')), 'rest')
        self.assertEqual(target(NODES[1], ('4','0','2')), '2')
        for node, t in ((NODES[1],('4','0','0')), (NODES[0],('4','1','3'))):
            with self.assertRaises(ValueError):
                target(node, t)

    def test_composition_ties_and_extremes(self):
        soft, hard = compose([0.,1.,.5,.4], [[.5,.5],[.2,.8],[.5,.5],[.5,.5]])
        np.testing.assert_allclose(soft.sum(1), 1)
        np.testing.assert_array_equal(hard, [1,0,0,1])
        np.testing.assert_array_equal(soft.argmax(1), [1,0,0,0])
        np.testing.assert_allclose(soft[0], [0,.5,.5])
        np.testing.assert_allclose(soft[1], [1,0,0])

    def test_invalid_probabilities_rejected(self):
        for root, branch in (([],[]), ([1.1],[[.5,.5]]), ([np.nan],[[.5,.5]]),
                             ([.5],[[.5,.6]]), ([.5],[[1.,-.1]]), ([.5],[[.5]])):
            with self.subTest(root=root,branch=branch), self.assertRaises(ValueError):
                compose(root, branch)

    def test_canonical_node_class_order(self):
        value = dict(classes=['rest','0'], scores=[[.8,.2]], predictions=['rest'], score_semantics='raw_probability')
        np.testing.assert_allclose(canonical_scores(value,NODES[0],1), [[.2,.8]])
        value['predictions'] = ['0']
        with self.assertRaisesRegex(ValueError, 'argmax'):
            canonical_scores(value,NODES[0],1)

    def test_gate_loss_and_raw_root_ap(self):
        truth = {'a':('4','0','0'), 'b':('4','0','1'), 'c':('5','0','2'),
                 'd':('5','1','3'), 'e':('4','0','0')}
        gate = dict(a='0',b='0',c='0',d='0',e='1')
        raw = dict(a=[.4,.5,.5],b=[.2,.7,.3],c=[.1,.2,.8],d=[.8,.4,.6],e=[.9,.5,.5])
        hard, hp = evaluate_policy(truth,gate,raw,'R65-HARD')
        soft, sp = evaluate_policy(truth,gate,raw,'R65-SOFT')
        self.assertEqual(hard['oracle_ap'], soft['oracle_ap'])
        self.assertEqual(hard['serving_rank_ap_full_positive_denominator'], soft['serving_rank_ap_full_positive_denominator'])
        self.assertEqual(hard['gate_lost_u0'], 1)
        self.assertEqual(soft['gate_lost_u0'], 1)
        self.assertEqual(hp['e'], '3')
        self.assertEqual(sp['e'], '3')
        self.assertEqual(hard['end_to_end_u0']['tp'], 0)
        self.assertEqual(soft['end_to_end_u0']['tp'], 1)
        self.assertEqual(hard['end_to_end_u0']['fp'], 1)
        self.assertEqual(soft['end_to_end_u0']['fp'], 1)
        with self.assertRaisesRegex(ValueError, 'coverage'):
            evaluate_policy(truth, gate, {i:v for i,v in raw.items() if i != 'd'}, 'R65-SOFT')

    def test_six_attempt_budget_and_no_retry(self):
        b = Budget()
        for fold in range(3):
            for node in NODES:
                b.record(node, fold)
        self.assertEqual(len(b.attempts), 6)
        with self.assertRaises(ValueError):
            b.record(NODES[0], 0)
        empty = Budget()
        empty.record(NODES[0], 0)
        with self.assertRaises(ValueError):
            empty.record(NODES[0], 0)
        self.assertEqual(len(empty.attempts), 1)

    def test_factory_contract_without_fitting(self):
        pipe, kwargs, weights, params = pipeline_contract(NODES[0], np.array(['0','rest','rest','rest']))
        self.assertEqual(params['C'], 1)
        self.assertEqual(params['max_iter'], 500)
        self.assertEqual(set(weights), {'0','rest'})
        self.assertGreater(weights['0'], weights['rest'])
        self.assertAlmostEqual(float(kwargs['classifier__sample_weight'].mean()), 1.)
        self.assertFalse(hasattr(pipe['classifier'], 'classes_'))


if __name__ == '__main__':
    unittest.main()
