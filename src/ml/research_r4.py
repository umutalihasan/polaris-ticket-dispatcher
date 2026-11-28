"""R4 early fusion: pinned train-only sparse anchors and immutable R3 embeddings."""
import hashlib
import io
import json
import warnings
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, hstack, issparse
from sklearn.exceptions import ConvergenceWarning

from src.ml import research_r3_contract as contract
from src.ml.research_r3_contract import require, safe, digest, read, write, new_run
from src.ml.research_r3_cv import cache_verify, compare, ANCHORS, GATE
from src.ml.research_r2 import prepare, ResearchCandidate, research_pipeline
from scripts.run_praktikum09_r3_preflight import verify_r2
from src.ml.baseline96 import LABELS
from src.ml.profiles import ENDAVA, select_scope
from src.ml.cv_protocol import TASKS
from src.ml.optimization import Candidate, pipeline_factory, task_metrics, combination_metrics
from src.ml.shortlist_opt10 import aligned_oof
from src.ml.optimization_runs import prediction_file, finish, provenance
from src.ml.resource_profile import supervised

POLICY = 'endava-r4-early-fusion-v1'
R3_RUN = 'runs/p097r3-20261127T073531Z-3eb90b32'
R3_PIN = '74dce474ce2ff599d286dcb980c100a246afa44f0c515a8288f89a1e6e3217be'
CACHE_RUN = 'runs/p097r3cache-20261127T071944Z-680a154c'
CACHE_PIN = '90619210c015e4695ca66f384799dae681d19992c3693f0220020964548add40'
SOURCES = ('src/ml/research_r4.py', 'scripts/run_praktikum09_r4.py', 'configs/praktikum09-r4.json')
EXCLUDED = {'EC-F04-W03-R02-M00-N01','EU-F05-W03-R00-M00-N01'}


def specs():
    return [dict(id=f'R4-{t}{i:02}', task=t, encoder=e, representation='J02', multiplier=w,
                 sparse_anchor=ANCHORS[t], weight='W03', reg='R02' if t=='EC' else 'R00', model='M00', norm='N00')
            for t in ('EC','EU') for i,(e,w) in enumerate(((e,w) for e in ('S01','S02') for w in (.5,1.)),1)]


def config():
    return dict(policy=POLICY, candidates=specs(), folds=3, max_cv_fits=24, max_configs=8,
                sparse_caps={'EC':90000,'EU':60000}, dense_dimensions=768, timeout_seconds=180,
                rss_limit_bytes=2*1024**3, threads=1, new_encoder_extractions=0)


def source_hashes(root):
    return {p:digest(safe(root,p)) for p in SOURCES}


def verify_manifest(out, pin, expected):
    require(digest(safe(out,'manifest.json'))==pin,'R3 manifest pin mismatch')
    m=read(safe(out,'manifest.json'))
    require(m['status']=='completed' and m['deployable'] is False and read(safe(out,'status.json'))=={'status':'completed'},'Incomplete R3')
    require(set(m['files'])==expected,'R3 manifest file set mismatch')
    actual={p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()}
    require(actual==expected|{'manifest.json','status.json'},'R3 physical file set mismatch')
    for name,h in m['files'].items(): require(digest(safe(out,name))==h,'R3 digest mismatch: '+name)
    return len(expected)


