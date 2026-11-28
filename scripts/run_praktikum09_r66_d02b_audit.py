"""D02B: ручное сравнение existing cache; 0 fits / 0 encoder forwards."""
import os
import sys
sys.dont_write_bytecode=True
for name in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[name]='1'
import argparse
from collections import Counter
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
from src.ml.research_r66_d02a import FLAGS,COUNTERS,COHORTS,check_scopes,require
from src.ml.research_r66_d02b import (LABELS,normalized_rows,common_pool,neighbor_geometry,paired_geometry,grouped_summary)
from src.ml.research_r66_d02b_io import (ROOT,CONFIG,LOCK,POLICY,file_path,digest,load,dump,id_hash,
    configuration,source_hashes,audit_guard,preflight,open_array,query_rows,data_context)

OUTPUTS={'plan.json','report.json',*[f'fold{f}/{n}' for f in (0,1,2) for n in ('report.json','queries.jsonl')]}
PUBLIC={'plan.json','report.json',*[f'fold{f}/report.json' for f in (0,1,2)]}

def run(c,writes):
    if (ROOT/c['claim']).exists():
        status(c,False); print('R66D02B_EXISTING_CLAIM_NO_RETRY',flush=True); return
    require(not (ROOT/c['completion']).exists(),'D02B orphan completion')
    sources=preflight(c)
    ref='runs/p097r66d02b-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]
    dest=ROOT/ref; writes.extend([dest,ROOT/c['claim'],ROOT/c['completion']]); dest.mkdir(exist_ok=False)
    plan=dict(policy=POLICY,run=ref,input_sha256=c['input_sha256'],source_sha256=sources,
        ks=c['ks'],query_labels=c['query_labels'],query_policy=c['query_policy'],pool_policy=c['pool_policy'],resources=c['resources'],
        margin_direction_tolerance=c['margin_direction_tolerance'],direction_band_is_not_a_calibrated_error_bound=True,
        manual_execution_authorized=True,assistant_execution_authorized=False,
        normalization='deterministic_row_L2_float64_no_fitted_transform',
        tie_policy='descending_cosine_then_lexicographic_ID_no_label_tie_break',
        private_group_mixed_labels_preserved=True,all_query_occurrences_in_primary_hit_denominator=True,
        exploratory_post_selection_inner_analysis=True,independent_acceptance_assessed=False,
        native_labels_unchanged=True,AI_observations_are_not_ground_truth=True,human_verification_not_inferred=True,
        manual_CSV_annotation_required=False,raw_ticket_text_used=False,new_embedding_cache_written=False,
        acceptance=c['acceptance'],**COUNTERS,**FLAGS)
    dump(dest/'plan.json',plan)
    dump(ROOT/c['claim'],dict(policy=POLICY,run=ref,plan_sha256=digest(dest/'plan.json'),**COUNTERS,**FLAGS))
    begin=time.monotonic(); process=psutil.Process(); peak=0
    def health():
        nonlocal peak
        memory=process.memory_info(); peak=max(peak,int(memory.rss),int(getattr(memory,'peak_wset',0)))
        require(peak<=c['resources']['rss_limit_bytes'],'D02B CPU RSS limit; no retry')
        require(time.monotonic()-begin<=c['resources']['audit_wall_seconds'],'D02B wall-time limit; no retry')
    print('R66D02B_RUN',ref,flush=True)
    try:
        truth,native,groups=data_context(c)
        e0_ids=load(file_path(c['E0']['ids.json']))
        require(e0_ids==list(truth) and len(e0_ids)==33995,'D02B E0 ordered train cache identity')
        e0_position={i:j for j,i in enumerate(e0_ids)}
        fold_summaries=[]; query_sets=[]
        with threadpool_limits(limits=1):
            for spec in c['folds']:
                health(); f=spec['fold']; scope=load(file_path(spec['scope'])); tr,iv=scope['train_ids'],scope['inner_ids']
                check_scopes(tr,iv,f,native,groups,truth)
                require(id_hash(tr)==spec['fit_id_sha256'] and id_hash(iv)==spec['inner_id_sha256']
                    and len(tr)+len(iv)==spec['rows'] and len(tr)<=c['resources']['max_pool_rows'],'D02B inner cache row scope')
                with file_path(spec['cases']).open(encoding='utf-8-sig',newline='') as stream:
                    queries=query_rows(stream,iv,f,native,groups,truth)
                require(queries and len(queries)<=c['resources']['max_queries_per_fold'],'D02B fixed all-rare query budget')
                paired_report=load(file_path(spec['paired_report']))
                for label in LABELS:
                    for co in COHORTS:
                        require(sum(q['native_label']==label and q['cohort']==co for q in queries)==
                            paired_report['comparisons']['D01_HYBRID_vs_C03_MLP'][label]['cohorts'][co]['rows'],
                            'D02B query subset differs from sealed D02A cohorts')
                block=c['resources']['normalization_block']; qids=[q['id'] for q in queries]; e1_position={i:j for j,i in enumerate(tr+iv)}
                a0=open_array(c['E0']['S02-J02.npy'],33995)
                a1=open_array(spec['E1'],spec['rows'])
                try:
                    p0,v0=normalized_rows(a0,[e0_position[i] for i in tr],block,health)
                    p1,v1=normalized_rows(a1,[e1_position[i] for i in tr],block,health)
                    q0,qv0=normalized_rows(a0,[e0_position[i] for i in qids],block,health)
                    q1,qv1=normalized_rows(a1,[e1_position[i] for i in qids],block,health)
                finally:
                    a0._mmap.close(); a1._mmap.close(); del a0,a1
                x0,x1,mask=common_pool(p0,v0,p1,v1)
                pool_ids=[i for i,valid in zip(tr,mask) if valid]
                pool_groups=[groups[i] for i in pool_ids]; pool_labels=[truth[i] for i in pool_ids]
                group_labels={}
                for g,label in zip(pool_groups,pool_labels): group_labels.setdefault(g,set()).add(label)
                require(len(group_labels)>=10,'D02B fewer than ten common neighbor groups')
                coverage=dict(original_inner_train_rows=len(tr),common_nonzero_pool_rows=len(pool_ids),
                    common_nonzero_pool_groups=len(group_labels),mixed_native_label_groups=sum(len(v)>1 for v in group_labels.values()),
                    E0_zero_pool_rows_by_native_label=dict(Counter(truth[i] for i,valid in zip(tr,v0) if not valid)),
                    E1_zero_pool_rows_by_native_label=dict(Counter(truth[i] for i,valid in zip(tr,v1) if not valid)),
                    common_pool_rows_by_native_label=dict(Counter(pool_labels)),
                    E0_zero_query_vectors=int((~qv0).sum()),E1_zero_query_vectors=int((~qv1).sum()))
                del p0,p1
                folder=dest/f'fold{f}'; folder.mkdir(exist_ok=False); records=[]
                with (folder/'queries.jsonl').open('x',encoding='utf-8',newline='\n') as stream:
                    for n,query in enumerate(queries):
                        health(); label=query['native_label']; group=query['group']
                        left=neighbor_geometry(x0,q0[n],pool_ids,pool_groups,pool_labels,label,group)
                        right=neighbor_geometry(x1,q1[n],pool_ids,pool_groups,pool_labels,label,group)
                        record=dict(**query,fold=f,native_fold=native[query['id']],E0=left,E1=right,paired=paired_geometry(left,right))
                        stream.write(json.dumps(record,sort_keys=True,allow_nan=False)+'\n'); records.append(record)
                        print('R66D02B_QUERY',f,n+1,'/',len(queries),flush=True)
                summary=grouped_summary(records)
                fold_report=dict(fold=f,query_occurrences=len(records),query_unique_ids=len(set(qids)),
                    query_unique_groups=len({groups[i] for i in qids}),coverage=coverage,by_native_label=summary,
                    grouping_uses_max_similarity_row_without_native_label_preference=True,
                    positive_negative_may_share_mixed_native_label_group=True,
                    zero_queries_remain_in_all_query_hit_denominator=True,**COUNTERS,**FLAGS)
                dump(folder/'report.json',fold_report)
                fold_summaries.append(dict(fold=f,query_occurrences=len(records),query_unique_groups=fold_report['query_unique_groups'],
                    aggregate_report=f'fold{f}/report.json',coverage=coverage,
                    all_queries_by_native_label={label:summary[label]['all'] for label in LABELS}))
                query_sets.append(set(qids)); health()
                print('R66D02B_FOLD_COMPLETE',f,json.dumps(dict(queries=len(records),common_pool_rows=len(pool_ids),
                    class1_E0_hits=summary['1']['all']['representations']['E0']['top_k']['5']['hit_count'],
                    class1_E1_hits=summary['1']['all']['representations']['E1']['top_k']['5']['hit_count'])),flush=True)
                del records,x0,x1,q0,q1
        for n,pin in c['input_sha256'].items(): require(digest(file_path(n))==pin,'D02B immutable input changed during audit')
        require(source_hashes(c)==sources,'D02B source changed during audit')
        health()
        report=dict(policy=POLICY,status='completed_zero_fit_representation_audit',run=ref,folds=fold_summaries,
            query_occurrences=sum(map(len,query_sets)),distinct_query_ids=len(set.union(*query_sets)),
            cross_fold_overlap=[dict(folds=[a,b],shared_query_ids=len(query_sets[a]&query_sets[b])) for a,b in ((0,1),(0,2),(1,2))],
            pooled_independent_OOF_metrics_computed=False,nearest_neighbors_are_descriptive_not_a_fitted_KNN_classifier=True,
            calibration_or_threshold_search_performed=False,candidate_selection_or_freeze_performed=False,
            native_label_corrections_performed=False,new_training_authorized=False,
            bit_for_bit_new_training_equivalence_claimed=False,
            resources=dict(peak_rss_bytes=peak,rss_limit_bytes=c['resources']['rss_limit_bytes'],
                audit_wall_seconds=time.monotonic()-begin,wall_limit_seconds=c['resources']['audit_wall_seconds'],
                threads=1,scope='sampled_RSS_and_available_OS_peak; wall excludes initial preflight'),**COUNTERS,**FLAGS)
        dump(dest/'report.json',report)
        dump(dest/'manifest.json',dict(policy=POLICY,status='completed',
            files={n:digest(file_path(ref+'/'+n)) for n in sorted(OUTPUTS)},**COUNTERS,**FLAGS))
        dump(ROOT/c['completion'],dict(policy=POLICY,run=ref,manifest_sha256=digest(dest/'manifest.json'),**COUNTERS,**FLAGS))
    except BaseException as exc:
        if not (dest/'failure.json').exists() and not (dest/'manifest.json').exists():
            dump(dest/'failure.json',dict(status='failed_preserved_no_retry',error_type=type(exc).__name__,**COUNTERS,**FLAGS))
        print('R66D02B_STOPPED_NO_AUTOMATIC_RETRY',ref,flush=True); raise
    print('R66D02B_REPRESENTATION_AUDIT_COMPLETE_NO_FIT',flush=True)
    status(c,True)

