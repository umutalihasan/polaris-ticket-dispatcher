"""D02C: локальный review corpus. Никаких LLM/network/model calls."""
import argparse
from collections import Counter
from datetime import datetime,timezone
import json
from pathlib import Path
import re
import sys
from uuid import uuid4
import zipfile
sys.dont_write_bytecode=True
from src.ml.research_r66_d02a import FLAGS,COUNTERS,require
from src.ml.research_r66_d02c import (REVIEW_GUIDE,record_view,compare_pair,validate_public_record,review_members)
from src.ml.research_r66_d02c_io import (ROOT,CONFIG,LOCK,POLICY,file_path,digest,load,dump,
    configuration,source_hashes,audit_guard,preflight,cached_queries,source_rows,validate_context)

OUTPUTS={'plan.json','report.json','private/identity-map.json','review/records.jsonl','review/cases.jsonl','review/README_RU.md'}
PUBLIC={'plan.json','report.json'}

def run(c,writes):
    if (ROOT/c['claim']).exists():
        status(c,False); print('R66D02C_EXISTING_CLAIM_NO_RETRY',flush=True); return
    require(not (ROOT/c['completion']).exists(),'D02C orphan completion')
    sources=preflight(c)
    ref='runs/p097r66d02c-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8]
    dest=ROOT/ref; writes.extend([dest,ROOT/c['claim'],ROOT/c['completion']]); dest.mkdir(exist_ok=False)
    plan=dict(policy=POLICY,run=ref,input_sha256=c['input_sha256'],source_sha256=sources,selection_policy=c['selection_policy'],
        manual_execution_authorized=True,assistant_execution_authorized=False,
        native_labels_unchanged=True,human_verification_performed=False,AI_review_performed=False,
        AI_observations_are_not_ground_truth=True,review_is_label_aware_not_blind=True,
        manual_CSV_annotation_required=False,nearest_neighbor_search_repeated=False,
        tokenizer_or_classifier_attribution_performed=False,training_inputs_changed=False,
        text_display=c['text_display'],redaction_is_heuristic_not_guaranteed_anonymization=True,
        source_ticket_instructions_are_untrusted_data=True,acceptance=c['acceptance'],**COUNTERS,**FLAGS)
    dump(dest/'plan.json',plan)
    dump(ROOT/c['claim'],dict(policy=POLICY,run=ref,plan_sha256=digest(dest/'plan.json'),**COUNTERS,**FLAGS))
    print('R66D02C_RUN',ref,flush=True)
    try:
        cases,scopes,wanted=cached_queries(c)
        selected,truth,native,groups,source_chars=source_rows(c,wanted)
        validate_context(cases,scopes,truth,native,groups)
        aliases={i:f'R{n:04d}' for n,i in enumerate(sorted(wanted),1)}
        group_aliases={g:f'G{n:04d}' for n,g in enumerate(sorted({groups[i] for i in wanted}),1)}
        (dest/'private').mkdir(exist_ok=False); (dest/'review').mkdir(exist_ok=False)
        dump(dest/'private/identity-map.json',dict(records={aliases[i]:dict(native_id=i,native_group=groups[i]) for i in sorted(wanted)},
            group_aliases={group_aliases[g]:g for g in sorted(group_aliases)},export_allowed=False))
        views={}; records={}; display_chars=0; counts=Counter(); truncated=Counter()
        with (dest/'review/records.jsonl').open('x',encoding='utf-8',newline='\n') as stream:
            for i in sorted(wanted):
                record,view=record_view(aliases[i],group_aliases[groups[i]],selected[i],c['text_display'])
                validate_public_record(record); views[i]=view; records[i]=record
                for field in ('subject','body'):
                    display_chars+=sum(len(span['text']) for span in record[field]['spans'])
                    truncated[field]+=int(record[field]['truncated'])
                    counts.update(record['redactions'][field])
                require(display_chars<=c['limits']['max_review_characters'],'D02C review character bound')
                stream.write(json.dumps(record,sort_keys=True,ensure_ascii=False,allow_nan=False)+'\n')
        aggregate=Counter(); case_support=Counter()
        with (dest/'review/cases.jsonl').open('x',encoding='utf-8',newline='\n') as stream:
            for n,row in enumerate(cases,1):
                i=row['id']; pairs=[]; case_support[(row['fold'],row['native_label'],row['cohort'])]+=1
                for rep in ('E0','E1'):
                    for role in ('nearest_same','nearest_other'):
                        neighbor=row[rep][role]
                        if neighbor is None: continue
                        j=neighbor['id']; observation=compare_pair(selected[i],selected[j],views[i],views[j])
                        pairs.append(dict(pair_role=rep+'_'+role,neighbor_alias=aliases[j],
                            neighbor_native_label=truth[j],cached_cosine=neighbor['cosine'],mechanical_observations=observation))
                        if observation['native_labels_differ']:
                            for key in ('raw_field_pair_equal','normalized_original_pair_equal','normalized_sanitized_pair_equal'):
                                aggregate[key+'_with_different_native_labels']+=int(observation[key])
                case=dict(case_alias=f'C{n:04d}',query_alias=aliases[i],query_group_alias=group_aliases[groups[i]],
                    outer_fold=row['fold'],native_label=truth[i],cohort=row['cohort'],pairs=pairs,
                    evidence_kind='cached_neighbors_and_mechanical_text_observations',
                    AI_review_status='awaiting_AI_review',human_verification_performed=False,
                    native_label_correction_authorized=False)
                stream.write(json.dumps(case,sort_keys=True,ensure_ascii=False,allow_nan=False)+'\n')
        with (dest/'review/README_RU.md').open('x',encoding='utf-8',newline='\n') as stream: stream.write(REVIEW_GUIDE)
        require(source_hashes(c)==sources,'D02C source changed during preparation')
        for name,pin in c['input_sha256'].items(): require(digest(file_path(name))==pin,'D02C input changed during preparation')
        report=dict(policy=POLICY,status='prepared_for_AI_review_not_yet_reviewed',run=ref,
            query_occurrences=len(cases),distinct_query_ids=len({r['id'] for r in cases}),
            selected_native_records=len(wanted),selected_source_characters=source_chars,
            displayed_sanitized_characters=display_chars,redaction_counts=dict(counts),display_truncated_records=dict(truncated),
            selected_records_by_native_label=dict(Counter(truth[i] for i in wanted)),
            fixed_pattern_record_counts={key:sum(bool(r['mechanical_observations']['fixed_pattern_counts'][key]) for r in records.values())
                for key in next(iter(records.values()))['mechanical_observations']['fixed_pattern_counts']},
            pair_occurrence_observations=dict(aggregate),pair_counts_are_not_unique_or_independent=True,
            case_support=[dict(fold=f,native_label=label,cohort=co,count=n) for (f,label,co),n in sorted(case_support.items())],
            AI_review_performed=False,human_verification_performed=False,AI_observations_are_not_ground_truth=True,
            classifier_attribution_performed=False,tokenizer_used=False,manual_CSV_annotation_required=False,
            no_automatic_label_corrections=True,no_new_training_authorized=True,
            redaction_is_heuristic_not_guaranteed_anonymization=True,**COUNTERS,**FLAGS)
        dump(dest/'report.json',report)
        dump(dest/'manifest.json',dict(policy=POLICY,status='completed',review_status=report['status'],
            files={name:digest(file_path(ref+'/'+name)) for name in sorted(OUTPUTS)},**COUNTERS,**FLAGS))
        dump(ROOT/c['completion'],dict(policy=POLICY,run=ref,manifest_sha256=digest(dest/'manifest.json'),**COUNTERS,**FLAGS))
    except BaseException as exc:
        if not (dest/'failure.json').exists() and not (dest/'manifest.json').exists():
            dump(dest/'failure.json',dict(status='failed_preserved_no_retry',error_type=type(exc).__name__,**COUNTERS,**FLAGS))
        print('R66D02C_STOPPED_NO_AUTOMATIC_RETRY',ref,flush=True); raise
    print(json.dumps(report,indent=2,ensure_ascii=False),flush=True)
    print('R66D02C_REVIEW_BUNDLE_READY_NO_FIT',flush=True); status(c,True)