def verify_r3(root,old,frames,plans,registry):
    out=contract.run_ref(root,R3_RUN,'p097r3')
    expected={'metadata.json','registry.json','paired_metrics.json','conditional_metrics.json','joint_metrics.json','ranking.csv','semantic_pareto.csv'}
    expected|={f"candidates/{s['id']}/{n}" for s in contract.specs() for n in ('candidate.json','fold_metrics.json','predictions.csv','resources.json','weights.json')}
    count=verify_manifest(out,R3_PIN,expected)
    meta=read(safe(out,'metadata.json')); contract.check_flags(meta)
    require(meta['source_sha256']==contract.source_hashes(root) and meta['cache_run']==CACHE_RUN and meta['cache_manifest_sha256']==CACHE_PIN,'R3 source/cache provenance')
    require(meta['attempted_fits']==24 and meta['completed_configs']==8 and meta['failed_configs']==0 and meta['planned_configs']==8 and meta['max_new_cv_fits']==24,'R3 fit budget')
    rows=read(safe(out,'registry.json')); expected_specs={s['id']:s for s in contract.specs()}
    require(len(rows)==8 and {r['id'] for r in rows}==set(expected_specs),'R3 registry scope')
    f=frames[ENDAVA]; plan=plans[ENDAVA]
    for r in rows:
        key=r['id']; d=safe(out,'candidates/'+key); spec=expected_specs[key]; t=spec['task']; target=TASKS[t][1]
        require(r['status']=='completed' and r['attempted_fits']==3 and r['run']==R3_RUN and r['spec']=={k:v for k,v in spec.items() if k!='id'},'R3 candidate contract')
        require(read(safe(d,'candidate.json'))==r,'R3 candidate registry mismatch')
        pred,_=aligned_oof(root,r,plan,LABELS[target]); folds=[]
        for i in range(3):
            scoped,_=select_scope(f.loc[plan.fold.eq(i).to_numpy()],registry[ENDAVA,target]); folds.append(dict(fold=i,**task_metrics(t,scoped[target],pred.loc[scoped.id])))
        require(folds==read(safe(d,'fold_metrics.json')),'R3 fold metrics mismatch')
        # Verify persisted raw scores against hard predictions, not calibration.
        dframe=pd.read_csv(safe(d,'predictions.csv'),dtype={'id':str,'predicted':str})
        labels=sorted(LABELS[target]); require({c for c in dframe if c.startswith('score_') and c!='score_semantics'}=={'score_'+k for k in labels},'R3 score columns')
        scores=dframe[['score_'+k for k in labels]].to_numpy(dtype=float)
        require(np.isfinite(scores).all() and (scores>=0).all() and (scores<=1).all() and np.allclose(scores.sum(1),1),'R3 invalid scores')
        require(np.array_equal(np.asarray(labels)[scores.argmax(1)],dframe.predicted.to_numpy()) and np.allclose(scores.max(1),dframe.confidence.to_numpy(dtype=float)) and set(dframe.score_semantics)=={'raw_probability'},'R3 score parity')
    paired,cond,joint=compare(root,old,rows,frames,plans,registry)
    for n,v in [('paired_metrics',paired),('conditional_metrics',cond),('joint_metrics',joint)]:
        require(read(safe(out,n+'.json'))==v,'R3 aggregate recomputation mismatch: '+n)
    return rows,meta,count


def anchor_pipeline(spec,y):
    require(spec in specs(),'Unapproved hybrid candidate')
    if spec['task']=='EC': return research_pipeline(ResearchCandidate('EC','01',reg='R02'),y)
    return pipeline_factory(Candidate('EU','F05','W03','R00','M00','N00'),y)


def fuse(sparse,dense,spec):
    require(spec in specs(),'Unapproved feature integration')
    cap=config()['sparse_caps'][spec['task']]
    require(issparse(sparse) and 0<sparse.shape[1]<=cap and np.isfinite(sparse.data).all() and (sparse.data>=0).all(),'Sparse anchor contract')
    require(dense.dtype==np.float32 and dense.shape==(sparse.shape[0],768) and np.isfinite(dense).all(),'Dense cache contract')
    norms=np.linalg.norm(dense,axis=1)
    require(np.all((norms==0)|np.isclose(norms,1,atol=2e-5)),'Dense normalization drift')
    # Preserve sparse anchor dtype/scale, no fitted global normalization. Signed semantic values allowed.
    return hstack((sparse,csr_matrix(dense*spec['multiplier'])),format='csr',dtype=sparse.dtype)


