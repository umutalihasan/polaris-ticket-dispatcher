"""R5: evidence audit, benchmark-only fits, and shared-encoder runtime comparison."""
import hashlib
import json
import os
import queue
import subprocess
import threading
import time
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import psutil
from sklearn.exceptions import ConvergenceWarning
from threadpoolctl import threadpool_limits

from src.ml import research_r4 as r4
from src.ml.research_r3_contract import require, safe, digest, read, write, new_run, run_ref
from src.ml.research_r2 import ResearchCandidate, research_pipeline
from src.ml.optimization import Candidate, pipeline_factory, task_metrics, combination_metrics
from src.ml.shortlist_opt10 import aligned_oof
from src.ml.baseline96 import LABELS
from src.ml.cv_protocol import TASKS
from src.ml.profiles import ENDAVA, select_scope
from src.ml.resource_profile import supervised
from src.ml.optimization_runs import finish

POLICY = 'endava-r5-comparative-v1'
R4_RUN = 'runs/p097r4-20261127T082851Z-71d5ebd9'
R4_PIN = '644102a7c682579842c47022c56bcd0a1d30e00ac136e84175578bc7ad2bfc62'
PROFILES = {'A':(r4.ANCHORS['EC'],r4.ANCHORS['EU'],None),
            'B':('R4-EC01','R4-EU01','S01'), 'C':('R4-EC04','R4-EU04','S02')}
