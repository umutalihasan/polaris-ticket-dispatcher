"""Неизменяемые стадии 9.7, проверка provenance и заморозка shortlist."""
from dataclasses import asdict
from pathlib import Path
from importlib.metadata import version
import hashlib
import platform
import re
import subprocess
import json

import numpy as np
import pandas as pd

from src.ml.baseline96 import ROOT, PINS, safe, require, digest, write_json, read_json, read_csv, new_run, LABELS
from src.ml.profiles import POLARIS, ENDAVA, tasks, select_scope
from src.ml.cv_protocol import TASKS, load_split, build_plan, validate_plan
from src.ml.optimization import (CONFIG, BUDGET, Candidate, fit_worker, task_metrics, stage_candidates, shortlist,
                                 rank, pareto, task_rows, combination_metrics)
from src.ml.resource_profile import supervised

STAGES=('preflight','features','weights','regularization','classifiers','normalization','freeze','validation')
SOURCES=('src/ml/baseline96.py','src/ml/profiles.py','src/ml/classifiers.py','src/ml/classification_metrics.py',
         'src/ml/evaluation.py','src/ml/dataset.py','src/ml/endava_data.py','src/ml/config.py','src/text.py',
         'src/data_pipeline.py','scripts/audit_endava_eda.py','scripts/audit_endava_quality.py',
         'src/ml/cv_protocol.py','src/ml/optimization.py','src/ml/optimization_runs.py','src/ml/resource_profile.py',
         'scripts/run_praktikum09_optimization.py','scripts/evaluate_praktikum09_shortlist.py',
         'configs/praktikum09-optimization.json','configs/praktikum09-baselines.json','configs/praktikum09-frequency.json',
         'configs/endava-real.json','contracts/domain-profiles.json','contracts/taxonomy.json','requirements-lock.txt')


def provenance(root):
    require(read_json(safe(root,'configs/praktikum09-optimization.json'))==CONFIG,'Optimization config mismatch')
    require(subprocess.run(['git','check-ignore','--no-index','-q','runs/p097-probe/file.json'],cwd=root).returncode==0,'Run directory not ignored')
    return dict(source_sha256={p:digest(safe(root,p)) for p in SOURCES},
                train_sha256={p:PINS[p]['train'] for p in PINS},
                environment={**{p:version(p) for p in ('scikit-learn','numpy','pandas','scipy','joblib','psutil','threadpoolctl')},
                             'python':platform.python_version(),'platform':platform.platform()},threads=1)


def relpath(root,out): return out.relative_to(root).as_posix()


def finish(out):
    files={p.relative_to(out).as_posix():digest(safe(out,p.relative_to(out))) for p in sorted(out.rglob('*')) if p.is_file() and p.name not in ('status.json','manifest.json')}
    require({'metadata.json','registry.json'}<=set(files),'Incomplete stage')
    write_json(out/'status.json',{'status':'completed'})
    tmp=out/'manifest.tmp'; write_json(tmp,dict(status='completed',deployable=False,files=files)); tmp.replace(out/'manifest.json')


def verify(root,ref,expected=None,prov=None):
    require(isinstance(ref,str) and re.fullmatch(r'runs/p097-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}',ref),'Invalid stage reference')
    out=safe(root,ref); m=read_json(safe(out,'manifest.json'))
    require(m['status']=='completed' and m['deployable'] is False and read_json(safe(out,'status.json'))['status']=='completed','Incomplete stage')
    actual={p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file() and p.name not in ('status.json','manifest.json')}
    require(actual==set(m['files']) and {'metadata.json','registry.json'}<=actual,'Unexpected manifest file set')
    for name,h in m['files'].items(): require(digest(safe(out,name))==h,'Stage digest mismatch: '+name)
    meta=read_json(out/'metadata.json'); require(meta['stage'] in STAGES and (expected is None or meta['stage']==expected),'Wrong predecessor stage')
    if prov is not None: require(meta['provenance']==prov,'Source/environment changed since preflight')
    i=STAGES.index(meta['stage']); prev=meta['previous']
    if i:
        require(prev!=ref,'Recursive reference')
        prior,pm=verify(root,prev,STAGES[i-1],prov)
        require(digest(prior/'manifest.json')==meta['previous_manifest_sha256'],'Predecessor manifest changed')
    else: require(prev is None,'Invalid preflight predecessor')
    return out,meta


