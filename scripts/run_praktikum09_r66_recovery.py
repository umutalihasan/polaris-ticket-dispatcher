"""Manual recovery R1. One failed parent attempt + six accepted new fits; no resume/retry loop."""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from uuid import uuid4

for _name in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[_name]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'; sys.dont_write_bytecode=True
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',
    HF_HUB_DISABLE_IMPLICIT_TOKEN='1',TOKENIZERS_PARALLELISM='false')

import numpy as np

from src.ml.research_r6_preflight import require,safe,verified,digest,load
from src.ml.research_r6_neural import eligible,joint
from src.ml.research_r6_hybrid import validate_array,probabilities
from src.ml.research_r66_audit_io import read_predictions
from src.ml.research_r66_balanced import CLASSES,FLAGS,Budget,metric,paired,geometry_health
from src.ml.research_r66_recovery_state import FILES as EPOCH_FILES,verify_epoch
from src.ml.research_r66_recovery_io import (ROOT,POLICY,PARENT,PARENT_PLAN_PIN,FAILURE_PIN,CLAIM,COMPLETION,
    config,source_hashes,prepare_context,parent_evidence,run_path,worker_contract,dump,guard,write_predictions)
from scripts.run_praktikum09_r66_balanced import semantic_python,FOLD_FILES as OLD_FOLD_FILES

FOLD_FILES=OLD_FOLD_FILES|{f'epoch{e}/{n}' for e in (1,2,3) for n in EPOCH_FILES}
OUTPUTS={'plan.json','report.json'}|{f'fold{f}/{n}' for f in (0,1,2) for n in FOLD_FILES}
DIRECT='R66-BR1-S5A-DIRECT'
HYBRID='R66-BR1-S5A-HYBRID'


def child(c,args,timeout,capture=False):
    command=[str(semantic_python(c)),'-B','-m','scripts.run_praktikum09_r66_recovery',*args]
    process=subprocess.Popen(command,cwd=ROOT,env=os.environ.copy(),stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,text=True,encoding='utf-8',errors='replace')
    try: out,err=process.communicate(timeout=timeout)
    except BaseException:
        if process.poll() is None: process.kill()
        process.wait(); raise
    if process.returncode!=0 and capture: print((err or '')[-6000:],flush=True)
    require(process.returncode==0,'recovery semantic worker failed; preserve evidence without retry')
    return out if capture else None


def semantic_check(c):
    text=child(c,['--semantic-preflight'],c['preflight_timeout_seconds'],True)
    prefix='R66BR1_SEMANTIC_META '; rows=[line[len(prefix):] for line in text.splitlines() if line.startswith(prefix)]
    require(len(rows)==1,'recovery semantic receipt missing'); result=json.loads(rows[0])
    require(result['optimizer_steps']==result['model_forwards']==0 and result['checkpoint_serializer_memory_roundtrip'] is True,'recovery no-fit serializer check')
    print('R66BR1_SEMANTIC_PREFLIGHT_OK_NO_FIT',flush=True); return result


def cpu_hybrid(ref,fold,x,y,ev,a,b):
    run=run_path(ref); guard([run/f'fold{fold}'],allow_train=False)
    _,dest,plan=worker_contract(ref,fold,'hybrid')
    from src.ml import research_r4 as r4
    spec=next(s for s in r4.specs() if s['id']=='R4-EC04')
    dump(dest/'hybrid-started.json',dict(fold=fold,source_sha256=plan['source_sha256']))
    return r4.fit_hybrid(spec,x,y,ev,a,b)


