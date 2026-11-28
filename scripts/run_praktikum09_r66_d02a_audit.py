"""D02A: ручной zero-fit runner. Только уже сохранённые данные train research."""
import argparse
import csv
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import re
import sys
from uuid import uuid4
import zipfile
sys.dont_write_bytecode=True
from src.ml.research_r66_d02a import (CLASSES,CANDIDATES,PAIRS,FLAGS,COUNTERS,require,
    check_scopes,read_predictions,metrics,verify_metrics,paired,private_case)
from src.ml.research_r66_d02a_io import (ROOT,CONFIG,LOCK,POLICY,file_path,digest,load,dump,
    id_hash,configuration,source_hashes,audit_guard,preflight,data_context)

OUTPUTS={'plan.json','report.json',*[f'fold{f}/{n}' for f in (0,1,2) for n in ('report.json','cases.csv')]}
PUBLIC={'plan.json','report.json',*[f'fold{f}/report.json' for f in (0,1,2)]}

def run(c,writes):
    if (ROOT/c['claim']).exists():
        status(c,False); print('R66D02A_EXISTING_CLAIM_NO_RETRY',flush=True); return
    require(not (ROOT/c['completion']).exists(),'D02A orphan completion')
    sources=preflight(c)
    ref='runs/p097r66d02a-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]
    dest=ROOT/ref; writes.extend([dest,ROOT/c['claim'],ROOT/c['completion']]); dest.mkdir(exist_ok=False)
    plan=dict(policy=POLICY,run=ref,input_sha256=c['input_sha256'],source_sha256=sources,
        manual_execution_authorized=True,assistant_execution_authorized=False,
        exploratory_inner_post_selection_analysis=True,no_new_threshold_or_checkpoint_selection=True,
        native_labels_unchanged=True,AI_observations_are_not_ground_truth=True,
        human_verification_not_inferred=True,manual_CSV_annotation_required=False,
        raw_ticket_text_used=False,model_cache_files_read=False,acceptance=c['acceptance'],**COUNTERS,**FLAGS)
    dump(dest/'plan.json',plan)
    dump(ROOT/c['claim'],dict(policy=POLICY,run=ref,plan_sha256=digest(dest/'plan.json'),**COUNTERS,**FLAGS))
    print('R66D02A_RUN',ref,flush=True)
    try:
        truth,native,groups=data_context(c); fold_reports=[]; inner_sets=[]
        for spec in c['folds']:
            f=spec['fold']; scope=load(file_path(spec['scope'])); tr,iv=scope['train_ids'],scope['inner_ids']
            check_scopes(tr,iv,f,native,groups,truth)
            require(id_hash(tr)==spec['fit_id_sha256'] and id_hash(iv)==spec['inner_id_sha256'],'D02A frozen inner scope identity')
            weights=None
            for tag,name in spec['features'].items():
                feature=load(file_path(name))
                require(feature['fold']==f and feature['feature_fit_scope']=='inner_train_only'
                    and feature['fit_ids_sha256']==id_hash(tr) and feature['inner_ids_sha256']==id_hash(iv),
                    'D02A reference feature scope mismatch')
                if weights is None: weights=feature['weights']
                else: require(weights==feature['weights'],'D02A W03 references differ')
            predictions={}; measures={}; stored={}
            for tag in CANDIDATES:
                with file_path(spec['predictions'][tag]).open(encoding='utf-8-sig',newline='') as stream:
                    predictions[tag]=read_predictions(stream,iv,f,native)
                stored[tag]=load(file_path(spec['results'][tag]))
                require(stored[tag]['status']=='completed' and stored[tag]['fold']==f
                    and all(stored[tag][k] is False for k in FLAGS),'D02A candidate result scope')
                measures[tag]=metrics(iv,truth,predictions[tag],weights)
                verify_metrics(measures[tag],stored[tag]['inner'])
            comparisons={}
            for candidate,reference in PAIRS:
                key=candidate+'_vs_'+reference
                comparisons[key]={label:paired([i for i in iv if label=='ALL' or truth[i]==label],truth,groups,
                    predictions[candidate],predictions[reference]) for label in ('ALL',*CLASSES)}
            supports={label:sum(truth[i]==label for i in tr) for label in CLASSES}
            for tag in ('D01_HYBRID','D01_DIRECT'):
                require({p['label']:p['support'] for p in stored[tag]['training']['metrics']['per_class']}==supports,
                    'D02A native training support mismatch')
            generalization={tag:dict(training=stored[tag]['training'],inner=stored[tag]['inner'])
                for tag in ('D01_HYBRID','D01_DIRECT','C03_MLP')}
            record=dict(fold=f,inner_rows=len(iv),train_rows=len(tr),
                inner_unique_groups=len({groups[i] for i in iv}),train_unique_groups=len({groups[i] for i in tr}),
                native_train_support=supports,
                rare_class_unique_groups={label:dict(train=len({groups[i] for i in tr if truth[i]==label}),
                    inner=len({groups[i] for i in iv if truth[i]==label})) for label in ('1','3','12')},
                metrics=measures,comparisons=comparisons,generalization=generalization,
                score_differences_are_uncalibrated_diagnostics=True,**COUNTERS,**FLAGS)
            fold_dest=dest/f'fold{f}'; fold_dest.mkdir(exist_ok=False)
            dump(fold_dest/'report.json',record)
            with (fold_dest/'cases.csv').open('x',encoding='utf-8',newline='') as stream:
                first=private_case(iv[0],f,native,groups,truth,predictions)
                writer=csv.DictWriter(stream,fieldnames=list(first)); writer.writeheader(); writer.writerow(first)
                for i in iv[1:]: writer.writerow(private_case(i,f,native,groups,truth,predictions))
            fold_reports.append(dict(fold=f,aggregate_report=f'fold{f}/report.json',
                inner_rows=len(iv),metrics=measures,
                rare_class_unique_groups=record['rare_class_unique_groups'],
                paired_cohort_counts={pair:{label:{name:value['rows'] for name,value in item['cohorts'].items()}
                    for label,item in rows.items()} for pair,rows in comparisons.items()}))
            inner_sets.append(set(iv))
            print('R66D02A_FOLD_COMPLETE',f,json.dumps(dict(matched_rows=len(iv),
                C03_only_correct=comparisons['D01_HYBRID_vs_C03_MLP']['ALL']['cohorts']['reference_only_correct']['rows'],
                D01_only_correct=comparisons['D01_HYBRID_vs_C03_MLP']['ALL']['cohorts']['candidate_only_correct']['rows'])),flush=True)
        source_hashes(c)
        for n,pin in c['input_sha256'].items(): require(digest(file_path(n))==pin,'D02A input changed during audit')
        overlaps=[dict(folds=[a,b],shared_inner_ids=len(inner_sets[a]&inner_sets[b]),
            shared_inner_groups=len({groups[i] for i in inner_sets[a]}&{groups[i] for i in inner_sets[b]}))
            for a,b in ((0,1),(0,2),(1,2))]
        report=dict(policy=POLICY,status='completed_zero_fit_paired_audit',run=ref,
            folds=fold_reports,cross_fold_overlap=overlaps,
            mean_inner_macro={tag:sum(row['metrics'][tag]['macro'] for row in fold_reports)/3 for tag in CANDIDATES},
            total_inner_evaluation_occurrences=sum(map(len,inner_sets)),
            distinct_inner_ids=len(set.union(*inner_sets)),pooled_independent_OOF_metrics_computed=False,
            candidate_selection_or_acceptance_performed=False,new_training_authorized=False,
            native_labels_unchanged=True,AI_observations_are_not_ground_truth=True,
            manual_CSV_annotation_required=False,private_case_CSV_exported=False,
            **COUNTERS,**FLAGS)
        dump(dest/'report.json',report)
        dump(dest/'manifest.json',dict(policy=POLICY,status='completed',
            files={n:digest(file_path(ref+'/'+n)) for n in sorted(OUTPUTS)},**COUNTERS,**FLAGS))
        dump(ROOT/c['completion'],dict(policy=POLICY,run=ref,manifest_sha256=digest(dest/'manifest.json'),**COUNTERS,**FLAGS))
    except BaseException as exc:
        if not (dest/'failure.json').exists() and not (dest/'manifest.json').exists():
            dump(dest/'failure.json',dict(status='failed_preserved_no_retry',error_type=type(exc).__name__,**COUNTERS,**FLAGS))
        print('R66D02A_STOPPED_NO_AUTOMATIC_RETRY',ref,flush=True); raise
    print('R66D02A_PAIRED_AUDIT_COMPLETE_NO_FIT',flush=True)
    status(c,True)

