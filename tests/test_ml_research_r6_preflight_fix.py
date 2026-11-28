import csv
import tempfile
import unittest
from pathlib import Path
from src.ml.research_r6_preflight_fix import score_inventory

class HistoricalAdapterTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'predictions.csv'
        self.train={'a':('4','0','0'),'b':('4','0','1'),'c':('1','0','2'),'d':('2','1','3')}
        self.folds={'a':0,'b':1,'c':2,'d':0}
        self.c={'category_labels':['1','4'],'urgency_labels':['0','1','2'],'decision_candidates':['EU-X']}
        self.candidate={'id':'EU-X','spec':{'task':'EU'},'metrics':{'labels':['0','1','2'],'confusion_matrix':[[1,0,0],[0,0,1],[0,0,1]]}}
        self.rows=[['a','0','0','.8','.8','.1','.1','raw_probability'],['b','1','2','.7','.1','.2','.7','raw_probability'],['c','2','2','.8','.1','.1','.8','raw_probability'],['d','0','0','.8','.8','.1','.1','raw_probability']]
        self.header=['id','fold','predicted','confidence','score_0','score_1','score_2','score_semantics']
    def run_fixture(self,serving=None):
        with self.path.open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f); w.writerow(self.header); w.writerows(self.rows)
        old=self.path.read_bytes()
        result=score_inventory(self.path,self.candidate,self.train,self.folds,self.c,serving)
        self.assertEqual(self.path.read_bytes(),old)
        return result
    def test_exact_historical_schema_join(self):
        x,_=self.run_fixture({'a','c','d'}); self.assertTrue(x['oracle_scores_usable']); self.assertTrue(x['serving_scores_usable']); self.assertTrue(x['confusion_matrix_parity']); self.assertEqual(x['truth_source'],'verified_frozen_train_id_join'); self.assertEqual(x['u0_end_to_end']['precision'],.5)
    def test_reordered_rows(self):
        self.rows.reverse(); x,_=self.run_fixture(); self.assertTrue(x['usable_scores'])
    def test_duplicate_id(self):
        self.rows[-1]=self.rows[0].copy()
        with self.assertRaisesRegex(ValueError,'identity'): self.run_fixture()
    def test_foreign_id(self):
        self.rows[-1][0]='foreign'
        with self.assertRaisesRegex(ValueError,'identity'): self.run_fixture()
    def test_missing_row(self):
        self.rows.pop()
        with self.assertRaisesRegex(ValueError,'coverage'): self.run_fixture()
    def test_wrong_fold(self):
        self.rows[0][1]='1'
        with self.assertRaisesRegex(ValueError,'fold'): self.run_fixture()
    def test_hard_label_matrix(self):
        self.rows[0][2]='1'
        with self.assertRaisesRegex(ValueError,'confusion'): self.run_fixture()
    def test_unknown_semantics(self):
        self.rows[0][-1]='mystery'; x,_=self.run_fixture(); self.assertFalse(x['usable_scores']); self.assertEqual(x['unknown_semantics'],['mystery'])
    def test_invalid_probability(self):
        self.rows[0][4]='1.1'; x,_=self.run_fixture(); self.assertFalse(x['usable_scores']); self.assertEqual(x['oracle_score_audit']['errors'],{'invalid_probability':1})
    def test_nonfinite(self):
        self.rows[0][4]='nan'; x,_=self.run_fixture(); self.assertEqual(x['oracle_score_audit']['errors'],{'nonfinite_score':1})
    def test_negative_margins(self):
        for row in self.rows:
            row[4:7]=['-1' if str(i)==row[2] else '-5' for i in range(3)]; row[-1]='decision_function'
        x,_=self.run_fixture({'a','d'}); self.assertTrue(x['serving_scores_usable']); self.assertEqual(x['score_semantics'],['margin'])
    def test_tie_membership(self):
        self.rows[1][4:7]=['.45','.1','.45']; x,_=self.run_fixture(); self.assertTrue(x['usable_scores']); self.assertEqual(x['oracle_score_audit']['argmax_ties'],1)
    def test_wrong_argmax(self):
        self.rows[0][4:7]=['.1','.8','.1']; x,_=self.run_fixture(); self.assertEqual(x['oracle_score_audit']['errors'],{'argmax_mismatch':1})
    def test_missing_serving_score(self):
        self.rows[-1][4]=''; x,_=self.run_fixture({'a','c','d'}); self.assertTrue(x['oracle_scores_usable']); self.assertFalse(x['serving_scores_usable']); self.assertEqual(x['serving_missing_score_rows'],1); self.assertEqual(x['u0_end_to_end']['precision'],.5)
    def test_missing_serving_prediction(self):
        self.rows[-1][2]=''; x,_=self.run_fixture({'a','c','d'}); self.assertTrue(x['oracle_scores_usable']); self.assertFalse(x['serving_scores_usable']); self.assertIsNone(x['u0_end_to_end']['precision']); self.assertEqual(x['u0_end_to_end']['recall'],1)
    def test_gate_false_negative(self):
        x,_=self.run_fixture({'b','c','d'}); self.assertEqual(x['u0_end_to_end']['gate_lost_u0'],1); self.assertEqual(x['u0_end_to_end']['recall'],0)
    def test_mixed_scope_semantics(self):
        self.rows[-1][-1]='raw_margin'; x,_=self.run_fixture({'d'}); self.assertTrue(x['oracle_scores_usable']); self.assertFalse(x['serving_scores_usable'])
    def test_extra_header(self):
        self.header.append('truth'); [row.append('0') for row in self.rows]; x,_=self.run_fixture(); self.assertEqual(x['status'],'BLOCKED_SCHEMA')
    def test_class_named_order_and_category_exclusions(self):
        self.header=['id','fold','predicted','confidence','score_4','score_1','score_semantics']
        self.rows=[['a','0','4','.8','.8','.2','raw_probability'],['b','1','4','.7','.7','.3','raw_probability'],['c','2','1','.8','.2','.8','raw_probability'],['d','0','4','.8','.8','.2','raw_probability']]
        self.candidate={'id':'EC-X','spec':{'task':'EC'},'metrics':{'labels':['1','4'],'confusion_matrix':[[1,0],[0,2]]}}
        x,_=self.run_fixture(); self.assertEqual(x['scope_rows'],3); self.assertTrue(x['usable_scores']); self.assertEqual(x['score_columns'],['score_1','score_4'])
    def test_type_gate(self):
        self.header=['id','fold','predicted','confidence','score_0','score_1','score_semantics']
        self.rows=[['a','0','0','.8','.8','.2','raw_probability'],['b','1','1','.7','.3','.7','raw_probability'],['c','2','0','.8','.8','.2','raw_probability'],['d','0','0','.8','.8','.2','raw_probability']]
        self.candidate={'id':'ET-X','spec':{'task':'ET'},'metrics':{'labels':['0','1'],'confusion_matrix':[[2,1],[1,0]]}}
        x,aligned=self.run_fixture(); self.assertTrue(x['usable_scores']); self.assertEqual({k for k,v in aligned.items() if v=='0'},{'a','c','d'})
    def test_conflicting_metadata(self):
        self.candidate['score_semantics']='raw_margin'; x,_=self.run_fixture(); self.assertEqual(x['oracle_score_audit']['errors'],{'conflicting_semantics':3})
