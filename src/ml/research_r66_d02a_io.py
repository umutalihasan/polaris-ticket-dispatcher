"""D02A: точный allowlist inputs; без model/cache imports и broad scans."""
import csv
import hashlib
import json
import os
from pathlib import Path,PurePosixPath
import re
import stat
import sys
from src.ml.research_r66_d02a import FLAGS,COUNTERS,require

ROOT=Path(__file__).resolve().parents[2]
CONFIG='configs/praktikum09-r66-d02a.json'
LOCK='configs/praktikum09-r66-d02a-source-lock.json'
POLICY='endava-r66-d02a-paired-error-audit-v1'

def safe_name(name):
    p=PurePosixPath(name)
    require(p.parts and not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name,
        'D02A unsafe relative path')
    if p.parts[0]=='data': require(name=='data/external/endava-real/prepared/train.csv','D02A closed dataset path')
    if p.parts[0] in ('data','runs'):
        require(not any(re.search(r'(^|[-_.])(validation|final_test|holdout|test)([-_.]|$)',v.lower()) for v in p.parts),
            'D02A closed split path')
    require(p.suffix.lower() not in ('.npy','.npz','.joblib','.safetensors','.pt','.pth'),
        'D02A model/cache input forbidden')
    return p

def file_path(name,root=ROOT):
    path=root
    for part in safe_name(name).parts:
        path=path/part; s=path.lstat()
        require(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400,'D02A link/reparse input')
    require(path.is_file() and path.stat().st_nlink==1 and path.resolve().is_relative_to(root.resolve()),'D02A input identity')
    return path

def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def load(path):
    require(path.stat().st_size<=4*1024**2,'D02A JSON input limit')
    return json.loads(path.read_text(encoding='utf-8-sig'))

def dump(path,value):
    with path.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(value,f,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False); f.write('\n')

