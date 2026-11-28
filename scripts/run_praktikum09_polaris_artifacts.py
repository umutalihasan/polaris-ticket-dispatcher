"""Ровно два разрешённых full-train artifacts; ручной запуск, без validation."""
import os
import sys
sys.dont_write_bytecode=True
for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import time
from uuid import uuid4
import zipfile
import psutil
from src.ml.polaris_artifact_contract import (POLICY,SPECS,TARGETS,FLAGS,OUTPUTS,PUBLIC,
    require,check_run,candidate_id,accounting,check_reload)
from src.ml.polaris_artifact_io import (ROOT,CONFIG,LOCK,path,digest,load,dump,
    configuration,environment,sources,preflight,guard,allowed_inputs,run_inputs,export_target)

def ledger(ref):
    started=sum((ROOT/ref/f'tasks/{t}/fit-started.json').is_file() for t in SPECS)
    returned=sum((ROOT/ref/f'tasks/{t}/fit-returned.json').is_file() for t in SPECS)
    return accounting(returned,started)

def supervise(c,task,ref,commands):
    cmd=[sys.executable,'-B','-m','scripts.run_praktikum09_polaris_artifacts','--worker-task',task,'--run-ref',ref]
    commands.update((tuple(cmd),subprocess.list2cmdline(cmd))); scratch=ROOT/ref/'runtime'/task
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',P09_ARTIFACT_CHILD='1',MPLBACKEND='Agg',
        MPLCONFIGDIR=str(scratch/'mplconfig'),TEMP=str(scratch/'temp'),TMP=str(scratch/'temp'),
        TMPDIR=str(scratch/'temp'),JOBLIB_TEMP_FOLDER=str(scratch/'temp'))
    begin=time.monotonic(); peak=0; last=begin; outcome='ok'; returncode=None
    process=subprocess.Popen(cmd,executable=sys.executable,cwd=ROOT,env=env)
    try:
        monitor=psutil.Process(process.pid)
        while True:
            try:
                mem=monitor.memory_info(); peak=max(peak,int(mem.rss),int(getattr(mem,'peak_wset',0)))
            except psutil.NoSuchProcess: pass
            elapsed=time.monotonic()-begin
            if peak>c['resources']['rss_limit_bytes']: outcome='RSS_LIMIT'; break
            if elapsed>c['resources']['timeout_seconds']: outcome='TIMEOUT'; break
            returncode=process.poll()
            if returncode is not None:
                if returncode!=0: outcome='WORKER_EXIT'
                break
            if time.monotonic()-last>=c['resources']['heartbeat_seconds']:
                print('P09_ARTIFACT_HEARTBEAT',task,'seconds',round(elapsed,1),'observed_RSS_MiB',round(peak/1024**2,1),flush=True)
                last=time.monotonic()
            time.sleep(.05)
    finally:
        if process.poll() is None: process.kill()
        returncode=process.wait()
    record=dict(status=outcome,returncode=returncode,task=task,worker_pid=process.pid,
        worker_wall_seconds=time.monotonic()-begin,observed_peak_RSS_bytes=peak,
        rss_limit_bytes=c['resources']['rss_limit_bytes'],timeout_seconds=c['resources']['timeout_seconds'],
        rss_enforcement='OS_peak_and_sampled_not_hard_cap',**FLAGS)
    dump(ROOT/ref/f'tasks/{task}/monitor.json',record)
    require(outcome=='ok' and returncode==0,'P09 artifact worker failed; preserve claim, no automatic retry')
    result=load(path(ref+f'/tasks/{task}/result.json'))
    observed=result['resources']['observed_OS_peak_RSS_bytes']
    require(observed<=c['resources']['rss_limit_bytes'],'P09 artifact returned OS peak exceeded limit')
    return result

