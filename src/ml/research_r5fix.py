"""Additive R5 measurement correction. No fit, no validation access."""
import hashlib
import json
import os
import queue
import subprocess
import threading
import time
from pathlib import Path

import joblib
import numpy as np
import psutil
from threadpoolctl import threadpool_limits

from src.ml import research_r5 as r5
from src.ml import research_r4 as r4
from src.ml.research_r3_contract import require, safe, digest, read, write, new_run, run_ref
from src.ml.optimization_runs import finish

POLICY='endava-r5-runtime-rss-v2'
OLD_RUN='runs/p097r5bench-20261127T092823Z-505a2387'
OLD_PIN='8900aeb8962a9bf02ec96aa6749af104a7daa266b4469149499a7959e5380462'
FIT_RUN='runs/p097r5fit-20261127T092105Z-066a06d8'
FIT_PIN='e664c29d2e4ee656ed31c8edb695d3a49d879e47ab529f67eb73e1d837ca4e63'
SOURCES=('src/ml/research_r5fix.py','scripts/run_praktikum09_r5fix.py','scripts/run_praktikum09_r5fix_encoder.py','configs/praktikum09-freeze-draft.json')
MODES=[('A','cpu'),('B','cpu'),('B','cuda'),('C','cpu'),('C','cuda')]


def source_hashes(root): return {n:digest(safe(root,n)) for n in SOURCES}


def tree_processes(launcher):
    """Only the launched encoder subtree; deduplicate process identities."""
    processes=[launcher]+launcher.children(recursive=True)
    return {p.pid:p for p in processes}


class MemoryMonitor:
    """Track simultaneous sampled RSS, not a sum of separate maxima or unique RAM."""
    def __init__(self,parent=None):
        self.parent=parent or psutil.Process(); self.launcher=None; self.actual=None
        self.stop=threading.Event(); self.lock=threading.Lock(); self.error=None
        self.peaks=dict(combined_sampled_rss_bytes=0,cpu_sampled_rss_bytes=0,encoder_sampled_rss_bytes=0,actual_encoder_sampled_rss_bytes=0)
        self.pids=set(); self.samples=0; self.actual_samples=0; self.combined_peak_components=None
        self.thread=threading.Thread(target=self.loop,daemon=True)
    def start(self): self.sample(); self.thread.start()
    def attach(self,pid):
        with self.lock: self.launcher=psutil.Process(pid)
    def confirm(self,pid):
        with self.lock:
            require(self.launcher is not None,'No encoder launcher')
            tree=tree_processes(self.launcher)
            require(type(pid) is int and pid in tree and pid!=self.parent.pid,'Encoder PID outside launched process tree')
            self.actual=tree[pid]
        self.sample()
    def sample(self):
        with self.lock:
            a=self.parent.memory_info().rss; b=0; actual=0
            if self.launcher is not None:
                tree=tree_processes(self.launcher)
                require(self.parent.pid not in tree,'Parent counted twice')
                rss={}
                for pid,p in tree.items():
                    try: rss[pid]=p.memory_info().rss
                    except (psutil.NoSuchProcess,psutil.ZombieProcess):
                        if pid==self.launcher.pid or (self.actual and pid==self.actual.pid): raise
                self.pids.update(rss); b=sum(rss.values())
                if self.actual is not None:
                    require(self.actual.pid in rss and tree[self.actual.pid].create_time()==self.actual.create_time(),'Verified encoder process disappeared or changed')
                    actual=rss[self.actual.pid]; self.actual_samples+=1
            if self.combined_peak_components is None or a+b>self.peaks['combined_sampled_rss_bytes']:
                self.combined_peak_components={'parent_bytes':a,'encoder_tree_bytes':b}
            for k,v in zip(self.peaks,(a+b,a,b,actual)): self.peaks[k]=max(self.peaks[k],v)
            self.samples+=1
    def loop(self):
        while not self.stop.wait(.02):
            try: self.sample()
            except Exception as e:
                self.error=e; self.stop.set(); return
    def result(self,hybrid):
        self.sample(); self.stop.set(); self.thread.join()
        if self.error is not None: raise RuntimeError('RSS monitor failed') from self.error
        require(self.samples>0 and (not hybrid or (self.actual_samples>0 and self.peaks['actual_encoder_sampled_rss_bytes']>0)),'Missing encoder RSS coverage')
        require(hybrid or self.launcher is None,'Unexpected encoder')
        return dict(**self.peaks,combined_peak_components=self.combined_peak_components,rss_samples=self.samples,verified_encoder_samples=self.actual_samples,launcher_pid=self.launcher.pid if self.launcher else None,actual_encoder_pid=self.actual.pid if self.actual else None,observed_encoder_tree_pids=sorted(self.pids),rss_sample_interval_seconds=.02)
    def close(self): self.stop.set(); self.thread.join()


