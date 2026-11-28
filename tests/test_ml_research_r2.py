from dataclasses import asdict, replace
import pandas as pd
import numpy as np
import pytest
from src.ml import research_r2 as r
from src.ml.baseline96 import ROOT,LABELS,read_json,digest
from src.ml.profiles import ENDAVA,POLARIS,tasks,select_scope
from src.ml.optimization import Candidate,feature_factory,task_metrics
from src.ml.cv_protocol import TASKS


def fixture():
    f=pd.DataFrame([dict(id=f'e{i}-{j}-{k}',subject=f'category label{label} common',text=f'urgency code{u} common ticket category label{label}',category=label,ticket_type='0' if u!='3' else '1',urgency=u) for k in range(3) for i,label in enumerate(LABELS['category']) for j,u in enumerate(['0','1','2','3']) if not (u=='2' and i in (0,1,2)) and not (u=='0' and i==0)])
    plan=pd.DataFrame(dict(id=f.id,fold=[int(x.rsplit('-',1)[-1]) for x in f.id],group=range(len(f))))
    return f,plan


def test_matrix():
    cs=r.candidates(); assert len(cs)==7 and len({c.id for c in cs})==7
    assert [c.id for c in cs]==['R2-EC01','R2-EC02','R2-EC03','R2-EU01','R2-EU02','R2-EU03','R2-EU04']
    assert all(sum(x[2] for x in r.MATRIX[c.task][c.feature])<=160000 for c in cs)
    assert read_json(ROOT/'configs/praktikum09-r2.json')==r.R2_CONFIG
    assert len({c.fingerprint({},'fold') for c in cs})==7

@pytest.mark.parametrize('change',[{'task':'ET'},{'weight':'W04'},{'model':'M01'},{'norm':'N01'},{'reg':'R01'},{'feature':'99'}])
def test_unapproved(change):
    with pytest.raises(ValueError): replace(r.candidates()[0],**change)

@pytest.mark.parametrize('c',r.candidates(),ids=lambda c:c.id)
def test_real_pipeline(c):
    f,plan=fixture(); task=tasks(ROOT)[ENDAVA,TASKS[c.task][1]]; tr=f[plan.fold!=0]; ev=f[plan.fold==0]
    result=r.fit_worker(c,task,tr,ev)
    assert len(result['predictions'])==len(ev) and result['score_semantics']=='raw_probability'
    assert set(result['classes'])==set(task.eligible_labels)
    assert np.allclose(np.array(result['scores']).sum(1),1)
    assert result['resources']['feature_count']<=160000
    scoped,_=select_scope(tr,task); m,kwargs,w=r.research_pipeline(c,scoped[task.task_id].to_numpy())
    assert np.isclose(kwargs['classifier__sample_weight'].mean(),1)

@pytest.mark.parametrize('new,old',[('R2-EU01','F04'),('R2-EU02','F02')])
def test_matching_features(new,old):
    f,_=fixture(); c=next(x for x in r.candidates() if x.id==new)
    a=r.feature_factory(c).fit_transform(f); b=feature_factory(Candidate('EU',old)).fit_transform(f)
    assert a.shape==b.shape and np.allclose(a.toarray(),b.toarray())