def status(c,verify):
    claim=load(file_path(c['claim'])); ref=claim['run']
    require(claim['policy']==POLICY and re.fullmatch(r'runs/p097r66d02a-\d{8}T\d{6}Z-[a-f0-9]{8}',ref),'D02A claim identity')
    if not (ROOT/c['completion']).exists():
        print(json.dumps(dict(run=ref,status='incomplete_no_retry',**COUNTERS,**FLAGS),indent=2))
        require(not verify,'D02A incomplete; preserve claim'); return
    completion=load(file_path(c['completion'])); require(completion['run']==ref and completion['policy']==POLICY,'D02A completion identity')
    manifest_path=file_path(ref+'/manifest.json'); require(digest(manifest_path)==completion['manifest_sha256'],'D02A manifest pin')
    manifest=load(manifest_path); require(manifest['status']=='completed' and set(manifest['files'])==OUTPUTS,'D02A output inventory')
    for n,pin in manifest['files'].items(): require(digest(file_path(ref+'/'+n))==pin,'D02A output changed: '+n)
    plan=load(file_path(ref+'/plan.json')); report=load(file_path(ref+'/report.json'))
    require(plan['source_sha256']==source_hashes(c) and plan['input_sha256']==c['input_sha256'],'D02A source/input linkage')
    require(all(report[k]==v for k,v in {**COUNTERS,**FLAGS}.items()),'D02A accounting/isolation')
    print(json.dumps(dict(run=ref,manifest_sha256=completion['manifest_sha256'],verified_files=len(OUTPUTS),**COUNTERS,**FLAGS),indent=2))
    print('R66D02A_VERIFY_OK_NO_FIT',flush=True)
    return ref,manifest,completion

