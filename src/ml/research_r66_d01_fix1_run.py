"""Ручной runner: exclusive claim, 3 encoder + 3 LR, private local evidence."""
import csv
from datetime import datetime,timezone
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
from uuid import uuid4
import zipfile
import numpy as np
from src.ml.research_r66_d01 import POLICY,CLASSES,FLAGS,Budget,all_outputs,public_json_outputs,require,score_stats
from src.ml.research_r66_d01_fix1_io import (ROOT,CONFIG,configuration,source_hashes,prepare,audit_guard,
    file_path,checked,digest,load,dump,run_path,context,predictions,id_hash)

def launch(c,stage,log,ref=None,fold=None):
    import psutil
    gpu=stage!='hybrid'
    python=c['semantic_python'] if gpu else str(ROOT/'.venv/Scripts/python.exe')
    timeout=c['resources'][{'encoder':'encoder_timeout_seconds','extraction':'extraction_timeout_seconds',
        'hybrid':'hybrid_timeout_seconds','preflight':'preflight_timeout_seconds'}[stage]]
    limit=c['resources']['semantic_worker_rss_limit_bytes' if gpu else 'hybrid_rss_limit_bytes']
    command=[python,'-B','-u','-m','scripts.run_praktikum09_r66_d01_fix1','--_worker',stage]
    if ref is not None: command+=['--_ref',ref]
    if fold is not None: command+=['--_fold',str(fold)]
    process=subprocess.Popen(command,cwd=ROOT,env=os.environ.copy(),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
        text=True,encoding='utf-8',errors='replace')
    errors=[]; begin=time.monotonic(); peak=0
    def drain():
        try:
            for line in process.stdout: log.write(line); log.flush(); print(line,end='',flush=True)
        except Exception as exc: errors.append(type(exc).__name__)
    reader=threading.Thread(target=drain,daemon=True); reader.start()
    try:
        observed=psutil.Process(process.pid)
        while process.poll() is None:
            try:
                memory=observed.memory_info(); peak=max(peak,int(memory.rss),int(getattr(memory,'peak_wset',0)))
            except psutil.NoSuchProcess: pass
            require(peak<=limit,'D01 worker RSS limit')
            require(time.monotonic()-begin<=timeout,'D01 worker timeout')
            time.sleep(.05)
        require(process.returncode==0,'D01 worker failed; inspect preserved log')
    finally:
        if process.poll() is None: process.kill()
        process.wait(); reader.join(5); process.stdout.close()
    require(not reader.is_alive() and not errors,'D01 log transport failed')
    return dict(peak_rss_bytes=peak,rss_limit_bytes=limit,worker_wall_seconds=time.monotonic()-begin,
        timeout_seconds=timeout,rss_enforcement='sampled_and_available_OS_process_peak')

