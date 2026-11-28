"""Только явные train/run пути. Восстановление проверенного D00 без stdin."""
import ast
import csv
import hashlib
import json
import os
from pathlib import Path,PurePosixPath
import re
import stat
import sys
import numpy as np
from src.ml.research_r66_d01 import POLICY,CLASSES,FLAGS,require,probabilities

ROOT=Path(__file__).resolve().parents[2]
CONFIG='configs/praktikum09-r66-d01-fix1.json'
LOCK='configs/praktikum09-r66-d01-fix1-source-lock.json'
TRAIN='data/external/endava-real/prepared/train.csv'
FOLDS='runs/p097-20261126T130859Z-31a840f3/endava-native-v1-folds.csv'
MODEL=ROOT/'runs/p097r3-models/S02'

def file_path(name,root=ROOT):
    rel=PurePosixPath(name)
    require(not rel.is_absolute() and rel.parts and '..' not in rel.parts
            and '\\' not in name and ':' not in name,'Unsafe relative input')
    if rel.parts[0] in ('data','runs'):
        require(not any(re.search(r'(^|[-_.])(validation|final_test|holdout|test)([-_.]|$)',p.lower()) for p in rel.parts),'Closed split path')
    path=root
    for part in rel.parts:
        path=path/part; info=path.lstat()
        require(not stat.S_ISLNK(info.st_mode) and not getattr(info,'st_file_attributes',0)&0x400,
                'Link/reparse input rejected')
    require(path.is_file() and path.stat().st_nlink==1 and path.resolve().is_relative_to(root.resolve()),
            'Input file identity')
    return path

def digest(path):
    with Path(path).open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()

def checked(name,pin,inventory=None):
    path=file_path(name); require(digest(path)==pin,'Hash mismatch: '+name)
    if inventory is not None:
        require(name not in inventory or inventory[name]==pin,'Conflicting input pins')
        inventory[name]=pin
    return path

def load(path): return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def dump(path,value):
    with Path(path).open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False); stream.write('\n')

def append(path,value):
    with Path(path).open('a',encoding='utf-8',newline='\n') as stream:
        stream.write(json.dumps(value,sort_keys=True,allow_nan=False)+'\n')

