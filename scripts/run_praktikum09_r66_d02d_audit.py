"""D02D: запуск пользователем; fixed cache, 0 fits и 0 encoder forwards."""
import os
import sys
sys.dont_write_bytecode=True
for key in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import re
import time
from uuid import uuid4
import zipfile
import numpy as np
import psutil
from threadpoolctl import threadpool_limits
from src.ml.research_r66_d02a import FLAGS,COUNTERS,check_scopes,require
from src.ml.research_r66_d02d import (VIEWS,ENCODERS,LABELS,validity_masks,intersection_mask,
    normalized_view_rows,neighbor_geometry,grouped_axes,pool_coverage)
from src.ml.research_r66_d02d_io import (ROOT,CONFIG,LOCK,POLICY,file_path,digest,load,dump,
    id_hash,data_context,configuration,source_hashes,preflight,audit_guard,open_array,queries)

OUTPUTS={'plan.json','report.json',*[f'fold{f}/{n}' for f in (0,1,2) for n in ('report.json','queries.jsonl')]}
PUBLIC={'plan.json','report.json',*[f'fold{f}/report.json' for f in (0,1,2)]}
PATTERN=r'runs/p097r66d02d-\d{8}T\d{6}Z-[a-f0-9]{8}'

def run(c,writes):
    if (ROOT/c['claim']).exists():
        status(c,False); print('R66D02D_EXISTING_CLAIM_NO_RETRY',flush=True); return
    require(not (ROOT/c['completion']).exists(),'D02D orphan completion')
    sources=preflight(c)
    ref='runs/p097r66d02d-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]
    dest=ROOT/ref; writes.extend([dest,ROOT/c['claim'],ROOT/c['completion']]); dest.mkdir(exist_ok=False)
    plan=dict(policy=POLICY,run=ref,input_sha256=c['input_sha256'],source_sha256=sources,
        views=c['views'],ks=c['ks'],query_policy=c['query_policy'],pool_policy=c['pool_policy'],
        resources=c['resources'],acceptance=c['acceptance'],AI_review_provenance=c['AI_review_provenance'],
        manual_execution_authorized=True,assistant_execution_authorized=False,
        field_slices=dict(J02=[0,768],SUBJECT=[0,384],BODY=[384,768]),
        normalization='per_view_L2_float64_no_fitted_transform',
        all_six_views_share_identical_inner_train_pool=True,
        historical_natural_pool_confounds_reported_separately=True,
        all_query_occurrences_in_primary_hit_denominator=True,
        tie_policy='descending_cosine_then_lexicographic_ID_no_label_tie_break',
        zero_vector_is_not_proof_of_empty_source_field=True,
        AI_observations_are_not_ground_truth=True,human_verification_performed=False,
        native_labels_unchanged=True,manual_CSV_annotation_required=False,
        exploratory_post_selection_inner_analysis=True,independent_acceptance_assessed=False,
        raw_ticket_text_used=False,new_embedding_cache_written=False,
        automatic_candidate_selection=False,new_training_authorized=False,**COUNTERS,**FLAGS)
    dump(dest/'plan.json',plan)
    dump(ROOT/c['claim'],dict(policy=POLICY,run=ref,plan_sha256=digest(dest/'plan.json'),**COUNTERS,**FLAGS))
    begin=time.monotonic(); process=psutil.Process(); peak=0
    def health():
        nonlocal peak
        memory=process.memory_info(); peak=max(peak,int(memory.rss),int(getattr(memory,'peak_wset',0)))
        require(peak<=c['resources']['rss_limit_bytes'],'D02D RSS cap exceeded; preserve claim')
        require(time.monotonic()-begin<=c['resources']['audit_wall_seconds'],'D02D wall limit exceeded; preserve claim')
    print('R66D02D_RUN',ref,flush=True)
    try:
        truth,native,groups=data_context(c)
        e0_ids=load(file_path(c['E0']['ids.json']))
        require(e0_ids==list(truth) and len(e0_ids)==33995,'D02D E0 ordered train identity')
        e0_pos={i:j for j,i in enumerate(e0_ids)}
        summaries=[]; query_sets=[]
        with threadpool_limits(limits=1):
            for spec in c['folds']:
                health(); f=spec['fold']; scope=load(file_path(spec['scope']))
                tr,iv=scope['train_ids'],scope['inner_ids']
                check_scopes(tr,iv,f,native,groups,truth)
                require(id_hash(tr)==spec['fit_id_sha256'] and id_hash(iv)==spec['inner_id_sha256']
                    and len(tr)+len(iv)==spec['rows'] and len(tr)<=c['resources']['max_pool_rows'],
                    'D02D immutable inner scope')
                old=queries(spec,iv,truth,native,groups); qids=[r['id'] for r in old]
                require(old and len(old)<=c['resources']['max_queries_per_fold'],'D02D rare query budget')
                e1_pos={i:j for j,i in enumerate(tr+iv)}
                pidx={'E0':[e0_pos[i] for i in tr],'E1':[e1_pos[i] for i in tr]}
                qidx={'E0':[e0_pos[i] for i in qids],'E1':[e1_pos[i] for i in qids]}
                arrays={}; records=[]; block=c['resources']['normalization_block']
                try:
                    arrays['E0']=open_array(c['E0']['S02-J02.npy'],33995)
                    arrays['E1']=open_array(spec['E1'],spec['rows'])
                    masks={}; raw_norms={}
                    for e in ENCODERS:
                        masks[e],raw_norms[e]=validity_masks(arrays[e],pidx[e],block,health)
                    common=intersection_mask(masks)
                    coverage=pool_coverage(tr,truth,groups,masks,common,raw_norms)
                    historical_report=load(file_path(spec['paired_report']))
                    require(coverage['natural_J02_pool_rows']==historical_report['coverage']['common_nonzero_pool_rows'],
                        'D02D historical J02 pool coverage mismatch')
                    pool_ids=[i for i,ok in zip(tr,common) if ok]
                    pool_groups=[groups[i] for i in pool_ids]; pool_labels=[truth[i] for i in pool_ids]
                    common_indices={e:[j for j,ok in zip(pidx[e],common) if ok] for e in ENCODERS}
                    for r in old:
                        records.append(dict(id=r['id'],group=r['group'],native_label=r['native_label'],
                            fold=f,native_fold=r['native_fold'],cohort=r['cohort'],
                            historical_J02={e:r[e] for e in ENCODERS},views={}))
                    for view in VIEWS:
                        pool={}; query={}; qvalid={}
                        try:
                            for e in ENCODERS:
                                pool[e],valid=normalized_view_rows(arrays[e],common_indices[e],view,block,health)
                                require(bool(valid.all()),'D02D zero vector unexpectedly entered common pool')
                                query[e],qvalid[e]=normalized_view_rows(arrays[e],qidx[e],view,block,health)
                            for n,r in enumerate(records):
                                health(); r['views'][view]={e:neighbor_geometry(pool[e],query[e][n],pool_ids,
                                    pool_groups,pool_labels,r['native_label'],r['group']) for e in ENCODERS}
                            print('R66D02D_VIEW_COMPLETE',f,view,json.dumps(dict(queries=len(records),
                                pool_rows=len(pool_ids),zero_queries={e:int((~qvalid[e]).sum()) for e in ENCODERS})),flush=True)
                        finally:
                            pool.clear(); query.clear(); qvalid.clear()
                        health()
                finally:
                    for array in arrays.values(): array._mmap.close()
                    arrays.clear()
                folder=dest/f'fold{f}'; folder.mkdir(exist_ok=False)
                with (folder/'queries.jsonl').open('x',encoding='utf-8',newline='\n') as stream:
                    for r in records: stream.write(json.dumps(r,sort_keys=True,allow_nan=False)+'\n')
                details=grouped_axes(records)
                fold_report=dict(fold=f,query_occurrences=len(records),query_unique_ids=len(set(qids)),
                    query_unique_groups=len({groups[i] for i in qids}),coverage=coverage,by_native_label=details,
                    same_queries_and_group_max_policy_in_every_view=True,
                    zero_queries_retained_in_primary_denominator=True,
                    raw_text_missingness_not_inferred_from_vectors=True,
                    independent_classifier_performance_measured=False,**COUNTERS,**FLAGS)
                dump(folder/'report.json',fold_report)
                summaries.append(dict(fold=f,query_occurrences=len(records),coverage=coverage,
                    by_native_label={label:dict(all=details[label]['all']) for label in LABELS},
                    aggregate_report=f'fold{f}/report.json'))
                query_sets.append(set(qids)); health()
                print('R66D02D_FOLD_COMPLETE',f,'queries',len(records),'common_pool',len(pool_ids),flush=True)
                del records,details,fold_report,old
        require(sum(map(len,query_sets))==c['expected_query_occurrences']
            and len(set.union(*query_sets))==c['expected_unique_queries'],'D02D complete 70/62 query identity')
        for n,pin in c['input_sha256'].items(): require(digest(file_path(n))==pin,'D02D immutable input changed')
        require(source_hashes(c)==sources,'D02D immutable source changed')
        health()
        report=dict(policy=POLICY,status='completed_zero_fit_field_ablation',run=ref,folds=summaries,
            query_occurrences=sum(map(len,query_sets)),distinct_query_ids=len(set.union(*query_sets)),
            cross_fold_overlap=[dict(folds=[a,b],shared_query_ids=len(query_sets[a]&query_sets[b])) for a,b in ((0,1),(0,2),(1,2))],
            views=list(VIEWS),pooled_independent_OOF_metrics_computed=False,
            nearest_neighbors_are_descriptive_not_a_fitted_KNN_classifier=True,
            classifier_macro_F1_improvement_claimed=False,causal_training_effect_identified=False,
            winner_selected=False,freeze_performed=False,new_training_authorized=False,
            labels_changed=False,human_verification_inferred=False,
            resources=dict(peak_rss_bytes=peak,rss_limit_bytes=c['resources']['rss_limit_bytes'],
                audit_wall_seconds=time.monotonic()-begin,wall_limit_seconds=c['resources']['audit_wall_seconds'],
                threads=1,scope='sampled_RSS_and_available_OS_peak; wall_excludes_initial_preflight'),**COUNTERS,**FLAGS)
        dump(dest/'report.json',report)
        dump(dest/'manifest.json',dict(policy=POLICY,status='completed',
            files={n:digest(file_path(ref+'/'+n)) for n in sorted(OUTPUTS)},**COUNTERS,**FLAGS))
        dump(ROOT/c['completion'],dict(policy=POLICY,run=ref,manifest_sha256=digest(dest/'manifest.json'),**COUNTERS,**FLAGS))
    except BaseException as exc:
        if not (dest/'failure.json').exists() and not (dest/'manifest.json').exists():
            dump(dest/'failure.json',dict(status='failed_preserved_no_retry',error_type=type(exc).__name__,**COUNTERS,**FLAGS))
        print('R66D02D_STOPPED_NO_AUTOMATIC_RETRY',ref,flush=True); raise
    print('R66D02D_FIELD_ABLATION_COMPLETE_NO_FIT',flush=True)
    status(c,True)