def hybrid(ref,fold):
    import joblib
    import pandas as pd
    import warnings
    from threadpoolctl import threadpool_limits
    from src.ml import research_r4 as r4
    from src.ml.research_r66_d01 import probabilities
    c=configuration(); dest=run_path(ref)/f'fold{fold}'
    from src.ml.research_r66_d01_fix1_runtime import scratch_path,activate_scratch
    audit_guard([dest],allow_train=True,scratch=[scratch_path(dest,'hybrid')])
    activate_scratch(dest,'hybrid')
    require(sys.version.split()[0]==c['cpu_python'],'CPU Python required')
    ctx=context(ref,fold,'hybrid'); tr,iv=ctx['tr'],ctx['iv']; rows=ctx['rows']
    extraction=load(dest/'extraction-result.json')
    require(extraction['status']=='completed' and digest(dest/'embeddings.npy')==extraction['array_sha256'],'Extracted embedding integrity')
    dense=np.load(dest/'embeddings.npy',mmap_mode='r',allow_pickle=False)
    require(dense.shape==(len(tr)+len(iv),768) and dense.dtype==np.float32 and not dense.flags.writeable,'Hybrid dense cache scope')
    feature_path=c['reference_runs']['C02']['run']+f'/fold{fold}/features.joblib'
    features=joblib.load(checked(feature_path,ctx['feature']['features_sha256']))
    frame=pd.DataFrame([dict(id=i,subject=rows[i]['subject'],text=rows[i]['text']) for i in tr+iv]).set_index('id')
    y=np.asarray([rows[i]['category'] for i in tr]); spec=next(s for s in r4.specs() if s['id']=='R4-EC04')
    pipe,kwargs,weights=r4.anchor_pipeline(spec,y); classifier=pipe['classifier']; del pipe
    require(set(kwargs)=={'classifier__sample_weight'} and weights==ctx['feature']['weights']
        and np.allclose(kwargs['classifier__sample_weight'],ctx['ce']['base_weights'],rtol=1e-12,atol=1e-12),'Hybrid natural W03 identity')
    with threadpool_limits(limits=1):
        sparse_train=features.transform(frame.loc[tr,['subject','text']]); sparse_inner=features.transform(frame.loc[iv,['subject','text']])
        require(sparse_train.shape[1]+768==ctx['feature']['feature_count'],'Sparse feature dimension changed')
        x=r4.fuse(sparse_train,np.asarray(dense[:len(tr)]),spec)
        z=r4.fuse(sparse_inner,np.asarray(dense[len(tr):]),spec)
        dump(dest/'hybrid-started.json',dict(fold=fold,fit_rows=len(tr),inner_rows=len(iv),new_feature_fits=0,**FLAGS))
        begin=time.monotonic()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always'); classifier.fit(x,y,sample_weight=kwargs['classifier__sample_weight'])
        require(not caught,'Hybrid warning; stop without retry')
        original=list(classifier.classes_); require(set(original)==set(CLASSES),'Hybrid class coverage')
        order=[original.index(label) for label in CLASSES]
        train_scores=probabilities(classifier.predict_proba(x)[:,order],len(tr))
        inner_scores=probabilities(classifier.predict_proba(z)[:,order],len(iv))
    with (dest/'hybrid-model.joblib').open('xb') as stream:
        joblib.dump(dict(classifier=classifier,features_reference=feature_path,
            features_sha256=ctx['feature']['features_sha256'],labels=list(CLASSES),fit_id_sha256=id_hash(tr)),stream,compress=3)
    predictions(dest/'hybrid-inner-predictions.csv',iv,fold,ctx['native'],inner_scores)
    dump(dest/'hybrid-result.json',dict(status='completed',stage='hybrid',fold=fold,
        training=score_stats(tr,train_scores,rows,weights),inner=score_stats(iv,inner_scores,rows,weights),
        weights=weights,features_sha256=ctx['feature']['features_sha256'],new_feature_fits=0,
        model_sha256=digest(dest/'hybrid-model.joblib'),predictions_sha256=digest(dest/'hybrid-inner-predictions.csv'),
        fit_seconds=time.monotonic()-begin,outer_scoring_performed=False,**FLAGS))

def preflight(c,writes):
    require(shutil.disk_usage(ROOT).free>=c['resources']['minimum_free_disk_bytes'],'At least 16 GiB free disk required')
    from src.ml.research_r66_d01_fix1_runtime import validate_parent
    source_hashes(c); recovery=validate_parent(c); ctx=prepare(c)
    probe_ref='runs/p097r66d01fix1-probe-'+uuid4().hex
    probe=ROOT/probe_ref; writes.append(probe); probe.mkdir(exist_ok=False)
    log=io.StringIO(); resources=launch(c,'preflight',log,probe_ref)
    dump(probe/'worker-resources.json',resources)
    lines=[line.split(' ',1)[1] for line in log.getvalue().splitlines() if line.startswith('R66D01FIX1_GPU_METADATA ')]
    require(len(lines)==1,'Semantic preflight response'); semantic=json.loads(lines[0])
    require(semantic['model_forwards']==semantic['optimizer_steps']==0 and semantic['model_loaded'] is False,'Preflight unexpectedly trained/loaded model')
    require(semantic['bert_import_verified'] and semantic['adamw_import_verified']
        and semantic['scoped_temp_IO_verified'] and semantic['optimizer_objects_created']==0,'FIX1 import/temp probe incomplete')
    dump(probe/'probe.json',semantic)
    ctx['runtime_probe']=dict(path=probe_ref+'/probe.json',sha256=digest(probe/'probe.json'),
        resources_path=probe_ref+'/worker-resources.json',resources_sha256=digest(probe/'worker-resources.json'))
    ctx['parent_failure_reconciliation']=recovery
    ctx['semantic_preflight']=semantic; ctx['preflight_resources']=resources
    print(json.dumps(dict(D00_sampling_plan_sha256=c['d00_plan_sha256'],D00_payload_replayed=True,
        loss_core_sha256=c['loss_core_sha256'],verified_input_files=len(ctx['inputs']),
        completed_fits=379,proposed_new_fits=6,unused_nested_inner_fits=24,
        new_fits=0,new_optimizer_steps=0,model_objects_loaded=0,new_model_forwards=0,probe_receipt_files_written=2,temporary_runtime_files_written=True,
        runtime_fix=c['runtime_fix'],BERT_AdamW_imports_verified=True,
        parent_failure_reconciliation=recovery,runtime_probe=ctx['runtime_probe'],
        encoder_training_memory_feasibility_verified=False,full_encoder_checkpoint_restoration_verified=False,
        ready_for_manual_bounded_attempt=True,**FLAGS),indent=2),flush=True)
    print('R66D01FIX1_PREFLIGHT_OK_NO_FIT',flush=True)
    return ctx

