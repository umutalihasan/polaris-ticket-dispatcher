"""R3 immutable contract and shared cache verification; no torch dependency."""
from pathlib import Path
import hashlib
import json
import stat
import os
import re

POLICY='endava-r3-semantic-v1'
MODELS={
    'S01':dict(repo='sentence-transformers/all-MiniLM-L6-v2',revision='1110a243fdf4706b3f48f1d95db1a4f5529b4d41',limit=256,pooling='mean',layers=6),
    'S02':dict(repo='BAAI/bge-small-en-v1.5',revision='5c38ec7c405ec4b44b94cc5a9bb96e735b38267a',limit=512,pooling='cls',layers=12),
}
ENV={'torch':'2.14.0+cu130','numpy':'2.5.5','transformers':'5.24.1','safetensors':'0.8.0','huggingface-hub':'2.5.0'}
TRAIN_PIN='4f493b1f2d95b5420fc14d72b463a2ff3bef3c780adfe812fba89248991357d9'
FOLD_PIN='ca716dfb75823ce1884ffd4d799cd0e744110c8bf307a629aeff4aef497b4715'
R2_PIN='8ce0b65a3533b0309361c95547c006bf109ff882a3d3e780294ce1e1039164da'
R2='runs/p097r2-20261127T054620Z-d2ccfaa6'
PREVIOUS='runs/p097-20261126T162258Z-3c5076b7'
R1='runs/p097r1-20261127T043302Z-98bbbfa4'
MIB=1024**2
VRAM_CAP=5120*MIB
RESERVE=512*MIB
BATCHES=(8,16,32,64,128)
REPS={'J01':384,'J02':768}
REQUIRED={'config.json','model.safetensors','tokenizer_config.json','tokenizer.json','1_Pooling/config.json'}
OPTIONAL={'special_tokens_map.json','vocab.txt','sentence_bert_config.json','modules.json'}
SOURCE_FILES=('src/ml/research_r3_contract.py','src/ml/research_r3_encoder.py','src/ml/research_r3_cv.py','scripts/run_praktikum09_r3_encoder.py','scripts/run_praktikum09_r3_cv.py','scripts/run_praktikum09_r3_preflight.py')

def require(ok,message):
    if not ok: raise ValueError(message)

def safe(root,rel):
    p=Path(root).resolve(strict=True)
    parts=str(rel).split('/')
    require(all(x not in ('','.','..') and ':' not in x and '\\' not in x for x in parts),'Unsafe path')
    for part in parts:
        p=p/part
        if p.exists() or p.is_symlink():
            st=p.lstat(); require(not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400,'Redirected path')
            if p.is_file(): require(st.st_nlink==1,'Hardlink forbidden')
    return p

def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for chunk in iter(lambda:f.read(1024**2),b''): h.update(chunk)
    return h.hexdigest()

def read(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,obj): Path(p).write_text(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+'\n',encoding='utf-8')
def source_hashes(root): return {p:digest(safe(root,p)) for p in SOURCE_FILES}

def publish(out,kind,metadata,files):
    require(not (out/'manifest.json').exists(),'Immutable completed run')
    write(out/'metadata.json',metadata)
    names=set(files)|{'metadata.json'}
    write(out/'status.json',{'status':'completed'})
    write(out/'manifest.tmp',dict(policy=POLICY,kind=kind,status='completed',deployable=False,files={p:digest(safe(out,p)) for p in sorted(names)}))
    os.replace(out/'manifest.tmp',out/'manifest.json')

def verify(out,kind,expected):
    m=read(safe(out,'manifest.json'))
    require(m['policy']==POLICY and m['kind']==kind and m['status']=='completed' and m['deployable'] is False,'Incomplete manifest')
    require(read(safe(out,'status.json'))=={'status':'completed'},'Incomplete status')
    actual={p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()}
    require(set(m['files'])==set(expected)|{'metadata.json'} and actual==set(m['files'])|{'manifest.json','status.json'},'Manifest file set')
    for p,h in m['files'].items(): require(digest(safe(out,p))==h,'Digest mismatch: '+p)
    return read(safe(out,'metadata.json'))

def run_ref(root,ref,prefix):
    require(re.fullmatch(r'runs/'+prefix+r'-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{8}',ref) is not None,'Invalid run reference')
    return safe(root,ref)

def new_run(root,prefix):
    from datetime import datetime,timezone
    from uuid import uuid4
    p=safe(root,'runs/'+prefix+'-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]); p.mkdir(parents=True,exist_ok=False)
    write(p/'status.json',{'status':'running'}); return p

def flags(): return dict(policy=POLICY,train_sha256=TRAIN_PIN,fold_sha256=FOLD_PIN,r2_manifest_sha256=R2_PIN,validation_read=False,final_test_read=False,deployable=False)

def check_flags(meta):
    require(all(meta.get(k)==v for k,v in flags().items()),'Scope/provenance mismatch')

def specs():
    return [dict(id=f'R3-{t}{i:02}',task=t,encoder=e,representation=r,weight='W03',reg='R00',model='M00',norm='N00') for t in ('EC','EU') for i,(e,r) in enumerate(((e,r) for e in MODELS for r in REPS),1)]

def chunk_ranges(n,capacity,max_chunks):
    require(n>=0 and capacity>0 and max_chunks in (1,4),'Invalid chunk contract')
    count=(n+capacity-1)//capacity
    indices=list(range(count)) if count<=max_chunks else ([0] if max_chunks==1 else [0,1,count-2,count-1])
    return [(i*capacity,min(n,(i+1)*capacity)) for i in indices]

def l2(x):
    import numpy as np
    x=np.asarray(x,dtype=np.float32); norm=np.linalg.norm(x,axis=-1,keepdims=True)
    return np.divide(x,norm,out=np.zeros_like(x),where=norm>0)

def verify_arrays(out,ids):
    import numpy as np
    require(read(safe(out,'ids.json'))==list(ids),'Cache ID order mismatch')
    for e in MODELS:
        for r,d in REPS.items():
            a=np.load(safe(out,e+'-'+r+'.npy'),mmap_mode='r',allow_pickle=False)
            require(a.shape==(len(ids),d) and a.dtype==np.float32,'Cache shape/dtype')
            for i in range(0,len(a),512):
                b=a[i:i+512]; norm=np.linalg.norm(b,axis=1)
                require(np.isfinite(b).all() and np.all((norm==0)|np.isclose(norm,1,atol=2e-5)),'Cache invalid vectors')
            del a
