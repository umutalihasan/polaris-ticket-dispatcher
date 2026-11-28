from dataclasses import asdict, replace
import pandas as pd
import pytest
import numpy as np

from src.ml import shortlist_opt10 as o
from src.ml import optimization_runs as r
from src.ml.optimization import Candidate, task_metrics
from src.ml.baseline96 import LABELS, ROOT, read_json, write_json
from src.ml.profiles import POLARIS, ENDAVA, select_scope
from src.ml.cv_protocol import TASKS, build_plan


def make_row(c, y, p, **kwargs):
    return dict(id=c.id,spec=asdict(c),status='completed',metrics=task_metrics(c.task,y,p),
                fold_summary=dict(macro_mean=1.,macro_std=0.,macro_min=1.),
                resources=dict(peak_rss_bytes=100,p95_ms=1.,serialized_bytes=100,fit_seconds=1.),**kwargs)


def selection_fixture():
    rows=[]; predictions={}; hashes={}
    for t,(_,target) in TASKS.items():
        c=Candidate(t); labels=LABELS[target]; y=pd.Series(labels,index=[str(i) for i in range(len(labels))])
        for variant in (c,replace(c,feature='F01'),*( [replace(c,norm='N01')] if t in ('EC','EU') else [])):
            row=make_row(variant,y,y); row['resources']['serialized_bytes']=99 if variant.norm=='N01' else 100
            row['resources']['peak_rss_bytes']=90 if variant.feature=='F01' else 100
            rows.append(row); predictions[variant.id]=y.copy(); hashes[variant.id]='fixture-'+variant.id
    return rows,predictions,hashes


def test_equivalence_and_representatives():
    rows,p,h=selection_fixture(); selected,reasons,e=o.select_equivalent(rows,p,h)
    assert len(rows)==12 and e['representative_count']==10 and len(e['excluded_ids'])==2
    assert all(x['agreement']==1 and x['representative'].endswith('N00') for x in e['groups'])
    assert all(r['spec']['norm']=='N00' for r in selected)
    assert o.select_equivalent(list(reversed(rows)),p,h)==(selected,reasons,e)


def test_same_aggregate_different_labels_not_collapsed():
    rows,p,h=selection_fixture(); key='EC-F00-W00-R00-M00-N01'
    p[key]=p[key].iloc[::-1].set_axis(p[key].index)
    _,_,e=o.select_equivalent(rows,p,h)
    assert key not in e['excluded_ids'] and e['groups'][0]['changed_predictions']>0


def test_alignment_by_id_not_position():
    rows,p,h=selection_fixture(); key='EU-F00-W00-R00-M00-N01'
    p[key]=p[key].iloc[::-1]
    _,_,e=o.select_equivalent(rows,p,h); assert key in e['excluded_ids']


def test_missing_id_rejected():
    rows,p,h=selection_fixture(); key='EU-F00-W00-R00-M00-N01'
    p[key]=p[key].iloc[1:]
    with pytest.raises(ValueError,match='Normalization ID mismatch'): o.select_equivalent(rows,p,h)


def test_inconsistent_metrics_rejected():
    rows,p,h=selection_fixture(); next(x for x in rows if x['id']=='EC-F00-W00-R00-M00-N01')['metrics']['macro']=.5
    with pytest.raises(ValueError,match='inconsistent metrics'): o.select_equivalent(rows,p,h)


@pytest.mark.parametrize('fault',['duplicate','fold','label','missing'])
def test_alignment_rejects_bad_evidence(tmp_path,fault):
    c=Candidate('EU'); row={'id':c.id,'run':'runs/fixture'}
    dest=tmp_path/row['run']/'candidates'/c.id; dest.mkdir(parents=True)
    plan=pd.DataFrame(dict(id=['a','b','c'],fold=[0,1,2])); d=plan.assign(predicted=['0','1','2'])
    if fault=='duplicate': d.loc[1,'id']='a'
    if fault=='fold': d.loc[1,'fold']=2
    if fault=='label': d.loc[1,'predicted']='3'
    if fault=='missing': d=d.iloc[:2]
    d.to_csv(dest/'predictions.csv',index=False)
    with pytest.raises(ValueError,match='OOF'): o.aligned_oof(tmp_path,row,plan,['0','1','2'])