def preflight(root=ROOT):
    root=Path(root).resolve(); prov=provenance(root); registry=tasks(root)
    out=new_run(root,'runs','p097')
    try:
        info={}
        for profile in PINS:
            f=load_split(root,profile,'train'); plan,diagnostics=build_plan(f,profile,registry)
            plan.to_csv(out/(profile+'-folds.csv'),index=False,encoding='utf-8')
            info[profile]=diagnostics
        write_json(out/'fold_diagnostics.json',info)
        write_json(out/'metadata.json',dict(stage='preflight',previous=None,provenance=prov,preflight=relpath(root,out),validation_read=False,final_test_read=False))
        write_json(out/'registry.json',[]); finish(out)
    except BaseException:
        write_json(out/'status.json',{'status':'failed'}); raise
    return out


def load_plans(root,meta,frames,registry,prov):
    pre,_=verify(root,meta['preflight'],'preflight',prov)
    plans={}; hashes={}
    for p,f in frames.items():
        path=safe(pre,p+'-folds.csv'); plan=read_csv(path); plan[['fold','group']]=plan[['fold','group']].astype(int)
        validate_plan(f,p,registry,plan); plans[p]=plan; hashes[p]=digest(path)
    return plans,hashes


def prediction_file(out,frame,value,fold):
    d=pd.DataFrame(dict(id=frame.id.to_numpy(),fold=fold,predicted=value['predictions'],confidence=value['confidence']))
    for i,label in enumerate(value['classes']): d['score_'+label]=np.asarray(value['scores'])[:,i]
    d['score_semantics']=value['score_semantics']
    return d


def run_candidate(root,out,c,task,frame,plan,plan_hash,prov,validation=None):
    dest=out/'candidates'/c.id; dest.mkdir(parents=True,exist_ok=False)
    row=dict(id=c.id,spec=asdict(c),fingerprint=c.fingerprint(prov,plan_hash),run=relpath(root,out),status='failed')
    preds=[]; resources=[]; fold_metrics=[]; weights=[]
    for i in (range(3) if validation is None else [-1]):
        tr=frame.loc[plan.fold.ne(i).to_numpy()] if i>=0 else frame
        ev=frame.loc[plan.fold.eq(i).to_numpy()] if i>=0 else validation
        # Restrict worker IPC to allowed task columns; prediction uses only subject/text.
        cols=['id','subject','text',task.task_id]+([task.scope[0]] if task.scope else [])
        tr=tr[cols]; ev=ev[cols]
        artifact=str(dest/'model.joblib') if i==-1 else None
        status,value,monitor=supervised(fit_worker,(c,task,tr,ev,artifact),CONFIG['timeout_seconds'],CONFIG['rss_limit_bytes'])
        if status!='ok':
            row.update(failure=value,failed_fold=i); resources.append(dict(fold=i,status=status,**monitor)); break
        d=prediction_file(dest,ev,value,i); preds.append(d)
        eligible,_=select_scope(ev,task)
        p=d.set_index('id').loc[eligible.id,'predicted']; require(set(p)<=set(task.eligible_labels),'Unexpected prediction label')
        fold_metrics.append(dict(fold=i,**task_metrics(c.task,eligible[task.task_id],p)))
        resources.append(dict(fold=i,status=status,**value['resources'],**monitor)); weights.append(dict(fold=i,weights=value['weights']))
    write_json(dest/'resources.json',resources); write_json(dest/'fold_metrics.json',fold_metrics); write_json(dest/'weights.json',weights)
    if len(fold_metrics)==(3 if validation is None else 1):
        d=pd.concat(preds,ignore_index=True); truth=frame if validation is None else validation
        require(d.id.is_unique and set(d.id)==set(truth.id),'OOF incomplete')
        d=d.set_index('id').loc[truth.id].reset_index(); require(d.id.tolist()==truth.id.tolist(),'ID alignment')
        if validation is None: require(d.fold.tolist()==plan.fold.tolist(),'OOF fold mismatch')
        scoped,_=select_scope(truth,task); p=d.set_index('id').loc[scoped.id,'predicted']
        m=task_metrics(c.task,scoped[task.task_id],p)
        macro=[m['macro'] for m in fold_metrics]; peaks=[r['peak_rss_bytes'] for r in resources]
        row.update(status='completed',metrics=m,fold_summary=dict(macro_mean=float(np.mean(macro)),macro_std=float(np.std(macro)),macro_min=min(macro)),
                   resources=dict(peak_rss_bytes=max(peaks) if all(x is not None for x in peaks) else None,
                                  p95_ms=max(r['single_ms']['p95'] for r in resources),serialized_bytes=max(r['serialized_bytes'] for r in resources),
                                  fit_seconds=sum(r['fit_seconds'] for r in resources)))
        d.to_csv(dest/'predictions.csv',index=False,encoding='utf-8')
    elif (dest/'model.joblib').exists(): (dest/'model.joblib').unlink()
    write_json(dest/'candidate.json',row)
    return row