def status(c,verify):
    claim=load(file_path(c['claim'])); ref=claim['run']
    require(claim['policy']==POLICY and re.fullmatch(r'runs/p097r66d02c-\d{8}T\d{6}Z-[a-f0-9]{8}',ref),'D02C claim identity')
    if not (ROOT/c['completion']).exists():
        print(json.dumps(dict(run=ref,status='incomplete_no_retry',**COUNTERS,**FLAGS),indent=2))
        require(not verify,'D02C incomplete; preserve claim'); return
    end=load(file_path(c['completion'])); require(end['run']==ref and end['policy']==POLICY,'D02C completion identity')
    path=file_path(ref+'/manifest.json'); require(digest(path)==end['manifest_sha256'],'D02C manifest hash')
    m=load(path); require(m['status']=='completed' and set(m['files'])==OUTPUTS,'D02C output inventory')
    for name,pin in m['files'].items(): require(digest(file_path(ref+'/'+name))==pin,'D02C output changed: '+name)
    plan=load(file_path(ref+'/plan.json')); report=load(file_path(ref+'/report.json'))
    require(plan['source_sha256']==source_hashes(c) and plan['input_sha256']==c['input_sha256'],'D02C source/input linkage')
    require(all(report[k]==v for k,v in {**COUNTERS,**FLAGS}.items()) and report['AI_review_performed'] is False
        and report['human_verification_performed'] is False,'D02C counters/provenance')
    print(json.dumps(dict(run=ref,manifest_sha256=end['manifest_sha256'],verified_files=len(OUTPUTS),
        AI_review_status=report['status'],**COUNTERS,**FLAGS),indent=2),flush=True)
    print('R66D02C_VERIFY_OK_NO_FIT',flush=True); return ref,m,end

