"""Manual R6.6.B controller. Only --run starts the accepted three encoder + three LR fits."""
import argparse
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from uuid import uuid4

for _key in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[_key]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',
                  HF_HUB_DISABLE_IMPLICIT_TOKEN='1',TOKENIZERS_PARALLELISM='false')
sys.dont_write_bytecode=True

import numpy as np

from src.ml.research_r6_preflight import require,safe,verified,digest,load
from src.ml.research_r6_neural import eligible,joint
from src.ml.research_r6_hybrid import validate_array,probabilities
from src.ml.research_r66_audit_io import read_predictions
from src.ml.research_r66_balanced import (POLICY,CLASSES,FLAGS,DIRECT,HYBRID,Budget,metric,paired,geometry_health)
from src.ml.research_r66_balanced_io import (ROOT,CLAIM,COMPLETION,config,source_hashes,dump,guard,run_path,
    input_context,save_payload,write_predictions,worker_contract)

FOLD_FILES={'sampler.npz','encoder-attempt.json','encoder-started.json','training-progress.jsonl',
    'checkpoint.safetensors','direct-predictions.csv','encoder-result.json','encoder-completed.json',
    'extraction-ticket.json','extraction-started.json','embeddings.npy','extraction.json',
    'hybrid-attempt.json','hybrid-started.json','hybrid-predictions.csv','hybrid-result.json',
    'hybrid-completed.json','geometry.json'}
OUTPUTS={'plan.json','report.json'}|{f'fold{f}/{name}' for f in (0,1,2) for name in FOLD_FILES}


def semantic_python(c):
    raw=Path(c['semantic_python']); require(raw.is_absolute() and raw.name.lower()=='python.exe','semantic Python path')
    path=raw.resolve(strict=True); require(path.is_file() and not raw.is_symlink(),'semantic Python missing/link')
    return path


def child(c,args,timeout,capture=False):
    command=[str(semantic_python(c)),'-B','-m','scripts.run_praktikum09_r66_balanced',*args]
    process=subprocess.Popen(command,cwd=ROOT,env=os.environ.copy(),
        stdout=subprocess.PIPE if capture else None,stderr=subprocess.PIPE if capture else None,
        text=True,encoding='utf-8',errors='replace')
    try:
        stdout,stderr=process.communicate(timeout=timeout)
    except BaseException:
        if process.poll() is None: process.kill()
        process.wait(); raise
    if process.returncode!=0 and capture: print((stderr or '')[-6000:],flush=True)
    require(process.returncode==0,'semantic worker failed; preserve attempt, no retry')
    return stdout if capture else None


def semantic_preflight(c):
    text=child(c,['--semantic-preflight'],c['preflight_timeout_seconds'],True)
    lines=[line[len('R66B_SEMANTIC_META '):] for line in text.splitlines() if line.startswith('R66B_SEMANTIC_META ')]
    require(len(lines)==1,'semantic preflight receipt missing')
    result=json.loads(lines[0]); require(result['optimizer_steps']==result['model_forwards']==0,'preflight must not train/forward')
    print('R66B_SEMANTIC_PREFLIGHT_OK_NO_FIT',flush=True); return result


def cpu_hybrid(ref,fold,x,y,ev,dense_train,dense_eval):
    run=run_path(ref); guard([run/f'fold{fold}'],allow_train=False)
    _,dest,plan=worker_contract(ref,fold,'hybrid')
    from src.ml import research_r4 as r4
    spec=next(s for s in r4.specs() if s['id']=='R4-EC04')
    dump(dest/'hybrid-started.json',dict(fold=fold,plan_source_sha256=plan['source_sha256']))
    # Exactly the historical H01 feature/LR factory; it has one real LR fit.
    return r4.fit_hybrid(spec,x,y,ev,dense_train,dense_eval)