def fit_hybrid(spec,x,y,ev,a,b):
    require(list(x.columns)==list(ev.columns)==['subject','text'],'Unexpected input fields')
    require(set(y)==set(LABELS[TASKS[spec['task']][1]]),'Missing train class')
    pipe,kwargs,weights=anchor_pipeline(spec,y); features=pipe['features']; model=pipe['classifier']
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always',ConvergenceWarning); start=perf_counter()
        matrix=fuse(features.fit_transform(x,y),a,spec)
        sparse_count=matrix.shape[1]-768
        model.fit(matrix,y,sample_weight=kwargs['classifier__sample_weight']); fit=perf_counter()-start
    require(not any(issubclass(w.category,ConvergenceWarning) for w in caught),'Convergence warning')
    del matrix
    def transform(text,embedding): return fuse(features.transform(text),embedding,spec)
    batch=[]
    for _ in range(3):
        start=perf_counter(); pred=model.predict(transform(ev,b)); batch.append(perf_counter()-start)
    m=transform(ev,b); scores=model.predict_proba(m); classes=model.classes_.tolist()
    require(np.isfinite(scores).all() and np.allclose(scores.sum(1),1) and (scores>=0).all() and (scores<=1).all(),'Invalid probabilities')
    require(np.array_equal(np.asarray(classes)[scores.argmax(1)],pred),'Argmax mismatch')
    density=m.nnz/(m.shape[0]*m.shape[1]); zeros=int((m.getnnz(axis=1)==0).sum()); count=m.shape[1]; del m
    indices=np.linspace(0,len(ev)-1,min(200,len(ev)),dtype=int)
    for i in indices[:10]: model.predict(transform(ev.iloc[[i]],b[i:i+1]))
    single=[]
    for i in indices:
        start=perf_counter(); model.predict(transform(ev.iloc[[i]],b[i:i+1])); single.append((perf_counter()-start)*1000)
    buf=io.BytesIO(); joblib.dump(dict(features=features,classifier=model,spec=spec),buf,compress=3)
    return dict(predictions=pred.tolist(),confidence=scores.max(1).tolist(),scores=scores.tolist(),classes=classes,score_semantics='raw_probability',weights=weights,
                resources=dict(fit_seconds=fit,batch_seconds=batch,feature_count=count,sparse_features=sparse_count,dense_features=768,matrix_density=density,zero_vectors=zeros,single_n=len(single),single_ms={f'p{p}':float(np.percentile(single,p)) for p in (50,95,99)},serialized_bytes=buf.tell(),convergence_warning=False))