FIT_IDS = [r4.GATE]+[k for a,b,_ in PROFILES.values() for k in (a,b)]
SOURCES = ('src/ml/research_r5.py','src/ml/research_r5_encoder.py','scripts/run_praktikum09_r5.py','scripts/run_praktikum09_r5_encoder.py')
THREAD_ENV = {k:'1' for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')}


def source_hashes(root):
    return {p:digest(safe(root,p)) for p in SOURCES}


def verify_r4(root, old, frames, plans, registry, prov):
    out=run_ref(root,R4_RUN,'p097r4')
    expected={'metadata.json','registry.json','paired_metrics.json','conditional_metrics.json','joint_metrics.json','all_joint_metrics.json','ranking.csv','hybrid_pareto.csv'}
    expected|={f"candidates/{s['id']}/{n}" for s in r4.specs() for n in ('candidate.json','fold_metrics.json','predictions.csv','resources.json','weights.json')}
    count=r4.verify_manifest(out,R4_PIN,expected)
    m=read(safe(out,'metadata.json'))
    require(all(m.get(k)==v for k,v in prov.items()),'R4 provenance mismatch')
    require(m['completed_configs']==8 and m['failed_configs']==0 and m['attempted_fits']==24 and m['max_new_cv_fits']==24,'R4 budget mismatch')
    rows=read(safe(out,'registry.json')); specs={s['id']:s for s in r4.specs()}
    require(len(rows)==8 and {r['id'] for r in rows}==set(specs),'R4 registry scope')
    frame=frames[ENDAVA]; plan=plans[ENDAVA]
    for r in rows:
        k=r['id']; t=r['spec']['task']; target=TASKS[t][1]; d=safe(out,'candidates/'+k)
        require(r['status']=='completed' and r['attempted_fits']==3 and r['run']==R4_RUN and r['spec']=={a:b for a,b in specs[k].items() if a!='id'},'R4 candidate contract')
        require(read(safe(d,'candidate.json'))==r,'R4 candidate parity')
        pred,_=aligned_oof(root,r,plan,LABELS[target]); folds=[]
        for i in range(3):
            scoped,_=select_scope(frame.loc[plan.fold.eq(i).to_numpy()],registry[ENDAVA,target])
            folds.append(dict(fold=i,**task_metrics(t,scoped[target],pred.loc[scoped.id])))
        require(folds==read(safe(d,'fold_metrics.json')),'R4 fold parity')
        df=pd.read_csv(safe(d,'predictions.csv'),dtype={'id':str,'predicted':str}); labels=sorted(LABELS[target]); a=df[['score_'+k for k in labels]].to_numpy(float)
        require(np.isfinite(a).all() and (a>=0).all() and (a<=1).all() and np.allclose(a.sum(1),1) and np.array_equal(np.asarray(labels)[a.argmax(1)],df.predicted.to_numpy()) and np.allclose(a.max(1),df.confidence.to_numpy(float)) and set(df.score_semantics)=={'raw_probability'},'R4 score parity')
    paired,cond,joint=r4.compare(root,old,rows,frames,plans,registry)
    selected=[r for r in old if r['id'] in set(r4.ANCHORS.values())|{r4.GATE}]+rows
    preds={r['id']:aligned_oof(root,r,plan,LABELS[TASKS[r['spec']['task']][1]])[0] for r in selected}
    _,all_joint=combination_metrics(frames,selected,preds,registry)
    for name,data in [('paired_metrics',paired),('conditional_metrics',cond),('joint_metrics',joint),('all_joint_metrics',all_joint)]:
        require(read(safe(out,name+'.json'))==data,'R4 aggregate parity: '+name)
    return rows,count,all_joint


def prepare(root):
    old,frames,plans,registry,cache,cm,prov=r4.prepare_r4(root)
    rows,count,joint=verify_r4(root,old,frames,plans,registry,prov)
    allrows=old+rows
    require(len(allrows)==104 and len({r['id'] for r in allrows})==104,'Candidate count')
    require(sum(r.get('attempted_fits',3) for r in allrows)==312 and all(r['status']=='completed' for r in allrows),'Historical fit count/status')
    meta=dict(policy=POLICY,r4_run=R4_RUN,r4_manifest_sha256=R4_PIN,verified_r4_files=count,previous=prov,source_sha256=source_hashes(root),historical_candidates=104,historical_cv_fits=312,new_cv_fits=0,max_benchmark_fits=7,validation_read=False,final_test_read=False,deployable=False)
    return allrows,frames[ENDAVA],registry,cache,cm,joint,meta


def comparative_registry(rows):
    # Preserve all evidence, including the two hard-label-equivalent non-representatives.
    return [dict(**r,selection_representative=r['id'] not in r4.EXCLUDED,
                 runtime_scope='cached_hybrid_cpu_plus_separate_encoder' if r['id'].startswith('R4-') else 'cached_dense_cpu_plus_separate_encoder' if r['id'].startswith('R3-') else 'sparse_pipeline',
                 common_runtime_benchmark_profile_ids=[p for p,(a,b,e) in PROFILES.items() if r['id'] in (a,b,r4.GATE)]) for r in rows]


def fit_one(key,x,y,embedding,path):
    """Exactly one full-train fit, no predictions or quality metrics."""
    spec=next((s for s in r4.specs() if s['id']==key),None)
    if spec is not None: pipe,kwargs,_=r4.anchor_pipeline(spec,y)
    elif key==r4.ANCHORS['EC']: pipe,kwargs,_=research_pipeline(ResearchCandidate('EC','01',reg='R02'),y)
    elif key==r4.ANCHORS['EU']: pipe,kwargs,_=pipeline_factory(Candidate('EU','F05','W03','R00','M00','N00'),y)
    elif key==r4.GATE: pipe,kwargs,_=pipeline_factory(Candidate('ET','F03','W04','R00','M01','N00'),y)
    else: raise ValueError('Unapproved fit')
    start=time.perf_counter()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always',ConvergenceWarning)
        if spec is None: pipe.fit(x,y,**kwargs)
        else:
            m=r4.fuse(pipe['features'].fit_transform(x,y),embedding,spec)
            pipe['classifier'].fit(m,y,sample_weight=kwargs['classifier__sample_weight']); del m
    require(not any(issubclass(w.category,ConvergenceWarning) for w in caught),'Convergence warning')
    elapsed=time.perf_counter()-start
    # Exclusive creation; own local artifacts only, not external joblib inputs.
    with Path(path).open('xb') as f: joblib.dump(dict(pipeline=pipe,spec=spec,id=key),f,compress=3)
    return dict(fit_seconds=elapsed,serialized_bytes=Path(path).stat().st_size)


def fit_stage(root,prepared):
    rows,frame,registry,cache,cm,joint,meta=prepared
    # Prior R2/R3/R4 runs serialize to BytesIO for size measurement, not durable models.
    claim=safe(root,'runs/p097r5-claims'); claim.mkdir(exist_ok=True)
    with safe(claim,R4_PIN+'.lock').open('x',encoding='utf-8') as f: f.write(POLICY+'\n')
    out=new_run(root,'p097r5fit'); (out/'artifacts').mkdir(); records=[]
    meta=dict(**meta,attempted_benchmark_fits=0,artifact_reuse=0)
    write(out/'metadata.json',meta)
    try:
        by={r['id']:r for r in rows}; idx=pd.Series(np.arange(len(frame)),index=frame.id)
        for key in FIT_IDS:
            t=by[key]['spec']['task']; target=TASKS[t][1]; scoped,_=select_scope(frame,registry[ENDAVA,target]); y=scoped[target].to_numpy()
            require(set(y)==set(LABELS[target]),'Benchmark label scope')
            spec=next((s for s in r4.specs() if s['id']==key),None); emb=None
            if spec:
                arr=np.load(safe(cache,spec['encoder']+'-J02.npy'),mmap_mode='r',allow_pickle=False); emb=arr[idx.loc[scoped.id].to_numpy()]; del arr
            require(meta['attempted_benchmark_fits']<7,'Fit budget'); meta['attempted_benchmark_fits']+=1; write(out/'metadata.json',meta)
            print('BENCHMARK_FIT:',key,flush=True)
            path=safe(out,'artifacts/'+key+'.joblib'); status,value,monitor=supervised(fit_one,(key,scoped[['subject','text']],y,emb,path),180,2*1024**3); del emb
            records.append(dict(id=key,status=status,metrics=value,monitor=monitor)); write(out/'fit_resources.json',records)
            require(status=='ok','Benchmark fit failed: '+key+' '+str(value)); require(path.is_file(),'Missing artifact')
        write(out/'registry.json',comparative_registry(rows)); write(out/'historical_joint.json',joint)
        require(source_hashes(root)==meta['source_sha256'],'Source drift'); finish(out)
    except BaseException:
        write(out/'status.json',{'status':'failed'}); raise
    with safe(claim,R4_PIN+'.receipt.json').open('x',encoding='utf-8') as f:
        json.dump({'run':out.relative_to(root).as_posix(),'manifest_sha256':digest(safe(out,'manifest.json'))},f)
    return dict(run=out.relative_to(root).as_posix(),**meta)


def verify_fit(root,ref,meta):
    out=run_ref(root,ref,'p097r5fit'); m=read(safe(out,'manifest.json'))
    receipt=read(safe(root,'runs/p097r5-claims/'+R4_PIN+'.receipt.json'))
    require(receipt=={'run':ref,'manifest_sha256':digest(safe(out,'manifest.json'))},'Local fit receipt mismatch')
    expected={'metadata.json','registry.json','historical_joint.json','fit_resources.json'}|{'artifacts/'+k+'.joblib' for k in FIT_IDS}
    require(m['status']=='completed' and m['deployable'] is False and read(safe(out,'status.json'))=={'status':'completed'} and set(m['files'])==expected,'Incomplete benchmark artifacts')
    require({p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()}==expected|{'manifest.json','status.json'},'Unexpected artifact files')
    for k,h in m['files'].items(): require(digest(safe(out,k))==h,'Fit artifact digest mismatch: '+k)
    stored=read(safe(out,'metadata.json')); require(all(stored.get(k)==v for k,v in meta.items()) and stored['attempted_benchmark_fits']==7,'Fit provenance mismatch')
    return out


class Bridge:
    """Persistent local subprocess. No ticket text persisted or sent over network."""
    def __init__(self,root,python,key,device,on_start=None):
        self.q=queue.Queue(); self.proc=subprocess.Popen([str(python),'-u','-m','scripts.run_praktikum09_r5_encoder',key,device],cwd=root,env={**os.environ,**THREAD_ENV,'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','HF_HUB_DISABLE_TELEMETRY':'1','HF_HUB_DISABLE_IMPLICIT_TOKEN':'1','PYTHONUTF8':'1'},stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf-8',bufsize=1)
        if on_start is not None: on_start(self.proc.pid)
        def reader():
            for line in self.proc.stdout: self.q.put(line)
            self.q.put(None)
        self.thread=threading.Thread(target=reader,daemon=True); self.thread.start()
        try: self.info=self.receive(); require(self.info.get('ready') is True,'Encoder startup failed')
        except BaseException: self.close(); raise
    def receive(self):
        try: line=self.q.get(timeout=120)
        except queue.Empty: raise TimeoutError('Encoder response timeout') from None
        require(line is not None,'Encoder subprocess ended'); return json.loads(line)
    def call(self,row):
        self.proc.stdin.write(json.dumps(dict(subject=row['subject'],text=row['text']),ensure_ascii=True)+'\n'); self.proc.stdin.flush()
        result=self.receive(); require('embedding' in result,'Encoder failed: '+str(result.get('error','unknown')))
        a=np.asarray(result['embedding'],dtype=np.float32); require(a.shape==(1,768) and np.isfinite(a).all(),'Invalid bridge embedding'); return a
    def close(self):
        if self.proc.poll() is None:
            try: self.proc.stdin.close(); self.proc.wait(timeout=10)
            except (OSError,subprocess.TimeoutExpired): self.proc.kill(); self.proc.wait()
        self.proc.stdout.close()


def predict_model(model,x,emb):
    pipe=model['pipeline']; spec=model['spec']
    m=pipe['features'].transform(x)
    if spec is not None: m=r4.fuse(m,emb,spec)
    classifier=pipe['classifier']
    if hasattr(classifier,'predict_proba'):
        scores=classifier.predict_proba(m); return str(classifier.classes_[scores[0].argmax()])
    return str(classifier.predict(m)[0])


def ticket(gate,category,urgency,row,encode=None):
    x=pd.DataFrame([row],columns=['subject','text'])
    t=predict_model(gate,x,None); emb=encode(row) if encode is not None else None
    c=predict_model(category,x,emb); u=predict_model(urgency,x,emb) if t=='0' else None
    return (c,t,u)


def benchmark_profile(root,fit,python,profile,device,sample,expected_env,expected_snapshot,cache_sample):
    ec,eu,key=PROFILES[profile]; bridge=None; stop=threading.Event(); peaks={'combined_sampled_rss_bytes':0,'cpu_sampled_rss_bytes':0,'encoder_sampled_rss_bytes':0}
    parent=psutil.Process(); child=[None]
    def monitor():
        while not stop.is_set():
            try:
                a=parent.memory_info().rss; b=child[0].memory_info().rss if child[0] else 0
                for k,v in zip(peaks,(a+b,a,b)): peaks[k]=max(peaks[k],v)
            except psutil.Error: pass
            stop.wait(.02)
    watcher=threading.Thread(target=monitor,daemon=True); watcher.start()
    try:
        start=time.perf_counter()
        models=[joblib.load(safe(fit,'artifacts/'+k+'.joblib')) for k in (r4.GATE,ec,eu)]
        require([m['id'] for m in models]==[r4.GATE,ec,eu],'Artifact ID mismatch')
        if key:
            bridge=Bridge(root,python,key,device,lambda pid:child.__setitem__(0,psutil.Process(pid)))
            require(bridge.info['environment']==expected_env and bridge.info['snapshot_sha256']==expected_snapshot,'Encoder benchmark provenance')
        load=time.perf_counter()-start
        def call(row): return ticket(*models,row,bridge.call if bridge else None)
        start=time.perf_counter(); call(sample[0]); first=(time.perf_counter()-start)*1000
        # Check the freshly encoded sample against frozen cached vectors, outside timing.
        maxdiff=None
        if bridge:
            parity=[bridge.call(row) for row in sample[:10]]; actual=np.concatenate(parity)
            maxdiff=float(np.max(np.abs(actual-cache_sample[:10])))
            require(np.allclose(actual,cache_sample[:10],atol=2e-5,rtol=1e-4),'Runtime/cache embedding parity')
        for row in sample[:10]: call(row)
        times=[]; predictions=[]
        for row in sample:
            start=time.perf_counter(); predictions.append(call(row)); times.append((time.perf_counter()-start)*1000)
        gpu=None
        if bridge:
            bridge.proc.stdin.write('{"stats":true}\n'); bridge.proc.stdin.flush(); gpu=bridge.receive()['stats']
        return dict(profile=profile,device=device,n=len(times),model_load_wall_seconds=load,first_ticket_ms=first,warmup_n=10,latency_ms={f'p{p}':float(np.percentile(times,p)) for p in (50,95,99)},serial_records_per_second=len(times)/(sum(times)/1000),predicted_applicable=sum(p[1]=='0' for p in predictions),encoder_calls_per_measured_ticket=1 if key else 0,prediction_sha256=hashlib.sha256(json.dumps(predictions,ensure_ascii=True).encode()).hexdigest(),cache_parity_max_abs=maxdiff,gpu=gpu,**peaks,artifact_bytes=sum(safe(fit,'artifacts/'+k+'.joblib').stat().st_size for k in (r4.GATE,ec,eu)))
    finally:
        if bridge: bridge.close()
        stop.set(); watcher.join()


def benchmark_stage(root,prepared,fit_ref,python):
    rows,frame,registry,cache,cm,joint,meta=prepared; fit=verify_fit(root,fit_ref,meta)
    require(Path(python).is_file(),'Semantic Python not found')
    out=new_run(root,'p097r5bench'); results=[]
    # Deterministic sample, same record order and same sample for every profile/device.
    idx=np.linspace(0,len(frame)-1,200,dtype=int); sample=frame.iloc[idx][['subject','text']].to_dict('records')
    metadata=dict(**meta,fit_run=fit_ref,fit_manifest_sha256=digest(safe(fit,'manifest.json')),new_benchmark_fits=0,benchmark_sample_n=len(sample),benchmark_sample_id_sha256=hashlib.sha256(json.dumps(frame.iloc[idx].id.tolist()).encode()).hexdigest(),benchmark_scope='train-only serial local inference, includes local IPC, no HTTP or database, not quality evaluation; parent RSS includes audit state; OS disk cache not flushed',cpu_threads=1)
    write(out/'metadata.json',metadata)
    try:
        for p,(_,_,key) in PROFILES.items():
            for device in (('cpu','cuda') if key else ('cpu',)):
                print('BENCHMARK:',p,device,flush=True)
                cache_sample=None
                if key:
                    a=np.load(safe(cache,key+'-J02.npy'),mmap_mode='r',allow_pickle=False); cache_sample=a[idx]; del a
                with threadpool_limits(limits=1): result=benchmark_profile(root,fit,python,p,device,sample,cm['environment'],cm['encoders'][key]['snapshot_sha256'] if key else None,cache_sample)
                result['encoder_snapshot_bytes']=cm['encoders'][key]['model_bytes'] if key else 0
                result['total_model_bytes']=result['artifact_bytes']+result['encoder_snapshot_bytes']; results.append(result); write(out/'runtime_metrics.json',results)
        require(source_hashes(root)==meta['source_sha256'],'Source drift')
        write(out/'registry.json',comparative_registry(rows)); write(out/'historical_joint.json',joint); finish(out)
    except BaseException:
        write(out/'status.json',{'status':'failed'}); raise
    return dict(run=out.relative_to(root).as_posix(),**metadata,completed_runtime_profiles=len(results))