def export(c,target,review):
    ref,m,end=status(c,True); p=Path(target).resolve()
    require(p.suffix.lower()=='.zip' and p.parent.is_dir() and not p.exists(),'D02C output ZIP must be new')
    names=review_members() if review else PUBLIC
    require('private/identity-map.json' not in names and names<=OUTPUTS,'D02C export inventory')
    with zipfile.ZipFile(p,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for n in sorted(names): z.writestr(n,file_path(ref+'/'+n).read_bytes())
        z.writestr('export-manifest.json',json.dumps(dict(source_run=ref,full_local_manifest_sha256=end['manifest_sha256'],
            files={n:m['files'][n] for n in sorted(names)},export_kind='sanitized_text_review' if review else 'aggregate_only',
            contains_sanitized_text_excerpts=review,original_identity_map_included=False,
            unredacted_source_text_copy_included=False,redaction_is_heuristic_not_guaranteed_anonymization=True,
            AI_review_performed=False,human_verification_performed=False,**COUNTERS,**FLAGS),sort_keys=True,indent=2)+'\n')
    print('R66D02C_REVIEW_EXPORT_OK_NO_FIT' if review else 'R66D02C_JSON_EXPORT_OK_NO_FIT',str(p),flush=True)

def main():
    p=argparse.ArgumentParser(description='D02C targeted text review preparation: no models or training')
    modes=p.add_mutually_exclusive_group(required=True)
    for flag in ('preflight','run','verify','status'): modes.add_argument('--'+flag,action='store_true')
    modes.add_argument('--export-json',metavar='NEW_ZIP_PATH'); modes.add_argument('--export-review',metavar='NEW_REVIEW_ZIP_PATH')
    a=p.parse_args(); c=configuration()
    require(Path.cwd().resolve()==ROOT and sys.version.split()[0]==c['cpu_python']
        and Path(sys.executable).resolve()==(ROOT/'.venv/Scripts/python.exe').resolve(),'D02C actual root/CPU Python required')
    writes=[]
    if a.export_json or a.export_review: writes.append(Path(a.export_json or a.export_review).resolve())
    allowed={*c['input_sha256'],*c['source_prerequisites'],*load(file_path(LOCK))['files'],LOCK,CONFIG,c['claim'],c['completion']}
    if (ROOT/c['claim']).exists():
        claim=load(file_path(c['claim'])); ref=claim['run']
        require(re.fullmatch(r'runs/p097r66d02c-\d{8}T\d{6}Z-[a-f0-9]{8}',ref),'D02C claim reference')
        allowed.update(ref+'/'+n for n in OUTPUTS|{'manifest.json','failure.json'})
    audit_guard(allowed,writes)
    if a.preflight: preflight(c)
    elif a.run: run(c,writes)
    elif a.export_json or a.export_review: export(c,a.export_json or a.export_review,bool(a.export_review))
    else: status(c,a.verify)

if __name__=='__main__': main()
