"""Synthetic fixture verification. No fit and no real dataset access."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from src.ml import baseline96 as b
from src.ml.classifiers import make_text_classifier


def fixture():
    return pd.DataFrame(dict(id=['a','b','c','d'],ticket_type=['0','0','1','1'],urgency=['0','2','3','3']))


def test_config_factory():
    a=make_text_classifier(); c=make_text_classifier('balanced')
    d=a.get_params(); e=c.get_params()
    # Compare concrete estimator params, not instance identity.
    assert a[0].get_params()==c[0].get_params()
    assert {k for k,v in a[-1].get_params().items() if v!=c[-1].get_params()[k]}=={'class_weight'}
    assert a[-1].max_iter==500 and a[-1].random_state==42 and a[0] is not c[0]
    assert sum(2*len(v) for v in b.SPECS.values())==6


def test_conditional_all_four_cells():
    f,r=b.conditional(fixture(),['0','1','0','1'],['0','2','1','2'],'G01')
    assert f.predicted_outcome.tolist()==['U0','N/A','U1','N/A']
    assert f.true_outcome.tolist()==['U0','U2','N/A','N/A']
    assert f.oracle_urgency_prediction.tolist()==['0','2','','']
    assert f.conditional_urgency_prediction.tolist()==['0','','1','']
    assert [r['gate'][k] for k in ('tp','fn','fp','tn')]==[1,1,1,1]
    assert r['outcome']['accuracy']==.5 and r['urgency_calls_simulated']==2

@pytest.mark.parametrize('t,u',[(['0','1','0','1'],['0','2','FAIL','2']),(['0','1','0','1'],['0','2','3','2']),(['0','1'],['0','2'])])
def test_conditional_rejects_invalid(t,u):
    with pytest.raises(ValueError): b.conditional(fixture(),t,u,'G01')


def test_frequency_gate():
    f,r=b.conditional(fixture(),['1']*4,['1']*4,'G00')
    assert r['gate']['fn']==2 and r['gate']['tp']==0 and r['urgency_calls_simulated']==0
    assert all(f.predicted_outcome=='N/A')


def test_alignment():
    truth=pd.DataFrame(dict(id=['a','b'],priority=['low','critical']))
    p=pd.DataFrame(dict(id=['b','a'],actual=['critical','low'],predicted=['high','low']))
    assert b.aligned(p,truth,'priority').tolist()==['low','high']
    for bad in (p.iloc[:1],pd.concat([p,p]),p.assign(actual=['low','low']),p.assign(predicted=['unknown','low'])):
        with pytest.raises(ValueError): b.aligned(bad,truth,'priority')


def test_joint():
    _,m=b.joint_rows(['a','b','c'],['x','x','x'],['x','y','x'],['a','a','a'],['a','a','b'],'test')
    assert m['correct']==1 and m['left_only']==1 and m['right_only']==1


def test_critical_and_undefined():
    r=b.priority_extra(['critical','critical','low','high'],['low','critical','critical','medium'])
    assert (r['tp'],r['fn'],r['fp'],r['tn'])==(1,1,1,1)
    assert r['critical_to_low']==1 and r['under']==2 and r['over']==1
    assert b.binary(['low'],['low'],'critical')['recall'] is None


def test_fixed_labels_and_interval():
    r=b.diagnostics(['0','1'],['1','1'],['0','1','2'])
    assert r['macro']==pytest.approx(2/9)
    assert r['per_class'][0]['precision'] is None and r['per_class'][2]['recall_wilson95'] is None


def test_probability_check():
    b.probability_check(np.array([[.2,.8],[.7,.3]]),['0','1'],['1','0'])
    for bad in [np.array([[.2,.8],[.7,.3]])[:,::-1],np.array([[np.nan,.8],[.7,.3]]),np.array([[.3,.8],[.7,.3]])]:
        with pytest.raises(ValueError): b.probability_check(bad,['0','1'],['1','0'])


def test_manifest(tmp_path):
    p=tmp_path/'run'; p.mkdir()
    for name in ('metadata.json','resolved_config.json','diagnostics.json','predictions.csv','validation.csv','probabilities.csv'):
        (p/name).write_text('fixture')
    b.write_json(p/'status.json',{'status':'running'})
    with pytest.raises(FileNotFoundError): b.verify_run(tmp_path,'run')
    b.complete(p); assert b.verify_run(tmp_path,'run')==p
    (p/'predictions.csv').write_text('changed')
    with pytest.raises(ValueError): b.verify_run(tmp_path,'run')


def test_path_guard(tmp_path):
    with pytest.raises(ValueError): b.safe(tmp_path,'../outside')
    p=tmp_path/'target'; p.write_text('synthetic fixture')
    link=tmp_path/'hardlink'
    import os
    try: os.link(p,link)
    except OSError: pytest.skip('Hard links unavailable')
    with pytest.raises(ValueError): b.safe(tmp_path,'hardlink')


def test_analytical_control():
    tr=pd.DataFrame({'priority':['low','low','critical','critical']})
    r=b.analytic_controls(tr,tr,'priority',['low','critical'])
    assert r['uniform']['macro']==pytest.approx(.5) and r['stratified']['accuracy']==.5


def test_replay_rejects_tamper():
    y=['low','critical']; p=['low','low']; r=b.score('priority','freq',y,p,b.LABELS['priority'])
    b.replay_metric({'metrics':[r]},'priority','freq',y,p)
    with pytest.raises(ValueError): b.replay_metric({'metrics':[r]},'priority','freq',y,['critical','critical'])


def test_unknown_profile_rejected(tmp_path,monkeypatch):
    monkeypatch.setattr(b,'digest',lambda p:pytest.fail('No read permitted'))
    with pytest.raises(ValueError): b.load_profile(tmp_path,'invalid')
