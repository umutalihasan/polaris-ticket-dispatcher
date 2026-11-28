"""D02B: pinned train-only arrays, existing D02A cohorts, no model loading."""
import csv
from importlib import metadata
import os
from pathlib import Path,PurePosixPath
import re
import stat
import sys
import numpy as np
from src.ml import research_r66_d02a_io as base
from src.ml.research_r66_d02a import FLAGS,COUNTERS,COHORTS,cohort,check_scopes,require
from src.ml.research_r66_d02a_io import digest,load,dump,id_hash,data_context

ROOT=Path(__file__).resolve().parents[2]
CONFIG='configs/praktikum09-r66-d02b.json'
LOCK='configs/praktikum09-r66-d02b-source-lock.json'
POLICY='endava-r66-d02b-fixed-cache-representation-audit-v1'
ARRAYS={'runs/p097r3cache-20261127T071944Z-680a154c/S02-J02.npy',
    *[f'runs/p097r66d01fix1-20261128T095434Z-ed2d949f/fold{f}/embeddings.npy' for f in (0,1,2)]}

def safe_name(name):
    if name in ARRAYS: return PurePosixPath(name)
    return base.safe_name(name)

def file_path(name):
    path=ROOT
    for part in safe_name(name).parts:
        path=path/part; info=path.lstat()
        require(not stat.S_ISLNK(info.st_mode) and not getattr(info,'st_file_attributes',0)&0x400,'D02B link/reparse input')
    require(path.is_file() and path.stat().st_nlink==1 and path.resolve().is_relative_to(ROOT),'D02B file identity')
    return path

def configuration():
    c=load(file_path(CONFIG))
    require(c['policy']==POLICY and c['query_labels']==['1','3','12'] and c['ks']==[1,5,10]
        and c['margin_direction_tolerance']==1e-4
        and c['query_policy']=='all_native_rare_inner_rows_no_sampling'
        and c['pool_policy']=='same_inner_train_rows_common_nonzero_group_max_v1'
        and c['completed_fits']==385 and c['unused_nested_inner_fits']==24
        and all(c[k]==0 for k in ('new_fit_budget','new_feature_fit_budget','model_objects_allowed','encoder_forwards_allowed'))
        and c['automatic_retry_or_resume'] is False and all(c[k] is False for k in FLAGS),'D02B fixed zero-fit protocol')
    require(c['acceptance']==dict(category_macro=.72,type_macro=.72,urgency_macro=.72,
        oracle_u0_recall=.8,e2e_u0_recall=.8),'D02B acceptance contract')
    return c

def source_hashes(c):
    result={**c['source_prerequisites'],**load(file_path(LOCK))['files']}; result[LOCK]=digest(file_path(LOCK))
    for n,pin in result.items(): require(digest(file_path(n))==pin,'D02B source mismatch: '+n)
    return result