def status(c,verify):
    claim=load(file_path(c['claim'])); ref=claim['run']
    require(claim['policy']==POLICY and re.fullmatch(PATTERN,ref),'D02D claim identity')
    if not (ROOT/c['completion']).exists():
        print(json.dumps(dict(run=ref,status='incomplete_no_retry',**COUNTERS,**FLAGS),indent=2))
        require(not verify,'D02D incomplete; preserve claim'); return
    end=load(file_path(c['completion']))
    require(end['run']==ref and end['policy']==POLICY,'D02D completion identity')
    require(digest(file_path(ref+'/manifest.json'))==end['manifest_sha256'],'D02D manifest hash')
    m=load(file_path(ref+'/manifest.json'))
    require(m['policy']==POLICY and m['status']=='completed' and set(m['files'])==OUTPUTS,'D02D sealed inventory')
    for n,pin in m['files'].items(): require(digest(file_path(ref+'/'+n))==pin,'D02D output hash mismatch: '+n)
    require(digest(file_path(ref+'/plan.json'))==claim['plan_sha256'],'D02D plan/claim hash')
    plan=load(file_path(ref+'/plan.json')); report=load(file_path(ref+'/report.json'))
    require(plan['source_sha256']==source_hashes(c) and plan['input_sha256']==c['input_sha256'],'D02D source/input linkage')
    require(all(v[k]==expected for v in (plan,report,m) for k,expected in {**COUNTERS,**FLAGS}.items()),
        'D02D accounting/isolation flags')
    require(report['query_occurrences']==70 and report['distinct_query_ids']==62,'D02D report coverage')
    print(json.dumps(dict(run=ref,manifest_sha256=end['manifest_sha256'],verified_files=len(OUTPUTS),**COUNTERS,**FLAGS),indent=2))
    print('R66D02D_VERIFY_OK_NO_FIT',flush=True); return ref,m,end