def candidate(root,out,spec,frame,plan,task,array,prov,encoder_info):
    dest=out/'candidates'/spec['id']; dest.mkdir(parents=True,exist_ok=False)
    fp=hashlib.sha256(json.dumps(dict(spec=spec,provenance=prov),sort_keys=True).encode()).hexdigest()
    row=dict(id=spec['id'],spec={k:v for k,v in spec.items() if k!='id'},fingerprint=fp,run=out.relative_to(root).as_posix(),status='failed',attempted_fits=0)
    preds=[]; resources=[]; fold_metrics=[]; weights=[]
    index=pd.Series(np.arange(len(frame)),index=frame.id)
    for i in range(3):
        tr=frame.loc[plan.fold.ne(i).to_numpy()]; ev=frame.loc[plan.fold.eq(i).to_numpy()]; scoped,_=select_scope(tr,task)
        require(set(scoped[task.task_id])==set(task.eligible_labels),'Missing class')
        a=array[index.loc[scoped.id].to_numpy()]; b=array[index.loc[ev.id].to_numpy()]
        row['attempted_fits']+=1
        status,value,monitor=supervised(fit_hybrid,(spec,scoped[['subject','text']],scoped[task.task_id].to_numpy(),ev[['subject','text']],a,b),180,2*1024**3)
        del a,b
        if status!='ok': row.update(failure=value,failed_fold=i); resources.append(dict(fold=i,status=status,**monitor)); break
        d=prediction_file(dest,ev,value,i); preds.append(d); eligible,_=select_scope(ev,task)
        fold_metrics.append(dict(fold=i,**task_metrics(spec['task'],eligible[task.task_id],d.set_index('id').loc[eligible.id,'predicted'])))
        resources.append(dict(fold=i,status=status,**value['resources'],**monitor)); weights.append(dict(fold=i,weights=value['weights']))
    for name,value in [('resources',resources),('fold_metrics',fold_metrics),('weights',weights)]: write(dest/(name+'.json'),value)
    if len(fold_metrics)==3:
        d=pd.concat(preds,ignore_index=True); require(d.id.is_unique and set(d.id)==set(frame.id),'OOF coverage'); d=d.set_index('id').loc[frame.id].reset_index(); require(d.fold.tolist()==plan.fold.tolist(),'OOF fold alignment')
        scoped,_=select_scope(frame,task); m=task_metrics(spec['task'],scoped[task.task_id],d.set_index('id').loc[scoped.id,'predicted']); macro=[x['macro'] for x in fold_metrics]; peaks=[x['peak_rss_bytes'] for x in resources]
        r=encoder_info['representations']['J02']
        row.update(status='completed',metrics=m,fold_summary=dict(macro_mean=float(np.mean(macro)),macro_std=float(np.std(macro)),macro_min=min(macro)),resources=dict(peak_rss_bytes=max(peaks) if all(x is not None for x in peaks) else None,p95_ms=max(x['single_ms']['p95'] for x in resources),serialized_bytes=max(x['serialized_bytes'] for x in resources),fit_seconds=sum(x['fit_seconds'] for x in resources)),encoder_resources=dict(snapshot_bytes=encoder_info['model_bytes'],cache_bytes=r['cache_bytes'],historical_extraction_seconds=r['elapsed_seconds'],encoder_p95_ms=r['encoder_single_ms']['p95'],peak_reserved_bytes=r['peak_reserved_bytes'],peak_allocated_bytes=r['peak_allocated_bytes'],classifier_latency_scope='sparse transform + fusion + LR using cached embedding; separate historical GPU encoder p95; not end-to-end'))
        d.to_csv(dest/'predictions.csv',index=False,encoding='utf-8')
    write(dest/'candidate.json',row); return row


def report(root,out,old,rows,frames,plans,registry):
    paired,cond,joint=compare(root,old,rows,frames,plans,registry)
    selected=[r for r in old if r['id'] in set(ANCHORS.values())|{GATE}]+[r for r in rows if r['status']=='completed']
    predictions={r['id']:aligned_oof(root,r,plans[ENDAVA],LABELS[TASKS[r['spec']['task']][1]])[0] for r in selected}
    _,all_joint=combination_metrics(frames,selected,predictions,registry)
    ranking=[]; frontier=[]
    def axes(r):
        m=r['metrics']; q=r['resources']; e=r['encoder_resources']
        return (m['macro'],m['weighted'],-q['peak_rss_bytes'],-q['p95_ms'],-e['encoder_p95_ms'],-e['peak_reserved_bytes'],-(e['snapshot_bytes']+q['serialized_bytes']))
    for t in ANCHORS:
        pool=[r for r in old+rows if r['status']=='completed' and r['spec']['task']==t and r['id'] not in EXCLUDED]
        for i,r in enumerate(sorted(pool,key=lambda r:(-r['metrics']['macro'],-r['metrics']['weighted'],r['id'])),1):
            ranking.append(dict(task=t,rank=i,id=r['id'],macro=r['metrics']['macro'],weighted=r['metrics']['weighted'],accuracy=r['metrics']['accuracy'],resource_scope='cached_hybrid_cpu' if r['id'].startswith('R4-') else 'cached_dense_cpu' if r['id'].startswith('R3-') else 'sparse_pipeline',**r['resources']))
        pool=[r for r in rows if r['status']=='completed' and r['spec']['task']==t and r['resources']['peak_rss_bytes'] is not None]
        for r in pool:
            if not any(all(a>=b for a,b in zip(axes(s),axes(r))) and any(a>b for a,b in zip(axes(s),axes(r))) for s in pool if s['id']!=r['id']): frontier.append(dict(task=t,id=r['id']))
    pd.DataFrame(ranking).to_csv(out/'ranking.csv',index=False)
    pd.DataFrame(frontier,columns=['task','id']).to_csv(out/'hybrid_pareto.csv',index=False)
    for n,v in [('registry',rows),('paired_metrics',paired),('conditional_metrics',cond),('joint_metrics',joint),('all_joint_metrics',all_joint)]: write(out/(n+'.json'),v)


