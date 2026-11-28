"""Pinned offline FP32 encoder. Download mode cannot access train."""
from pathlib import Path
import os
import shutil
import tempfile
import time
import gc
from importlib import metadata
import numpy as np
from src.ml.research_r3_contract import *
from scripts.run_praktikum09_r3_preflight import verify_r2, train_rows
from src.text import combine_text

MODELDIR='runs/p097r3-models'

class MemoryBudgetError(RuntimeError):
    pass

def host_memory():
    # Optional on Linux; Windows standard library path needs no extra dependency.
    if os.name=='nt':
        import ctypes as c
        from ctypes import wintypes as w
        class Mem(c.Structure):
            _fields_=[('length',w.DWORD),('load',w.DWORD)]+[(k,c.c_ulonglong) for k in ('total','available','page_total','page_available','virtual_total','virtual_available','extended_available')]
        class ProcessMem(c.Structure):
            _fields_=[('cb',w.DWORD),('faults',w.DWORD)]+[(k,c.c_size_t) for k in ('peak_working','working','quota_peak_paged','quota_paged','quota_peak_nonpaged','quota_nonpaged','pagefile','peak_pagefile')]
        m=Mem(); m.length=c.sizeof(m); p=ProcessMem(); p.cb=c.sizeof(p)
        c.windll.kernel32.GetCurrentProcess.restype=w.HANDLE
        f=c.windll.psapi.GetProcessMemoryInfo; f.argtypes=[w.HANDLE,c.POINTER(ProcessMem),w.DWORD]
        if c.windll.kernel32.GlobalMemoryStatusEx(c.byref(m)) and f(c.windll.kernel32.GetCurrentProcess(),c.byref(p),p.cb):
            return dict(available_ram_bytes=int(m.available),rss_bytes=int(p.working),process_peak_rss_bytes=int(p.peak_working))
    return dict(available_ram_bytes=None,rss_bytes=None,process_peak_rss_bytes=None)


def env_check():
    import sys
    require(sys.version_info[:2]==(3,13),'Semantic Python 3.13 required')
    installed={k:metadata.version(k) for k in ENV}; require(installed==ENV,'Semantic dependency mismatch')
    return dict(python=sys.version.split()[0],packages=installed,freeze=sorted(f'{d.metadata["Name"]}=={d.version}' for d in metadata.distributions()))

def snapshot(root,key):
    out=safe(root,MODELDIR+'/'+key); m=read(safe(out,'snapshot.json'))
    require(m['model']==MODELS[key] and REQUIRED<=set(m['files'])<=REQUIRED|OPTIONAL,'Snapshot contract')
    require({p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()}==set(m['files'])|{'snapshot.json'},'Unexpected snapshot files')
    for n,h in m['files'].items(): require(digest(safe(out,n))==h,'Snapshot digest mismatch')
    return out,m

def download(root):
    env_check()
    from huggingface_hub import HfApi,hf_hub_download
    base=safe(root,MODELDIR); base.mkdir(parents=True,exist_ok=True)
    for k,s in MODELS.items():
        dest=safe(base,k)
        if dest.exists(): snapshot(root,k); continue
        info=HfApi().model_info(s['repo'],revision=s['revision'],token=False)
        require(info.sha==s['revision'],'Remote revision mismatch')
        names={f.rfilename for f in info.siblings}; require(REQUIRED<=names,'Missing safe model files')
        # Download to library cache and copy regular bytes into a new local snapshot.
        stage=Path(tempfile.mkdtemp(prefix=k+'-',dir=base))
        try:
            hashes={}
            for name in sorted(names&(REQUIRED|OPTIONAL)):
                path=hf_hub_download(s['repo'],name,revision=s['revision'],token=False)
                target=stage/name; target.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(path,target); hashes[name]=digest(target)
            write(stage/'snapshot.json',dict(model=s,files=hashes)); stage.rename(dest)
            snapshot(root,k)
        finally:
            if stage.exists(): shutil.rmtree(stage)
        print('SNAPSHOT_OK',k,flush=True)