def id_hash(ids):
    return hashlib.sha256(json.dumps(ids,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()

def configuration():
    c=load(file_path(CONFIG))
    require(c['policy']==POLICY and c['completed_fits']==385 and c['unused_nested_inner_fits']==24
        and all(c[k]==0 for k in ('new_fit_budget','new_feature_fit_budget','encoder_forwards_allowed','model_objects_allowed'))
        and c['automatic_retry_or_resume'] is False,'D02A zero-fit contract')
    require(all(c[k] is False for k in FLAGS),'D02A isolation flags')
    require(c['acceptance']==dict(category_macro=.72,type_macro=.72,urgency_macro=.72,
        oracle_u0_recall=.8,e2e_u0_recall=.8),'D02A acceptance contract changed')
    return c

def source_hashes(c):
    result={**c['source_prerequisites'],**load(file_path(LOCK))['files']}
    result[LOCK]=digest(file_path(LOCK))
    for n,pin in result.items(): require(digest(file_path(n))==pin,'D02A source hash mismatch: '+n)
    return result

def audit_guard(inputs,writes):
    allowed={ROOT/n for n in inputs}
    data=ROOT/'data'; runs=ROOT/'runs'
    def writable(p): return any(p==v or p.is_relative_to(v) for v in writes)
    def hook(event,args):
        if event=='import' and args:
            require(str(args[0]).split('.')[0] not in ('torch','transformers','sklearn','numpy','pandas','scipy','joblib','xgboost','lightgbm'),
                'D02A_ML_LIBRARY_IMPORT_BLOCKED')
        if event in ('os.listdir','os.scandir') and args and isinstance(args[0],(str,bytes,os.PathLike)):
            p=Path(os.fsdecode(args[0])).resolve()
            require(not p.is_relative_to(data) and not p.is_relative_to(runs),'D02A_DATA_RUN_ENUMERATION_BLOCKED')
        if event in ('os.mkdir','os.remove','os.rename','os.rmdir','os.link','os.symlink','os.truncate'):
            for value in (args[:2] if event in ('os.rename','os.link','os.symlink') else args[:1]):
                if isinstance(value,(str,bytes,os.PathLike)):
                    require(writable(Path(os.fsdecode(value)).resolve()),'D02A_UNLISTED_MUTATION_BLOCKED')
        if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
            p=Path(os.fsdecode(args[0])).resolve(); flags=args[2] if len(args)>2 and isinstance(args[2],int) else 0
            writing=bool(flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
            if p.is_relative_to(data) or p.is_relative_to(runs):
                require(writable(p) or (not writing and p in allowed),'D02A_UNLISTED_DATA_RUN_ACCESS_BLOCKED')
            if writing: require(writable(p),'D02A_UNLISTED_WRITE_BLOCKED')
        if event.startswith('socket.') or event in ('os.system','subprocess.Popen'):
            raise PermissionError('D02A_EXTERNAL_EXECUTION_BLOCKED')
    sys.addaudithook(hook)

def preflight(c,emit=True):
    require(sys.version.split()[0]==c['cpu_python'] and Path(sys.executable).resolve()==(ROOT/'.venv/Scripts/python.exe').resolve(),
        'D02A use original CPU .venv')
    sources=source_hashes(c)
    for n,pin in c['input_sha256'].items(): require(digest(file_path(n))==pin,'D02A input fingerprint mismatch: '+n)
    for tag,record in c['references'].items():
        ref=record['run']; manifest=load(file_path(ref+'/manifest.json'))
        require(manifest['status']=='completed' and all(manifest[k] is False for k in FLAGS),'D02A historical status/scope')
        for name,pin in c['input_sha256'].items():
            if name.startswith(ref+'/') and name!=ref+'/manifest.json':
                require(manifest['files'][name[len(ref)+1:]]==pin,'D02A input not linked to sealed manifest')
    claim=load(file_path(c['D01_claim'])); completion=load(file_path(c['D01_completion']))
    ref=c['references']['D01']; old_plan=load(file_path(ref['run']+'/plan.json'))
    require(claim['run']==completion['run']==ref['run'] and completion['manifest_sha256']==ref['manifest_sha256']
        and digest(file_path(ref['run']+'/plan.json'))==claim['plan_sha256'],'D02A D01 claim/seal linkage')
    require(old_plan['sources']==c['source_prerequisites'],'D02A D01 historical source identity')
    report=load(file_path(ref['run']+'/report.json'))
    require(report['cumulative_completed_97_fits']==385 and report['new_completed_fits']==6
        and report['unused_nested_inner_fits']==24,'D02A completed accounting mismatch')
    if emit:
        print(json.dumps(dict(verified_inputs=len(c['input_sha256']),verified_sources=len(sources),
            prediction_rows_read=0,files_written=0,**COUNTERS,**FLAGS),indent=2),flush=True)
        print('R66D02A_PREFLIGHT_OK_NO_FIT',flush=True)
    return sources

def data_context(c):
    csv.field_size_limit(8*1024**2)
    truth={}
    with file_path(c['train']).open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f); require('id' in reader.fieldnames and 'category' in reader.fieldnames,'D02A native train schema')
        for row in reader:
            i=row['id']; require(i and i not in truth,'D02A duplicate train ID'); truth[i]=row['category']
    require(len(truth)==c['train_rows'],'D02A immutable train row count')
    native={}; groups={}
    with file_path(c['frozen_folds']).open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f); header=reader.fieldnames
        def col(names):
            found=[v for v in names if v in header]; require(len(found)==1,'D02A frozen fold schema'); return found[0]
        ik=col(('id','row_id','ticket_id')); fk=col(('fold','fold_id','outer_fold'))
        gk=col(('group','group_id','group_key','group_hash','group_sha256','group_fingerprint','group_sha','group_digest','text_group'))
        for row in reader:
            i=row[ik]; require(i not in native and int(row[fk]) in (0,1,2) and row[gk],'D02A frozen fold identity')
            native[i]=int(row[fk]); groups[i]=row[gk]
    require(set(native)==set(truth),'D02A train/frozen ID coverage')
    return truth,native,groups