def status(c,verify):
    claim=load(file_path(c['claim'])); ref=claim['run']
    require(claim['policy']==POLICY and re.fullmatch(r'runs/p097r66d02b-\d{8}T\d{6}Z-[a-f0-9]{8}',ref),'D02B claim identity')
    if not (ROOT/c['completion']).exists():
        print(json.dumps(dict(run=ref,status='incomplete_no_retry',**COUNTERS,**FLAGS),indent=2))
        require(not verify,'D02B incomplete; preserve claim'); return
    end=load(file_path(c['completion'])); require(end['run']==ref and end['policy']==POLICY,'D02B completion identity')
    path=file_path(ref+'/manifest.json'); require(digest(path)==end['manifest_sha256'],'D02B manifest hash')
    m=load(path); require(m['status']=='completed' and set(m['files'])==OUTPUTS,'D02B output inventory')
    for n,pin in m['files'].items(): require(digest(file_path(ref+'/'+n))==pin,'D02B output hash mismatch: '+n)
    plan=load(file_path(ref+'/plan.json')); report=load(file_path(ref+'/report.json'))
    require(plan['source_sha256']==source_hashes(c) and plan['input_sha256']==c['input_sha256'],'D02B source/input linkage')
    require(all(report[k]==v for k,v in {**COUNTERS,**FLAGS}.items()),'D02B counters/isolation')
    print(json.dumps(dict(run=ref,manifest_sha256=end['manifest_sha256'],verified_files=len(OUTPUTS),**COUNTERS,**FLAGS),indent=2))
    print('R66D02B_VERIFY_OK_NO_FIT',flush=True); return ref,m,end

