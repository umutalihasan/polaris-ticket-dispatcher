"""Train-only dense classifier stage. Encoder is never loaded in legacy environment."""
from pathlib import Path
from time import perf_counter
import io
import warnings
import hashlib
import json
import numpy as np
import pandas as pd
import joblib
from sklearn.exceptions import ConvergenceWarning
from src.ml.research_r3_contract import *
from src.ml.research_r2 import prepare
from scripts.run_praktikum09_r3_preflight import verify_r2
from src.ml.baseline96 import LABELS,read_json,write_json
from src.ml.profiles import ENDAVA,select_scope
from src.ml.optimization import Candidate,pipeline_factory,task_metrics,combination_metrics
from src.ml.cv_protocol import TASKS
from src.ml.shortlist_opt10 import aligned_oof
from src.ml.optimization_runs import prediction_file,finish
from src.ml.resource_profile import supervised

ANCHORS={'EC':'R2-EC01','EU':'EU-F05-W03-R00-M00-N00'}
GATE='ET-F03-W04-R00-M01-N00'

def fit_dense(task,x,y,v):
    require(x.dtype==v.dtype==np.float32 and x.shape[1]==v.shape[1] and x.shape[1] in (384,768),'Dense shape/dtype')
    require(np.isfinite(x).all() and np.isfinite(v).all(),'Nonfinite embedding')
    pipeline,kwargs,weights=pipeline_factory(Candidate(task,'F04' if task=='EC' else 'F05','W03','R00','M00','N00'),y)
    model=pipeline['classifier']; require(set(y)==set(LABELS[TASKS[task][1]]),'Train class support')
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always',ConvergenceWarning); start=perf_counter(); model.fit(x,y,sample_weight=kwargs['classifier__sample_weight']); fit=perf_counter()-start
    require(not any(issubclass(w.category,ConvergenceWarning) for w in caught),'Convergence warning')
    times=[]
    for _ in range(3):
        start=perf_counter(); pred=model.predict(v); times.append(perf_counter()-start)
    idx=np.linspace(0,len(v)-1,min(200,len(v)),dtype=int)
    for i in idx[:10]: model.predict(v[i:i+1])
    single=[]
    for i in idx:
        start=perf_counter(); model.predict(v[i:i+1]); single.append((perf_counter()-start)*1000)
    scores=model.predict_proba(v); classes=model.classes_.tolist()
    require(np.isfinite(scores).all() and np.allclose(scores.sum(1),1) and (scores>=0).all() and (scores<=1).all(),'Invalid probability')
    require(np.array_equal(np.asarray(classes)[scores.argmax(1)],pred),'Probability argmax mismatch')
    buff=io.BytesIO(); joblib.dump(model,buff,compress=3)
    return dict(predictions=pred.tolist(),confidence=scores.max(1).tolist(),scores=scores.tolist(),classes=classes,score_semantics='raw_probability',weights=weights,resources=dict(fit_seconds=fit,batch_seconds=times,feature_count=x.shape[1],zero_vectors=int((np.linalg.norm(v,axis=1)==0).sum()),single_n=len(single),single_ms={f'p{p}':float(np.percentile(single,p)) for p in (50,95,99)},serialized_bytes=buff.tell(),convergence_warning=False))

def cache_verify(root,ref,frame):
    out=run_ref(root,ref,'p097r3cache'); meta=verify(out,'cache',['ids.json']+[e+'-'+r+'.npy' for e in MODELS for r in REPS]); check_flags(meta)
    require(meta['source_sha256']==source_hashes(root) and meta['new_cv_fits']==0 and meta['rows']==len(frame) and meta['precision']=='FP32_TF32_OFF','Cache provenance')
    require(set(meta['encoders'])==set(MODELS) and meta['environment']['packages']==ENV,'Cache encoder contract')
    smoke=run_ref(root,meta['smoke_run'],'p097r3smoke'); sm=verify(smoke,'smoke',[]); check_flags(sm)
    require(digest(safe(smoke,'manifest.json'))==meta['smoke_manifest_sha256'] and sm['source_sha256']==meta['source_sha256'] and sm['environment']==meta['environment'],'Smoke provenance mismatch')
    for key in MODELS:
        snap=safe(root,'runs/p097r3-models/'+key); m=read(safe(snap,'snapshot.json'))
        require(meta['encoders'][key]['snapshot_sha256']==digest(safe(snap,'snapshot.json')) and m['model']==MODELS[key] and REQUIRED<=set(m['files'])<=REQUIRED|OPTIONAL,'Snapshot provenance')
        require(sm['profiles'][key]['snapshot_sha256']==meta['encoders'][key]['snapshot_sha256'] and {p.relative_to(snap).as_posix() for p in snap.rglob('*') if p.is_file()}==set(m['files'])|{'snapshot.json'},'Snapshot manifest mismatch')
        for n,h in m['files'].items(): require(digest(safe(snap,n))==h,'Snapshot digest mismatch')
    verify_arrays(out,frame.id.tolist()); return out,meta

