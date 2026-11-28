"""D02C: exact historical queries, no cache/model/prediction recomputation."""
import csv
import json
import math
from pathlib import Path
import sys
from src.ml.research_r66_d02a import FLAGS,COUNTERS,COHORTS,check_scopes,require
from src.ml.research_r66_d02a_io import (ROOT,file_path,digest,load,dump,id_hash,audit_guard)

CONFIG='configs/praktikum09-r66-d02c.json'
LOCK='configs/praktikum09-r66-d02c-source-lock.json'
POLICY='endava-r66-d02c-targeted-native-text-review-v1'

def configuration():
    c=load(file_path(CONFIG))
    require(c['policy']==POLICY and c['query_labels']==['1','3','12']
        and c['selection_policy']=='all_D02B_rare_queries_and_cached_nearest_same_other_E0_E1'
        and c['completed_fits']==385 and c['unused_nested_inner_fits']==24
        and c['expected_query_occurrences']==70 and c['expected_unique_queries']==62
        and all(c[k]==0 for k in ('new_fit_budget','new_feature_fit_budget','model_objects_allowed','encoder_forwards_allowed'))
        and c['automatic_retry_or_resume'] is False and all(c[k] is False for k in FLAGS),'D02C fixed zero-fit contract')
    require(c['acceptance']==dict(category_macro=.72,type_macro=.72,urgency_macro=.72,
        oracle_u0_recall=.8,e2e_u0_recall=.8),'D02C acceptance contract changed')
    return c

def source_hashes(c):
    result={**c['source_prerequisites'],**load(file_path(LOCK))['files']}; result[LOCK]=digest(file_path(LOCK))
    for n,pin in result.items(): require(digest(file_path(n))==pin,'D02C source hash mismatch: '+n)
    return result

def preflight(c,emit=True):
    require(Path(sys.executable).resolve()==(ROOT/'.venv/Scripts/python.exe').resolve()
        and sys.version.split()[0]==c['cpu_python'],'D02C original CPU Python required')
    sources=source_hashes(c)
    for n,pin in c['input_sha256'].items(): require(digest(file_path(n))==pin,'D02C input hash mismatch: '+n)
    for tag,ref in c['references'].items():
        m=load(file_path(ref['run']+'/manifest.json'))
        require(m['status']=='completed' and all(m[k] is False for k in FLAGS),'D02C reference scope')
        for n,pin in c['input_sha256'].items():
            if n.startswith(ref['run']+'/') and n!=ref['run']+'/manifest.json':
                require(m['files'][n[len(ref['run'])+1:]]==pin,'D02C historical member linkage')
    ref=c['references']['D02B']; plan=load(file_path(ref['run']+'/plan.json')); report=load(file_path(ref['run']+'/report.json'))
    claim=load(file_path('runs/p097r66d02b-claim-v1.json')); end=load(file_path('runs/p097r66d02b-completion-v1.json'))
    require(claim['run']==end['run']==ref['run'] and end['manifest_sha256']==ref['manifest_sha256']
        and claim['plan_sha256']==digest(file_path(ref['run']+'/plan.json')),'D02C parent claim/seal')
    require(plan['source_sha256']==c['parent_source_sha256'] and report['completed_fits']==385
        and report['new_fits']==0 and report['query_occurrences']==70 and report['distinct_query_ids']==62,
        'D02C D02B accounting/source identity')
    if emit:
        print(json.dumps(dict(verified_sources=len(sources),verified_inputs=len(c['input_sha256']),
            source_text_records_read=0,cached_queries_parsed=0,files_written=0,**COUNTERS,**FLAGS),indent=2),flush=True)
        print('R66D02C_PREFLIGHT_OK_NO_FIT',flush=True)
    return sources

