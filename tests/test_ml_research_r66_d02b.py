"""D02B synthetic CPU contracts; actual caches/data never read."""
import csv
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import numpy as np
from src.ml.research_r66_d02b import (normalize_block,normalized_rows,common_pool,neighbor_geometry,
    paired_geometry,summarize,grouped_summary)
from src.ml.research_r66_d02b_io import safe_name,query_rows

class GeometryContracts(unittest.TestCase):
    def fixture(self):
        return np.array([[1.,0.],[0.,1.],[-1.,0.]])
    def geometry(self):
        return neighbor_geometry(self.fixture(),np.array([1.,0.]),['a','b','c'],['A','B','C'],['1','3','4'],'1','Q')
    def test_normalization_is_copy_and_preserves_zero(self):
        a=np.array([[1.,0.],[0.,0.]],dtype=np.float32); a.flags.writeable=False
        b,valid=normalize_block(a)
        self.assertEqual(valid.tolist(),[True,False]); self.assertEqual(b.dtype,np.float64)
        self.assertFalse(np.shares_memory(a,b)); np.testing.assert_array_equal(a,b)
    def test_nonfinite_and_nonunit_cache_rows_rejected(self):
        for a in (np.array([[np.nan,0.]]),np.array([[2.,0.]])):
            with self.assertRaises(ValueError): normalize_block(a)
    def test_index_order_and_duplicate_rejection(self):
        a=self.fixture(); b,valid=normalized_rows(a,[2,0],1,lambda:None)
        np.testing.assert_array_equal(b,a[[2,0]]); self.assertTrue(valid.all())
        with self.assertRaises(ValueError): normalized_rows(a,[0,0],1,lambda:None)
    def test_common_pool_identical_rows_for_both_spaces(self):
        a=self.fixture(); x,y,mask=common_pool(a,np.array([True,False,True]),a,np.array([True,True,True]))
        self.assertEqual(mask.tolist(),[True,False,True]); np.testing.assert_array_equal(x,y)
    def test_no_common_nonzero_pool_rejected(self):
        with self.assertRaises(ValueError): common_pool(self.fixture(),np.zeros(3,dtype=bool),self.fixture(),np.ones(3,dtype=bool))
    def test_margin_and_top_k(self):
        g=self.geometry(); self.assertEqual(g['nearest_same_cosine'],1.)
        self.assertEqual(g['nearest_other_cosine'],0.); self.assertEqual(g['same_minus_other_margin'],1.)
        self.assertTrue(g['top_k']['1']['hit']); self.assertAlmostEqual(g['top_k']['5']['purity'],1/3)
        self.assertEqual(g['nearest_same']['id'],'a'); self.assertEqual(g['nearest_other']['id'],'b')
    def test_group_max_not_duplicate_row_voting(self):
        a=np.array([[1.,0.],[1.,0.],[0.,1.]])
        g=neighbor_geometry(a,np.array([1.,0.]),['b','a','c'],['A','A','B'],['3','1','4'],'1','Q')
        self.assertEqual(len(g['top']),2); self.assertEqual(g['top'][0]['id'],'a')
        self.assertTrue(g['top'][0]['mixed_native_labels']); self.assertTrue(g['positive_negative_same_group'])
    def test_label_independent_tie_and_row_permutation(self):
        a=np.array([[1.,0.],[1.,0.],[0.,1.]])
        args=(['b','a','c'],['A','A','B'],['1','3','4'])
        left=neighbor_geometry(a,np.array([1.,0.]),*args,'1','Q')
        order=[2,1,0]; changed=tuple([[v[j] for j in order] for v in args])
        right=neighbor_geometry(a[order],np.array([1.,0.]),*changed,'1','Q')
        self.assertEqual(left,right); self.assertEqual(left['top'][0]['native_label'],'3')
    def test_query_group_leakage_rejected(self):
        with self.assertRaises(ValueError): neighbor_geometry(self.fixture(),np.array([1.,0.]),['a','b','c'],['Q','B','C'],['1','3','4'],'1','Q')
    def test_zero_query_stays_in_primary_denominator(self):
        good=self.geometry(); zero=neighbor_geometry(self.fixture(),np.array([0.,0.]),['a','b','c'],['A','B','C'],['1','3','4'],'1','Q')
        rows=[dict(group=str(n),native_label='1',cohort='both_wrong',E0=v,E1=v,paired=paired_geometry(v,v)) for n,v in enumerate((good,zero))]
        summary=summarize(rows)['representations']['E0']
        self.assertEqual(summary['valid_queries'],1); self.assertEqual(summary['zero_query_vectors'],1)
        self.assertEqual(summary['top_k']['1']['hit_rate_all_queries'],.5)
        self.assertEqual(summary['top_k']['1']['hit_rate_valid_queries'],1.)
        repeated=summarize([rows[0],rows[0],rows[1]])['representations']['E0']['top_k']['1']
        self.assertAlmostEqual(repeated['hit_rate_all_queries'],2/3)
        self.assertEqual(repeated['group_balanced_hit_rate'],.5)
    def test_identical_geometry_zero_drift(self):
        g=self.geometry(); p=paired_geometry(g,g)
        self.assertEqual(p['margin_delta_E1_minus_E0'],0.); self.assertEqual(p['top10_group_jaccard'],1.)
        self.assertFalse(p['top1_group_changed'])
        row=dict(group='A',native_label='1',cohort='both_wrong',E0=g,E1=g,
            paired=dict(p,margin_delta_E1_minus_E0=1e-5))
        self.assertEqual(summarize([row])['paired']['tied_margin'],1)
    def test_no_same_class_neighbor_is_explicit(self):
        g=neighbor_geometry(self.fixture(),np.array([1.,0.]),['a','b','c'],['A','B','C'],['3','3','4'],'1','Q')
        self.assertIsNone(g['nearest_same_cosine']); self.assertIsNone(g['same_minus_other_margin'])
        self.assertIsNone(g['nearest_same_representative_group_rank'])
    def test_empty_subgroups_have_no_fake_metrics(self):
        a=grouped_summary([])
        self.assertEqual(a['1']['all']['query_occurrences'],0)
        self.assertIsNone(a['3']['all']['representations']['E0']['top_k']['5']['hit_rate_all_queries'])
    def test_only_exact_train_cache_paths_allowed(self):
        safe_name('runs/p097r3cache-20261127T071944Z-680a154c/S02-J02.npy')
        for n in ('runs/other/cache.npy','runs/final_test/cache.npy','data/final_test.csv','runs/model.safetensors'):
            with self.assertRaises(ValueError): safe_name(n)
    def test_saved_case_identity_and_complete_query_scope(self):
        fields=['id','group','outer_fold','native_fold','native_label','D01_HYBRID_vs_C03_MLP','D01_HYBRID_predicted','C03_MLP_predicted']
        f=io.StringIO(); w=csv.writer(f); w.writerow(fields); w.writerow(['a','A',0,1,'1','reference_only_correct','4','1']); f.seek(0)
        rows=query_rows(f,['a'],0,{'a':1},{'a':'A'},{'a':'1'})
        self.assertEqual(len(rows),1); self.assertEqual(rows[0]['cohort'],'reference_only_correct')
        f.seek(0)
        with self.assertRaises(ValueError): query_rows(f,['a'],0,{'a':1},{'a':'WRONG'},{'a':'1'})
    def test_guard_blocks_models_outside_data_and_writes(self):
        code="""
import sys
from pathlib import Path
from src.ml import research_r66_d02b_io as audit
root=Path(sys.argv[1]); audit.ROOT=root; (root/'data').mkdir()
audit.audit_guard(set(),[])
for name in ('torch','sklearn','transformers'):
    try: __import__(name)
    except ValueError: pass
    else: raise AssertionError('model library allowed')
try: (root/'outside.txt').write_text('blocked')
except ValueError: pass
else: raise AssertionError('external write allowed')
try: (root/'data/final_test.csv').open('rb')
except ValueError: pass
else: raise AssertionError('closed data allowed')
"""
        with tempfile.TemporaryDirectory() as directory:
            p=subprocess.run([sys.executable,'-B','-c',code,directory],capture_output=True,text=True,timeout=15)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr)

if __name__=='__main__': unittest.main()
