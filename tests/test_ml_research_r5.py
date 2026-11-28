import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import pandas as pd
import joblib
from src.ml import research_r5 as r
from src.ml import research_r4 as r4
from src.ml.baseline96 import LABELS
from src.ml.cv_protocol import TASKS

class R5Tests(unittest.TestCase):
    def test_fixed_budget(self):
        self.assertEqual(len(set(r.FIT_IDS)),7)
        self.assertEqual(r.PROFILES['B'][:2],('R4-EC01','R4-EU01'))
        self.assertEqual(r.PROFILES['C'][:2],('R4-EC04','R4-EU04'))
    def test_shared_encoder(self):
        with patch.object(r,'predict_model',side_effect=['0','4','1']) as pred:
            calls=[]
            def enc(row): calls.append(row); return np.ones((1,768),np.float32)
            row={'subject':'a','text':'b'}
            self.assertEqual(r.ticket('g','c','u',row,enc),('4','0','1'))
            self.assertEqual(len(calls),1)
            self.assertIs(pred.call_args_list[1].args[2],pred.call_args_list[2].args[2])
    def test_gate_skips_urgency(self):
        with patch.object(r,'predict_model',side_effect=['1','4']) as pred:
            self.assertEqual(r.ticket('g','c','u',{'subject':'a','text':'b'}),('4','1',None))
            self.assertEqual(pred.call_count,2)
    def test_registry_preserves_equivalence(self):
        rows=[{'id':k} for k in sorted(r4.EXCLUDED)]+[{'id':'R4-EC04'}]
        out=r.comparative_registry(rows)
        self.assertEqual(len(out),3); self.assertEqual(sum(x['selection_representative'] for x in out),1)
        self.assertEqual(out[-1]['common_runtime_benchmark_profile_ids'],['C'])
    def test_seven_real_benchmark_fits(self):
        with tempfile.TemporaryDirectory() as d:
            for key in r.FIT_IDS:
                task='ET' if key==r4.GATE else 'EC' if 'EC' in key else 'EU'
                labels=list(LABELS[TASKS[task][1]])
                y=np.asarray(labels*5); x=pd.DataFrame({'subject':['access category '+v for v in y],'text':['service request topic '+v for v in y]})
                emb=None
                if key.startswith('R4-'):
                    emb=np.zeros((len(y),768),np.float32); emb[:,0]=-1
                p=Path(d)/(key+'.joblib'); info=r.fit_one(key,x,y,emb,p)
                self.assertGreater(info['serialized_bytes'],0)
                model=joblib.load(p); self.assertIn(r.predict_model(model,x.iloc[[0]],emb[:1] if emb is not None else None),labels)
    def test_invalid_fit(self):
        with self.assertRaises(ValueError): r.fit_one('unknown',None,None,None,None)