def run(c,writes,commands):
    if (ROOT/c['claim']).exists():
        status(c,False); print('P09_ARTIFACT_EXISTING_CLAIM_NO_RETRY',flush=True); return
    require(not (ROOT/c['completion']).exists(),'P09 artifact orphan completion')
    ss=preflight(c)
    ref='runs/p097polarisart-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]
    dest=ROOT/ref; writes.extend([dest,ROOT/c['claim'],ROOT/c['completion']]); dest.mkdir(exist_ok=False)
    for n in ('models','tasks','runtime'): (dest/n).mkdir()
    for task in SPECS:
        (dest/'tasks'/task).mkdir(); (dest/'runtime'/task).mkdir()
        for n in ('temp','mplconfig'): (dest/'runtime'/task/n).mkdir()
    plan=dict(policy=POLICY,run=ref,source_sha256=ss,input_sha256=c['input_sha256'],
        specs=SPECS,fit_budget=2,authorization=c['authorization'],resources=c['resources'],
        feature_policy=c['feature_policy'],training_authorized=True,execution_by='user',
        assistant_execution_authorized=False,selection='approved_pair_for_artifact_generation_not_global_freeze',
        independent_generalization_or_acceptance_assessed=False,
        new_Endava_fits=0,new_search_fits=0,new_CV_fits=0,new_encoder_training=0,
        nested_reserve_untouched=24,formal_validation_reload_completed=False,
        runtime_scratch_scope='TEMP_and_Matplotlib_support_only_excluded_from_evidence_inventory',**FLAGS)
    dump(dest/'plan.json',plan)
    dump(ROOT/c['claim'],dict(policy=POLICY,run=ref,plan_sha256=digest(dest/'plan.json'),fit_budget=2,**FLAGS))
    print('P09_ARTIFACT_RUN',ref,flush=True)
    results={}
    try:
        for ordinal,task in enumerate(SPECS,1):
            dump(dest/f'tasks/{task}/attempt.json',dict(run=ref,task=task,ordinal=ordinal,
                candidate=candidate_id(SPECS[task]),fit_budget=2,retry_allowed=False,**FLAGS))
            print('FIT',ordinal,'/2',candidate_id(SPECS[task]),flush=True)
            results[task]=supervise(c,task,ref,commands)
        counts=ledger(ref); require(counts['new_completed_fits']==counts['fit_calls_started']==2,'P09 artifact ledger completion')
        require(sources(c)==ss,'P09 artifact sources changed before sealing')
        for n,pin in c['input_sha256'].items(): require(digest(path(n))==pin,'P09 artifact input changed before sealing')
        smoke=dict(matched_models=sum(r['synthetic_reload_smoke']['matched'] for r in results.values()),
            expected_models=2,input=c['synthetic_input'],models={t:r['synthetic_reload_smoke'] for t,r in results.items()},
            source='authored_synthetic_input_no_ground_truth',formal_slide19_validation_check=False,**FLAGS)
        dump(dest/'reload-smoke.json',smoke)
        meta=dict(policy=POLICY,run=ref,profile_id='polaris-support-v1',taxonomy_version='1.0.0',
            model_version=ref.rsplit('/',1)[1],models={TARGETS[t]:{k:r[k] for k in ('candidate','spec','classes',
                'classifier_params','class_weights','sample_weights_used','feature_policy','score_semantics',
                'model_path','model_sha256','model_bytes','train_sha256','train_rows','train_label_counts')}
                for t,r in results.items()},source_sha256=ss,environment=c['packages']|{'python':c['cpu_python']},
            raw_probabilities_calibrated=False,priority_confidence=None,
            mixed_LR_SVC_API_adapter_verified=False,**counts,**FLAGS)
        dump(dest/'metadata.json',meta)
        report=dict(policy=POLICY,status='completed_train_only_artifact_generation',run=ref,
            results={t:{k:r[k] for k in ('candidate','train_metrics','train_loss_diagnostic','historical_train_OOF_metrics',
                'apparent_generalization_gap','resources','score_semantics','model_bytes','model_sha256')}
                for t,r in results.items()},synthetic_reload_matches=2,formal_validation_reload_matches=None,
            raw_train_text_or_record_predictions_exported=False,old_OOF_recomputed=False,
            overfitting_absence_claimed=False,hyperparameters_or_selection_changed=False,
            independent_acceptance_assessed=False,course_delivery_complete=False,API_integration_complete=False,
            automatic_next_experiment=False,**counts,**FLAGS)
        dump(dest/'report.json',report)
        dump(dest/'manifest.json',dict(policy=POLICY,status='completed',
            files={n:digest(path(ref+'/'+n)) for n in sorted(OUTPUTS)},**counts,**FLAGS))
        dump(ROOT/c['completion'],dict(policy=POLICY,run=ref,manifest_sha256=digest(dest/'manifest.json'),**counts,**FLAGS))
    except BaseException as exc:
        if not (dest/'failure.json').exists() and not (dest/'manifest.json').exists():
            dump(dest/'failure.json',dict(status='failed_preserved_no_retry',error_type=type(exc).__name__,**ledger(ref),**FLAGS))
        print('P09_ARTIFACT_STOPPED_NO_RETRY',ref,flush=True); raise
    print('P09_ARTIFACT_COMPLETE_TRAIN_ONLY',flush=True); status(c,True)

