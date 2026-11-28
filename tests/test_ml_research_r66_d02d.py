"""Синтетические контракты D02D, без чтения проектных данных и без fit."""
import unittest
import numpy as np
from src.ml.research_r66_d02d import (VIEWS,ENCODERS,view_block,validity_masks,
    normalized_view_rows,intersection_mask,query_identity,pair_summary,axes,pool_coverage,
    neighbor_geometry)

def vectors():
    a=np.zeros((3,768),dtype=np.float32)
    a[0,0]=a[0,384]=np.sqrt(.5)
    a[1,1]=1
    a[2,385]=1
    return a

def geometry(q):
    return neighbor_geometry(np.array([[1.,0.],[0.,1.]]),np.array(q),['a','b'],['ga','gb'],['1','3'],'1','gq')

def masks():
    return {e:{v:np.ones(12,dtype=bool) for v in VIEWS} for e in ENCODERS}

class FieldContracts(unittest.TestCase):
    def test_subject_slice_and_renormalization(self):
        a=vectors(); out,ok=view_block(a,'SUBJECT')
        self.assertEqual(out.shape,(3,384)); self.assertEqual(ok.tolist(),[True,True,False])
        self.assertEqual(out[0,0],1.); self.assertEqual(out[1,1],1.)

    def test_body_slice_and_renormalization(self):
        out,ok=view_block(vectors(),'BODY')
        self.assertEqual(ok.tolist(),[True,False,True]); self.assertEqual(out[0,0],1.)
        self.assertEqual(out[2,1],1.); self.assertTrue(np.all(out[1]==0))

    def test_full_cache_norm_contract_is_preserved(self):
        with self.assertRaisesRegex(ValueError,'norm contract'): view_block(vectors()*2,'BODY')
        with self.assertRaisesRegex(ValueError,'768'): view_block(np.ones((2,384)),'SUBJECT')

    def test_nonfinite_cache_is_rejected(self):
        a=vectors(); a[1,0]=np.nan
        with self.assertRaisesRegex(ValueError,'nonfinite'): view_block(a,'SUBJECT')

    def test_zero_full_and_half_vectors_remain_zero(self):
        for v in VIEWS:
            a,ok=view_block(np.zeros((2,768),dtype=np.float32),v)
            self.assertFalse(ok.any()); self.assertTrue(np.all(a==0))

    def test_zero_query_stays_in_primary_denominator(self):
        zero=geometry([0.,0.]); hit=geometry([1.,0.])
        rows=[dict(group='g1',left=zero,right=hit),dict(group='g2',left=hit,right=hit)]
        s=pair_summary(rows,lambda r:r['left'],lambda r:r['right'],'J02','BODY')
        left=s['representations']['J02']
        self.assertEqual(s['query_occurrences'],2); self.assertEqual(left['zero_query_vectors'],1)
        self.assertEqual(left['top_k']['1']['hit_rate_all_queries'],.5)
        self.assertEqual(left['top_k']['1']['hit_rate_valid_queries'],1.)

    def test_common_pool_intersects_all_six_views(self):
        m=masks(); m['E0']['SUBJECT'][0]=False; m['E1']['BODY'][1]=False
        x=intersection_mask(m)
        self.assertEqual(x.tolist(),[False,False]+[True]*10)

    def test_empty_common_pool_fails_without_dropping_view(self):
        m=masks(); m['E1']['SUBJECT'][:]=False
        with self.assertRaisesRegex(ValueError,'no common nonzero'): intersection_mask(m)

    def test_inconsistent_mask_shapes_are_rejected(self):
        m=masks(); m['E1']['BODY']=np.ones(11,dtype=bool)
        with self.assertRaisesRegex(ValueError,'malformed'): intersection_mask(m)

    def test_query_order_and_coverage_cannot_change(self):
        truth={'q1':'1','q2':'12','q3':'4'}; native={i:1 for i in truth}; groups={i:'g'+i for i in truth}
        rows=[dict(id=i,fold=0,native_fold=1,native_label=truth[i],group=groups[i],cohort='both_wrong',
            E0=dict(status='valid'),E1=dict(status='valid')) for i in ('q1','q2')]
        self.assertIs(query_identity(rows,list(truth),0,truth,native,groups),rows)
        with self.assertRaisesRegex(ValueError,'order/coverage'):
            query_identity(rows[::-1],list(truth),0,truth,native,groups)

    def test_query_native_labels_and_folds_cannot_change(self):
        row=dict(id='q',fold=0,native_fold=1,native_label='3',group='g',cohort='both_wrong',
            E0=dict(status='valid'),E1=dict(status='valid'))
        with self.assertRaisesRegex(ValueError,'native identity'):
            query_identity([row],['q'],0,{'q':'1'},{'q':1},{'q':'g'})

    def test_field_comparison_axes_and_delta_are_named_correctly(self):
        a,b=geometry([1.,0.]),geometry([0.,1.])
        rows=[dict(group='q',left=a,right=b)]
        s=pair_summary(rows,lambda r:r['left'],lambda r:r['right'],'J02','SUBJECT')
        self.assertEqual(set(s['representations']),{'J02','SUBJECT'})
        self.assertEqual(s['paired']['margin_delta_candidate_minus_reference']['mean'],-2.)
        self.assertNotIn('margin_delta_E1_minus_E0',s['paired'])
        self.assertEqual(s['paired']['top_k']['1']['reference_only_hit'],1)

    def test_identical_geometry_has_no_effect(self):
        a=geometry([1.,0.]); s=pair_summary([dict(group='q',g=a)],lambda r:r['g'],lambda r:r['g'],'E0','E1')
        self.assertEqual(s['paired']['margin_delta_candidate_minus_reference']['mean'],0.)
        self.assertEqual(s['paired']['top1_group_changed'],0)

    def test_pool_restriction_is_explicit_and_native_coverage_retained(self):
        m=masks(); m['E1']['BODY'][0]=False
        ids=[str(i) for i in range(12)]; truth={i:('1' if i=='0' else '3') for i in ids}
        groups={i:'g'+i for i in ids}; common=intersection_mask(m)
        s=pool_coverage(ids,truth,groups,m,common,{})
        self.assertTrue(s['pool_changed_from_D02B']); self.assertEqual(s['natural_J02_pool_rows'],12)
        self.assertEqual(s['excluded_rows_by_native_label'],{'1':1}); self.assertEqual(s['common_pool_rows'],11)

    def test_readonly_input_is_never_mutated(self):
        a=vectors(); before=a.copy(); a.flags.writeable=False
        for v in VIEWS: view_block(a,v)
        np.testing.assert_array_equal(a,before); self.assertFalse(a.flags.writeable)

    def test_batched_scan_and_extraction_share_validity_and_order(self):
        a=vectors(); calls=[]; ids=[2,0,1]
        m,norms=validity_masks(a,ids,2,lambda:calls.append(1))
        for v in VIEWS:
            out,valid=normalized_view_rows(a,ids,v,2,lambda:calls.append(1))
            expected,ev=view_block(a[ids],v)
            np.testing.assert_array_equal(valid,m[v]); np.testing.assert_array_equal(valid,ev)
            np.testing.assert_array_equal(out,expected)
            self.assertEqual(norms[v]['zero_rows'],int((~valid).sum()))
        self.assertGreater(len(calls),2)

if __name__=='__main__': unittest.main(verbosity=2)