def existing(verify=False):
    claim=load(safe(ROOT,CLAIM)); require(claim['policy']==POLICY,'B claim identity'); run=run_path(claim['run'])
    require(claim['source_sha256']==source_hashes(),'B claim/current source mismatch')
    if not (ROOT/COMPLETION).exists():
        ledger=[]
        for f in (0,1,2):
            for stage in ('encoder','hybrid'):
                name=f'fold{f}/{stage}-attempt.json'; end=f'fold{f}/{stage}-completed.json'
                if (run/name).exists(): ledger.append(dict(fold=f,stage=stage,completed=(run/end).exists()))
        result=dict(run=claim['run'],status='incomplete_no_automatic_retry',attempted_fits=len(ledger),
            completed_fits=sum(r['completed'] for r in ledger),ledger=ledger)
        if (run/'failure.json').exists(): result['failure']=load(safe(run,'failure.json'))
        require(not verify,'B completion absent; inspect --status without deleting claims')
        return result
    receipt=load(safe(ROOT,COMPLETION)); require(receipt['run']==claim['run'] and receipt['policy']==POLICY,'B completion identity')
    manifest=load(verified(run,'manifest.json',receipt['manifest_sha256']))
    require(manifest['policy']==POLICY and manifest['status']=='completed' and set(manifest['files'])==OUTPUTS,'B sealed output set')
    require(all(manifest[k]==v for k,v in FLAGS.items()),'B manifest scope')
    for name,pin in manifest['files'].items(): verified(run,name,pin)
    plan=load(verified(run,'plan.json',claim['plan_sha256'])); report=load(safe(run,'report.json'))
    require(plan['source_sha256']==report['source_sha256']==manifest['source_sha256']==source_hashes(),'B report source identity')
    expected=[dict(stage=s,fold=f) for f in (0,1,2) for s in ('encoder','hybrid')]
    require(report['attempts']==expected and report['completed_encoder_fits']==report['completed_hybrid_fits']==3
        and report['new_fits']==6 and report['cumulative_completed_97_fits']==367 and report['unused_nested_inner_fits']==24,'B fit accounting')
    require(all(report[k]==v for k,v in FLAGS.items()),'B report scope')
    for f,steps in enumerate((1698,1701,1707)):
        er=load(safe(run,f'fold{f}/encoder-result.json')); xr=load(safe(run,f'fold{f}/extraction.json'))
        require(er['training']['optimizer_steps']==steps and er['status']=='completed','B encoder ledger')
        require(er['checkpoint_sha256']==manifest['files'][f'fold{f}/checkpoint.safetensors']==xr['checkpoint_sha256'],'B checkpoint receipt parity')
        require(xr['array_sha256']==manifest['files'][f'fold{f}/embeddings.npy'],'B array receipt parity')
    return dict(run=claim['run'],status='completed',manifest_sha256=receipt['manifest_sha256'],verified_files=len(OUTPUTS),
        completed_encoder_fits=3,completed_hybrid_fits=3,new_fits_this_invocation=0,
        cumulative_completed_97_fits=367,unused_nested_inner_fits=24,verification_scope='sealed_outputs_and_sources_no_data_no_fit',**FLAGS)


def prepare(c,p,environment):
    print('R66B_VERIFYING_PINNED_INPUTS',flush=True)
    ctx=input_context(c,p,references=True)
    from src.ml import research_r4 as r4
    spec=next(s for s in r4.specs() if s['id']=='R4-EC04')
    for f in (0,1,2):
        outer=ctx['scopes'][f][2]; y=np.asarray([ctx['truth'][i][0] for i in outer])
        pipe,kwargs,weights=r4.anchor_pipeline(spec,y)  # Factory inspection only, no fitting.
        old=ctx['reference_hybrid_weights'][f]
        require(set(weights)==set(old) and all(abs(weights[k]-old[k])<1e-10 for k in old),'H01 natural outer-train W03 parity')
        parameters=pipe['classifier'].get_params()
        ctx['records'][f]['hybrid_class_weights']=weights
        ctx['records'][f]['hybrid_classifier_params']={k:parameters[k] for k in ('C','max_iter','solver','random_state','class_weight')}
        require(set(kwargs)=={'classifier__sample_weight'},'H01 sample-weight contract')
    gpu=semantic_preflight(c)
    require(shutil.disk_usage(ROOT).free>=4*1024**3,'4 GiB free disk required')
    plan=dict(policy=POLICY,accepted_budget=dict(encoder=3,hybrid=3,total=6),execution_by='user_console_only',
        source_sha256=source_hashes(),historical_input_sha256=dict(ctx['history'].checked),
        cpu_environment=environment,semantic_preflight=gpu,folds=ctx['records'],
        train_sha256=ctx['train_sha256'],fold_sha256=ctx['fold_sha256'],gate_sha256=ctx['gate_sha256'],
        reference_metrics=ctx['reference_metrics'],completed_fits_at_start=361,unused_nested_inner_fits=24,
        expected_optimizer_steps=5106,selection='inner_macro_weighted_earliest',
        sampling_payload='CPU_saved_probability_weights_and_PCG64_orders; no training_seed_selection',
        exposure_status='prepared_schedule_not_consumed_until_encoder_completion',
        input_architecture='FT02_joined256_training_then_H01_separate512_J02_hybrid',**FLAGS)
    return ctx,plan