def status(c,verify):
    claim=load(path(c['claim'])); ref=claim['run']; check_run(ref)
    require(claim['policy']==POLICY and claim['fit_budget']==2,'P09 artifact claim policy/budget')
    if not (ROOT/c['completion']).exists():
        print(json.dumps(dict(run=ref,status='incomplete_preserve_claim_no_retry',**ledger(ref),**FLAGS),indent=2))
        require(not verify,'P09 artifact incomplete; no verification success'); return
    end=load(path(c['completion']))
    require(end['run']==ref and end['policy']==POLICY
        and digest(path(ref+'/manifest.json'))==end['manifest_sha256'],'P09 artifact completion seal')
    m=load(path(ref+'/manifest.json'))
    require(m['status']=='completed' and m['policy']==POLICY and set(m['files'])==OUTPUTS,'P09 artifact output inventory')
    for n,pin in m['files'].items(): require(digest(path(ref+'/'+n))==pin,'P09 artifact output hash mismatch: '+n)
    plan=load(path(ref+'/plan.json')); report=load(path(ref+'/report.json'))
    require(digest(path(ref+'/plan.json'))==claim['plan_sha256'] and plan['source_sha256']==sources(c)
        and plan['input_sha256']==c['input_sha256'],'P09 artifact source/plan linkage')
    require(report['new_completed_fits']==2 and report['cumulative_completed_97_fits']==387
        and report['unused_nested_inner_fits']==24 and all(report[k] is False for k in FLAGS),
        'P09 artifact accounting/isolation')
    meta=load(path(ref+'/metadata.json')); smoke=load(path(ref+'/reload-smoke.json'))
    require(all(record[k] is False for record in (plan,meta,report,m,end) for k in FLAGS),
        'P09 artifact isolation chain')
    require(all(record['new_completed_fits']==2 and record['unused_nested_inner_fits']==24
        and record['cumulative_completed_97_fits']==387 for record in (meta,report,m,end)),
        'P09 artifact final accounting chain')
    require(meta['source_sha256']==plan['source_sha256'] and smoke['matched_models']==2
        and smoke['formal_slide19_validation_check'] is False,'P09 artifact metadata/smoke lineage')
    for task in SPECS:
        result=load(path(ref+f'/tasks/{task}/result.json'))
        receipt=load(path(ref+f'/tasks/{task}/fit-returned.json'))
        model_name='models/'+TARGETS[task]+'.joblib'; entry=meta['models'][TARGETS[task]]
        require(result['status']=='completed' and result['candidate']==candidate_id(SPECS[task])
            and result['spec']==SPECS[task] and receipt['fit_call_returned'] is True
            and receipt['convergence_warning'] is False,'P09 artifact model completion receipt')
        require(result['model_sha256']==entry['model_sha256']==m['files'][model_name]
            and entry['model_path']==model_name and entry['train_sha256']==c['input_sha256'][c['train']]
            and entry['train_rows']==16153 and set(entry['classes'])==set(c['label_counts'][task]),
            'P09 artifact model/metadata/train linkage')
        check_reload(result['synthetic_reload_smoke']['before'],result['synthetic_reload_smoke']['after'])
    print(json.dumps(dict(run=ref,manifest_sha256=end['manifest_sha256'],verified_files=len(OUTPUTS),
        new_fits_during_verification=0,model_objects_loaded_during_verification=0,**ledger(ref),**FLAGS),indent=2),flush=True)
    print('P09_ARTIFACT_VERIFY_OK_NO_FIT',flush=True); return ref,m,end

