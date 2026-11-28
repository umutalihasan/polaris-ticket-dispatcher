"""Synthetic D02A contracts only: no actual train/predictions/models."""
import csv
import io
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from src.ml.research_r66_d02a import (CLASSES,HEADER,probability,predicted,read_predictions,
    check_scopes,cohort,paired,metrics,verify_metrics,distribution,score_info)
from src.ml.research_r66_d02a_io import safe_name

class AuditContracts(unittest.TestCase):
    def vector(self,j):
        p=[.01]*10; p[j]=.91; return tuple(p)
    def stream(self,ids=('a',),outer=0,native=1,scope='inner_holdout'):
        f=io.StringIO(); writer=csv.writer(f); writer.writerow(HEADER)
        for i in ids: writer.writerow([i,outer,native,scope,'1',.91,'raw_probability',*self.vector(0)])
        f.seek(0); return f
    def test_probability_nonfinite_range_and_sum(self):
        for values in ([.2]*10,[float('nan')]*10,[-.1,.3]+[.1]*8,[.1]*9):
            with self.assertRaises(ValueError): probability(values)
        self.assertEqual(probability([.1]*10),tuple([.1]*10))
    def test_probability_tie_uses_fixed_class_order(self):
        self.assertEqual(predicted([.1]*10),'1')
        self.assertEqual(score_info([.1]*10,'3')['true_rank'],2)
    def test_prediction_identity_and_native_fold(self):
        self.assertEqual(len(read_predictions(self.stream(),['a'],0,{'a':1})),1)
        for stream in (self.stream(native=2),self.stream(ids=('b',)),self.stream(scope='outer_eval')):
            with self.assertRaises(ValueError): read_predictions(stream,['a'],0,{'a':1})
    def test_prediction_missing_and_extra_rows(self):
        with self.assertRaises(ValueError): read_predictions(self.stream(ids=()),['a'],0,{'a':1})
        with self.assertRaises(ValueError): read_predictions(self.stream(ids=('a','b')),['a'],0,{'a':1})
    def test_group_and_outer_scope_leakage(self):
        truth={'a':'1','b':'3'}; native={'a':1,'b':2}; groups={'a':'A','b':'B'}
        check_scopes(['a'],['b'],0,native,groups,truth)
        with self.assertRaises(ValueError): check_scopes(['a'],['b'],0,native,{'a':'A','b':'A'},truth)
        with self.assertRaises(ValueError): check_scopes(['a'],['b'],1,native,groups,truth)
        with self.assertRaises(ValueError): check_scopes(['a'],['a'],0,native,groups,truth)
    def test_paired_cohorts_partition_and_direction(self):
        ids=['a','b','c','d']; truth=dict.fromkeys(ids,'1'); groups={i:i for i in ids}
        candidate=dict(zip(ids,[self.vector(0),self.vector(0),self.vector(1),self.vector(1)]))
        reference=dict(zip(ids,[self.vector(0),self.vector(1),self.vector(0),self.vector(1)]))
        result=paired(ids,truth,groups,candidate,reference)
        self.assertEqual([v['rows'] for v in result['cohorts'].values()],[1,1,1,1])
        self.assertEqual(result['candidate_net_correct_gain'],0)
        self.assertEqual(cohort('1','3','1'),'reference_only_correct')
    def test_confusion_counts_and_natural_weighted_CE(self):
        scores={'a':self.vector(0),'b':self.vector(1)}; truth={'a':'1','b':'3'}
        a=metrics(['a','b'],truth,scores,{'1':2.,'3':4.})
        b=metrics(['a','b'],truth,scores,{'1':4.,'3':8.})
        self.assertEqual(a['confusion_matrix'][0][0],1)
        self.assertAlmostEqual(a['macro'],.2)
        self.assertAlmostEqual(a['weighted_CE_without_L2'],-math.log(.91))
        self.assertAlmostEqual(a['weighted_CE_without_L2'],b['weighted_CE_without_L2'])
    def test_frozen_metric_mismatch_rejected(self):
        a=metrics(['a'],{'a':'1'},{'a':self.vector(0)},{'1':1.})
        stored={'metrics':dict(a,labels=list(CLASSES),n=1),'weighted_CE_without_L2':a['weighted_CE_without_L2']}
        verify_metrics(a,stored)
        stored['metrics']['macro']=0
        with self.assertRaises(ValueError): verify_metrics(a,stored)
    def test_margin_and_true_rank(self):
        info=score_info(self.vector(1),'1')
        self.assertAlmostEqual(info['true_margin'],-.9)
        self.assertEqual(info['true_rank'],2)
    def test_empty_cohort_is_defined(self):
        result=paired([],{}, {},{}, {})
        self.assertEqual(result['n'],0)
        self.assertIsNone(result['cohorts']['both_wrong']['candidate']['confidence']['mean'])
        self.assertEqual(distribution([1.,3.])['median'],2.)
    def test_closed_split_and_model_cache_paths_rejected(self):
        for n in ('../outside','data/final_test.csv','runs/holdout/predictions.csv','runs/cache.npy','runs/model.safetensors'):
            with self.assertRaises(ValueError): safe_name(n)
        safe_name('data/external/endava-real/prepared/train.csv')
    def test_guard_blocks_ML_import_external_write_and_closed_data(self):
        code="""
import os, sys
from pathlib import Path
from src.ml import research_r66_d02a_io as audit
root=Path(sys.argv[1]); audit.ROOT=root; (root/'data').mkdir()
audit.audit_guard(set(),[])
for name in ('torch','sklearn','numpy'):
    try: __import__(name)
    except ValueError: pass
    else: raise AssertionError('ML library import allowed')
try: (root/'outside.txt').write_text('blocked')
except ValueError: pass
else: raise AssertionError('external write allowed')
try: (root/'data/final_test.csv').open('rb')
except ValueError: pass
else: raise AssertionError('closed dataset access allowed')
try: list((root/'data').iterdir())
except ValueError: pass
else: raise AssertionError('data enumeration allowed')
"""
        with tempfile.TemporaryDirectory() as directory:
            result=subprocess.run([sys.executable,'-B','-c',code,directory],capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)

if __name__=='__main__': unittest.main()
