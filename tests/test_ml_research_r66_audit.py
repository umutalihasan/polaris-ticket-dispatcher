"""Synthetic numerical/provenance contracts only. No real datasets or model fits."""
from copy import deepcopy
import itertools
import unittest
from unittest.mock import patch

import numpy as np

from src.ml.research_r6_hybrid import id_hash
from src.ml.research_r6_neural import LABELS, split
from src.ml.research_r66_audit import (
    sampler_probabilities, sampling_report, pr_curve, geometry_part, geometry_summary,
    query_ids, common_errors, restore_inner, urgency_errors, paired_disagreements, expected_seen,
)
from src.ml.research_r66_audit_text import (
    normalized, jaccard, exact_views, unrank_pair, sampled_pairs, PairPool,
    near_relations, candidate_pairs, text_structure,
)
from src.ml.research_r66_audit_io import History, read_predictions
from src.ml.research_r6_preflight import safe
from pathlib import Path


def tick(*args,**kwargs):
    pass


class AuditTests(unittest.TestCase):
    def test_unlisted_cache_and_closed_member_rejected_before_any_io(self):
        h=History({'inputs':{}})
        for name in ('S01-J01.npy','validation.csv','../final_test.csv'):
            with self.assertRaisesRegex(ValueError,'unlisted historical member'): h.file('pretrained_cache',name)
        with self.assertRaisesRegex(ValueError,'blocked split path'):
            safe(Path('unused_synthetic_root'),'data/final_test.csv')

    def test_prediction_adapter_rejects_nonprobability_and_wrong_fold(self):
        columns=['id','fold','predicted','score_semantics','score_0','score_1','score_2']
        row=dict(id='synthetic',fold='0',predicted='0',score_semantics='raw_margin',score_0='.8',score_1='.1',score_2='.1')
        with patch('src.ml.research_r66_audit_io.read_csv',return_value=(columns,[row])):
            with self.assertRaisesRegex(ValueError,'probability contract'):
                read_predictions(Path('unused'),{'synthetic':('4','0','0')},{'synthetic':0},'EU')
        row['score_semantics']='raw_probability'
        with patch('src.ml.research_r66_audit_io.read_csv',return_value=(columns,[row])):
            with self.assertRaisesRegex(ValueError,'ID/fold'):
                read_predictions(Path('unused'),{'synthetic':('4','0','0')},{'synthetic':1},'EU')

    def sampling_fixture(self):
        return ['1','1','3','3','3','3','3','3'],['mixed','rare','mixed','big','big','big','other','other'],('1','3')

    def test_sampling_policies_normalized_and_class_vs_group_difference(self):
        labels,groups,classes=self.sampling_fixture(); policies=sampler_probabilities(labels,groups,classes)
        for q in policies.values():
            self.assertAlmostEqual(q.sum(),1); self.assertTrue((q>0).all())
        rare=np.array(labels)=='1'
        self.assertAlmostEqual(policies['S1'][rare].sum(),.375)
        self.assertAlmostEqual(policies['S2'][rare].sum(),.5)
        self.assertAlmostEqual(policies['S3'][rare].sum(),.5)

    def test_class_aware_balances_groups_within_class(self):
        labels,groups,classes=self.sampling_fixture(); p=sampler_probabilities(labels,groups,classes)
        self.assertAlmostEqual(p['S3'][2],p['S3'][3:6].sum())
        self.assertNotAlmostEqual(p['S2'][2],p['S2'][3:6].sum())

    def test_partial_balancing_is_explicit_mixture(self):
        p=sampler_probabilities(*self.sampling_fixture())
        np.testing.assert_allclose(p['S4a'],.75*p['S0R']+.25*p['S3'])
        np.testing.assert_allclose(p['S4b'],.5*p['S0R']+.5*p['S3'])

    def test_effective_number_raises_rare_row_probability(self):
        p=sampler_probabilities(*self.sampling_fixture())
        self.assertGreater(p['S5a'][0],p['S5a'][2]); self.assertGreater(p['S5b'][0],p['S5b'][2])

    def test_missing_class_stops_sampling(self):
        with self.assertRaisesRegex(ValueError,'missing inner class'):
            sampler_probabilities(['1'],['a'],('1','3'))

    def report(self):
        return sampling_report(*self.sampling_fixture(),[101],tick)

    def test_shuffle_covers_every_row_every_epoch(self):
        r=self.report()['policies']['S0']; sim=r['simulations'][0]
        self.assertEqual(r['draws'],24); self.assertEqual(r['expected_unique_records'],8)
        self.assertEqual(sim['unique_records'],8); self.assertEqual(sim['unique_groups'],4)
        self.assertEqual(sim['by_class']['1']['multiplicity']['maximum'],3)
        self.assertEqual(r['per_epoch']['expected_repetition_fraction'],0)
        self.assertEqual(r['by_class']['1']['exposure_multiplier_relative_to_natural'],1)

    def test_replacement_expected_coverage_has_correct_denominator(self):
        r=self.report()['policies']['S0R']
        self.assertAlmostEqual(r['expected_unique_records'],8*(1-(7/8)**24))
        self.assertLess(r['expected_unique_records'],8)
        self.assertAlmostEqual(r['expected_repetition_fraction'],1-r['expected_unique_records']/24)

    def test_certain_group_coverage_is_finite(self):
        np.testing.assert_array_equal(expected_seen([0,1,1+1e-15],8),[0,1,1])

    def test_importance_corrected_class_loss_mass_does_not_change_with_sampler(self):
        r=self.report()['policies']; baseline=r['S0']['by_class']
        for p in r.values():
            for c in ('1','3'):
                self.assertAlmostEqual(p['by_class'][c]['objective_mass']['importance_corrected_W03'],
                    baseline[c]['objective_mass']['uncorrected_W03'])

    def test_pr_ties_are_order_invariant_and_noninterpolated(self):
        a=pr_curve([.5,.5,.1],[True,False,True]); b=pr_curve([.5,.1,.5],[False,True,True])
        self.assertAlmostEqual(a['average_precision'],7/12); self.assertEqual(a,b)
        self.assertEqual(len(a['points']),2)

    def test_pr_without_positive_has_no_invented_ap(self):
        self.assertIsNone(pr_curve([.5,.1],[False,False])['average_precision'])

    def test_pair_indexing_and_bounded_sampling(self):
        self.assertEqual([unrank_pair(j,4) for j in range(6)],list(itertools.combinations(range(4),2)))
        ids=list(map(str,range(100)))
        a=list(sampled_pairs(ids,9,'fixed')); self.assertEqual(len(set(a)),9)
        self.assertEqual(a,list(sampled_pairs(list(reversed(ids)),9,'fixed')))
        with self.assertRaises(ValueError): unrank_pair(6,4)

    def test_pair_reservoir_is_bounded_and_order_independent(self):
        pairs=list(itertools.combinations('abcdefghij',2)); a=PairPool(7); b=PairPool(7)
        for x,y in pairs: a.add(x,y,'group')
        for x,y in reversed(pairs): b.add(y,x,'group')
        self.assertEqual(set(a.members),set(b.members)); self.assertEqual(len(a.members),7)
        x,y=next(iter(a.members)); a.add(y,x,'semantic',.99)
        self.assertEqual(a.members[x,y],{'group','semantic'}); self.assertEqual(a.semantic[x,y]['semantic'],.99)

    def text_fixture(self):
        data={'a':dict(subject='x',text='y z'),'b':dict(subject='x y',text='z'),'c':dict(subject=' X ',text='Y  Z')}
        truth={'a':('1','0','0'),'b':('3','0','1'),'c':('3','0','1')}
        return data,truth

    def test_exact_field_boundaries_are_not_joined_duplicates(self):
        data,truth=self.text_fixture(); r,_=exact_views(data,truth)
        self.assertEqual(r['raw_field_pair']['EC_benchmark']['repeated_buckets'],0)
        self.assertEqual(r['normalized_field_pair']['EC_benchmark']['conflicting_pairs'],1)
        self.assertEqual(r['joined_normalized']['EC_benchmark']['conflicting_pairs'],2)

    def test_unicode_normalization_and_empty_similarity(self):
        self.assertEqual(normalized(' E\u0301  X '),normalized('é x'))
        self.assertIsNone(jaccard(set(),set()))

    def test_same_frozen_group_conflicts_are_kept(self):
        data={'a':dict(subject='same',text='same body'),'b':dict(subject='same',text='same body')}
        truth={'a':('1','0','0'),'b':('3','0','1')}; groups={'a':'g','b':'g'}
        pool,coverage=candidate_pairs(data,groups,[],8,10,tick)
        report,evidence=near_relations(data,truth,groups,pool,tick)
        self.assertEqual(report['by_scope']['EC_benchmark']['raw_exact_conflict'],1)
        self.assertTrue(evidence[0]['same_frozen_group']); self.assertEqual(coverage['examined_unique_candidates'],1)

    def test_semantic_only_is_not_lexical_near_duplicate(self):
        data={'a':dict(subject='alpha',text='one'),'b':dict(subject='zebra',text='two')}
        truth={'a':('1','0','0'),'b':('3','0','1')}; pool=PairPool(3); pool.add('a','b','E0_EC_fold0',.99)
        report,evidence=near_relations(data,truth,{'a':'a','b':'b'},pool,tick)
        self.assertEqual(evidence[0]['relation'],'semantic_only'); self.assertFalse(evidence[0]['flags']['lexical_near'])
        self.assertEqual(report['by_scope']['EC_benchmark']['flag_semantic_ge_099_conflict'],1)

    def geometry_fixture(self):
        ids=[str(j) for j in range(9)]; truth={i:('4','0',str(int(i)%3)) for i in ids}
        groups={i:i for i in ids}; array=np.tile(np.eye(3,dtype=np.float32),(3,1))
        return array,ids,truth,groups

    def test_geometry_uses_references_and_zero_queries_are_missing(self):
        array,ids,truth,groups=self.geometry_fixture(); array[1]=0
        rows,m=geometry_part(array,list(range(3,9)),[('0',0),('1',1)],ids,truth,groups,'EU',0,'E0',{'0':False,'1':True},tick)
        self.assertEqual(rows[0]['s_same'],1); self.assertEqual(rows[0]['s_other'],0)
        self.assertTrue(rows[1]['zero_query']); self.assertIsNone(rows[1]['margin'])
        stat=geometry_summary(rows)['E0']['EU']['1']['all']
        self.assertEqual(stat['queries'],1); self.assertEqual(stat['cosine_queries'],0)
        self.assertEqual(m['reference_native_support'],{'0':2,'1':2,'2':2})

    def test_geometry_rejects_group_overlap(self):
        array,ids,truth,groups=self.geometry_fixture(); groups['0']=groups['3']
        with self.assertRaisesRegex(ValueError,'group leakage'):
            geometry_part(array,list(range(3,9)),[('0',0)],ids,truth,groups,'EU',0,'E0',{'0':False},tick)

    def test_query_selection_keeps_all_rare_rows(self):
        truth={str(j):('1','0','0') for j in range(20)}; groups={i:'shared' for i in truth}
        self.assertEqual(set(query_ids('EC',truth,groups)),set(truth))

    def test_common_and_paired_error_denominators(self):
        truth={'a':('1','0','0'),'b':('1','0','1'),'c':('3','0','2')}
        p={'old':{'a':'3','b':'1','c':'1'},'new':{'a':'3','b':'3','c':'3'}}
        report,mask=common_errors('EC',truth,p)
        self.assertEqual(report['1']['all_references_wrong'],1); self.assertTrue(mask['a'])
        paired=paired_disagreements('EC',truth,p)[0]['by_class']
        self.assertEqual(paired['1']['a_correct_b_wrong'],1); self.assertEqual(paired['3']['a_wrong_b_correct'],1)

    def test_recorded_inner_scope_and_tampered_identity(self):
        truth={str(j):(LABELS['EC'][j%10],'0','0') for j in range(300)}
        folds={i:int(i)%3 for i in truth}; groups={i:'g'+i for i in truth}
        tr,iv,_,seed=split('EC',0,truth,folds,groups)  # Synthetic historical producer, no data/model I/O.
        from collections import Counter
        rec=dict(task='EC',fold=0,seed_index=seed,fit_rows=len(tr),inner_rows=len(iv),
                 fit_id_sha256=id_hash(tr),inner_id_sha256=id_hash(iv),fit_support=dict(Counter(truth[i][0] for i in tr)))
        self.assertEqual(restore_inner(rec,truth,folds,groups),tr)
        bad=deepcopy(rec); bad['fit_id_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'hash mismatch'): restore_inner(bad,truth,folds,groups)

    def test_urgency_gate_losses_and_false_positive_sources(self):
        truth={'a':('4','0','0'),'b':('4','0','0'),'c':('4','0','1'),
               'd':('4','0','2'),'e':('4','1','3'),'f':('4','0','0')}
        folds=dict(zip(truth,[0,1,2,0,1,2])); gate={i:('1' if i=='a' else '0') for i in truth}
        pred=dict(zip(truth,['0','1','0','2','0','0']))
        prob={i:(np.eye(3)[int(pred[i])]*.7+.1).tolist() for i in truth}
        r=urgency_errors(truth,gate,pred,prob,folds)
        self.assertEqual(r['gate_lost_u0'],1); self.assertEqual(r['u0_false_negative_by_output'],{'3':1,'1':1})
        self.assertEqual(r['u0_false_positive_by_native'],{'1':1,'3':1})
        self.assertEqual(r['e2e_u0']['tp'],1); self.assertAlmostEqual(r['e2e_u0']['recall'],1/3)

    def test_subject_body_cosine_renormalizes_halves_and_availability_stays_unknown(self):
        data={'a':dict(subject='priority: high',text='resolved priority: high')}; truth={'a':('1','0','0')}
        array=np.zeros((1,768),dtype=np.float32); array[0,0]=array[0,384]=1/np.sqrt(2)
        refs={'EC':{'x':{'a':'1'}},'EU':{'x':{'a':'0'}}}
        structure,availability,_=text_structure(data,truth,array,['a'],refs,tick)
        self.assertAlmostEqual(structure['by_class']['EC_all_native']['1']['measurements']['field_cosine']['mean'],1,places=6)
        self.assertEqual(availability['ledger']['priority']['status'],'unknown')
        self.assertEqual(availability['automatic_verified_fields'],0)


if __name__=='__main__':
    unittest.main()