def prepare(c,p,environment):
    print('R66BR1_VERIFYING_PARENT_AND_INPUTS',flush=True)
    ctx=prepare_context(c,p,references=True)
    from src.ml import research_r4 as r4
    spec=next(s for s in r4.specs() if s['id']=='R4-EC04')
    for f in (0,1,2):
        outer=ctx['scopes'][f][2]; y=np.asarray([ctx['truth'][i][0] for i in outer])
        pipe,kwargs,w=r4.anchor_pipeline(spec,y)
        old=ctx['records'][f]['hybrid_class_weights']
        require(set(w)==set(old) and all(abs(w[k]-old[k])<1e-10 for k in old),'recovery H01 W03 parity')
        params=pipe['classifier'].get_params(); actual={k:params[k] for k in ('C','max_iter','solver','random_state','class_weight')}
        require(actual==ctx['records'][f]['hybrid_classifier_params'] and set(kwargs)=={'classifier__sample_weight'},'recovery fixed LR params')
    gpu=semantic_check(c)
    require(shutil.disk_usage(ROOT).free>=c['minimum_free_disk_bytes'],'8 GiB free disk required for durable epoch states')
    plan=dict(policy=POLICY,source_sha256=source_hashes(),cpu_environment=environment,semantic_preflight=gpu,
        historical_input_sha256=dict(ctx['history'].checked),folds=ctx['records'],reference_metrics=ctx['reference_metrics'],
        train_sha256=ctx['train_sha256'],fold_sha256=ctx['fold_sha256'],gate_sha256=ctx['gate_sha256'],
        parent_run=PARENT,parent_plan_sha256=PARENT_PLAN_PIN,parent_failure_sha256=FAILURE_PIN,
        failed_parent_attempts=1,parent_last_logged_optimizer_step=1600,parent_exact_optimizer_steps=None,
        accepted_recovery_fits=6,additional_encoder_attempt_authorized=1,max_B_attempts=7,
        completed_fits_at_start=361,unused_nested_inner_fits=24,expected_optimizer_steps=5106,
        checkpoint_commit='three immutable full epoch states per encoder, receipt last',automatic_resume=False,**FLAGS)
    return ctx,plan


def existing(verify=False):
    parent_evidence()
    claim=load(safe(ROOT,CLAIM)); require(claim['policy']==POLICY and claim['source_sha256']==source_hashes(),'recovery claim/source')
    run=run_path(claim['run'])
    if not (ROOT/COMPLETION).exists():
        ledger=[]; states={}
        for f in (0,1,2):
            for stage in ('encoder','hybrid'):
                if (run/f'fold{f}/{stage}-attempt.json').exists():
                    ledger.append(dict(fold=f,stage=stage,completed_receipt_present=(run/f'fold{f}/{stage}-completed.json').exists()))
            states[str(f)]=[e for e in (1,2,3) if (run/f'fold{f}/epoch{e}/receipt.json').exists()]
        result=dict(run=claim['run'],status='incomplete_no_automatic_retry_or_resume',parent_failed_attempts=1,
            recovery_attempted_fits=len(ledger),B_attempts_including_parent=1+len(ledger),ledger=ledger,
            epoch_receipts_present_not_yet_integrity_verified=states)
        if (run/'failure.json').exists(): result['failure']=load(safe(run,'failure.json'))
        require(not verify,'recovery incomplete; inspect --status without deleting claims')
        return result
    receipt=load(safe(ROOT,COMPLETION)); require(receipt['policy']==POLICY and receipt['run']==claim['run'],'recovery completion identity')
    manifest=load(verified(run,'manifest.json',receipt['manifest_sha256']))
    require(manifest['policy']==POLICY and manifest['status']=='completed' and set(manifest['files'])==OUTPUTS,'recovery output set')
    require(all(manifest[k]==v for k,v in FLAGS.items()),'recovery manifest scope')
    for name,pin in manifest['files'].items(): verified(run,name,pin)
    plan=load(verified(run,'plan.json',claim['plan_sha256'])); report=load(safe(run,'report.json'))
    require(plan['source_sha256']==report['source_sha256']==manifest['source_sha256']==source_hashes(),'recovery sealed source chain')
    expected=[dict(stage=s,fold=f) for f in (0,1,2) for s in ('encoder','hybrid')]
    require(report['attempts']==expected and report['new_completed_fits']==6 and report['B_attempts_including_parent']==7
        and report['failed_parent_attempts']==1 and report['cumulative_completed_97_fits']==367
        and report['unused_nested_inner_fits']==24 and all(report[k]==v for k,v in FLAGS.items()),'recovery accounting/scope')
    for f,steps in enumerate((1698,1701,1707)):
        er=load(safe(run,f'fold{f}/encoder-result.json')); xr=load(safe(run,f'fold{f}/extraction.json'))
        require(er['training']['optimizer_steps']==steps and er['status']=='completed','recovery completed encoder steps')
        require(er['checkpoint_sha256']==manifest['files'][f'fold{f}/checkpoint.safetensors']==xr['checkpoint_sha256']
            and xr['array_sha256']==manifest['files'][f'fold{f}/embeddings.npy'],'recovery checkpoint/cache receipts')
        for e in (1,2,3):
            meta,_=verify_epoch(run/f'fold{f}/epoch{e}')
            require(meta['lineage']['plan_source_sha256']==plan['source_sha256']
                and meta['lineage']['fold']==f and meta['lineage']['sampler_sha256']==plan['folds'][f]['sampler_sha256'],
                'recovery epoch lineage')
            require(er['training']['epoch_receipt_sha256'][e-1]==manifest['files'][f'fold{f}/epoch{e}/receipt.json'],'recovery epoch receipt pin')
    return dict(run=claim['run'],status='completed',manifest_sha256=receipt['manifest_sha256'],verified_files=len(OUTPUTS),
        verified_epoch_states=9,failed_parent_attempts=1,B_attempts_including_parent=7,
        completed_new_fits=6,new_fits_this_invocation=0,cumulative_completed_97_fits=367,unused_nested_inner_fits=24,
        verification_scope='sealed_artifacts_and_sources_no_dataset_or_model_forward',**FLAGS)