def export(c,target):
    ref,m,end=status(c,True); p=export_target(target)
    with zipfile.ZipFile(p,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for n in sorted(PUBLIC): z.writestr(n,path(ref+'/'+n).read_bytes())
        z.writestr('export-manifest.json',json.dumps(dict(source_run=ref,
            full_local_manifest_sha256=end['manifest_sha256'],files={n:m['files'][n] for n in sorted(PUBLIC)},
            model_artifact_sha256={n:m['files'][n] for n in sorted(OUTPUTS-PUBLIC)},
            model_files_included=False,raw_records_included=False,**ledger(ref),**FLAGS),sort_keys=True,indent=2)+'\n')
    print('P09_ARTIFACT_JSON_EXPORT_OK',str(p),flush=True)

def main():
    parser=argparse.ArgumentParser(description='Approved two full-train Polaris artifacts; validation stays closed')
    modes=parser.add_mutually_exclusive_group(required=True)
    for flag in ('preflight','run','verify','status'): modes.add_argument('--'+flag,action='store_true')
    modes.add_argument('--export-json',metavar='NEW_ZIP_PATH'); modes.add_argument('--worker-task',choices=list(SPECS),help=argparse.SUPPRESS)
    parser.add_argument('--run-ref',help=argparse.SUPPRESS)
    args=parser.parse_args(); c=configuration(); environment(c)
    writes=[]; commands=set(); allowed=allowed_inputs(c); scratch=[]
    if args.export_json: writes.append(export_target(args.export_json))
    if (ROOT/c['claim']).exists():
        ref=load(path(c['claim']))['run']; check_run(ref); allowed.update(run_inputs(ref))
    if args.worker_task:
        check_run(args.run_ref)
        require((ROOT/c['claim']).is_file() and load(path(c['claim']))['run']==args.run_ref
            and not (ROOT/c['completion']).exists(),'P09 artifact worker claim not active')
        writes.append(ROOT/args.run_ref); scratch.append(ROOT/args.run_ref/'runtime'/args.worker_task)
        require(os.environ.get('MPLCONFIGDIR')==str(scratch[0]/'mplconfig')
            and os.environ.get('TEMP')==str(scratch[0]/'temp'),'P09 artifact worker scratch environment')
    guard(allowed,writes,commands,scratch)
    if args.worker_task:
        from src.ml.polaris_artifact_worker import work
        try: work(c,args.worker_task,args.run_ref)
        except BaseException as exc:
            message=str(exc) if str(exc).startswith('P09') else 'details_omitted_to_avoid_source_text'
            print('P09_ARTIFACT_WORKER_STOPPED',args.worker_task,type(exc).__name__,message,flush=True); sys.exit(1)
    elif args.preflight: preflight(c)
    elif args.run: run(c,writes,commands)
    elif args.export_json: export(c,args.export_json)
    else: status(c,args.verify)

if __name__=='__main__': main()