def run(c,writes):
    if (ROOT/c['claim']).exists():
        status(c,verify=False); print('R66D01FIX1_EXISTING_CLAIM_NO_RETRY',flush=True); return
    require(not (ROOT/c['completion']).exists(),'Orphan D01 completion; reconcile first')
    ctx=preflight(c,writes)
    ref='runs/p097r66d01fix1-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]
    root=ROOT/'runs'; info=root.lstat()
    require(root.is_dir() and not root.is_symlink() and not getattr(info,'st_file_attributes',0)&0x400,'Unsafe runs root')
    run=ROOT/ref; writes.extend([run,ROOT/c['claim'],ROOT/c['completion']]); run.mkdir(exist_ok=False)
    fold_plan=[]
    for f,item in enumerate(ctx['folds']):
        dest=run/f'fold{f}'; dest.mkdir(exist_ok=False)
        dump(dest/'scope.json',dict(train_ids=item['train_ids'],inner_ids=item['inner_ids']))
        with (dest/'auxiliary.npz').open('xb') as stream:
            np.savez_compressed(stream,steps=item['steps'],indices=item['auxiliary'])
        fold_plan.append(dict(fold=f,scope_sha256=digest(dest/'scope.json'),auxiliary_sha256=digest(dest/'auxiliary.npz'),
            fit_id_sha256=item['report']['fit_id_sha256'],inner_id_sha256=item['report']['inner_id_sha256'],
            exposure=item['report']['by_class']))
    plan=dict(policy=POLICY,run=ref,manual_execution_authorized=True,assistant_execution_authorized=False,
        fit_budget=6,encoder_fits=3,hybrid_fits=3,starting_completed_fits=379,unused_nested_inner_fits=24,
        D00_sampling_plan_sha256=c['d00_plan_sha256'],loss_core_sha256=c['loss_core_sha256'],
        update_source_sha256=c['update_source_sha256'],sources=source_hashes(c),inputs=ctx['inputs'],
        folds=fold_plan,semantic_preflight=ctx['semantic_preflight'],configuration=c,
        runtime_fix=c['runtime_fix'],runtime_probe=ctx['runtime_probe'],
        parent_failure_reconciliation=ctx['parent_failure_reconciliation'],
        outer_scoring_performed=False,independent_acceptance_assessed=False,**FLAGS)
    dump(run/'plan.json',plan); plan_sha=digest(run/'plan.json')
    dump(ROOT/c['claim'],dict(policy=POLICY,run=ref,plan_sha256=plan_sha,fit_budget=6,**FLAGS))
    print('R66D01FIX1_RUN',ref,flush=True)
    ledger=Budget(); completed=0; reports=[]
    try:
        for f in (0,1,2):
            dest=run/f'fold{f}'
            for stage in ('encoder','extraction','hybrid'):
                attempt=ledger.record(stage,f) if stage!='extraction' else None
                require(source_hashes(c)==plan['sources'],'Source changed before worker')
                require(shutil.disk_usage(ROOT).free>=c['resources']['minimum_free_disk_bytes'],'Free disk below 16 GiB; no retry')
                dump(dest/(stage+'-ticket.json'),dict(stage=stage,fold=f,fit_attempt=attempt,plan_sha256=plan_sha))
                print('FIT' if attempt else 'EXTRACTION',attempt if attempt else '', '/6' if attempt else '',stage,'fold',f,flush=True)
                with (dest/(stage+'-worker.log')).open('x',encoding='utf-8',newline='\n') as log:
                    resources=launch(c,stage,log,ref,f)
                result=load(dest/(stage+'-result.json'))
                require(result['status']=='completed' and result['stage']==stage and result['fold']==f
                    and all(result[k] is False for k in FLAGS),'Worker result/scope mismatch')
                dump(dest/(stage+'-resources.json'),resources)
                if stage!='extraction': completed+=1
            encoder=load(dest/'encoder-result.json'); hybrid_result=load(dest/'hybrid-result.json')
            baseline=ctx['reference']['folds'][f]
            row=dict(fold=f,selected_epoch=encoder['selected_epoch'],direct_inner=encoder['inner'],
                hybrid_training=hybrid_result['training'],hybrid_inner=hybrid_result['inner'],
                C03_inner=baseline['C03_inner'],C02_inner=baseline['C02_inner'],LR_inner=baseline['LR_inner'],
                hybrid_minus_C03_macro=hybrid_result['inner']['metrics']['macro']-baseline['C03_inner']['metrics']['macro'])
            reports.append(row)
            print('R66D01FIX1_FOLD_COMPLETE',f,json.dumps(dict(hybrid_macro=row['hybrid_inner']['metrics']['macro'],
                C03_macro=row['C03_inner']['metrics']['macro'],difference=row['hybrid_minus_C03_macro'])),flush=True)
        require(completed==len(ledger.attempts)==6,'D01 completed fit ledger mismatch')
        require(source_hashes(c)==plan['sources'],'Final source contract mismatch')
        for name,pin in plan['inputs'].items(): checked(name,pin)
        mean=lambda name: float(np.mean([r[name]['metrics']['macro'] for r in reports]))
        report=dict(policy=POLICY,run=ref,status='completed_exploratory_inner_selection_only',new_completed_fits=6,
            completed_encoder_fits=3,completed_hybrid_fits=3,new_feature_fits=0,new_urgency_fits=0,
            cumulative_completed_97_fits=385,unused_nested_inner_fits=24,mean_direct_inner_macro=mean('direct_inner'),
            mean_hybrid_inner_macro=mean('hybrid_inner'),mean_C03_inner_macro=mean('C03_inner'),mean_reused_LR_inner_macro=mean('LR_inner'),
            folds=reports,inner_means_are_not_independent_OOF_estimates=True,
            sampling_and_auxiliary_loss_effects_are_combined=True,automatic_next_experiment=False,
            outer_scoring_performed=False,independent_acceptance_assessed=False,minimum_acceptance_targets_changed=False,**FLAGS)
        dump(run/'report.json',report)
        dump(run/'manifest.json',dict(policy=POLICY,status='completed',files={name:digest(file_path(ref+'/'+name)) for name in sorted(all_outputs())},**FLAGS))
        manifest_sha=digest(run/'manifest.json')
        dump(ROOT/c['completion'],dict(policy=POLICY,run=ref,manifest_sha256=manifest_sha,**FLAGS))
    except BaseException as exc:
        if not (run/'failure.json').exists() and not (run/'manifest.json').exists():
            dump(run/'failure.json',dict(status='failed_preserved_no_retry',error_type=type(exc).__name__,
                accepted_completed_fits=completed,attempts=[dict(stage=s,fold=f) for s,f in ledger.attempts],
                partial_accounting_requires_reconciliation=True,**FLAGS))
        print('R66D01FIX1_STOPPED_NO_AUTOMATIC_RETRY',ref,flush=True); raise
    print(json.dumps(dict(run=ref,manifest_sha256=manifest_sha,new_completed_fits=6,cumulative_completed_97_fits=385,
        mean_hybrid_inner_macro=report['mean_hybrid_inner_macro'],mean_C03_inner_macro=report['mean_C03_inner_macro'],
        unused_nested_inner_fits=24,outer_scoring_performed=False,independent_acceptance_assessed=False,**FLAGS),indent=2))
    print('R66D01FIX1_COMPLETE_INNER_RESEARCH_ONLY',flush=True)
    status(c,verify=True)