def run_main(c,p,environment,writes):
    ctx,plan=prepare(c,p,environment)
    parent=ROOT/'runs'; st=parent.lstat()
    require(parent.is_dir() and not parent.is_symlink() and not getattr(st,'st_file_attributes',0)&0x400,'recovery runs parent')
    ref='runs/p097r66br1-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]
    run=ROOT/ref; run.mkdir(exist_ok=False); writes.extend([run,ROOT/CLAIM,ROOT/COMPLETION])
    print('R66BR1_RUN',ref,flush=True)
    try:
        for f in (0,1,2):
            dest=run/f'fold{f}'; dest.mkdir(exist_ok=False); pin=plan['folds'][f]['sampler_sha256']
            original=verified(ROOT,PARENT+f'/fold{f}/sampler.npz',pin)
            with (dest/'sampler.npz').open('xb') as target: target.write(original.read_bytes())
            verified(dest,'sampler.npz',pin)
        dump(run/'plan.json',plan); plan_pin=digest(safe(run,'plan.json'))
        dump(ROOT/CLAIM,dict(policy=POLICY,run=ref,plan_sha256=plan_pin,source_sha256=plan['source_sha256'],
            recovery_budget=6,parent_failed_attempts=1,max_B_attempts=7,**FLAGS))
        ledger=Budget(); direct={}; hybrid={}; reports=[]; truth=ctx['truth']
        all_ids=[i for i in truth if eligible('EC',truth[i])]
        import pandas as pd
        from src.ml.resource_profile import supervised
        frame=pd.DataFrame([dict(id=i,subject=ctx['data'][i]['subject'],text=ctx['data'][i]['text']) for i in truth]).set_index('id')
        for f in (0,1,2):
            dest=run/f'fold{f}'; record=plan['folds'][f]; tr,iv,outer,ev=ctx['scopes'][f]
            require(source_hashes()==plan['source_sha256'],'recovery source changed before fit')
            n=ledger.record('encoder',f); dump(dest/'encoder-attempt.json',dict(stage='encoder',fold=f,attempt=n,plan_sha256=plan_pin))
            print('FIT',n,'/6 RECOVERY_ENCODER fold',f,'B attempt',n+1,'/7',flush=True)
            child(c,['--fit-worker',str(f),'--run-ref',ref],c['encoder_timeout_seconds'])
            er=load(safe(dest,'encoder-result.json')); verified(dest,'checkpoint.safetensors',er['checkpoint_sha256'])
            prob,_=read_predictions(verified(dest,'direct-predictions.csv',er['predictions_sha256']),truth,ctx['folds'],'EC')
            require(list(prob)==ev and not set(direct)&set(prob) and metric(truth,ev,prob)==er['outer']
                and er['training']['optimizer_steps']==record['optimizer_steps'],'recovery direct output parity')
            for e in (1,2,3): verify_epoch(dest/f'epoch{e}')
            direct.update(prob)
            dump(dest/'encoder-completed.json',dict(stage='encoder',fold=f,attempt=n,completed=True,result_sha256=digest(safe(dest,'encoder-result.json'))))
            dump(dest/'extraction-ticket.json',dict(stage='extraction',fold=f,plan_sha256=plan_pin))
            child(c,['--extract-worker',str(f),'--run-ref',ref],c['extraction_timeout_seconds'])
            xr=load(safe(dest,'extraction.json')); require(xr['checkpoint_sha256']==er['checkpoint_sha256']
                and xr['train_ids']==record['train_ids'] and xr['eval_ids']==record['eval_ids'] and xr['encoder_training'] is False,'recovery extraction receipt')
            arr=np.load(verified(dest,'embeddings.npy',xr['array_sha256']),mmap_mode='r',allow_pickle=False)
            validate_array(arr,len(outer)+len(ev))
            require(not {ctx['groups'][i] for i in outer}&{ctx['groups'][i] for i in ev},'recovery hybrid group leakage')
            geometry=geometry_health(arr,outer,ev,truth,f); dump(dest/'geometry.json',geometry)
            n=ledger.record('hybrid',f); dump(dest/'hybrid-attempt.json',dict(stage='hybrid',fold=f,attempt=n,plan_sha256=plan_pin))
            print('FIT',n,'/6 RECOVERY_HYBRID fold',f,'B attempt',n+1,'/7',flush=True)
            status,value,resources=supervised(cpu_hybrid,(ref,f,frame.loc[outer,['subject','text']],np.asarray([truth[i][0] for i in outer]),
                frame.loc[ev,['subject','text']],np.array(arr[:len(outer)]),np.array(arr[len(outer):])),
                timeout=c['hybrid_timeout_seconds'],rss_limit=c['hybrid_rss_limit_bytes']); del arr
            require(status=='ok','recovery hybrid failed without retry: '+str(value) if status!='ok' else '')
            w=record['hybrid_class_weights']; require(set(value['weights'])==set(w) and all(abs(value['weights'][k]-w[k])<1e-10 for k in w),'recovery LR weights')
            scores=probabilities(value,'EC',len(ev)); write_predictions(dest/'hybrid-predictions.csv',ev,f,scores)
            prob=dict(zip(ev,scores.tolist())); require(not set(hybrid)&set(prob),'recovery duplicate hybrid rows'); hybrid.update(prob)
            m=metric(truth,ev,prob); hr=dict(fold=f,status='completed',outer=m,weights=value['weights'],extraction=xr,
                resources=dict(**value['resources'],**resources),predictions_sha256=digest(safe(dest,'hybrid-predictions.csv')),**FLAGS)
            dump(dest/'hybrid-result.json',hr); dump(dest/'hybrid-completed.json',dict(stage='hybrid',fold=f,attempt=n,
                completed=True,result_sha256=digest(safe(dest,'hybrid-result.json'))))
            reports.append(dict(fold=f,direct=er['outer'],hybrid=m,training=er['training'],geometry=geometry,hybrid_resources=hr['resources']))
            print('R66BR1_FOLD_COMPLETE',f,'direct',er['outer']['macro'],'hybrid',m['macro'],flush=True)
        require(len(ledger.attempts)==6 and sum(r['training']['optimizer_steps'] for r in reports)==5106,'recovery final fit/step accounting')
        candidates={}
        for cid,prob in ((DIRECT,direct),(HYBRID,hybrid)):
            m=metric(truth,all_ids,prob); pred={i:CLASSES[int(np.argmax(prob[i]))] for i in all_ids}
            candidates[cid]=dict(metrics=m,minimum_macro_pass=m['macro']>=.72,
                paired_by_reference={name:paired(truth,all_ids,pred,old) for name,old in ctx['references'].items()},
                joint_with_fixed_R4_EU04=joint(truth,pred,ctx['fixed_urgency']))
        ctx['history'].recheck(lambda *args,**kwargs:None); parent_evidence()
        require(source_hashes()==plan['source_sha256'],'recovery final source identity')
        report=dict(policy=POLICY,status='completed_exploratory_not_nested_verified',run=ref,source_sha256=plan['source_sha256'],
            parent_run=PARENT,parent_plan_sha256=PARENT_PLAN_PIN,parent_failure_sha256=FAILURE_PIN,failed_parent_attempts=1,
            parent_last_logged_optimizer_step=1600,parent_exact_optimizer_steps=None,
            attempts=[dict(stage=s,fold=f) for s,f in ledger.attempts],B_attempts_including_parent=7,new_completed_fits=6,
            completed_encoder_fits=3,completed_hybrid_fits=3,cumulative_completed_97_fits=367,unused_nested_inner_fits=24,
            total_recovery_optimizer_steps=5106,epoch_states_committed=9,new_smoke_optimizer_steps=0,new_urgency_fits=0,
            approved_numbered_ml_decisions=131,architectural_adrs=81,classical_reserve_remaining=0,
            candidates=candidates,folds=reports,reference_metrics=ctx['reference_metrics'],
            latency_scope='cached hybrid timings, not encoder-inclusive API benchmark',**FLAGS)
        dump(run/'report.json',report)
        files={name:digest(safe(run,name)) for name in sorted(OUTPUTS)}
        dump(run/'manifest.json',dict(policy=POLICY,status='completed',source_sha256=plan['source_sha256'],files=files,**FLAGS))
        pin=digest(safe(run,'manifest.json')); dump(ROOT/COMPLETION,dict(policy=POLICY,run=ref,manifest_sha256=pin,**FLAGS))
        print(json.dumps(dict(run=ref,manifest_sha256=pin,new_completed_fits=6,failed_parent_attempts=1,B_attempts=7,
            cumulative_completed_97_fits=367,candidates={k:v['metrics']['macro'] for k,v in candidates.items()}),indent=2))
        print('R66BR1_COMPLETE_TRAIN_ONLY',flush=True)
    except BaseException as exc:
        if not (run/'failure.json').exists(): dump(run/'failure.json',dict(status='failed_preserved_no_retry',error_type=type(exc).__name__,
            reason=str(exc) if isinstance(exc,(ValueError,subprocess.TimeoutExpired)) else 'inspect last stage progress',**FLAGS))
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__); mode=parser.add_mutually_exclusive_group(required=True)
    for name in ('preflight','run','verify','status','semantic-preflight'): mode.add_argument('--'+name,action='store_true')
    mode.add_argument('--fit-worker',type=int); mode.add_argument('--extract-worker',type=int); parser.add_argument('--run-ref')
    args=parser.parse_args(); semantic=args.semantic_preflight or args.fit_worker is not None or args.extract_worker is not None
    writes=[]
    if args.fit_worker is not None or args.extract_worker is not None: writes.append(run_path(args.run_ref))
    guard(writes,allow_train=not(args.verify or args.status or args.semantic_preflight)); c,p,environment=config(cpu=not semantic)
    if semantic:
        from src.ml.research_r66_recovery_gpu import preflight,worker
        if args.semantic_preflight: print('R66BR1_SEMANTIC_META '+json.dumps(preflight(),sort_keys=True))
        else: worker(args.run_ref,args.fit_worker if args.fit_worker is not None else args.extract_worker,
                     'encoder' if args.fit_worker is not None else 'extraction')
        return
    require(args.run_ref is None,'recovery --run-ref only for internal workers')
    if args.verify or args.status or (args.run and (ROOT/CLAIM).exists()):
        if not (ROOT/CLAIM).exists():
            require(not args.verify,'recovery not started'); print('R66BR1_NOT_STARTED'); return
        print(json.dumps(existing(args.verify),ensure_ascii=False,indent=2))
        print('R66BR1_VERIFY_OK_NO_FIT' if args.verify else 'R66BR1_STATUS_NO_RETRY'); return
    require(not (ROOT/COMPLETION).exists(),'orphan recovery completion receipt')
    if args.preflight:
        ctx,plan=prepare(c,p,environment)
        print(json.dumps(dict(policy=POLICY,parent_failed_attempts=1,planned_recovery_fits=6,max_B_attempts=7,new_fits=0,
            optimizer_steps=[r['optimizer_steps'] for r in plan['folds']],encoder_timeout_seconds=1800,
            source_sha256=plan['source_sha256'],semantic_preflight=plan['semantic_preflight'],**FLAGS),indent=2))
        print('R66BR1_PREFLIGHT_OK_NO_FIT',flush=True)
    else: run_main(c,p,environment,writes)


if __name__=='__main__': main()