def offline():
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',HF_HUB_DISABLE_IMPLICIT_TOKEN='1',TOKENIZERS_PARALLELISM='false')

def gpu_init():
    import torch
    require(torch.cuda.is_available() and torch.version.cuda=='13.0' and torch.cuda.get_device_capability(0)==(8,6),'CUDA contract')
    torch.set_float32_matmul_precision('highest'); torch.backends.cuda.matmul.allow_tf32=False; torch.backends.cudnn.allow_tf32=False
    free,total=torch.cuda.mem_get_info(); require(free>RESERVE,'Insufficient free VRAM')
    cap=min(VRAM_CAP,free-RESERVE)
    torch.cuda.set_per_process_memory_fraction(cap/total,0)
    return torch,cap

def bert_special_ids(tokenizer):
    # Both pinned encoders use single-sequence BERT, not a general adapter.
    ids=tuple(getattr(tokenizer,n+'_token_id',None) for n in ('cls','sep','pad'))
    require(all(isinstance(x,int) and x>=0 for x in ids) and len(set(ids))==3,'Invalid BERT special token IDs')
    require(tokenizer.num_special_tokens_to_add(pair=False)==2 and tokenizer.padding_side=='right','Unexpected BERT tokenizer contract')
    return ids

def bert_pack(ids,special,limit):
    cls,sep,_=special
    require(len(ids)<=limit-2,'Token limit exceeded')
    return [cls,*ids,sep]

def bert_batch(sequences,special,limit):
    cls,sep,pad=special
    require(bool(sequences) and all(2<=len(s)<=limit and s[0]==cls and s[-1]==sep for s in sequences),'Invalid BERT sequences')
    width=max(map(len,sequences)); shape=(len(sequences),width)
    ids=np.full(shape,pad,dtype=np.int64); mask=np.zeros(shape,dtype=np.int64)
    for i,seq in enumerate(sequences):
        ids[i,:len(seq)]=seq; mask[i,:len(seq)]=1
    return dict(input_ids=ids,attention_mask=mask,token_type_ids=np.zeros(shape,dtype=np.int64))

def verify_bert_tokenizer(tokenizer,special,limit):
    texts=['service','The service is unavailable.']
    sequences=[bert_pack(tokenizer(text,add_special_tokens=False,truncation=False)['input_ids'],special,limit) for text in texts]
    explicit=bert_batch(sequences,special,limit)
    native=tokenizer(texts,add_special_tokens=True,truncation=False,padding=True,return_attention_mask=True,return_token_type_ids=True)
    require(all(k in native and np.array_equal(v,np.asarray(native[k])) for k,v in explicit.items()),'BERT tokenizer parity failed')