def prepare_r4(root):
    require(read(safe(root,'configs/praktikum09-r4.json'))==config(),'R4 config drift')
    verify_r2(root); info,old,frames,plans,registry,_=prepare(root,contract.PREVIOUS,contract.R1)
    require(info['fold_hashes'][ENDAVA]==contract.FOLD_PIN,'Frozen fold mismatch')
    old+=read(safe(root,contract.R2+'/registry.json'))
    r3,meta,count=verify_r3(root,old,frames,plans,registry)
    require(meta['historical']==info['provenance'],'Historical provenance mismatch')
    cache,cm=cache_verify(root,CACHE_RUN,frames[ENDAVA])
    require(digest(safe(cache,'manifest.json'))==CACHE_PIN and cm['environment']==meta['environment'],'Pinned cache mismatch')
    cpu=provenance(root)['environment']; require(cpu==info['provenance']['legacy']['environment'],'CPU environment mismatch')
    prov=dict(policy=POLICY,train_sha256=contract.TRAIN_PIN,fold_sha256=contract.FOLD_PIN,r2_manifest_sha256=contract.R2_PIN,r3_run=R3_RUN,r3_manifest_sha256=R3_PIN,verified_r3_files=count,cache_run=CACHE_RUN,cache_manifest_sha256=CACHE_PIN,historical=info['provenance'],r3_source_sha256=contract.source_hashes(root),source_sha256=source_hashes(root),cpu_environment=cpu,semantic_environment=cm['environment'],validation_read=False,final_test_read=False,deployable=False,new_encoder_extractions=0)
    require(len(old+r3)==96 and len({r['id'] for r in old+r3})==96,'Historical candidate count')
    return old+r3,frames,plans,registry,cache,cm,prov


def run(root,preflight=False):
    old,frames,plans,registry,cache,cm,prov=prepare_r4(root)
    meta=dict(**prov,planned_configs=8,max_new_cv_fits=24,attempted_fits=0,resource_policy=config(),historical_candidates=len(old))
    if preflight: return meta
    claim=safe(root,'runs/p097r4-claims'); claim.mkdir(exist_ok=True); lock=safe(claim,R3_PIN+'.lock')
    with lock.open('x',encoding='utf-8') as f: f.write(CACHE_PIN+'\n')
    out=new_run(root,'p097r4'); rows=[]; frame=frames[ENDAVA]; plan=plans[ENDAVA]
    try:
        write(out/'metadata.json',meta)
        for spec in specs():
            require(sum(r['attempted_fits'] for r in rows)+3<=24,'Fit budget')
            print('FIT:',spec['id'],flush=True); e=spec['encoder']
            arr=np.load(safe(cache,e+'-J02.npy'),mmap_mode='r',allow_pickle=False)
            r=candidate(root,out,spec,frame,plan,registry[ENDAVA,TASKS[spec['task']][1]],arr,prov,cm['encoders'][e]); del arr; rows.append(r)
            print(r['status'],r['id'],flush=True)
        report(root,out,old,rows,frames,plans,registry)
        require(source_hashes(root)==prov['source_sha256'],'R4 source changed during execution')
        meta.update(attempted_fits=sum(r['attempted_fits'] for r in rows),completed_configs=sum(r['status']=='completed' for r in rows),failed_configs=sum(r['status']!='completed' for r in rows))
        write(out/'metadata.json',meta); finish(out)
    except BaseException: write(out/'status.json',{'status':'failed'}); raise
    return dict(run=out.relative_to(root).as_posix(),**meta)