def export(c,target):
    ref,m,end=status(c,True); p=Path(target).resolve()
    require(p.suffix.lower()=='.zip' and p.parent.is_dir() and not p.exists(),'D02B output ZIP must be new')
    with zipfile.ZipFile(p,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for n in sorted(PUBLIC): z.writestr(n,file_path(ref+'/'+n).read_bytes())
        z.writestr('export-manifest.json',json.dumps(dict(source_run=ref,full_local_manifest_sha256=end['manifest_sha256'],
            files={n:m['files'][n] for n in sorted(PUBLIC)},private_artifacts_included=False,
            neighbor_IDs_and_queries_included=False,embedding_arrays_included=False,**COUNTERS,**FLAGS),sort_keys=True,indent=2)+'\n')
    print('R66D02B_JSON_EXPORT_OK_NO_FIT',str(p),flush=True)

def main():
    p=argparse.ArgumentParser(description='D02B: fixed E0 vs D01 caches, no model/fit/encoder forward')
    modes=p.add_mutually_exclusive_group(required=True)
    for flag in ('preflight','run','verify','status'): modes.add_argument('--'+flag,action='store_true')
    modes.add_argument('--export-json',metavar='NEW_ZIP_PATH'); a=p.parse_args(); c=configuration()
    require(Path.cwd().resolve()==ROOT and sys.version.split()[0]==c['cpu_python']
        and Path(sys.executable).resolve()==(ROOT/'.venv/Scripts/python.exe').resolve(),'D02B actual root/CPU Python required')
    writes=[]
    if a.export_json: writes.append(Path(a.export_json).resolve())
    allowed={*c['input_sha256'],*c['source_prerequisites'],*load(file_path(LOCK))['files'],LOCK,CONFIG,c['claim'],c['completion']}
    if (ROOT/c['claim']).exists():
        claim=load(file_path(c['claim'])); ref=claim['run']
        require(re.fullmatch(r'runs/p097r66d02b-\d{8}T\d{6}Z-[a-f0-9]{8}',ref),'D02B claim reference')
        allowed.update(ref+'/'+n for n in OUTPUTS|{'manifest.json','failure.json'})
    audit_guard(allowed,writes)
    if a.preflight: preflight(c)
    elif a.run: run(c,writes)
    elif a.export_json: export(c,a.export_json)
    else: status(c,a.verify)

if __name__=='__main__': main()
