"""Точные source/train allowlists и sealed receipts; без ML import в parent."""
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import stat
import sys
from src.ml.polaris_artifact_contract import (POLICY,SPECS,FLAGS,OUTPUTS,require,safe_name,
    candidate_id,validate_configuration,check_run)

ROOT=Path(__file__).resolve().parents[2]
CONFIG='configs/praktikum09-polaris-artifacts.json'
LOCK='configs/praktikum09-polaris-artifacts-source-lock.json'

def path(name,exists=True):
    p=ROOT
    for part in safe_name(name).parts:
        p=p/part
        if p.exists() or p.is_symlink():
            s=p.lstat()
            require(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400,'P09 artifact link/reparse path')
    require(p.resolve().is_relative_to(ROOT),'P09 artifact path escapes repo')
    if exists: require(p.is_file() and p.stat().st_nlink==1,'P09 artifact missing/hardlinked file: '+name)
    return p

def digest(p):
    with p.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()

def load(p):
    require(p.stat().st_size<=8*1024**2,'P09 artifact metadata size cap')
    return json.loads(p.read_text(encoding='utf-8-sig'))

def dump(p,value):
    with p.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False); stream.write('\n')

def configuration(): return validate_configuration(load(path(CONFIG)))

def sources(c):
    result={**c['source_prerequisites'],**load(path(LOCK))['files']}; result[LOCK]=digest(path(LOCK))
    for name,pin in result.items(): require(digest(path(name))==pin,'P09 artifact source mismatch: '+name)
    return result

def environment(c):
    require(Path.cwd().resolve()==ROOT and sys.version.split()[0]==c['cpu_python']
        and Path(sys.executable).resolve()==(ROOT/'.venv/Scripts/python.exe').resolve(),
        'P09 artifact original CPU .venv and root required')
    require({k:metadata.version(k) for k in c['packages']}==c['packages'],'P09 artifact CPU package drift')

def preflight(c,emit=True):
    environment(c); ss=sources(c)
    for name,pin in c['input_sha256'].items(): require(digest(path(name))==pin,'P09 artifact input mismatch: '+name)
    for ref,pin in c['manifests'].items():
        m=load(path(ref+'/manifest.json'))
        require(digest(path(ref+'/manifest.json'))==pin and m['status']=='completed','P09 artifact historical manifest')
        for name,pin2 in c['input_sha256'].items():
            if name.startswith(ref+'/') and name!=ref+'/manifest.json':
                require(m['files'][name[len(ref)+1:]]==pin2,'P09 artifact manifest member mismatch')
    registry=load(path(c['registry']))
    for task,spec in SPECS.items():
        r=next((v for v in registry if v['id']==candidate_id(spec)),None)
        require(r is not None and r['spec']==spec and r['metrics']==c['historical_OOF'][task]
            and r['metrics']['n']==c['train_rows'],'P09 artifact candidate historical linkage')
    if emit:
        print(json.dumps(dict(verified_inputs=len(c['input_sha256']),verified_sources=len(ss),
            authorized_full_train_fits=2,new_fits=0,model_objects_loaded=0,train_values_analyzed=0,
            files_written=0,completed_fits=385,unused_nested_inner_fits=24,**FLAGS),indent=2),flush=True)
        print('P09_ARTIFACT_PREFLIGHT_OK_NO_FIT',flush=True)
    return ss

def child_event_allowed(args,commands):
    if len(args)<3 or not isinstance(args[0],(str,bytes,os.PathLike)) or args[2] is None: return False
    actual=tuple(args[1]) if isinstance(args[1],(list,tuple)) else args[1]
    return actual in commands and Path(os.fsdecode(args[0])).resolve()==(ROOT/'.venv/Scripts/python.exe').resolve() \
        and Path(args[2]).resolve()==ROOT

def guard(inputs,writes,commands,scratch=()):
    allowed={ROOT/n for n in inputs}; data=ROOT/'data'; runs=ROOT/'runs'
    def writable(p): return any(p==v or p.is_relative_to(v) for v in writes)
    def hook(event,args):
        if event=='import' and args:
            require(str(args[0]).split('.')[0] not in ('torch','transformers','xgboost','lightgbm'),
                'P09_ARTIFACT_ENCODER_LIBRARY_BLOCKED')
        if event in ('os.listdir','os.scandir') and args and isinstance(args[0],(str,bytes,os.PathLike)):
            p=Path(os.fsdecode(args[0])).resolve()
            require((not p.is_relative_to(data) and not p.is_relative_to(runs))
                or any(p==s or p.is_relative_to(s) for s in scratch),'P09_ARTIFACT_DATA_RUN_ENUMERATION_BLOCKED')
        if event in ('os.mkdir','os.remove','os.rename','os.rmdir','os.link','os.symlink','os.truncate'):
            for item in (args[:2] if event in ('os.rename','os.link','os.symlink') else args[:1]):
                if isinstance(item,(str,bytes,os.PathLike)):
                    require(writable(Path(os.fsdecode(item)).resolve()),'P09_ARTIFACT_UNLISTED_MUTATION_BLOCKED')
        if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
            p=Path(os.fsdecode(args[0])).resolve(); flags=args[2] if len(args)>2 and isinstance(args[2],int) else 0
            writing=bool(flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
            if p.is_relative_to(data) or p.is_relative_to(runs):
                require(writable(p) or (not writing and p in allowed),'P09_ARTIFACT_UNLISTED_DATA_RUN_ACCESS_BLOCKED')
            if writing: require(writable(p),'P09_ARTIFACT_UNLISTED_WRITE_BLOCKED')
        if event=='subprocess.Popen':
            require(child_event_allowed(args,commands),'P09_ARTIFACT_UNAPPROVED_SUBPROCESS_BLOCKED')
        if event.startswith('socket.') or event=='os.system': raise PermissionError('P09_ARTIFACT_NETWORK_OR_SHELL_BLOCKED')
    sys.addaudithook(hook)

def allowed_inputs(c):
    return {*c['input_sha256'],*c['source_prerequisites'],*load(path(LOCK))['files'],LOCK,CONFIG,c['claim'],c['completion']}

def export_target(value):
    p=Path(value).resolve()
    require(not p.is_relative_to(ROOT/'data') and not p.is_relative_to(ROOT/'runs'),
        'P09 artifact export may not target data/runs')
    require(p.suffix.lower()=='.zip' and p.parent.is_dir() and not p.exists(),'P09 artifact new export ZIP required')
    return p

def run_inputs(ref):
    check_run(ref); return {ref+'/'+n for n in OUTPUTS|{'manifest.json','failure.json'}}