def export(c,target):
    ref,m,end=status(c,True); path=Path(target).resolve()
    require(path.suffix.lower()=='.zip' and path.parent.is_dir() and not path.exists(),'D02D export path must be new')
    with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for n in sorted(PUBLIC): z.writestr(n,file_path(ref+'/'+n).read_bytes())
        z.writestr('export-manifest.json',json.dumps(dict(source_run=ref,full_local_manifest_sha256=end['manifest_sha256'],
            files={n:m['files'][n] for n in sorted(PUBLIC)},private_artifacts_included=False,
            neighbor_IDs_and_queries_included=False,embedding_arrays_included=False,**COUNTERS,**FLAGS),sort_keys=True,indent=2)+'\n')
    print('R66D02D_JSON_EXPORT_OK_NO_FIT',str(path),flush=True)

def main():
    p=argparse.ArgumentParser(description='D02D: J02/subject/body frozen-cache geometry; no fitting or forwards')
    modes=p.add_mutually_exclusive_group(required=True)
    for flag in ('preflight','run','verify','status'): modes.add_argument('--'+flag,action='store_true')
    modes.add_argument('--export-json',metavar='NEW_ZIP_PATH'); a=p.parse_args(); c=configuration()
    require(Path.cwd().resolve()==ROOT and sys.version.split()[0]==c['cpu_python']
        and Path(sys.executable).resolve()==(ROOT/'.venv/Scripts/python.exe').resolve(),'D02D actual root/CPU .venv required')
    writes=[]
    if a.export_json: writes.append(Path(a.export_json).resolve())
    allowed={*c['input_sha256'],*c['source_prerequisites'],*load(file_path(LOCK))['files'],LOCK,CONFIG,c['claim'],c['completion']}
    if (ROOT/c['claim']).exists():
        ref=load(file_path(c['claim']))['run']; require(re.fullmatch(PATTERN,ref),'D02D claim reference')
        allowed.update(ref+'/'+n for n in OUTPUTS|{'manifest.json','failure.json'})
    audit_guard(allowed,writes)
    if a.preflight: preflight(c)
    elif a.run: run(c,writes)
    elif a.export_json: export(c,a.export_json)
    else: status(c,a.verify)

if __name__=='__main__': main()
