"""FIX1: локальный scratch и проверка нулевого failed attempt. Без ML imports."""
import json
import os
from pathlib import Path
import re
import stat
import tempfile

REVISION='r66d01-fix1-scoped-temp-v1'
STAGES=('preflight','encoder','extraction','hybrid')
PROTOCOL_EXCEPTIONS={'claim','completion','legacy_prerequisites','runtime_fix','recovery_parent'}

def require(ok,message):
    if not ok: raise ValueError(message)

def same_protocol(original,current):
    require({k:v for k,v in original.items() if k not in PROTOCOL_EXCEPTIONS}==
        {k:v for k,v in current.items() if k not in PROTOCOL_EXCEPTIONS},'FIX1 changed experimental protocol')
    require(current['runtime_fix']==REVISION,'Unknown runtime revision')

def scratch_path(dest,stage):
    require(stage in STAGES and Path(dest).is_absolute(),'FIX1 scratch stage/destination')
    return Path(dest)/'_runtime'/stage

def environment_map(scratch):
    p=Path(scratch).resolve()
    return dict(TMP=str(p/'tmp'),TEMP=str(p/'tmp'),TMPDIR=str(p/'tmp'),
        TORCHINDUCTOR_CACHE_DIR=str(p/'inductor'),TRITON_CACHE_DIR=str(p/'triton'),
        TORCH_EXTENSIONS_DIR=str(p/'extensions'),XDG_CACHE_HOME=str(p/'xdg'))

def no_links(path):
    path=Path(path)
    for part in (path,*path.parents):
        if part.exists() or part.is_symlink():
            info=part.lstat()
            require(not stat.S_ISLNK(info.st_mode) and not getattr(info,'st_file_attributes',0)&0x400,
                'FIX1 scratch link/reparse rejected')
    return path

def activate_scratch(dest,stage):
    no_links(dest); p=scratch_path(dest,stage); no_links(p)
    p.parent.mkdir(exist_ok=True)
    p.mkdir(exist_ok=False)
    mapping=environment_map(p)
    for value in sorted(set(mapping.values())): Path(value).mkdir(exist_ok=False)
    os.environ.update(mapping)
    # Avoid Python's fallback search/probe outside the private worker scope.
    tempfile.tempdir=mapping['TMP']
    require(Path(tempfile.gettempdir()).resolve()==(p/'tmp').resolve(),'FIX1 tempfile routing failed')
    print('R66D01FIX1_RUNTIME_SCOPED',stage,flush=True)
    return p

def parent_inventory(c,root):
    parent=c['recovery_parent']['run']
    return [root/parent,*[root/parent/f'fold{f}' for f in (0,1,2)]]

def inventory_matches(root,parent,files):
    expected=set(files)
    require(set(p.name for p in (root/parent).iterdir())=={'plan.json','failure.json','fold0','fold1','fold2'},
        'FIX1 failed parent root changed')
    for f in (0,1,2):
        wanted={n.rsplit('/',1)[1] for n in expected if n.startswith(parent+f'/fold{f}/')}
        require(set(p.name for p in (root/parent/f'fold{f}').iterdir())==wanted,
            'FIX1 unexpected parent stage/epoch artifact')

def zero_fit_failure(failure,started,log):
    require(failure['status']=='failed_preserved_no_retry' and failure['accepted_completed_fits']==0
        and failure['attempts']==[dict(stage='encoder',fold=0)] and failure['error_type']=='ValueError',
        'FIX1 failed parent accounting')
    require(started['fold']==0 and started['optimizer_steps']==0,'FIX1 parent start counter')
    require("m=Model(ROOT,'S02',10,(8,4,False),90400+f); opt=None" in log
        and 'tempfile.py' in log and 'modeling_bert.py' in log and 'torch\\_dynamo\\package.py' in log
        and log.rstrip().endswith('ValueError: D01_UNLISTED_WRITE_BLOCKED')
        and not any(x in log for x in ('R66D01_STEP','R66D01_EPOCH','R66D01_FOLD_COMPLETE')),
        'FIX1 parent failure is not the known pre-optimizer import failure')

def validate_parent(c):
    from src.ml.research_r66_d01_fix1_io import ROOT,checked,load,file_path
    original=load(file_path('configs/praktikum09-r66-d01.json'))
    same_protocol(original,c)
    p=c['recovery_parent']; ref=p['run']
    require(p['accepted_completed_fits']==0 and p['remaining_original_fit_budget']==6,
        'FIX1 remaining budget mismatch')
    require(not (ROOT/p['completion']).exists() and not (ROOT/ref/'manifest.json').exists(),
        'FIX1 parent completed; do not repeat')
    for name,pin in p['files'].items(): checked(name,pin)
    inventory_matches(ROOT,ref,p['files'])
    claim=load(file_path(p['claim'])); plan=load(checked(ref+'/plan.json',p['expected_plan_sha256']))
    require(claim['run']==ref and claim['plan_sha256']==p['expected_plan_sha256']
        and plan['run']==ref and plan['configuration']==original
        and plan['sources']==c['legacy_prerequisites'],'FIX1 parent claim/plan/source identity')
    failure=load(file_path(ref+'/failure.json')); started=load(file_path(ref+'/fold0/encoder-started.json'))
    log=file_path(ref+'/fold0/encoder-worker.log').read_text(encoding='utf-8')
    zero_fit_failure(failure,started,log)
    flags=('validation_read','final_test_read','freeze_authorized','deployable')
    require(all(v[k] is False for v in (claim,plan,failure,started) for k in flags),'FIX1 parent isolation flags')
    return dict(parent_run=ref,parent_plan_sha256=p['expected_plan_sha256'],parent_accepted_completed_fits=0,
        parent_optimizer_creation_reached=False,parent_training_not_started=True,
        verification_basis='pinned_traceback_and_source_call_order_plus_exact_parent_inventory',
        runtime_optimizer_instrumentation_available=False,old_claim_deleted=False,old_artifacts_modified=False,
        remaining_original_fit_budget=6,completed_fits_before_recovery=379,unused_nested_inner_fits=24)

def import_probe(c):
    from src.ml.research_r66_d01_fix1_gpu import environment
    info=environment(c)
    # Exercise the exact import chain that failed, without model/optimizer instances.
    from transformers.models.bert.modeling_bert import BertModel
    from torch.optim import AdamW
    from torch._inductor.runtime.cache_dir_utils import cache_dir
    p=Path(cache_dir()).resolve()
    require(p==Path(os.environ['TORCHINDUCTOR_CACHE_DIR']).resolve(),'FIX1 inductor routing failed')
    with tempfile.TemporaryFile(mode='w+b') as stream:
        stream.write(b'polaris-d01-fix1-temp-probe'); stream.seek(0)
        require(stream.read()==b'polaris-d01-fix1-temp-probe','FIX1 temporary I/O probe')
    info.update(runtime_fix=REVISION,bert_import_verified=True,adamw_import_verified=True,
        scoped_temp_IO_verified=True,pretrained_model_objects_created=0,optimizer_objects_created=0,
        temporary_probe_writes=True,new_fits=0)
    return info