def candidate(root,out,spec,frame,plan,task,array,prov,encoder_info):
    dest=out/'candidates'/spec['id']; dest.mkdir(parents=True,exist_ok=False)
    fingerprint=hashlib.sha256(json.dumps(dict(spec=spec,provenance=prov),sort_keys=True).encode()).hexdigest()
    row=dict(id=spec['id'],spec={k:v for k,v in spec.items() if k!='id'},fingerprint=fingerprint,run=out.relative_to(root).as_posix(),status='failed',attempted_fits=0)
    preds=[]; resources=[]; fold_metrics=[]; weights=[]
    for i in range(3):
        tr=frame.loc[plan.fold.ne(i).to_numpy()]; ev=frame.loc[plan.fold.eq(i).to_numpy()]; scoped,_=select_scope(tr,task)
        require(set(scoped[task.task_id])==set(task.eligible_labels),'Missing class')
        index=pd.Series(np.arange(len(frame)),index=frame.id); x=array[index.loc[scoped.id].to_numpy()]; v=array[index.loc[ev.id].to_numpy()]
        row['attempted_fits']+=1
        status,value,monitor=supervised(fit_dense,(spec['task'],x,scoped[task.task_id].to_numpy(),v),180,2*1024**3)
        if status!='ok': row.update(failure=value,failed_fold=i); resources.append(dict(fold=i,status=status,**monitor)); break
        d=prediction_file(dest,ev,value,i); preds.append(d); eligible,_=select_scope(ev,task)
        fold_metrics.append(dict(fold=i,**task_metrics(spec['task'],eligible[task.task_id],d.set_index('id').loc[eligible.id,'predicted'])))
        resources.append(dict(fold=i,status=status,**value['resources'],**monitor)); weights.append(dict(fold=i,weights=value['weights']))
    for name,value in [('resources',resources),('fold_metrics',fold_metrics),('weights',weights)]: write_json(dest/(name+'.json'),value)
    if len(fold_metrics)==3:
        d=pd.concat(preds,ignore_index=True); require(d.id.is_unique and set(d.id)==set(frame.id),'OOF ID coverage'); d=d.set_index('id').loc[frame.id].reset_index(); require(d.fold.tolist()==plan.fold.tolist(),'OOF fold alignment')
        scoped,_=select_scope(frame,task); m=task_metrics(spec['task'],scoped[task.task_id],d.set_index('id').loc[scoped.id,'predicted']); macro=[x['macro'] for x in fold_metrics]; peaks=[x['peak_rss_bytes'] for x in resources]
        r=encoder_info['representations'][spec['representation']]
        row.update(status='completed',metrics=m,fold_summary=dict(macro_mean=float(np.mean(macro)),macro_std=float(np.std(macro)),macro_min=min(macro)),resources=dict(peak_rss_bytes=max(peaks) if all(x is not None for x in peaks) else None,p95_ms=max(x['single_ms']['p95'] for x in resources),serialized_bytes=max(x['serialized_bytes'] for x in resources),fit_seconds=sum(x['fit_seconds'] for x in resources)),encoder_resources=dict(snapshot_bytes=encoder_info['model_bytes'],cache_bytes=r['cache_bytes'],extraction_seconds=r['elapsed_seconds'],encoder_p95_ms=r['encoder_single_ms']['p95'],peak_reserved_bytes=r['peak_reserved_bytes'],peak_allocated_bytes=r['peak_allocated_bytes'],classifier_latency_scope='cached embedding only; encoder and classifier p95 not additive as joint quantile'))
        d.to_csv(dest/'predictions.csv',index=False,encoding='utf-8')
    write_json(dest/'candidate.json',row); return row

def compare(root,old,new,frames,plans,registry):
    frame=frames[ENDAVA]; plan=plans[ENDAVA]; by={r['id']:r for r in old+new}; pred={}; paired=[]
    for key in list(ANCHORS.values())+[GATE]+[r['id'] for r in new if r['status']=='completed']:
        r=by[key]; t=r['spec']['task']; pred[key],_=aligned_oof(root,r,plan,LABELS[TASKS[t][1]])
        scoped,_=select_scope(frame,registry[ENDAVA,TASKS[t][1]])
        require(task_metrics(t,scoped[TASKS[t][1]],pred[key].loc[scoped.id])==r['metrics'],'OOF metric mismatch')
    cond,joint=combination_metrics(frames,[by[k] for k in list(ANCHORS.values())+[GATE]],pred,registry)
    for r in new:
        if r['status']!='completed': continue
        t=r['spec']['task']; target=TASKS[t][1]; f,_=select_scope(frame,registry[ENDAVA,target]); y=f.set_index('id')[target]; a=pred[ANCHORS[t]].loc[y.index]; b=pred[r['id']].loc[y.index]; ac=a.eq(y); bc=b.eq(y)
        paired.append(dict(id=r['id'],anchor=ANCHORS[t],n=len(y),both_correct=int((ac&bc).sum()),anchor_only_correct=int((ac&~bc).sum()),challenger_only_correct=int((~ac&bc).sum()),both_wrong=int((~ac&~bc).sum()),prediction_disagreement=int(a.ne(b).sum()),macro_delta=r['metrics']['macro']-by[ANCHORS[t]]['metrics']['macro'],weighted_delta=r['metrics']['weighted']-by[ANCHORS[t]]['metrics']['weighted']))
        other='EU' if t=='EC' else 'EC'; cc,jj=combination_metrics(frames,[r,by[ANCHORS[other]],by[GATE]],pred,registry)
        if t=='EU': cond+=cc
        joint+=jj
    return paired,cond,joint