def export(c,target):
    ref,manifest,completion=status(c,True); p=Path(target).resolve()
    require(p.suffix.lower()=='.zip' and p.parent.is_dir() and not p.exists(),'D02A results ZIP must be new')
    with zipfile.ZipFile(p,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for n in sorted(PUBLIC): z.writestr(n,file_path(ref+'/'+n).read_bytes())
        z.writestr('export-manifest.json',json.dumps(dict(source_run=ref,
            full_local_manifest_sha256=completion['manifest_sha256'],files={n:manifest['files'][n] for n in sorted(PUBLIC)},
            private_artifacts_included=False,case_CSVs_included=False,**COUNTERS,**FLAGS),sort_keys=True,indent=2)+'\n')
    print('R66D02A_JSON_EXPORT_OK_NO_FIT',str(p),flush=True)

def main():
    p=argparse.ArgumentParser(description='D02A paired errors: zero fits, no models, no cache inference')
    modes=p.add_mutually_exclusive_group(required=True)
    for flag in ('preflight','run','verify','status'): modes.add_argument('--'+flag,action='store_true')
    modes.add_argument('--export-json',metavar='NEW_ZIP_PATH')
    a=p.parse_args(); c=configuration()
    require(Path.cwd().resolve()==ROOT and sys.version.split()[0]==c['cpu_python']
        and Path(sys.executable).resolve()==(ROOT/'.venv/Scripts/python.exe').resolve(),'D02A repository/CPU Python required')
    writes=[]
    if a.export_json: writes.append(Path(a.export_json).resolve())
    allowed={*c['input_sha256'],*c['source_prerequisites'],*load(file_path(LOCK))['files'],LOCK,CONFIG,c['claim'],c['completion']}
    if (ROOT/c['claim']).exists():
        claim=load(file_path(c['claim'])); ref=claim['run']
        require(re.fullmatch(r'runs/p097r66d02a-\d{8}T\d{6}Z-[a-f0-9]{8}',ref),'D02A claim reference')
        allowed.update(ref+'/'+n for n in OUTPUTS|{'manifest.json','failure.json'})
    audit_guard(allowed,writes)
    if a.preflight: preflight(c)
    elif a.run: run(c,writes)
    elif a.export_json: export(c,a.export_json)
    else: status(c,a.verify)

if __name__=='__main__': main()