def prediction_map(root,rows):
    result={}
    for r in rows:
        c=Candidate(**r['spec']); require(c.id==r['id'],'Invalid candidate ID')
        path=safe(root,r['run']+'/candidates/'+c.id+'/predictions.csv'); d=read_csv(path)
        require(d.id.is_unique,'Duplicate prediction IDs'); result[c.id]=d.set_index('id').predicted
    return result


def verify_registry(root,rows,hashes,prov,ancestors):
    seen=set()
    for r in rows:
        c=Candidate(**r['spec']); p=TASKS[c.task][0]
        require(c.id==r['id'] and c.fingerprint(prov,hashes[p])==r['fingerprint'] and r['fingerprint'] not in seen,'Registry identity mismatch')
        require(r['run'] in ancestors,'Unverified candidate source')
        require(read_json(safe(root,r['run']+'/candidates/'+c.id+'/candidate.json'))==r,'Registry evidence mismatch')
        seen.add(r['fingerprint'])
    require(len(rows)<=81,'CV budget exceeded')


def chain_refs(root,ref):
    result=[]
    while ref:
        result.append(ref); ref=read_json(safe(root,ref+'/metadata.json'))['previous']
    return result


def run_stage(stage,previous,root=ROOT):
    root=Path(root).resolve(); require(stage in STAGES[1:-1],'Unknown stage')
    prov=provenance(root); prior,meta=verify(root,previous,STAGES[STAGES.index(stage)-1],prov)
    registry=tasks(root); frames={p:load_split(root,p,'train') for p in PINS}; plans,hashes=load_plans(root,meta,frames,registry,prov)
    rows=read_json(prior/'registry.json'); verify_registry(root,rows,hashes,prov,chain_refs(root,previous))
    out=new_run(root,'runs','p097')
    try:
        info=dict(stage=stage,previous=previous,previous_manifest_sha256=digest(prior/'manifest.json'),preflight=meta['preflight'],provenance=prov,validation_read=False,final_test_read=False)
        if stage=='freeze':
            chosen,reasons=shortlist(rows); require(len(chosen)<=10,'Shortlist budget')
            cond,joint=combination_metrics(frames,chosen,prediction_map(root,chosen),registry)
            write_json(out/'shortlist.json',dict(candidates=chosen,reasons=reasons,fold_hashes=hashes,validation_read=False))
            write_json(out/'conditional_metrics.json',cond); write_json(out/'joint_metrics.json',joint)
        else:
            planned=stage_candidates(stage,rows); seen={r['fingerprint'] for r in rows}; decisions=[]
            for c in planned:
                p,target=TASKS[c.task]; key=c.fingerprint(prov,hashes[p]); duplicate=key in seen
                decisions.append(dict(candidate=c.id,fingerprint=key,reused=duplicate))
                if duplicate: continue
                require(len(rows)<81,'CV budget exceeded')
                print('FIT:',c.id,flush=True)
                r=run_candidate(root,out,c,registry[p,target],frames[p],plans[p],hashes[p],prov); rows.append(r); seen.add(key)
                print(r['status'],c.id,flush=True)
            write_json(out/'stage_matrix.json',decisions)
        write_json(out/'metadata.json',info); write_json(out/'registry.json',rows)
        rankings=[]; front=[]
        for t in TASKS:
            for i,r in enumerate(rank(task_rows(rows,t)),1): rankings.append(dict(task=t,rank=i,id=r['id'],macro=r['metrics']['macro'],weighted=r['metrics']['weighted'],**r['resources']))
            front.extend(dict(task=t,id=r['id']) for r in pareto(task_rows(rows,t)))
        pd.DataFrame(rankings).to_csv(out/'ranking.csv',index=False); pd.DataFrame(front).to_csv(out/'pareto_frontier.csv',index=False)
        finish(out)
    except BaseException:
        write_json(out/'status.json',{'status':'failed'}); raise
    return out