def status(c,verify=False):
    require((ROOT/c['claim']).exists(),'D01 not started')
    claim=load(file_path(c['claim'])); require(claim['policy']==POLICY,'Claim policy')
    ref=claim['run']; run=run_path(ref)
    if not (ROOT/c['completion']).exists():
        result=dict(run=ref,status='incomplete_no_automatic_retry',new_fits_this_invocation=0)
        if (run/'failure.json').exists(): result['failure']=load(file_path(ref+'/failure.json'))
        print(json.dumps(result,indent=2),flush=True)
        require(not verify,'Incomplete D01; do not remove claim or retry'); return None
    completion=load(file_path(c['completion']))
    require(completion['policy']==POLICY and completion['run']==ref,'Completion identity')
    manifest=load(checked(ref+'/manifest.json',completion['manifest_sha256']))
    require(manifest['status']=='completed' and manifest['policy']==POLICY
        and set(manifest['files'])==all_outputs() and all(manifest[k] is False for k in FLAGS),'D01 manifest inventory/scope')
    for name,pin in manifest['files'].items(): checked(ref+'/'+name,pin)
    plan=load(checked(ref+'/plan.json',claim['plan_sha256'])); report=load(file_path(ref+'/report.json'))
    from src.ml.research_r66_d01_fix1_runtime import validate_parent
    require(plan['parent_failure_reconciliation']==validate_parent(c),'FIX1 parent evidence changed')
    probe=plan['runtime_probe']
    checked(probe['path'],probe['sha256']); checked(probe['resources_path'],probe['resources_sha256'])
    require(plan['sources']==source_hashes(c) and report['new_completed_fits']==6
        and report['cumulative_completed_97_fits']==385 and report['unused_nested_inner_fits']==24
        and all(report[k] is False for k in FLAGS),'D01 source/accounting mismatch')
    from src.ml.research_r66_d01 import counters
    for f in (0,1,2):
        for e in (1,2,3):
            prefix=f'fold{f}/epoch{e}/'; meta=load(file_path(ref+'/'+prefix+'state.json'))
            receipt=load(file_path(ref+'/'+prefix+'receipt.json'))
            counters(e,meta['fit_rows'],meta['optimizer_steps'],meta['completed_aux_batches'],meta['next_draw_index'],meta['accumulation_pending'])
            require(receipt['status']=='committed' and all(receipt['files'][n]==manifest['files'][prefix+n] for n in receipt['files']),'Epoch receipt/manifest mismatch')
    print(json.dumps(dict(run=ref,manifest_sha256=completion['manifest_sha256'],verified_files=len(manifest['files']),
        verified_epoch_states=9,new_fits_this_invocation=0,cumulative_completed_97_fits=385,unused_nested_inner_fits=24,
        verification_scope='sealed_artifacts_and_sources_no_model_loading_or_metric_recalculation',**FLAGS),indent=2),flush=True)
    print('R66D01FIX1_VERIFY_OK_NO_FIT',flush=True)
    return ref,run,manifest,completion

def export_json(c,destination):
    result=status(c,verify=True); ref,run,manifest,completion=result
    destination=Path(destination).resolve()
    require(destination.suffix.lower()=='.zip' and destination.parent.is_dir() and not destination.exists(),'Results ZIP target must be new in existing directory')
    names=public_json_outputs()
    require(names<=set(manifest['files']) and all(n.endswith('.json') and not n.endswith('/scope.json') for n in names),'Public export inventory')
    with zipfile.ZipFile(destination,'x',compression=zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(names): archive.writestr(name,file_path(ref+'/'+name).read_bytes())
        export=dict(source_run=ref,full_local_manifest_sha256=completion['manifest_sha256'],
            files={name:manifest['files'][name] for name in sorted(names)},private_artifacts_included=False,
            local_binary_and_prediction_verification_required=True,**FLAGS)
        archive.writestr('export-manifest.json',json.dumps(export,sort_keys=True,indent=2)+'\n')
    print('R66D01FIX1_JSON_EXPORT_OK_NO_FIT',str(destination),flush=True)