class Encoder:
    def __init__(self,root,key):
        offline(); self.t,self.cap=gpu_init(); self.spec=MODELS[key]; self.key=key
        from transformers import AutoModel,AutoTokenizer
        path,self.snapshot=snapshot(root,key); cfg=read(path/'config.json'); pool=read(path/'1_Pooling/config.json')
        require(cfg.get('model_type')=='bert' and cfg['hidden_size']==384 and cfg['num_hidden_layers']==self.spec['layers'] and not cfg.get('auto_map'),'Unexpected model architecture')
        require(pool['word_embedding_dimension']==384 and pool.get('pooling_mode_'+('mean_tokens' if self.spec['pooling']=='mean' else 'cls_token')) is True,'Pooling mismatch')
        self.tokenizer=AutoTokenizer.from_pretrained(str(path),local_files_only=True,trust_remote_code=False)
        self.model,loading=AutoModel.from_pretrained(str(path),local_files_only=True,trust_remote_code=False,use_safetensors=True,dtype=self.t.float32,add_pooling_layer=False,output_loading_info=True)
        require(not loading.get('missing_keys') and not loading.get('mismatched_keys') and not loading.get('error_msgs'),'Missing or mismatched encoder weights')
        # Unused pooler/position-id entries may be present in the snapshot.
        self.model=self.model.eval().to('cuda'); require(all(p.dtype==self.t.float32 for p in self.model.parameters()),'Unexpected encoder dtype')
        self.model.requires_grad_(False); self.special=bert_special_ids(self.tokenizer); self.payload=self.spec['limit']-2
        verify_bert_tokenizer(self.tokenizer,self.special,self.spec['limit'])
        self.guard()
    def guard(self):
        free,_=self.t.cuda.mem_get_info()
        if free<RESERVE:
            self.t.cuda.empty_cache(); free,_=self.t.cuda.mem_get_info()
        if free<RESERVE or self.t.cuda.memory_reserved()>self.cap: raise MemoryBudgetError('VRAM budget/reserve exceeded')
        return free
    def tokenize(self,text,max_chunks):
        if not text.strip(): return [],0,0
        # Tokenization is bounded by the historical record; no dataset-level fit.
        ids=self.tokenizer(text,add_special_tokens=False,truncation=False,verbose=False)['input_ids']
        ranges=chunk_ranges(len(ids),self.payload,max_chunks)
        chunks=[(bert_pack(ids[a:b],self.special,self.spec['limit']),b-a) for a,b in ranges]
        return chunks,len(ids),sum(b-a for a,b in ranges)
    def forward(self,sequences):
        t=self.t; self.guard()
        features=bert_batch(sequences,self.special,self.spec['limit'])
        with t.inference_mode():
            inputs={k:t.from_numpy(v).to('cuda') for k,v in features.items()}; hidden=self.model(**inputs).last_hidden_state
            if self.spec['pooling']=='mean':
                mask=inputs['attention_mask'].unsqueeze(-1).to(hidden.dtype); pooled=(hidden*mask).sum(1)/mask.sum(1).clamp_min(1)
            else: pooled=hidden[:,0,:]
            output=t.nn.functional.normalize(pooled.float(),p=2,dim=1).cpu().numpy()
        t.cuda.synchronize(); self.guard()
        require(output.shape==(len(sequences),384) and np.isfinite(output).all(),'Invalid encoder output')
        return output
    def attempt(self,sequences):
        # Do not retain exception traceback GPU tensors across retries.
        try: return self.forward(sequences)
        except (self.t.cuda.OutOfMemoryError,MemoryBudgetError): return None
    def reset(self):
        gc.collect(); self.t.cuda.empty_cache(); self.t.cuda.reset_peak_memory_stats()
    def profile(self):
        token=self.tokenizer('service',add_special_tokens=False)['input_ids'][0]
        seq=bert_pack([token]*self.payload,self.special,self.spec['limit'])
        results=[]
        for b in BATCHES:
            self.reset(); a=self.attempt([seq]*b)
            samples=[]
            if a is not None:
                for _ in range(3):
                    self.t.cuda.synchronize(); start=time.perf_counter(); a=self.attempt([seq]*b)
                    if a is None: break
                    samples.append(time.perf_counter()-start)
            if a is None:
                results.append(dict(batch=b,status='oom_or_budget',peak_reserved_bytes=self.t.cuda.max_memory_reserved(),peak_allocated_bytes=self.t.cuda.max_memory_allocated())); self.reset(); break
            elapsed=float(np.median(samples))
            results.append(dict(batch=b,status='ok',tokens_per_second=b*len(seq)/elapsed,elapsed=elapsed,measured_seconds=samples,peak_reserved_bytes=self.t.cuda.max_memory_reserved(),peak_allocated_bytes=self.t.cuda.max_memory_allocated(),free_bytes=self.guard(),**host_memory()))
        ok=[x for x in results if x['status']=='ok']; require(ok,'No feasible batch size')
        batch=max(ok,key=lambda x:x['tokens_per_second'])['batch']; self.reset()
        return dict(selected_batch=batch,results=results,cap_bytes=self.cap,profile_scope='synthetic full-length, one warmup + three measured forwards per batch; median; not serving benchmark')
    def encode(self,texts,max_chunks,batch):
        vectors=np.zeros((len(texts),384),np.float32); jobs=[]; total=kept=0; trunc=0
        for i,text in enumerate(texts):
            chunks,n,k=self.tokenize(text,max_chunks); total+=n; kept+=k; trunc+=int(k<n)
            jobs.extend((i,s,w) for s,w in chunks)
        jobs.sort(key=lambda x:len(x[1])); pos=0; retries=0; current=batch
        while pos<len(jobs):
            part=jobs[pos:pos+current]; result=self.attempt([s for _,s,_ in part])
            if result is None:
                require(current>1,'OOM at batch 1'); current=max(1,current//2); retries+=1; self.reset(); continue
            for (i,_,w),v in zip(part,result,strict=True): vectors[i]+=v*w
            pos+=len(part)
        return l2(vectors),dict(tokens=total,retained_tokens=kept,truncated_records=trunc,chunks=len(jobs),oom_retries=retries,final_batch=current)
    def representation(self,rows,rep,batch):
        if rep=='J01': return self.encode([combine_text(r['subject'],r['text']) for r in rows],4,batch)
        a,x=self.encode([r['subject'] for r in rows],1,batch); b,y=self.encode([r['text'] for r in rows],4,x['final_batch'])
        return l2(np.concatenate([a,b],axis=1)),dict(tokens=x['tokens']+y['tokens'],retained_tokens=x['retained_tokens']+y['retained_tokens'],truncated_records=x['truncated_records']+y['truncated_records'],chunks=x['chunks']+y['chunks'],oom_retries=x['oom_retries']+y['oom_retries'],final_batch=y['final_batch'])
    def close(self):
        del self.model; gc.collect(); self.t.cuda.empty_cache()

def run(root,mode,smoke_ref=None):
    env=env_check(); offline(); evidence=verify_r2(root)
    # Snapshot and synthetic profiling only in smoke. No ticket reads until extraction.
    for key in MODELS: snapshot(root,key)
    source=source_hashes(root); reports={}
    if mode=='smoke':
        for key in MODELS:
            encoder=Encoder(root,key)
            try:
                p=encoder.profile(); a,_=encoder.representation([{'subject':'Access issue','text':'The service is unavailable.'},{'subject':'','text':'Password reset request.'}],'J02',p['selected_batch'])
                require(a.shape==(2,768) and np.all(a[1,:384]==0),'Smoke field contract')
                b,_=encoder.representation([{'subject':'Access issue','text':'The service is unavailable.'},{'subject':'','text':'Password reset request.'}],'J02',1)
                require(np.allclose(a,b,atol=2e-5,rtol=1e-4),'Batch parity failed')
                p['batch_parity_max_abs']=float(np.max(np.abs(a-b)))
                reports[key]=dict(**p,snapshot_sha256=digest(safe(root,MODELDIR+'/'+key+'/snapshot.json')))
            finally: encoder.close(); del encoder
        meta=dict(**flags(),new_cv_fits=0,environment=env,profiles=reports,source_sha256=source)
        out=new_run(root,'p097r3smoke'); publish(out,'smoke',meta,[])
        return dict(run=out.relative_to(root).as_posix(),**meta)
    require(smoke_ref is not None,'Verified smoke run required')
    smoke=run_ref(root,smoke_ref,'p097r3smoke'); sm=verify(smoke,'smoke',[]); check_flags(sm)
    require(sm['environment']==env and sm['source_sha256']==source and set(sm['profiles'])==set(MODELS),'Smoke provenance mismatch')
    for key in MODELS:
        require(sm['profiles'][key]['snapshot_sha256']==digest(safe(root,MODELDIR+'/'+key+'/snapshot.json')) and sm['profiles'][key]['selected_batch'] in BATCHES,'Smoke snapshot mismatch')
    rows=train_rows(root); ids=[r['id'] for r in rows]
    out=new_run(root,'p097r3cache'); files=['ids.json']; write(out/'ids.json',ids)
    try:
        for key in MODELS:
            encoder=Encoder(root,key)
            try:
                p=encoder.profile(); reps={}
                for rep,d in REPS.items():
                    print('EXTRACT',key,rep,flush=True); encoder.reset(); start=time.perf_counter(); name=key+'-'+rep+'.npy'; files.append(name)
                    arr=np.lib.format.open_memmap(out/name,mode='w+',dtype=np.float32,shape=(len(rows),d)); batch=p['selected_batch']; stats={k:0 for k in ('tokens','retained_tokens','truncated_records','chunks','oom_retries')}; peak_reserved=peak_allocated=0; min_free=encoder.guard(); min_ram=None; peak_host=None
                    for i in range(0,len(rows),256):
                        a,s=encoder.representation(rows[i:i+256],rep,batch); arr[i:i+len(a)]=a; batch=s['final_batch']
                        for k in stats: stats[k]+=s[k]
                        peak_reserved=max(peak_reserved,encoder.t.cuda.max_memory_reserved()); peak_allocated=max(peak_allocated,encoder.t.cuda.max_memory_allocated())
                        min_free=min(min_free,encoder.guard()); hm=host_memory()
                        if hm['available_ram_bytes'] is not None: min_ram=hm['available_ram_bytes'] if min_ram is None else min(min_ram,hm['available_ram_bytes'])
                        if hm['process_peak_rss_bytes'] is not None: peak_host=hm['process_peak_rss_bytes'] if peak_host is None else max(peak_host,hm['process_peak_rss_bytes'])
                        if i%4096==0: print('ROWS',i+len(a),'/',len(rows),flush=True)
                    arr.flush(); del arr; elapsed=time.perf_counter()-start
                    # Individual real-train text -> embedding latency, not cache lookup.
                    indices=np.linspace(0,len(rows)-1,200,dtype=int)
                    for i in indices[:10]: encoder.representation([rows[i]],rep,1)
                    lat=[]
                    for i in indices:
                        t=time.perf_counter(); encoder.representation([rows[i]],rep,1); lat.append((time.perf_counter()-t)*1000)
                    reps[rep]=dict(**stats,elapsed_seconds=elapsed,records_per_second=len(rows)/elapsed,tokens_per_second=stats['retained_tokens']/elapsed,encoder_single_ms={f'p{x}':float(np.percentile(lat,x)) for x in (50,95,99)},single_n=len(lat),peak_reserved_bytes=max(peak_reserved,encoder.t.cuda.max_memory_reserved()),peak_allocated_bytes=max(peak_allocated,encoder.t.cuda.max_memory_allocated()),final_batch=batch,cache_bytes=(out/name).stat().st_size,min_sampled_free_vram_bytes=min_free,min_sampled_available_ram_bytes=min_ram,process_peak_rss_bytes=peak_host,truncation_unit='field occurrences' if rep=='J02' else 'records')
                reports[key]=dict(profile=p,representations=reps,snapshot_sha256=digest(safe(root,MODELDIR+'/'+key+'/snapshot.json')),model_bytes=sum((safe(root,MODELDIR+'/'+key+'/'+n)).stat().st_size for n in encoder.snapshot['files']))
            finally: encoder.close(); del encoder
        verify_arrays(out,ids)
        meta=dict(**flags(),new_cv_fits=0,smoke_run=smoke_ref,smoke_manifest_sha256=digest(safe(smoke,'manifest.json')),environment=env,encoders=reports,source_sha256=source,rows=len(ids),precision='FP32_TF32_OFF',representation='J01 joined; J02 concatenated L2; normalized chunks token-count weighted; head/tail bounded')
        publish(out,'cache',meta,files)
    except BaseException:
        write(out/'status.json',{'status':'failed'}); raise
    return dict(run=out.relative_to(root).as_posix(),**meta)