def run(root,cache_ref,preflight=False):
    verify_r2(root); info,old,frames,plans,registry,_=prepare(root,PREVIOUS,R1)
    require(info['fold_hashes'][ENDAVA]==FOLD_PIN,'Fold mismatch'); frame=frames[ENDAVA]; plan=plans[ENDAVA]
    r2=read_json(safe(root,R2+'/registry.json')); old+=r2
    cache,cm=cache_verify(root,cache_ref,frame); prov=dict(**flags(),source_sha256=source_hashes(root),cache_run=cache_ref,cache_manifest_sha256=digest(safe(cache,'manifest.json')),historical=info['provenance'],environment=cm['environment'])
    meta=dict(**prov,planned_configs=8,max_new_cv_fits=24,resource_policy='CPU classifier: 180s, 2 GiB sampled RSS, 1 thread; encoder resources reported separately')
    if preflight: return meta
    claim=safe(root,'runs/p097r3-claims'); claim.mkdir(exist_ok=True); lock=safe(claim,R2_PIN+'.lock')
    with lock.open('x',encoding='utf-8') as f: f.write(cache_ref+'\n')
    out=new_run(root,'p097r3'); rows=[]
    try:
        for spec in specs():
            require(sum(r['attempted_fits'] for r in rows)+3<=24,'Fit budget'); print('FIT:',spec['id'],flush=True)
            e=spec['encoder']; rep=spec['representation']; arr=np.load(safe(cache,e+'-'+rep+'.npy'),mmap_mode='r',allow_pickle=False)
            r=candidate(root,out,spec,frame,plan,registry[ENDAVA,TASKS[spec['task']][1]],arr,prov,cm['encoders'][e]); del arr; rows.append(r); print(r['status'],r['id'],flush=True)
        paired,cond,joint=compare(root,old,rows,frames,plans,registry)
        ranking=[]
        for t in ANCHORS:
            for i,r in enumerate(sorted([r for r in old+rows if r['status']=='completed' and r['spec']['task']==t and r['id'] not in {'EC-F04-W03-R02-M00-N01','EU-F05-W03-R00-M00-N01'}],key=lambda r:(-r['metrics']['macro'],-r['metrics']['weighted'],r['id'])),1):
                ranking.append(dict(task=t,rank=i,id=r['id'],macro=r['metrics']['macro'],weighted=r['metrics']['weighted'],accuracy=r['metrics']['accuracy'],resource_scope='classifier_only_plus_separate_encoder' if r['id'].startswith('R3-') else 'sparse_pipeline',**r['resources'],**{k:v for k,v in r.get('encoder_resources',{}).items() if k!='classifier_latency_scope'}))
        pd.DataFrame(ranking).to_csv(out/'ranking.csv',index=False)
        # Separate semantic-only frontier, distinct from sparse pipeline resource axes.
        def axes(r):
            e=r['encoder_resources']; q=r['resources']; m=r['metrics']
            return (m['macro'],m['weighted'],-q['peak_rss_bytes'],-q['p95_ms'],-e['encoder_p95_ms'],-e['peak_reserved_bytes'],-(e['snapshot_bytes']+q['serialized_bytes']))
        front=[]
        for t in ANCHORS:
            pool=[r for r in rows if r['status']=='completed' and r['spec']['task']==t and r['resources']['peak_rss_bytes'] is not None]
            for r in pool:
                if not any(all(x>=y for x,y in zip(axes(s),axes(r))) and any(x>y for x,y in zip(axes(s),axes(r))) for s in pool if s['id']!=r['id']): front.append(dict(task=t,id=r['id']))
        pd.DataFrame(front,columns=['task','id']).to_csv(out/'semantic_pareto.csv',index=False)
        # Mixed sparse/dense resource scopes are not one Pareto frontier. R5 must benchmark full serving.
        for n,v in [('registry',rows),('paired_metrics',paired),('conditional_metrics',cond),('joint_metrics',joint)]: write_json(out/(n+'.json'),v)
        meta.update(attempted_fits=sum(r['attempted_fits'] for r in rows),completed_configs=sum(r['status']=='completed' for r in rows),failed_configs=sum(r['status']!='completed' for r in rows)); write_json(out/'metadata.json',meta)
        finish(out)
    except BaseException: write_json(out/'status.json',{'status':'failed'}); raise
    return dict(run=out.relative_to(root).as_posix(),**meta)