def audit_guard(inputs,writes):
    allowed={ROOT/n for n in inputs}; data=ROOT/'data'; runs=ROOT/'runs'
    def writable(p): return any(p==v or p.is_relative_to(v) for v in writes)
    def hook(event,args):
        if event=='import' and args:
            require(str(args[0]).split('.')[0] not in ('torch','transformers','sklearn','pandas','scipy','joblib','xgboost','lightgbm'),
                'D02B_ML_MODEL_LIBRARY_IMPORT_BLOCKED')
        if event in ('os.listdir','os.scandir') and args and isinstance(args[0],(str,bytes,os.PathLike)):
            p=Path(os.fsdecode(args[0])).resolve()
            require(not p.is_relative_to(data) and not p.is_relative_to(runs),'D02B_DATA_RUN_ENUMERATION_BLOCKED')
        if event in ('os.mkdir','os.remove','os.rename','os.rmdir','os.link','os.symlink','os.truncate'):
            for value in (args[:2] if event in ('os.rename','os.link','os.symlink') else args[:1]):
                if isinstance(value,(str,bytes,os.PathLike)):
                    require(writable(Path(os.fsdecode(value)).resolve()),'D02B_UNLISTED_MUTATION_BLOCKED')
        if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
            p=Path(os.fsdecode(args[0])).resolve(); flags=args[2] if len(args)>2 and isinstance(args[2],int) else 0
            writing=bool(flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
            if p.is_relative_to(data) or p.is_relative_to(runs):
                require(writable(p) or (not writing and p in allowed),'D02B_UNLISTED_DATA_RUN_ACCESS_BLOCKED')
            if writing: require(writable(p),'D02B_UNLISTED_WRITE_BLOCKED')
        if event.startswith('socket.') or event in ('os.system','subprocess.Popen'):
            raise PermissionError('D02B_EXTERNAL_EXECUTION_BLOCKED')
    sys.addaudithook(hook)

def open_array(name,rows):
    a=np.load(file_path(name),mmap_mode='r',allow_pickle=False)
    require(isinstance(a,np.memmap) and a.shape==(rows,768) and a.dtype==np.float32
        and a.flags.c_contiguous and not a.flags.writeable,'D02B readonly cache shape/dtype/header')
    return a

def preflight(c,emit=True):
    require(sys.version.split()[0]==c['cpu_python'] and Path(sys.executable).resolve()==(ROOT/'.venv/Scripts/python.exe').resolve(),
        'D02B original CPU .venv required')
    require({k:metadata.version(k) for k in c['packages']}==c['packages'],'D02B CPU dependencies changed')
    sources=source_hashes(c)
    for n,pin in c['input_sha256'].items(): require(digest(file_path(n))==pin,'D02B input fingerprint mismatch: '+n)
    for tag,ref in c['references'].items():
        m=load(file_path(ref['run']+'/manifest.json'))
        require(m['status']=='completed' and all(m[k] is False for k in FLAGS if k in m),'D02B reference scope')
        for n,pin in c['input_sha256'].items():
            if n.startswith(ref['run']+'/') and n!=ref['run']+'/manifest.json':
                require(m['files'][n[len(ref['run'])+1:]]==pin,'D02B manifest member mismatch')
    ap=load(file_path(c['references']['D02A']['run']+'/plan.json'))
    require(ap['source_sha256']==c['source_prerequisites'],'D02B D02A source linkage')
    for tag,stem in (('D02A','p097r66d02a'),('D01','p097r66d01fix1')):
        claim=load(file_path('runs/'+stem+'-claim-v1.json')); end=load(file_path('runs/'+stem+'-completion-v1.json'))
        ref=c['references'][tag]
        require(claim['run']==end['run']==ref['run'] and end['manifest_sha256']==ref['manifest_sha256']
            and digest(file_path(ref['run']+'/plan.json'))==claim['plan_sha256'],'D02B claim/seal linkage')
    meta=load(file_path(c['E0']['metadata.json']))
    require(meta['train_sha256']==c['input_sha256'][c['train']] and meta['fold_sha256']==c['input_sha256'][c['frozen_folds']]
        and meta['precision']=='FP32_TF32_OFF' and meta['rows']==33995,'D02B E0 cache provenance')
    for name,rows in [(c['E0']['S02-J02.npy'],33995),*[(s['E1'],s['rows']) for s in c['folds']]]:
        a=open_array(name,rows); a._mmap.close(); del a
    dmanifest=load(file_path(c['references']['D01']['run']+'/manifest.json'))
    for s in c['folds']:
        e=load(file_path(s['extraction'])); encoder=load(file_path(s['encoder']))
        require(e['status']=='completed' and e['fold']==s['fold'] and e['rows']==s['rows'] and e['outer_rows_extracted']==0
            and e['fit_id_sha256']==s['fit_id_sha256'] and e['inner_id_sha256']==s['inner_id_sha256']
            and e['array_sha256']==c['input_sha256'][s['E1']]
            and e['checkpoint_sha256']==encoder['checkpoint_sha256']==dmanifest['files'][f"fold{s['fold']}/checkpoint.safetensors"]
            and e['resources']['representation']=='J02' and e['resources']['precision']=='FP32_TF32_OFF',
            'D02B E1 cache/extraction/checkpoint lineage')
    if emit:
        print(__import__('json').dumps(dict(verified_inputs=len(c['input_sha256']),verified_sources=len(sources),
            readonly_cache_headers_verified=4,cache_values_analyzed=0,files_written=0,**COUNTERS,**FLAGS),indent=2),flush=True)
        print('R66D02B_PREFLIGHT_OK_NO_FIT',flush=True)
    return sources

def query_rows(stream,iv,fold,native,groups,truth):
    reader=csv.DictReader(stream)
    keys={'id','group','outer_fold','native_fold','native_label','D01_HYBRID_vs_C03_MLP',
        'D01_HYBRID_predicted','C03_MLP_predicted'}
    require(reader.fieldnames and keys<=set(reader.fieldnames) and len(set(reader.fieldnames))==len(reader.fieldnames),
        'D02B D02A private case schema')
    result=[]; count=0
    for i,row in zip(iv,reader):
        count+=1
        require(row['id']==i and row['group']==groups[i] and row['native_label']==truth[i]
            and int(row['outer_fold'])==fold and int(row['native_fold'])==native[i] and native[i]!=fold,
            'D02B D02A row/fold/native identity')
        if truth[i] in ('1','3','12'):
            value=row['D01_HYBRID_vs_C03_MLP']
            require(value in COHORTS and value==cohort(truth[i],row['D01_HYBRID_predicted'],row['C03_MLP_predicted']),
                'D02B D02A cohort identity')
            result.append(dict(id=i,native_label=truth[i],group=groups[i],cohort=value))
    require(count==len(iv) and next(reader,None) is None,'D02B private case row coverage')
    return result