class VerifiedBridge(r5.Bridge):
    def __init__(self,root,python,key,device,monitor):
        self.q=queue.Queue(); self.proc=subprocess.Popen([str(python),'-u','-m','scripts.run_praktikum09_r5fix_encoder',key,device],cwd=root,env={**os.environ,**r5.THREAD_ENV,'HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','HF_HUB_DISABLE_TELEMETRY':'1','HF_HUB_DISABLE_IMPLICIT_TOKEN':'1','PYTHONUTF8':'1'},stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf-8',bufsize=1)
        try:
            monitor.attach(self.proc.pid)
            def reader():
                for line in self.proc.stdout: self.q.put(line)
                self.q.put(None)
            self.thread=threading.Thread(target=reader,daemon=True); self.thread.start()
            pid=self.receive(); require(set(pid)=={'encoder_pid'},'Missing encoder PID handshake')
            monitor.confirm(pid['encoder_pid'])
            self.info=self.receive(); require(self.info.get('ready') is True,'Encoder startup failed'); monitor.sample()
        except BaseException: self.close(); raise
    def close(self):
        # Graceful stdin EOF, then terminate only our launched tree if necessary.
        if self.proc.poll() is None:
            try: self.proc.stdin.close(); self.proc.wait(timeout=10)
            except (OSError,subprocess.TimeoutExpired):
                try: children=psutil.Process(self.proc.pid).children(recursive=True)
                except psutil.NoSuchProcess: children=[]
                for p in reversed(children):
                    try: p.kill()
                    except psutil.NoSuchProcess: pass
                self.proc.kill(); self.proc.wait(timeout=10)
        self.proc.stdout.close()


def verify_old(root,prepared):
    rows,frame,registry,cache,cm,joint,meta=prepared
    fit=r5.verify_fit(root,FIT_RUN,meta)
    require(digest(safe(fit,'manifest.json'))==FIT_PIN,'R5 fit pin mismatch')
    old=run_ref(root,OLD_RUN,'p097r5bench')
    r4.verify_manifest(old,OLD_PIN,{'metadata.json','registry.json','historical_joint.json','runtime_metrics.json'})
    m=read(safe(old,'metadata.json'))
    require(all(m.get(k)==v for k,v in meta.items()) and m['fit_run']==FIT_RUN and m['fit_manifest_sha256']==FIT_PIN and m['new_benchmark_fits']==0,'R5 old benchmark lineage')
    require(read(safe(old,'registry.json'))==r5.comparative_registry(rows) and read(safe(old,'historical_joint.json'))==joint,'R5 registry/joint parity')
    results=read(safe(old,'runtime_metrics.json'))
    require([(r['profile'],r['device']) for r in results]==MODES and all(r['n']==200 for r in results),'R5 old runtime scope')
    return fit,m,results


def compare(old,new):
    keys=('profile','device','n','warmup_n','predicted_applicable','encoder_calls_per_measured_ticket','prediction_sha256','artifact_bytes','encoder_snapshot_bytes','total_model_bytes')
    require(all(old[k]==new[k] for k in keys),'R5 corrected benchmark parity mismatch')
    return dict(profile=new['profile'],device=new['device'],prediction_parity=True,old_p95_ms=old['latency_ms']['p95'],new_p95_ms=new['latency_ms']['p95'],old_encoder_rss_bytes=old['encoder_sampled_rss_bytes'],new_encoder_tree_rss_bytes=new['encoder_sampled_rss_bytes'])


def benchmark_profile(root,fit,python,profile,device,sample,expected_env,expected_snapshot,cache_sample):
    ec,eu,key=r5.PROFILES[profile]; bridge=None; monitor=MemoryMonitor(); monitor.start()
    try:
        start=time.perf_counter()
        models=[joblib.load(safe(fit,'artifacts/'+k+'.joblib')) for k in (r4.GATE,ec,eu)]
        require([m['id'] for m in models]==[r4.GATE,ec,eu],'Artifact ID mismatch')
        if key:
            bridge=VerifiedBridge(root,python,key,device,monitor)
            require(bridge.info['environment']==expected_env and bridge.info['snapshot_sha256']==expected_snapshot,'Encoder benchmark provenance')
        load=time.perf_counter()-start
        def call(row): return r5.ticket(*models,row,bridge.call if bridge else None)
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
        return dict(profile=profile,device=device,n=len(times),model_load_wall_seconds=load,first_ticket_ms=first,warmup_n=10,latency_ms={f'p{p}':float(np.percentile(times,p)) for p in (50,95,99)},serial_records_per_second=len(times)/(sum(times)/1000),predicted_applicable=sum(p[1]=='0' for p in predictions),encoder_calls_per_measured_ticket=1 if key else 0,prediction_sha256=hashlib.sha256(json.dumps(predictions,ensure_ascii=True).encode()).hexdigest(),cache_parity_max_abs=maxdiff,gpu=gpu,**monitor.result(bool(key)),artifact_bytes=sum(safe(fit,'artifacts/'+k+'.joblib').stat().st_size for k in (r4.GATE,ec,eu)))
    finally:
        monitor.close()
        if bridge: bridge.close()



def benchmark(root,prepared,python):
    rows,frame,registry,cache,cm,joint,meta=prepared
    fit,oldmeta,old=verify_old(root,prepared)
    require(Path(python).is_file(),'Semantic Python not found')
    out=new_run(root,'p097r5fix'); results=[]; parity=[]
    idx=np.linspace(0,len(frame)-1,200,dtype=int); sample=frame.iloc[idx][['subject','text']].to_dict('records')
    sample_hash=hashlib.sha256(json.dumps(frame.iloc[idx].id.tolist()).encode()).hexdigest()
    require(sample_hash==oldmeta['benchmark_sample_id_sha256'],'Benchmark sample drift')
    m=dict(**meta,measurement_policy=POLICY,correction_source_sha256=source_hashes(root),old_benchmark_run=OLD_RUN,old_benchmark_manifest_sha256=OLD_PIN,fit_run=FIT_RUN,fit_manifest_sha256=FIT_PIN,new_benchmark_fits=0,benchmark_sample_n=len(sample),benchmark_sample_id_sha256=sample_hash,cpu_threads=1,benchmark_scope='same R5 workload; RSS is sampled parent plus launched encoder process tree; parent includes audit state; shared pages may be double counted; no HTTP or database; OS disk cache not flushed')
    write(out/'metadata.json',m)
    try:
        for (p,device),before in zip(MODES,old):
            key=r5.PROFILES[p][2]; cache_sample=None
            if key:
                a=np.load(safe(cache,key+'-J02.npy'),mmap_mode='r',allow_pickle=False); cache_sample=a[idx]; del a
            print('BENCHMARK_RSS:',p,device,flush=True)
            with threadpool_limits(limits=1): result=benchmark_profile(root,fit,python,p,device,sample,cm['environment'],cm['encoders'][key]['snapshot_sha256'] if key else None,cache_sample)
            result['encoder_snapshot_bytes']=cm['encoders'][key]['model_bytes'] if key else 0
            result['total_model_bytes']=result['artifact_bytes']+result['encoder_snapshot_bytes']
            parity.append(compare(before,result)); results.append(result)
            write(out/'runtime_metrics.json',results); write(out/'prior_run_comparison.json',parity)
        require(source_hashes(root)==m['correction_source_sha256'] and r5.source_hashes(root)==meta['source_sha256'],'Source drift')
        write(out/'registry.json',r5.comparative_registry(rows)); write(out/'historical_joint.json',joint); finish(out)
    except BaseException:
        write(out/'status.json',{'status':'failed'}); raise
    return dict(run=out.relative_to(root).as_posix(),**m,completed_runtime_profiles=len(results),manifest_sha256=digest(out/'manifest.json'))


def draft(root,prepared):
    rows,_,_,_,_,_,_=prepared; verify_old(root,prepared)
    d=read(safe(root,'configs/praktikum09-freeze-draft.json'))
    ids={x for c in d['polaris_chains'] for x in c['models']}|{x for c in d['endava_chains'] for x in c['models']}
    require(len(ids)==10 and ids==set(r5.FIT_IDS)|{'PD-F03-W04-R02-M00-N00','PP-F03-W03-R00-M01-N00','PP-F03-W03-R02-M00-N00'},'Shortlist scope')
    by={r['id']:r for r in rows}; require(ids<=set(by) and all(by[i]['status']=='completed' and i not in r4.EXCLUDED for i in ids),'Invalid shortlist candidate')
    return dict(draft=d,candidates=[dict(id=i,spec=by[i]['spec'],metrics=by[i]['metrics']) for i in sorted(ids)],freeze_created=False,validation_read=False,final_test_read=False,new_cv_fits=0,new_benchmark_fits=0)