def test_full_synthetic_chain_preview_and_freeze(tmp_path,monkeypatch):
    # Synthetic labels only; no fitted models, real files, validation, or final split.
    p=pd.DataFrame([dict(id=f'p{i}',subject=LABELS['department'][i%5],text=f'issue {i}',department=LABELS['department'][i%5],priority=LABELS['priority'][i%4]) for i in range(120)])
    e=pd.DataFrame([dict(id=f'e{i}',subject='category',text=f'issue {i}',category=LABELS['category'][i%10],ticket_type=str(i%2),urgency=str(3 if i%2 else (i//2)%3)) for i in range(180)])
    frames={POLARIS:p,ENDAVA:e}; reg=r.tasks(ROOT); calls=[]
    monkeypatch.setattr(r,'provenance',lambda root:{'fixture':True})
    monkeypatch.setattr(o,'policy_hashes',lambda root:{'fixture':'policy'})
    monkeypatch.setattr(r,'tasks',lambda root:reg)
    def load(root,profile,split,**kw):
        calls.append(split); assert split=='train'; return frames[profile]
    monkeypatch.setattr(r,'load_split',load)
    monkeypatch.setattr(r,'build_plan',lambda f,p,reg:build_plan(f,p,reg,lexical=False))
    def candidate(root,out,c,task,frame,plan,plan_hash,prov,validation=None):
        assert validation is None
        # Predict synthetic truth except urgency N/A and any ineligible label.
        d=plan[['id','fold']].copy(); d['predicted']=frame[task.task_id].where(frame[task.task_id].isin(task.eligible_labels),task.eligible_labels[0])
        dest=out/'candidates'/c.id; dest.mkdir(parents=True)
        scoped,_=select_scope(frame,task); pred=d.set_index('id').predicted
        row=make_row(c,scoped[task.task_id],pred.loc[scoped.id],run=r.relpath(root,out),fingerprint=c.fingerprint(prov,plan_hash))
        row['resources']['serialized_bytes']=90 if c.feature=='F03' else 100
        ms=[]
        for i in range(3):
            s,_=select_scope(frame.loc[plan.fold.eq(i).to_numpy()],task)
            ms.append(dict(fold=i,**task_metrics(c.task,s[task.task_id],pred.loc[s.id])))
        v=[m['macro'] for m in ms]; row['fold_summary']=dict(macro_mean=float(np.mean(v)),macro_std=float(np.std(v)),macro_min=min(v))
        d.to_csv(dest/'predictions.csv',index=False); write_json(dest/'fold_metrics.json',ms); write_json(dest/'candidate.json',row)
        return row
    monkeypatch.setattr(r,'run_candidate',candidate)
    out=r.preflight(tmp_path)
    for stage in ('features','weights','regularization','classifiers','normalization'):
        out=r.run_stage(stage,r.relpath(tmp_path,out),tmp_path)
    ref=r.relpath(tmp_path,out); before={p:p.read_bytes() for p in (tmp_path/'runs').rglob('*') if p.is_file()}
    report=o.preview(ref,tmp_path)
    assert report['evidence']['verified_oof_candidates']==81 and report['evidence']['representative_count']==79
    assert report['evidence']['verified_stage_count']==6 and report['evidence']['new_cv_fits']==0
    assert before=={p:p.read_bytes() for p in (tmp_path/'runs').rglob('*') if p.is_file()}
    frozen=o.freeze(ref,tmp_path); _,_,verified,*_=o.verify_frozen(r.relpath(tmp_path,frozen),tmp_path)
    assert report==verified and set(calls)=={'train'}
    assert all(p.read_bytes()==b for p,b in before.items())
    (out/'registry.json').write_text('[]',encoding='utf-8')
    with pytest.raises(ValueError,match='digest mismatch'): o.preview(ref,tmp_path)
