import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import pandas as pd
from src.ml import research_r6_asymmetric_run as r
from src.ml.research_r6_asymmetric import CANDIDATES
from src.ml.profiles import tasks,ENDAVA

ROOT=Path(__file__).resolve().parents[1]

def fixture(c):
    labels=r.LABELS[r.TASKS[c.task][1]]
    y=np.array(labels*4); x=pd.DataFrame({'subject':['subject token '+k for k in y], 'text':['body word '+k for k in y]})
    a=np.zeros((len(y),768),np.float32); a[:,0]=1
    _,_,w=r.r4.anchor_pipeline(r.anchor(c),y)
    return x,y,a,w

class RunnerTests(unittest.TestCase):
    def test_anchor(self):
        for c in CANDIDATES:
            s=r.anchor(c); self.assertEqual((s['encoder'],s['representation'],s['weight'],s['model'],s['multiplier']),('S02','J02','W03','M00',1.))
    def test_fold_weight_parity(self):
        c=CANDIDATES[0]; x,y,a,w=fixture(c); _,_,w2=r.weight_contract(c,y,w); self.assertAlmostEqual(w2['mean'],1); self.assertAlmostEqual(w2['adjusted']['1']/w2['adjusted']['4'],2*w['1']/w['4'])
    def test_weight_drift(self):
        c=CANDIDATES[0]; _,y,_,w=fixture(c); w['1']*=1.1
        with self.assertRaises(ValueError): r.weight_contract(c,y,w)
    def test_worker_category(self):
        c=CANDIDATES[0]; x,y,a,w=fixture(c); d=r.fit_worker(c,x,y,x,a,a,w); self.assertEqual(len(d['predictions']),len(y)); self.assertEqual(d['score_semantics'],'raw_probability'); self.assertEqual(d['resources']['dense_features'],768)
    def test_worker_urgency(self):
        c=CANDIDATES[3]; x,y,a,w=fixture(c); d=r.fit_worker(c,x,y,x,a,a,w); self.assertTrue(np.allclose(np.array(d['scores']).sum(1),1)); self.assertEqual(d['classes'],['0','1','2'])
    def test_worker_fields(self):
        c=CANDIDATES[3]; x,y,a,w=fixture(c)
        with self.assertRaises(ValueError): r.fit_worker(c,x.assign(category='4'),y,x,a,a,w)
    def test_candidate_coverage_and_attempts(self):
        c=CANDIDATES[3]; x,y,a,w=fixture(c); f=x.assign(id=[str(i) for i in range(len(y))],urgency=y,ticket_type='0'); plan=pd.DataFrame({'id':f.id,'fold':np.repeat([0,1,2],4)}); task=tasks(ROOT)[ENDAVA,'urgency']; expected={}
        for i in range(3): _,_,expected[i]=r.r4.anchor_pipeline(r.anchor(c),y[plan.fold.ne(i)])
        calls=[]
        def direct(fn,args,timeout,limit): return 'ok',fn(*args),{'peak_rss_bytes':1000}
        with tempfile.TemporaryDirectory() as t, patch.object(r,'supervised',direct):
            root=Path(t); out=root/'runs'/'synthetic'; out.mkdir(parents=True)
            result=r.candidate(root,out,c,f,plan,task,a,expected,{},lambda *x:calls.append(x))
            self.assertEqual(result['status'],'completed'); self.assertEqual(calls,[(c.id,0),(c.id,1),(c.id,2)])
            d=pd.read_csv(out/'candidates'/c.id/'predictions.csv',dtype={'id':str}); self.assertEqual(d.id.tolist(),f.id.tolist()); self.assertEqual(d.fold.tolist(),plan.fold.tolist())
    def test_candidate_failure_no_retry(self):
        c=CANDIDATES[3]; x,y,a,w=fixture(c); f=x.assign(id=[str(i) for i in range(len(y))],urgency=y,ticket_type='0'); plan=pd.DataFrame({'id':f.id,'fold':np.repeat([0,1,2],4)}); task=tasks(ROOT)[ENDAVA,'urgency']; calls=[]
        with tempfile.TemporaryDirectory() as t, patch.object(r,'supervised',return_value=('error','TIMEOUT',{'peak_rss_bytes':1000})):
            root=Path(t); out=root/'runs'/'synthetic'; out.mkdir(parents=True); result=r.candidate(root,out,c,f,plan,task,a,{0:w}, {},lambda *x:calls.append(x)); self.assertEqual(result['status'],'failed'); self.assertEqual(calls,[(c.id,0)]); self.assertFalse((out/'candidates'/c.id/'predictions.csv').exists())
    def test_evaluate_full_scope(self):
        # Synthetic labels only; sizes match fixed contract, no repository dataset read.
        n=33995; truth=np.array(['0']*1171+['1']*4744+['2']*3798+['3']*24282); typ=np.where(truth=='3','1','0'); categories=np.array(['4']*(n-9)+['0']*9)
        for i,l in enumerate(r.LABELS['category']): categories[i]=l
        frame=pd.DataFrame({'id':[str(i) for i in range(n)],'category':categories,'urgency':truth,'ticket_type':typ}); registry=tasks(ROOT); gate=typ.copy(); gate[:15]='1'; gate[1171:1171+133]='1'; gate[9713:9713+98]='0'
        u=np.where(truth=='3','0',truth); cat=np.where(categories=='0','4',categories); idx=frame.id
        rows=[dict(id='R4-EC04',spec={'task':'EC'},metrics=r.task_metrics('EC',categories[:-9],cat[:-9])),dict(id='R4-EU04',spec={'task':'EU'},metrics=r.task_metrics('EU',truth[:9713],u[:9713]))]
        result=r.evaluate(frame,registry,rows,{'R4-EC04':pd.Series(cat,index=idx),'R4-EU04':pd.Series(u,index=idx)},{'R4-EU04':pd.Series(np.where(u=='0',.9,.1),index=idx)},pd.Series(gate,index=idx))
        q=result['targets'][1]; self.assertEqual(q['end_to_end']['tp'],1156); self.assertEqual(q['end_to_end']['fp'],98); self.assertEqual(q['gate_lost_u0'],15); self.assertEqual(len(result['joint']),1); self.assertEqual(result['joint'][0]['n'],33986)