def run_main(c,p,environment,writes):
    ctx,plan=prepare(c,p,environment)
    parent=ROOT/'runs'; st=parent.lstat()
    require(parent.is_dir() and not parent.is_symlink() and not getattr(st,'st_file_attributes',0)&0x400,'B runs parent')
    ref='runs/p097r66b-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]
    run=ROOT/ref; run.mkdir(exist_ok=False); writes.extend([run,ROOT/CLAIM,ROOT/COMPLETION])
    print('R66B_RUN',ref,flush=True)
    try:
        for f in (0,1,2):
            dest=run/f'fold{f}'; dest.mkdir(exist_ok=False); save_payload(dest/'sampler.npz',ctx['payloads'][f])
            plan['folds'][f]['sampler_sha256']=digest(safe(dest,'sampler.npz'))
        dump(run/'plan.json',plan); plan_pin=digest(safe(run,'plan.json'))
        dump(ROOT/CLAIM,dict(policy=POLICY,run=ref,plan_sha256=plan_pin,source_sha256=plan['source_sha256'],budget=6,**FLAGS))
        ledger=Budget(); direct={}; hybrid={}; fold_reports=[]
        truth=ctx['truth']; ids=[i for i in truth if eligible('EC',truth[i])]
        import pandas as pd
        from src.ml.resource_profile import supervised
        frame=pd.DataFrame([dict(id=i,subject=ctx['data'][i]['subject'],text=ctx['data'][i]['text']) for i in truth]).set_index('id')
        for f in (0,1,2):
            dest=run/f'fold{f}'; rec=plan['folds'][f]; tr,iv,outer,ev=ctx['scopes'][f]
            require(source_hashes()==plan['source_sha256'],'source drift before fit')
            attempt=ledger.record('encoder',f); dump(dest/'encoder-attempt.json',dict(stage='encoder',fold=f,attempt=attempt,plan_sha256=plan_pin))
            print('FIT',attempt,'/6 ENCODER fold',f,flush=True)
            child(c,['--fit-worker',str(f),'--run-ref',ref],c['encoder_timeout_seconds'])
            er=load(safe(dest,'encoder-result.json')); verified(dest,'checkpoint.safetensors',er['checkpoint_sha256'])
            part,dp=read_predictions(verified(dest,'direct-predictions.csv',er['predictions_sha256']),truth,ctx['folds'],'EC')
            require(list(part)==ev and metric(truth,ev,part)==er['outer'] and er['training']['optimizer_steps']==rec['optimizer_steps'],'encoder output parity')
            require(not set(direct)&set(part),'direct prediction overlap'); direct.update(part)
            dump(dest/'encoder-completed.json',dict(stage='encoder',fold=f,attempt=attempt,completed=True,result_sha256=digest(safe(dest,'encoder-result.json'))))
            dump(dest/'extraction-ticket.json',dict(stage='extraction',fold=f,plan_sha256=plan_pin))
            print('R66B_EXTRACT fold',f,flush=True)
            child(c,['--extract-worker',str(f),'--run-ref',ref],c['extraction_timeout_seconds'])
            xr=load(safe(dest,'extraction.json')); require(xr['checkpoint_sha256']==er['checkpoint_sha256'] and xr['train_ids']==rec['train_ids']
                and xr['eval_ids']==rec['eval_ids'] and xr['encoder_training'] is False,'B extraction receipt')
            arr=np.load(verified(dest,'embeddings.npy',xr['array_sha256']),mmap_mode='r',allow_pickle=False)
            validate_array(arr,len(outer)+len(ev))
            require(not {ctx['groups'][i] for i in outer}&{ctx['groups'][i] for i in ev},'B hybrid group leakage')
            geom=geometry_health(arr,outer,ev,truth,f); dump(dest/'geometry.json',geom)
            attempt=ledger.record('hybrid',f); dump(dest/'hybrid-attempt.json',dict(stage='hybrid',fold=f,attempt=attempt,plan_sha256=plan_pin))
            print('FIT',attempt,'/6 HYBRID_LR fold',f,flush=True)
            status,value,monitor=supervised(cpu_hybrid,(ref,f,frame.loc[outer,['subject','text']],np.asarray([truth[i][0] for i in outer]),
                frame.loc[ev,['subject','text']],np.array(arr[:len(outer)]),np.array(arr[len(outer):])),
                timeout=c['hybrid_timeout_seconds'],rss_limit=c['hybrid_rss_limit_bytes']); del arr
            require(status=='ok','hybrid worker failed without retry: '+str(value) if status!='ok' else '')
            require(set(value['weights'])==set(rec['hybrid_class_weights']) and
                all(abs(value['weights'][k]-rec['hybrid_class_weights'][k])<1e-10 for k in value['weights']),'hybrid fit W03 parity')
            scores=probabilities(value,'EC',len(ev)); write_predictions(dest/'hybrid-predictions.csv',ev,f,scores)
            part=dict(zip(ev,scores.tolist())); require(not set(hybrid)&set(part),'hybrid prediction overlap'); hybrid.update(part)
            hm=metric(truth,ev,part)
            result=dict(fold=f,status='completed',outer=hm,weights=value['weights'],resources=dict(**value['resources'],**monitor),
                extraction=xr,predictions_sha256=digest(safe(dest,'hybrid-predictions.csv')),**FLAGS)
            dump(dest/'hybrid-result.json',result); dump(dest/'hybrid-completed.json',dict(stage='hybrid',fold=f,attempt=attempt,
                completed=True,result_sha256=digest(safe(dest,'hybrid-result.json'))))
            fold_reports.append(dict(fold=f,direct=er['outer'],hybrid=hm,geometry=geom,training=er['training'],hybrid_resources=result['resources']))
            print('R66B_FOLD_COMPLETE',f,'direct',er['outer']['macro'],'hybrid',hm['macro'],flush=True)
        require(len(ledger.attempts)==6,'B six fits required')
        candidates={}
        for cid,prob in ((DIRECT,direct),(HYBRID,hybrid)):
            m=metric(truth,ids,prob); pred={i:CLASSES[int(np.argmax(prob[i]))] for i in ids}
            candidates[cid]=dict(metrics=m,minimum_macro_pass=m['macro']>=.72,
                paired_by_reference={name:paired(truth,ids,pred,old) for name,old in ctx['references'].items()},
                joint_with_fixed_R4_EU04=joint(truth,pred,ctx['fixed_urgency']))
        ctx['history'].recheck(lambda *args,**kwargs:None)
        require(source_hashes()==plan['source_sha256'],'source drift at B completion')
        report=dict(policy=POLICY,status='completed_exploratory_not_nested_verified',run=ref,candidates=candidates,folds=fold_reports,
            reference_metrics=ctx['reference_metrics'],source_sha256=plan['source_sha256'],
            attempts=[dict(stage=s,fold=f) for s,f in ledger.attempts],completed_encoder_fits=3,completed_hybrid_fits=3,new_fits=6,
            cumulative_completed_97_fits=367,unused_nested_inner_fits=24,classical_reserve_remaining=0,
            approved_numbered_ml_decisions=131,architectural_adrs=81,new_numbered_OPT_decisions=[],
            new_smoke_optimizer_steps=0,new_urgency_fits=0,outer_encoder_refits=0,new_nested_inner_fits=0,
            total_encoder_optimizer_steps=sum(r['training']['optimizer_steps'] for r in fold_reports),
            latency_scope='hybrid cached embeddings; encoder-inclusive API benchmark not performed',**FLAGS)
        require(report['total_encoder_optimizer_steps']==5106,'B total optimizer budget')
        dump(run/'report.json',report)
        files={name:digest(safe(run,name)) for name in sorted(OUTPUTS)}
        dump(run/'manifest.json',dict(policy=POLICY,status='completed',files=files,source_sha256=plan['source_sha256'],**FLAGS))
        pin=digest(safe(run,'manifest.json')); dump(ROOT/COMPLETION,dict(policy=POLICY,run=ref,manifest_sha256=pin,**FLAGS))
        print(json.dumps(dict(run=ref,manifest_sha256=pin,new_fits=6,cumulative_completed_97_fits=367,
            candidates={k:v['metrics']['macro'] for k,v in candidates.items()}),indent=2))
        print('R66B_COMPLETE_TRAIN_ONLY',flush=True)
    except BaseException as exc:
        if not (run/'failure.json').exists():
            dump(run/'failure.json',dict(status='failed_preserved_no_retry',error_type=type(exc).__name__,
                reason=str(exc) if isinstance(exc,(ValueError,subprocess.TimeoutExpired)) else 'inspect last console progress',**FLAGS))
        raise


