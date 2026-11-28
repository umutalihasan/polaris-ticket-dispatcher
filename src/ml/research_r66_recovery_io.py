"""Additive recovery scope. Frozen B v1 modules and failed run are immutable inputs."""
from copy import deepcopy
from pathlib import Path
import re
import stat

from src.ml import research_r66_balanced_io as b1
from src.ml.research_r66_balanced import FLAGS,CLASSES,check_payload,array_hash
from src.ml.research_r6_preflight import require,safe,verified,digest,load

ROOT=b1.ROOT
POLICY='endava-r66-b-s5a-icw03-recovery1-v1'
CONFIG='configs/praktikum09-r66-recovery.json'
PROPOSAL='configs/praktikum09-r66-b-recovery-proposal.json'
PROPOSAL_PIN='a750b6f5b1da6c0dc26478f5d12fdc4de68902ed8a590dfaad53b9d6ade9e1bc'
PARENT='runs/p097r66b-20261127T185843Z-d7271bd9'
PARENT_PLAN_PIN='881d5285f8f831a745c0dc9812bac64d5d1e35e06aec4519dca029b03fd30a7b'
PARENT_CLAIM_PIN='3bf9238356cd16c93790d482eb9e0453a347798e1dd252db8182b81be155dbc8'
FAILURE_PIN='90f88412bc859e1501ac094390937bed2b9ce57076760368357f09053daf1c68'
ATTEMPT_PIN='3ea63218fc912af0de4cf5582bd7a8599a47ecc7992e197bc83ac090c3bdd72a'
PROGRESS_PIN='08fb2edc67e111d5120c3bd0388f427efc035c52d4a7755625a6ec7404c1ca24'
STARTED_PIN='87c70a312071ae40b3ec67ee5a3db1da9fd59e848d24bb30bb11536f39f3430d'
CLAIM='runs/p097r66br1-claim-v1.json'
COMPLETION='runs/p097r66br1-completion-v1.json'
SOURCES=(CONFIG,PROPOSAL,'scripts/run_praktikum09_r66_recovery.py',
    'src/ml/research_r66_recovery_io.py','src/ml/research_r66_recovery_gpu.py','src/ml/research_r66_recovery_state.py',
    'tests/test_ml_research_r66_recovery.py')
dump=b1.dump
append=b1.append
guard=b1.guard
read_payload=b1.read_payload
write_predictions=b1.write_predictions


def source_hashes():
    out=b1.source_hashes()
    for name in SOURCES:
        if name.startswith('tests/'):
            path=ROOT
            for part in Path(name).parts:
                path=path/part; st=path.lstat()
                require(not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400,'recovery test source link')
            require(path.is_file() and path.stat().st_nlink==1,'recovery test source identity')
        else: path=safe(ROOT,name)
        out[name]=digest(path)
    return out


def config(cpu=True):
    c=load(safe(ROOT,CONFIG)); p=load(verified(ROOT,PROPOSAL,PROPOSAL_PIN))
    legacy,old_proposal,environment=b1.config(cpu=cpu)
    require(c['policy']==POLICY and c['proposal_path']==PROPOSAL and c['proposal_sha256']==PROPOSAL_PIN,'recovery proposal identity')
    require(c['manual_execution_authorized'] is True and c['assistant_execution_authorized'] is False,'recovery manual-only authorization')
    require(c['encoder_fit_budget']==c['hybrid_fit_budget']==3 and c['recovery_fit_budget']==6
        and c['failed_parent_attempts']==c['additional_encoder_attempt_authorized']==1 and c['max_B_attempts']==7,'recovery attempt budget')
    require(c['historical_completed_fits']==361 and c['unused_nested_inner_fits']==24,'recovery completed/nested accounting')
    require(c['claim']==CLAIM and c['completion']==COMPLETION and all(c[k]==v for k,v in FLAGS.items()),'recovery destination/scope')
    require((c['encoder_timeout_seconds'],c['extraction_timeout_seconds'],c['hybrid_timeout_seconds'],c['hybrid_rss_limit_bytes'])
        ==(1800,1800,180,2*1024**3),'recovery resource bounds')
    require(c['minimum_free_disk_bytes']==8*1024**3 and c['epoch_training_states']==3
        and c['automatic_retry_or_resume'] is False and c['new_optimizer_smoke_steps']==0
        and c['new_numbered_OPT_decisions']==[],'recovery durability/retry policy')
    require(c['semantic_python']==legacy['semantic_python'] and c['semantic_python_version']==legacy['semantic_python_version'],'recovery environment unchanged')
    require(p['parent_run']==PARENT and p['parent_plan_sha256']==PARENT_PLAN_PIN
        and p['additional_encoder_attempt_over_original_budget']==1 and p['max_B_attempts_including_failed_parent']==7,'recovery approved parent/budget')
    return c,old_proposal,environment