def id_hash(ids):
    return hashlib.sha256(json.dumps(ids,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()

def configuration():
    c=load(file_path(CONFIG))
    from src.ml.research_r66_d01_fix1_runtime import same_protocol
    same_protocol(load(file_path('configs/praktikum09-r66-d01.json')),c)
    require(c['policy']==POLICY and c['proposed_fit_budget']=={'encoder':3,'hybrid':3,'total':6}
        and c['starting_completed_fits']==379 and c['unused_nested_inner_fits']==24
        and c['outer_scoring'] is False and c['outer_refits']==0
        and c['new_optimizer_smoke_steps']==0 and c['automatic_retry_or_resume'] is False,
        'D01 budget/isolation contract')
    require(all(c[k] is False for k in FLAGS),'D01 closed flags')
    require(c['acceptance']==dict(category_macro=.72,type_macro=.72,urgency_macro=.72,
        oracle_u0_recall=.8,e2e_u0_recall=.8),'Acceptance targets changed')
    return c

def source_hashes(c):
    lock=load(file_path(LOCK)); out={}
    for name,pin in {**c['legacy_prerequisites'],**lock['files']}.items(): checked(name,pin,out)
    out[LOCK]=digest(file_path(LOCK))
    return out

def audit_guard(writes,allow_train,scratch=(),inventory_roots=()):
    data=ROOT/'data'; runs=ROOT/'runs'; train=ROOT/TRAIN
    def writable(path):
        return any(path==p or path.is_relative_to(p) for p in writes)
    def hook(event,args):
        if event in ('os.listdir','os.scandir') and args and isinstance(args[0],(str,bytes,os.PathLike)):
            p=Path(os.fsdecode(args[0])).resolve()
            if p.is_relative_to(data) or (p.is_relative_to(runs) and not p.is_relative_to(MODEL)
                and not any(p==s or p.is_relative_to(s) for s in scratch) and p not in inventory_roots):
                raise PermissionError('D01_DATA_RUN_ENUMERATION_BLOCKED')
        if event in ('os.remove','os.rename','os.rmdir','os.mkdir','os.link','os.symlink','os.truncate'):
            paths=args[:2] if event in ('os.rename','os.link','os.symlink') else args[:1]
            for value in paths:
                if isinstance(value,(str,bytes,os.PathLike)):
                    require(writable(Path(os.fsdecode(value)).resolve()),'D01_UNLISTED_MUTATION_BLOCKED')
        if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
            p=Path(os.fsdecode(args[0])).resolve()
            flags=args[2] if len(args)>2 and isinstance(args[2],int) else 0
            writing=bool(flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
            if p.is_relative_to(data): require(p==train and not writing and allow_train,'D01_DATA_ACCESS_BLOCKED')
            if p.is_relative_to(runs):
                require(not any(re.search(r'(^|[-_.])(validation|final_test|holdout|test)([-_.]|$)',v.lower()) for v in p.relative_to(runs).parts),'D01_CLOSED_RUN_INPUT_BLOCKED')
            if writing: require(writable(p),'D01_UNLISTED_WRITE_BLOCKED')
        if event.startswith('socket.') or event=='os.system': raise PermissionError('D01_EXTERNAL_OPERATION_BLOCKED')
    sys.addaudithook(hook)

def history_member(c,tag,name,inventory=None):
    rec=c['reference_runs'][tag]
    m=load(checked(rec['run']+'/manifest.json',rec['manifest_sha256'],inventory))
    require(m['status']=='completed' and all(m[k] is False for k in FLAGS),'Historical manifest scope')
    return checked(rec['run']+'/'+name,m['files'][name],inventory)

def prepare(c):
    require(sys.version.split()[0]==c['cpu_python'] and Path(sys.executable).resolve()==(ROOT/'.venv/Scripts/python.exe').resolve(),'Use original CPU .venv')
    from importlib import metadata
    require({k:metadata.version(k) for k in c['cpu_packages']}==c['cpu_packages'],'CPU dependency mismatch')
    inputs=source_hashes(c); captured=[]; summary={}
    raw=checked('src/ml/research_r66_d01_d00_source.txt',c['d00_source_sha256'],inputs).read_bytes().decode('utf-8-sig')
    tree=ast.parse(raw); body=[]; hooks=entries=0
    for node in tree.body:
        hook=(isinstance(node,ast.Expr) and isinstance(node.value,ast.Call)
            and isinstance(node.value.func,ast.Attribute) and isinstance(node.value.func.value,ast.Name)
            and node.value.func.value.id=='sys' and node.value.func.attr=='addaudithook')
        if hook: hooks+=1; continue
        if isinstance(node,ast.Try) and any(isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=='main' for x in ast.walk(node)):
            entries+=1; continue
        body.append(node)
    require((hooks,entries)==(1,1),'D00 entrypoint structure mismatch'); tree.body=body
    class Capture(ast.NodeTransformer):
        count=0
        def visit_FunctionDef(self,node):
            if node.name!='fold_plan': return node
            out=[]
            for statement in node.body:
                if isinstance(statement,ast.Return) and isinstance(statement.value,ast.Name) and statement.value.id=='report':
                    out.append(ast.Expr(ast.Call(ast.Name('_capture',ast.Load()),[ast.Name(n,ast.Load()) for n in ('tr','iv','steps','auxiliary','report')],[]))); self.count+=1
                out.append(statement)
            node.body=out; return node
    transformer=Capture(); tree=transformer.visit(tree); require(transformer.count==1,'D00 capture point')
    def capture(tr,iv,steps,auxiliary,report):
        captured.append(dict(train_ids=list(tr),inner_ids=list(iv),steps=steps.copy(),auxiliary=auxiliary.copy(),report=report))
    def emit(tag,value):
        if tag=='R66D00_PLAN_SUMMARY': summary.update(value)
        elif tag=='R66D00_FOLD_PLAN': print('D01_PAYLOAD_REPLAY',value['fold'],value['aux_indices_sha256'],flush=True)
    ns={'__name__':'_d01_replay','D00_SOURCE':raw,'_capture':capture}
    exec(compile(ast.fix_missing_locations(tree),'<D01-D00-replay>','exec'),ns)
    ns['emit']=emit
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1): ns['main']()
    require(summary['sampling_plan_sha256']==c['d00_plan_sha256'] and summary['all_exposure_gates_pass'] is True and len(captured)==3,'D00 replay fingerprint mismatch')
    for name,(_,pin) in ns['CHECKED'].items(): inputs[name]=pin
    for f,item in enumerate(captured):
        require(item['report']['fold']==f,'D00 fold order')
        for key,value in c['folds'][f].items(): require(item['report'][key]==value,'D00 expected field mismatch: '+key)
        prefix=f'fold{f}/'
        feature=load(history_member(c,'C02',prefix+'features.json',inputs))
        history_member(c,'C02',prefix+'features.joblib',inputs)
        require(feature['fit_ids_sha256']==id_hash(item['train_ids']) and feature['inner_ids_sha256']==id_hash(item['inner_ids']),'Sparse feature scope')
        item['feature']=feature
    for name in ('loss','update'):
        checked('src/ml/research_r66_d01_'+name+'_source.txt',c['loss_core_sha256' if name=='loss' else 'update_source_sha256'],inputs)
    snap=load(checked(c['snapshot']['path'],c['snapshot']['sha256'],inputs))
    require(snap['model']['repo']=='BAAI/bge-small-en-v1.5' and snap['model']['revision']=='5c38ec7c405ec4b44b94cc5a9bb96e735b38267a','S02 identity')
    base=c['snapshot']['path'].rsplit('/',1)[0]
    for name,pin in snap['files'].items(): checked(base+'/'+name,pin,inputs)
    br1=load(history_member(c,'BR1','plan.json',inputs))
    reference=load(history_member(c,'C03','report.json',inputs))
    require(reference['cumulative_completed_97_fits']==379 and reference['unused_nested_inner_fits']==24,'C03 accounting')
    return dict(folds=captured,inputs=inputs,br1=br1,reference=reference,summary=summary)

def run_path(ref):
    require(isinstance(ref,str) and re.fullmatch(r'runs/p097r66d01fix1-\d{8}T\d{6}Z-[a-f0-9]{8}',ref),'Unexpected D01 run reference')
    path=ROOT
    for part in PurePosixPath(ref).parts:
        path=path/part; info=path.lstat()
        require(stat.S_ISDIR(info.st_mode) and not stat.S_ISLNK(info.st_mode) and not getattr(info,'st_file_attributes',0)&0x400,'Unsafe run directory')
    return path

def context(ref,fold,stage):
    c=configuration(); claim=load(file_path(c['claim'])); run=run_path(ref)
    require(claim['run']==ref and claim['policy']==POLICY and not (run/'manifest.json').exists(),'Worker claim/seal')
    plan=load(checked(ref+'/plan.json',claim['plan_sha256']))
    require(plan['sources']==source_hashes(c),'Worker source mismatch')
    for name,pin in plan['inputs'].items(): checked(name,pin)
    require(fold in (0,1,2) and stage in ('encoder','extraction','hybrid'),'Worker stage scope')
    dest=run/f'fold{fold}'; ticket=load(file_path(f'{ref}/fold{fold}/{stage}-ticket.json'))
    require(ticket['stage']==stage and ticket['fold']==fold and ticket['plan_sha256']==claim['plan_sha256'],'Worker ticket')
    expected_attempt=2*fold+(1 if stage=='encoder' else 2) if stage!='extraction' else None
    require(ticket['fit_attempt']==expected_attempt,'Worker fit attempt ledger')
    require(not (dest/(stage+'-started.json')).exists(),'Stage already started; no retry')
    if stage=='encoder' and fold>0:
        require(load(file_path(f'{ref}/fold{fold-1}/hybrid-result.json'))['status']=='completed','Previous fold incomplete')
    if stage in ('extraction','hybrid'):
        prerequisite='encoder' if stage=='extraction' else 'extraction'
        require(load(file_path(f'{ref}/fold{fold}/{prerequisite}-result.json'))['status']=='completed','Prerequisite stage incomplete')
    scope=load(checked(f'{ref}/fold{fold}/scope.json',plan['folds'][fold]['scope_sha256']))
    tr,iv=scope['train_ids'],scope['inner_ids']
    require(id_hash(tr)==c['folds'][fold]['fit_id_sha256'] and id_hash(iv)==c['folds'][fold]['inner_id_sha256'] and not set(tr)&set(iv),'Worker immutable scopes')
    rows={}; wanted=set(tr)|set(iv)
    with file_path(TRAIN).open(encoding='utf-8-sig',newline='') as stream:
        for row in csv.DictReader(stream):
            if row['id'] in wanted:
                require(row['id'] not in rows,'Duplicate scoped train ID'); rows[row['id']]=row
    require(set(rows)==wanted,'Worker scoped row coverage')
    native={}; groups={}
    with file_path(FOLDS).open(encoding='utf-8-sig',newline='') as stream:
        reader=csv.DictReader(stream); h=reader.fieldnames
        def col(names):
            found=[n for n in names if n in h]; require(len(found)==1,'Frozen fold column'); return found[0]
        ik=col(('id','row_id','ticket_id')); fk=col(('fold','fold_id','outer_fold'))
        gk=col(('group','group_id','group_key','group_hash','group_sha256','group_fingerprint','group_sha','group_digest','text_group'))
        for row in reader:
            if row[ik] in wanted: native[row[ik]]=int(row[fk]); groups[row[ik]]=row[gk]
    require(all(native[i]!=fold for i in wanted) and not {groups[i] for i in tr}&{groups[i] for i in iv},'Worker group/native-fold leakage')
    with np.load(checked(f'{ref}/fold{fold}/auxiliary.npz',plan['folds'][fold]['auxiliary_sha256']),allow_pickle=False) as archive:
        require(set(archive.files)=={'steps','indices'},'Aux payload inventory'); aux={k:archive[k] for k in archive.files}
    from src.ml.research_r66_balanced import array_hash
    require(array_hash(aux['steps'])==c['folds'][fold]['aux_steps_sha256'] and array_hash(aux['indices'])==c['folds'][fold]['aux_indices_sha256'],'Aux array fingerprints')
    with np.load(file_path(c['reference_runs']['BR1']['run']+f'/fold{fold}/sampler.npz'),allow_pickle=False) as archive:
        ce={k:archive[k] for k in archive.files}
    require({k:array_hash(v) for k,v in ce.items()}==c['folds'][fold]['historical_CE_array_sha256'],'CE payload fingerprints')
    feature=load(file_path(c['reference_runs']['C02']['run']+f'/fold{fold}/features.json'))
    require(np.allclose([feature['weights'][rows[i]['category']] for i in tr],ce['base_weights'],rtol=1e-12,atol=1e-12),'Natural W03 mismatch')
    return dict(c=c,run=run,dest=dest,plan=plan,tr=tr,iv=iv,rows=rows,native=native,groups=groups,aux=aux,ce=ce,feature=feature)

def predictions(path,ids,fold,native,scores):
    a=probabilities(scores,len(ids)); require(all(native[i]!=fold for i in ids),'Prediction scope')
    with Path(path).open('x',encoding='utf-8',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(['id','outer_fold','native_fold','scope','predicted','confidence','score_semantics',*['score_'+c for c in CLASSES]])
        for i,p in zip(ids,a): writer.writerow([i,fold,native[i],'inner_holdout',CLASSES[int(p.argmax())],float(p.max()),'raw_probability',*map(float,p)])