def cached_queries(c):
    cases=[]; scopes={}; wanted=set()
    for s in c['folds']:
        f=s['fold']; scope=load(file_path(s['scope'])); tr,iv=scope['train_ids'],scope['inner_ids']
        require(id_hash(tr)==s['fit_id_sha256'] and id_hash(iv)==s['inner_id_sha256'],'D02C immutable inner IDs')
        scopes[f]=scope; trset=set(tr); ivset=set(iv); seen=set(); folds=[]
        with file_path(s['queries']).open(encoding='utf-8') as stream:
            for line in stream:
                require(len(line.encode('utf-8'))<=c['limits']['max_query_line_bytes'],'D02C query line limit')
                row=json.loads(line); i=row['id']
                require(row['fold']==f and i in ivset and i not in seen and row['native_label'] in c['query_labels']
                    and row['cohort'] in COHORTS,'D02C cached query identity')
                seen.add(i); wanted.add(i); folds.append(row); cases.append(row)
                for rep in ('E0','E1'):
                    for role in ('nearest_same','nearest_other'):
                        neighbor=row[rep][role]
                        if neighbor is not None:
                            require(neighbor['id'] in trset and neighbor['group']!=row['group']
                                and math.isfinite(neighbor['cosine']) and -1<=neighbor['cosine']<=1,'D02C cached neighbor scope')
                            wanted.add(neighbor['id'])
        old=load(file_path(s['report']))
        for label in c['query_labels']:
            for co in COHORTS:
                require(sum(q['native_label']==label and q['cohort']==co for q in folds)==
                    old['by_native_label'][label]['cohorts'][co]['query_occurrences'],'D02C sealed cohort count')
    require(len(cases)==70 and len({q['id'] for q in cases})==62
        and len(wanted)<=c['limits']['max_selected_records'],'D02C fixed corpus coverage')
    return cases,scopes,wanted

def source_rows(c,wanted):
    truth={}; selected={}; total=0
    csv.field_size_limit(8*1024**2)
    with file_path(c['train']).open(encoding='utf-8-sig',newline='') as stream:
        reader=csv.DictReader(stream); require({'id','category','subject','text'}<=set(reader.fieldnames),'D02C native train schema')
        for row in reader:
            i=row['id']; require(i and i not in truth,'D02C duplicate train ID'); truth[i]=row['category']
            if i in wanted:
                require(max(len(row['subject']),len(row['text']))<=c['limits']['max_source_field_characters'],'D02C source field bound')
                total+=len(row['subject'])+len(row['text'])
                require(total<=c['limits']['max_total_source_characters'],'D02C selected source character bound')
                selected[i]={k:row[k] for k in ('id','category','subject','text')}
    require(len(truth)==c['train_rows'] and set(selected)==wanted,'D02C source ID coverage')
    native={}; groups={}
    with file_path(c['frozen_folds']).open(encoding='utf-8-sig',newline='') as stream:
        reader=csv.DictReader(stream); header=reader.fieldnames
        def col(options):
            names=[n for n in options if n in header]; require(len(names)==1,'D02C frozen schema'); return names[0]
        ik=col(('id','row_id','ticket_id')); fk=col(('fold','fold_id','outer_fold'))
        gk=col(('group','group_id','group_key','group_hash','group_sha256','group_fingerprint','group_sha','group_digest','text_group'))
        for row in reader:
            i=row[ik]; require(i not in native and row[gk] and int(row[fk]) in (0,1,2),'D02C frozen identity')
            native[i]=int(row[fk]); groups[i]=row[gk]
    require(set(native)==set(truth),'D02C train/frozen coverage')
    for i in selected: selected[i]['native_fold']=native[i]
    return selected,truth,native,groups,total

def validate_context(cases,scopes,truth,native,groups):
    for f,s in scopes.items(): check_scopes(s['train_ids'],s['inner_ids'],f,native,groups,truth)
    for row in cases:
        i=row['id']; f=row['fold']
        require(row['native_label']==truth[i] and row['native_fold']==native[i] and row['group']==groups[i],'D02C query native identity')
        for rep in ('E0','E1'):
            for role in ('nearest_same','nearest_other'):
                n=row[rep][role]
                if n is not None:
                    j=n['id']; require(n['native_label']==truth[j] and n['group']==groups[j] and native[j]!=f,'D02C neighbor native identity')
                    require((truth[j]==truth[i])==(role=='nearest_same'),'D02C positive/negative native relation')
