"""D02D: allowlist frozen train cache, без загрузки моделей или новых splits."""
from importlib import metadata
import json
from pathlib import Path
import sys
from src.ml.research_r66_d02a import FLAGS,COUNTERS,require
from src.ml.research_r66_d02b_io import (ROOT,file_path,open_array,audit_guard,
    digest,load,dump,id_hash,data_context)
from src.ml.research_r66_d02d import VIEWS,query_identity

CONFIG='configs/praktikum09-r66-d02d.json'
LOCK='configs/praktikum09-r66-d02d-source-lock.json'
POLICY='endava-r66-d02d-fixed-cache-field-ablation-v1'

def configuration():
    c=load(file_path(CONFIG))
    require(c['policy']==POLICY and c['views']==list(VIEWS) and c['ks']==[1,5,10]
        and c['query_labels']==['1','3','12'] and c['expected_query_occurrences']==70
        and c['expected_unique_queries']==62 and c['completed_fits']==385 and c['unused_nested_inner_fits']==24
        and all(c[k]==0 for k in ('new_fit_budget','new_feature_fit_budget','model_objects_allowed','encoder_forwards_allowed'))
        and all(c[k] is False for k in FLAGS) and c['automatic_retry_or_resume'] is False,
        'D02D fixed zero-fit protocol')
    require(c['query_policy']=='reuse_all_D02B_rare_inner_queries_no_sampling'
        and c['pool_policy']=='intersection_nonzero_all_six_views_group_max_v1'
        and c['acceptance']==dict(category_macro=.72,type_macro=.72,urgency_macro=.72,
            oracle_u0_recall=.8,e2e_u0_recall=.8),'D02D unchanged scope/acceptance')
    return c

def source_hashes(c):
    result={**c['source_prerequisites'],**load(file_path(LOCK))['files']}
    result[LOCK]=digest(file_path(LOCK))
    for n,pin in result.items(): require(digest(file_path(n))==pin,'D02D source mismatch: '+n)
    return result

def preflight(c,emit=True):
    require(sys.version.split()[0]==c['cpu_python']
        and Path(sys.executable).resolve()==(ROOT/'.venv/Scripts/python.exe').resolve(),'D02D original CPU .venv required')
    require({k:metadata.version(k) for k in c['packages']}==c['packages'],'D02D dependency version mismatch')
    sources=source_hashes(c)
    for n,pin in c['input_sha256'].items(): require(digest(file_path(n))==pin,'D02D input fingerprint mismatch: '+n)
    for tag,ref in c['references'].items():
        m=load(file_path(ref['run']+'/manifest.json'))
        require(m['status']=='completed' and all(m[k] is False for k in FLAGS if k in m),'D02D reference isolation')
        for n,pin in c['input_sha256'].items():
            if n.startswith(ref['run']+'/') and n!=ref['run']+'/manifest.json':
                require(m['files'][n[len(ref['run'])+1:]]==pin,'D02D manifest member linkage')
    parent=load(file_path(c['references']['D02C']['run']+'/plan.json'))
    require(parent['source_sha256']==c['source_prerequisites'],'D02D source chain differs from sealed D02C')
    for tag,stem in (('D01','p097r66d01fix1'),('D02B','p097r66d02b'),('D02C','p097r66d02c')):
        claim=load(file_path('runs/'+stem+'-claim-v1.json'))
        end=load(file_path('runs/'+stem+'-completion-v1.json')); ref=c['references'][tag]
        require(claim['run']==end['run']==ref['run'] and end['manifest_sha256']==ref['manifest_sha256']
            and digest(file_path(ref['run']+'/plan.json'))==claim['plan_sha256'],'D02D claim/completion linkage')
    meta=load(file_path(c['E0']['metadata.json']))
    require(meta['train_sha256']==c['input_sha256'][c['train']]
        and meta['fold_sha256']==c['input_sha256'][c['frozen_folds']]
        and meta['precision']=='FP32_TF32_OFF' and meta['rows']==33995,'D02D E0 provenance')
    dm=load(file_path(c['references']['D01']['run']+'/manifest.json'))
    for spec in c['folds']:
        e=load(file_path(spec['extraction'])); encoder=load(file_path(spec['encoder']))
        require(e['status']=='completed' and e['fold']==spec['fold'] and e['rows']==spec['rows']
            and e['outer_rows_extracted']==0 and e['fit_id_sha256']==spec['fit_id_sha256']
            and e['inner_id_sha256']==spec['inner_id_sha256']
            and e['array_sha256']==c['input_sha256'][spec['E1']]
            and e['checkpoint_sha256']==encoder['checkpoint_sha256']==dm['files'][f"fold{spec['fold']}/checkpoint.safetensors"]
            and e['resources']['representation']=='J02' and e['resources']['precision']=='FP32_TF32_OFF',
            'D02D E1 cache/checkpoint lineage')
    for name,n in [(c['E0']['S02-J02.npy'],33995),*[(s['E1'],s['rows']) for s in c['folds']]]:
        a=open_array(name,n); a._mmap.close(); del a
    if emit:
        print(json.dumps(dict(verified_inputs=len(c['input_sha256']),verified_sources=len(sources),
            readonly_cache_headers_verified=4,cache_values_analyzed=0,files_written=0,**COUNTERS,**FLAGS),indent=2),flush=True)
        print('R66D02D_PREFLIGHT_OK_NO_FIT',flush=True)
    return sources

def queries(spec,iv,truth,native,groups):
    rows=[]
    with file_path(spec['queries']).open(encoding='utf-8-sig') as stream:
        for line in stream:
            require(len(line.encode('utf-8'))<=262144 and len(rows)<64,'D02D private query budget')
            rows.append(json.loads(line))
    query_identity(rows,iv,spec['fold'],truth,native,groups)
    report=load(file_path(spec['paired_report']))
    require(len(rows)==report['query_occurrences'],'D02D historical query count')
    for label in ('1','3','12'):
        for co in ('both_correct','candidate_only_correct','reference_only_correct','both_wrong'):
            require(sum(r['native_label']==label and r['cohort']==co for r in rows)==
                report['by_native_label'][label]['cohorts'][co]['query_occurrences'],'D02D historical cohort count')
    return rows