def parent_evidence():
    claim=load(verified(ROOT,b1.CLAIM,PARENT_CLAIM_PIN))
    require(claim['run']==PARENT and claim['plan_sha256']==PARENT_PLAN_PIN and claim['budget']==6,'failed parent claim identity')
    plan=load(verified(ROOT,PARENT+'/plan.json',PARENT_PLAN_PIN))
    require(plan['source_sha256']==claim['source_sha256']==b1.source_hashes(),'failed parent sources changed')
    failure=load(verified(ROOT,PARENT+'/failure.json',FAILURE_PIN))
    require(failure['error_type']=='TimeoutExpired' and failure['status']=='failed_preserved_no_retry','failed parent cause')
    attempt=load(verified(ROOT,PARENT+'/fold0/encoder-attempt.json',ATTEMPT_PIN))
    verified(ROOT,PARENT+'/fold0/training-progress.jsonl',PROGRESS_PIN)
    verified(ROOT,PARENT+'/fold0/encoder-started.json',STARTED_PIN)
    require(attempt['attempt']==1 and attempt['stage']=='encoder' and attempt['fold']==0,'one failed parent attempt')
    absent=['manifest.json','report.json','fold0/checkpoint.safetensors','fold0/encoder-result.json','fold0/encoder-completed.json']
    absent += [f'fold{f}/hybrid-attempt.json' for f in (0,1,2)]
    absent += [f'fold{f}/encoder-attempt.json' for f in (1,2)]
    require(not any((ROOT/PARENT/name).exists() for name in absent) and not (ROOT/b1.COMPLETION).exists(),
        'parent state advanced unexpectedly; reconcile without retry')
    return plan


def prepare_context(c,old_proposal,references=False):
    parent=parent_evidence()
    ctx=b1.input_context(c,old_proposal,references=references,build_payloads=False)
    require(parent['train_sha256']==ctx['train_sha256'] and parent['fold_sha256']==ctx['fold_sha256']
        and parent['gate_sha256']==ctx['gate_sha256'],'recovery immutable data/gate')
    proposal=load(verified(ROOT,PROPOSAL,PROPOSAL_PIN)); records=deepcopy(parent['folds']); payloads={}
    for f,record in enumerate(records):
        live=ctx['records'][f]
        require(record['fold']==f and record['split']==live['split'] and record['train_ids']==live['train_ids']
            and record['eval_ids']==live['eval_ids'],'recovery original scope order')
        entry=proposal['sampler_parent_files'][f]
        require(entry['fold']==f and entry['path']==PARENT+f'/fold{f}/sampler.npz'
            and entry['sha256']==record['sampler_sha256'],'recovery parent sampler pin')
        path=ctx['history'].direct(entry['path'],entry['sha256']); payload=read_payload(path)
        tr=ctx['scopes'][f][0]
        hashes=check_payload(payload,[ctx['truth'][i][0] for i in tr],[ctx['groups'][i] for i in tr])
        require(hashes==record['payload_arrays_sha256'],'recovery parent payload array hashes')
        payloads[f]=payload
    for name,pin in ((b1.CLAIM,PARENT_CLAIM_PIN),(PARENT+'/plan.json',PARENT_PLAN_PIN),
        (PARENT+'/failure.json',FAILURE_PIN),(PARENT+'/fold0/encoder-attempt.json',ATTEMPT_PIN),
        (PARENT+'/fold0/training-progress.jsonl',PROGRESS_PIN),(PARENT+'/fold0/encoder-started.json',STARTED_PIN)):
        ctx['history'].direct(name,pin)
    ctx.update(records=records,payloads=payloads,parent_plan=parent)
    return ctx


def run_path(ref):
    require(isinstance(ref,str) and re.fullmatch(r'runs/p097r66br1-\d{8}T\d{6}Z-[a-f0-9]{8}',ref),'recovery run path')
    path=ROOT
    for part in Path(ref).parts:
        path=path/part; st=path.lstat()
        require(stat.S_ISDIR(st.st_mode) and not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400,'recovery run directory')
    return path


def worker_contract(ref,fold,stage):
    require(fold in (0,1,2) and stage in ('encoder','extraction','hybrid'),'recovery worker scope')
    run=run_path(ref); claim=load(safe(ROOT,CLAIM)); plan=load(verified(run,'plan.json',claim['plan_sha256']))
    require(claim['policy']==POLICY and claim['run']==ref and not (run/'manifest.json').exists(),'recovery worker claim/seal')
    require(plan['source_sha256']==source_hashes() and plan['failed_parent_attempts']==1 and plan['max_B_attempts']==7,'recovery worker source/budget')
    name={'encoder':'encoder-attempt.json','extraction':'extraction-ticket.json','hybrid':'hybrid-attempt.json'}[stage]
    dest=run/f'fold{fold}'; ticket=load(safe(dest,name))
    require(ticket['stage']==stage and ticket['fold']==fold and ticket['plan_sha256']==claim['plan_sha256'],'recovery worker ticket')
    return run,dest,plan