def test_r2_chain(tmp_path,monkeypatch):
    f,plan=fixture(); reg=tasks(ROOT); old=[]
    for key in list(r.ANCHORS.values())+[r.GATE]:
        c=Candidate(*key.split('-')); dest=tmp_path/'runs/fixture/candidates'/key; dest.mkdir(parents=True)
        target=TASKS[c.task][1]; scoped,_=select_scope(f,reg[ENDAVA,target]); pred=f[target].where(f[target].isin(LABELS[target]),LABELS[target][0]); d=pd.DataFrame(dict(id=f.id,fold=plan.fold,predicted=pred)); d.to_csv(dest/'predictions.csv',index=False)
        old.append(dict(id=key,spec=asdict(c),run='runs/fixture',status='completed',metrics=task_metrics(c.task,scoped[target],pred.loc[scoped.index]),resources=dict(peak_rss_bytes=100,p95_ms=1.,serialized_bytes=100,fit_seconds=1.)))
    info=dict(provenance={'legacy_manifest':'fixture'},fold_hashes={ENDAVA:'fold'},validation_read=False,final_test_read=False)
    monkeypatch.setattr(r,'prepare',lambda *a:(dict(info),old,{ENDAVA:f,POLARIS:f},{ENDAVA:plan},reg,r.candidates()))
    calls=[]
    def monitor(fn,args,*a):
        c,task,tr,ev=args; calls.append(c.id); assert not set(tr.id)&set(ev.id); assert set(tr.columns)<={'id','subject','text',task.task_id,'ticket_type'}
        return 'ok',fn(*args),{'peak_rss_bytes':1024}
    monkeypatch.setattr(r,'supervised',monitor)
    assert r.run('previous','r1',tmp_path,preflight=True)==info and not calls
    out=r.run('previous','r1',tmp_path); m=read_json(out/'metadata.json'); assert len(calls)==21 and m['attempted_fits']==21 and m['completed_configs']==7
    assert len(read_json(out/'registry.json'))==7 and len(read_json(out/'paired_metrics.json'))==7
    assert len(read_json(out/'conditional_metrics.json'))==5 and len(read_json(out/'joint_metrics.json'))==8
    for name,h in read_json(out/'manifest.json')['files'].items(): assert digest(out/name)==h
    with pytest.raises(FileExistsError): r.run('previous','r1',tmp_path)
    assert len(calls)==21


def test_worker_failure(tmp_path,monkeypatch):
    f,plan=fixture(); c=r.candidates()[0]; out=tmp_path/'run'; out.mkdir()
    monkeypatch.setattr(r,'supervised',lambda *a:('error','TIMEOUT',{'peak_rss_bytes':100}))
    row=r.run_candidate(tmp_path,out,c,tasks(ROOT)[ENDAVA,'category'],f,plan,'fold',{})
    assert row['status']=='failed' and row['attempted_fits']==1 and row['failed_fold']==0
    assert not (out/'candidates'/c.id/'predictions.csv').exists()


def test_r1_manifest_binding(tmp_path):
    from src.ml.baseline96 import write_json,PINS
    ref='runs/p097r1-20261127T043302Z-98bbbfa4'; out=tmp_path/ref; out.mkdir(parents=True)
    script=tmp_path/'scripts/run_praktikum09_r1.py'; script.parent.mkdir(); script.write_text('fixture')
    preview={'evidence':{'source_manifest_sha256':'legacy','fold_hashes':{ENDAVA:'fold'}}}
    meta=dict(policy='endava-r1-diagnostics-v1',source_run='previous',source_manifest_sha256='legacy',policy_sha256=digest(script),fold_hashes={ENDAVA:'fold'},train_sha256={ENDAVA:PINS[ENDAVA]['train']},verified_oof_candidates=81,new_cv_fits=0,validation_read=False,final_test_read=False,deployable=False,source_prediction_sha256={})
    d={t:dict(anchor=r.ANCHORS[t],scope_n=n,errors=e) for t,n,e in [('EC',33986,4478),('EU',9713,4078)]}
    write_json(out/'metadata.json',meta); write_json(out/'diagnostics.json',d); write_json(out/'status.json',{'status':'completed'})
    write_json(out/'manifest.json',dict(status='completed',deployable=False,files={n:digest(out/n) for n in ('metadata.json','diagnostics.json')}))
    assert r.verify_r1(tmp_path,ref,'previous',preview,[])==digest(out/'manifest.json')
    write_json(out/'diagnostics.json',{})
    with pytest.raises(ValueError,match='R1 digest mismatch'): r.verify_r1(tmp_path,ref,'previous',preview,[])


def test_spawned_worker():
    f,plan=fixture(); c=r.candidates()[0]; task=tasks(ROOT)[ENDAVA,'category']
    status,value,monitor=r.supervised(r.fit_worker,(c,task,f[plan.fold!=0],f[plan.fold==0]),180,2*1024**3)
    assert status=='ok' and len(value['predictions'])==sum(plan.fold==0)
    assert monitor['peak_rss_bytes']>0