def validate_frozen(previous,root=ROOT):
    root=Path(root).resolve(); prov=provenance(root); prior,meta=verify(root,previous,'freeze',prov)
    registry=tasks(root); frames={p:load_split(root,p,'train') for p in PINS}; plans,hashes=load_plans(root,meta,frames,registry,prov)
    rows=read_json(prior/'registry.json'); verify_registry(root,rows,hashes,prov,chain_refs(root,previous)); frozen=read_json(prior/'shortlist.json')
    chosen,reasons=shortlist(rows)
    require(frozen==dict(candidates=chosen,reasons=reasons,fold_hashes=hashes,validation_read=False),'Shortlist not reproducible')
    # Exclusive claim prevents repeated validation against the same freeze (even after failure).
    claim=safe(root,'runs/p097-validation-claims'); claim.mkdir(exist_ok=True)
    key=digest(prior/'shortlist.json')
    with safe(claim,key+'.lock').open('x',encoding='utf-8') as f: f.write(previous+'\n')
    out=new_run(root,'runs','p097')
    try:
        validation={p:load_split(root,p,'validation',validation_authorized=True) for p in PINS}
        from src.ml.dataset import validate_splits
        from src.ml.endava_data import guard
        validate_splits(frames[POLARIS],validation[POLARIS],{k:LABELS[k] for k in ('department','priority')})
        guard({'train':frames[ENDAVA],'validation':validation[ENDAVA]})
        final=[]
        for r in chosen:
            c=Candidate(**r['spec']); p,t=TASKS[c.task]
            print('VALIDATION FIT:',c.id,flush=True)
            final.append(run_candidate(root,out,c,registry[p,t],frames[p],plans[p],hashes[p],prov,validation[p]))
        successful=[r for r in final if r['status']=='completed']
        cond,joint=combination_metrics(validation,successful,prediction_map(root,successful),registry)
        write_json(out/'conditional_metrics.json',cond); write_json(out/'joint_metrics.json',joint)
        write_json(out/'shortlist.json',frozen)
        write_json(out/'metadata.json',dict(stage='validation',previous=previous,previous_manifest_sha256=digest(prior/'manifest.json'),preflight=meta['preflight'],provenance=prov,validation_read=True,validation_sha256={p:PINS[p]['validation'] for p in PINS},final_test_read=False))
        write_json(out/'registry.json',final); finish(out)
    except BaseException:
        write_json(out/'status.json',{'status':'failed'}); raise
    return out