def main():
    parser=argparse.ArgumentParser(description=__doc__); modes=parser.add_mutually_exclusive_group(required=True)
    for name in ('preflight','run','verify','status','semantic-preflight'): modes.add_argument('--'+name,action='store_true')
    modes.add_argument('--fit-worker',type=int); modes.add_argument('--extract-worker',type=int)
    parser.add_argument('--run-ref'); args=parser.parse_args()
    semantic=args.semantic_preflight or args.fit_worker is not None or args.extract_worker is not None
    writes=[]
    if args.fit_worker is not None or args.extract_worker is not None: writes.append(run_path(args.run_ref))
    guard(writes,allow_train=not(args.verify or args.status or args.semantic_preflight))
    c,p,environment=config(cpu=not semantic)
    if semantic:
        from src.ml.research_r66_balanced_gpu import preflight,worker
        if args.semantic_preflight: print('R66B_SEMANTIC_META '+json.dumps(preflight(),sort_keys=True))
        else:
            f=args.fit_worker if args.fit_worker is not None else args.extract_worker
            worker(args.run_ref,f,'encoder' if args.fit_worker is not None else 'extraction')
        return
    require(args.run_ref is None,'--run-ref only applies to internal workers')
    if args.verify or args.status or (args.run and (ROOT/CLAIM).exists()):
        if not (ROOT/CLAIM).exists():
            require(not args.verify,'B run not started'); print('R66B_NOT_STARTED'); return
        print(json.dumps(existing(args.verify),indent=2,ensure_ascii=False))
        print('R66B_VERIFY_OK_NO_FIT' if args.verify else 'R66B_STATUS_NO_FIT_NO_RETRY'); return
    require(not (ROOT/COMPLETION).exists(),'orphan B completion receipt')
    if args.preflight:
        ctx,plan=prepare(c,p,environment)
        print(json.dumps(dict(policy=POLICY,planned_encoder_fits=3,planned_hybrid_fits=3,new_fits=0,
            folds=[dict(fold=r['fold'],inner_rows=r['split']['fit_rows'],optimizer_steps=r['optimizer_steps'],
                        payload_arrays_sha256=r['payload_arrays_sha256']) for r in plan['folds']],
            semantic_preflight=plan['semantic_preflight'],source_sha256=plan['source_sha256'],**FLAGS),indent=2))
        print('R66B_PREFLIGHT_OK_NO_FIT',flush=True)
    else: run_main(c,p,environment,writes)


if __name__=='__main__': main()
