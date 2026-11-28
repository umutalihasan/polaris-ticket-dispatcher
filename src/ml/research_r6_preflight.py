"""Additive R6.0 evidence inspection; no estimator fitting on real data."""
import csv
import hashlib
import io
import json
import math
import re
import stat
from collections import Counter
from pathlib import Path, PurePosixPath


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe(root, name):
    p = PurePosixPath(name)
    require(not p.is_absolute() and p.parts and '..' not in p.parts and '\\' not in name and ':' not in name, 'unsafe relative path')
    require(not any(re.search(r'(^|[-_.])(validation|final_test|holdout|test)([-_.]|$)', x.lower()) for x in p.parts), 'blocked split path')
    root = root.resolve()
    result = root
    for part in p.parts:
        result = result / part
        st = result.lstat()
        require(not stat.S_ISLNK(st.st_mode) and not getattr(st, 'st_file_attributes', 0) & 0x400, 'link/reparse point rejected')
    require(result.is_file() and result.stat().st_nlink == 1, 'not a regular single-link file')
    require(result.resolve().is_relative_to(root), 'path escaped root')
    return result


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verified(root, name, sha):
    p = safe(root, name)
    require(digest(p) == sha, 'hash mismatch: '+name)
    return p


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def manifest(root, run, sha):
    require(re.fullmatch(r'runs/p097[a-z0-9]*-\d{8}T\d{6}Z-[a-f0-9]{8}', run), 'unexpected run path')
    m = load(verified(root, run+'/manifest.json', sha))
    require(m.get('status') == 'completed' and isinstance(m.get('files'), dict) and m['files'], 'invalid manifest: '+run)
    for name, h in m['files'].items():
        require(re.fullmatch(r'[a-f0-9]{64}', h), 'invalid digest')
        verified(root, run+'/'+name, h)
    return m['files']


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        r = csv.DictReader(f)
        require(r.fieldnames and len(set(r.fieldnames)) == len(r.fieldnames), 'invalid CSV columns')
        rows = list(r)
        require(all(None not in row and all(v is not None for v in row.values()) for row in rows), 'malformed CSV')
        return r.fieldnames, rows


def column(headers, aliases):
    found = [x for x in aliases if x in headers]
    require(len(found) == 1, 'unknown or ambiguous column: '+ '/'.join(aliases)+'; headers='+','.join(headers))
    return found[0]


def train_index(path, c):
    h, rows = read_csv(path)
    require(set(['id','category','ticket_type','urgency','subject','text']).issubset(h), 'unexpected train schema')
    out = {r['id']: (r['category'],r['ticket_type'],r['urgency']) for r in rows}
    require(len(out)==len(rows)==33995 and all(out.keys()), 'train identity/count')
    require(all((t=='1')==(u=='3') and t in ('0','1') and u in ('0','1','2','3') for _,t,u in out.values()), 'native applicability')
    require(Counter(u for _,_,u in out.values())=={'0':1171,'1':4744,'2':3798,'3':24282}, 'urgency support changed')
    require(sum(cat in c['category_labels'] for cat,_,_ in out.values())==33986, 'category scope changed')
    return out


def folds_index(path, ids):
    h, rows = read_csv(path)
    i=column(h, ('id','row_id','ticket_id')); f=column(h, ('fold','fold_id','outer_fold'))
    g=column(h, ('group','group_id','group_key','group_hash','group_sha256','group_fingerprint','group_sha','group_digest','text_group'))
    byid={}; groups={}
    for r in rows:
        key=r[i]; fold=int(r[f]); group=r[g]
        require(key not in byid and fold in (0,1,2) and group, 'invalid fold assignment')
        require(groups.setdefault(group,fold)==fold, 'group crosses outer folds')
        byid[key]=fold
    require(set(byid)==set(ids) and set(byid.values())=={0,1,2}, 'fold coverage mismatch')
    return byid, len(groups)


def registry_summary(rows, c):
    require(len(rows)==104 and len({r['id'] for r in rows})==104, 'registry count/identity')
    require(all(r['status']=='completed' for r in rows), 'registry incomplete')
    count=Counter(r['spec']['task'] for r in rows)
    require(count=={'PD':13,'PP':13,'EC':32,'ET':13,'EU':33}, 'unexpected task count')
    byid={r['id']:r for r in rows}
    def u0(r): return next(v for v in r['metrics']['per_class'] if v['label']=='0')
    def summary(r): return {'id':r['id'],'macro':r['metrics']['macro'],'per_class':r['metrics']['per_class'],'confusion_matrix':r['metrics']['confusion_matrix'],'labels':r['metrics']['labels']}
    return {'counts':dict(count),'leaders':{t:summary(max((r for r in rows if r['spec']['task']==t),key=lambda r:r['metrics']['macro'])) for t in count},'u0_recall_leader':summary(max((r for r in rows if r['spec']['task']=='EU'),key=lambda r:u0(r)['recall'])),'decision_candidates':[summary(byid[i]) for i in c['decision_candidates']]}


# Explicit metadata values, not inference from the score column prefix.
SEMANTICS = {
    'raw_probability':'probability', 'probability':'probability',
    'raw_logit':'logit', 'logit':'logit', 'logits':'logit',
    'raw_margin':'margin', 'margin':'margin', 'decision_function':'margin',
    'raw_decision_function':'margin',
}


def expected_ids(task, train, c):
    return {i:y[0] if task=='EC' else y[2] if task=='EU' else y[1]
            for i,y in train.items() if (task!='EC' or y[0] in c['category_labels'])
            and (task!='EU' or y[1]=='0')}


def score_inventory(path, candidate, train, folds, c, serving=None):
    """Return aggregate report and internal aligned hard labels. No rows exported.

    serving is the set of IDs predicted applicable by the verified gate. Unknown
    schema or semantics is not promoted to usable scores; integrity errors fail.
    """
    h, rows = read_csv(path)
    task=candidate['spec']['task']; labels=candidate['metrics']['labels']
    expected=expected_ids(task,train,c)
    result={'id':candidate['id'],'task':task,'headers':h,'rows':len(rows),'status':'BLOCKED_SCHEMA','usable_scores':False,'oracle_scores_usable':False,'serving_scores_usable':False,'active_reference':candidate['id'] in c.get('decision_candidates',[]),'expected_oracle_rows':len(expected)}
    try:
        ident=column(h,('id','row_id','ticket_id')); fold=column(h,('fold','fold_id','outer_fold'))
        pred=column(h,('prediction','predicted','y_pred','pred','predicted_label'))
        true=column(h,('truth','true','y_true','actual','true_label'))
    except ValueError as exc:
        result['reason']=str(exc); return result,{}
    require(labels== (c['category_labels'] if task=='EC' else c.get('urgency_labels',['0','1','2']) if task=='EU' else ['0','1']), 'class order mismatch')
    aligned={}; scoped={}; row_index={}; matrix=[[0]*len(labels) for _ in labels]
    for r in rows:
        key=r[ident]; require(key in train and key not in row_index and int(r[fold])==folds[key], 'OOF ID/fold mismatch: '+candidate['id'])
        row_index[key]=r
        # All candidate predictions are expected to be in the trained label set.
        # On offline-only rows the historical truth may be the native label or
        # explicit N/A marker. Do not infer any truth from predictions.
        native=train[key][0 if task=='EC' else 2 if task=='EU' else 1]
        if key in expected:
            require(r[true]==expected[key] and r[pred] in labels,'OOF truth/prediction mismatch: '+candidate['id'])
            matrix[labels.index(r[true])][labels.index(r[pred])]+=1; scoped[key]=r; aligned[key]=r[pred]
        else:
            # An offline row with unknown schema is excluded from serving coverage.
            if r[true] in (native,'','N/A') and r[pred] in labels: aligned[key]=r[pred]
    require(set(expected)<=set(scoped) and matrix==candidate['metrics']['confusion_matrix'], 'OOF coverage/confusion mismatch: '+candidate['id'])
    result.update(status='HARD_LABELS_VERIFIED',scope_rows=len(scoped),all_train_rows=len(row_index)==len(train),fold_provenance='pinned_manifest_source_train_and_fold_identity')
    if task=='EU':
        needed=set(serving) if serving is not None else None
        if needed is not None:
            fp={i for i in needed if train[i][1]=='1'}
            result.update(serving_expected_rows=len(needed),serving_hard_rows=len(needed & aligned.keys()),serving_missing_hard_rows=len(needed-aligned.keys()),gate_false_positive_rows=len(fp),gate_false_positive_hard_rows=len(fp & aligned.keys()))
            tp=sum(aligned.get(i)=='0' and i in needed for i,y in train.items() if y[2]=='0'); n=sum(y[2]=='0' for y in train.values())
            if n:
                lost=sum(i not in needed for i,y in train.items() if y[2]=='0')
                result['u0_end_to_end']={'tp':tp,'fn':n-tp,'recall':tp/n,'gate_lost_u0':lost,'precision':None,'false_alarms':None,'complete_serving_hard_labels':needed<=aligned.keys()}
                if needed<=aligned.keys():
                    false=sum(aligned[i]=='0' and train[i][2]!='0' for i in needed)
                    result['u0_end_to_end'].update(false_alarms=false,precision=tp/(tp+false) if tp+false else None)
        else: result['serving_reason']='verified fixed gate unavailable'
    schemes=[[prefix+label for label in labels] for prefix in ('score_','prob_','logit_','margin_','proba_','p_')]
    complete=[cols for cols in schemes if all(col in h for col in cols)]
    if len(complete)!=1:
        result['reason']='No unambiguous class-named score columns; reviewed adapter needed.'; return result,aligned
    cols=complete[0]; result['score_columns']=cols
    checked=set(); kinds=set(); unsupported=set(); mismatches=0
    # Score scope includes oracle rows AND every present valid serving row.
    keys=set(scoped)
    if task=='EU' and serving is not None: keys |= set(serving)&aligned.keys()
    for key in keys:
        r=row_index[key]; vals=[float(r[col]) for col in cols]
        require(all(math.isfinite(v) for v in vals),'nonfinite OOF score: '+candidate['id'])
        explicit=r.get('score_semantics') or candidate.get('score_semantics')
        if r.get('score_semantics') and candidate.get('score_semantics'):
            require(r['score_semantics']==candidate['score_semantics'],'conflicting score semantics')
        kind=SEMANTICS.get(explicit)
        if kind is None: unsupported.add(str(explicit)); continue
        kinds.add(kind)
        if kind=='probability':
            require(all(0<=v<=1 for v in vals) and math.isclose(sum(vals),1,rel_tol=0,abs_tol=1e-6),'invalid raw probability: '+candidate['id'])
        if labels[max(range(len(vals)),key=vals.__getitem__)]!=r[pred]: mismatches+=1; continue
        checked.add(key)
    oracle_ok=set(scoped)<=checked and len(kinds)==1 and not unsupported and not mismatches
    serving_ok=(task=='EU' and serving is not None and set(serving)<=checked and oracle_ok)
    result.update(score_semantics=sorted(kinds),unknown_semantics=sorted(unsupported),score_argmax_mismatches=mismatches,oracle_verified_score_rows=len(set(scoped)&checked),oracle_scores_usable=oracle_ok,serving_scores_usable=serving_ok,usable_scores=oracle_ok,status='SCORE_COLUMNS_VERIFIED' if oracle_ok else 'SCORE_POLICY_REVIEW')
    if task=='EU' and serving is not None:
        result.update(serving_verified_score_rows=len(set(serving)&checked),serving_missing_score_rows=len(set(serving)-checked),gate_false_positive_verified_score_rows=sum(i in checked and train[i][1]=='1' for i in serving))
    if not oracle_ok: result['reason']='Score semantics/argmax require review; no threshold authorization.'
    elif task=='EU' and not serving_ok: result['reason']='Oracle scores verified; serving coverage incomplete.'
    return result,aligned


def gpu_budget(free,total,reserve=512*2**20,cap=5*2**30):
    require(type(free) is int and type(total) is int and 0<=free<=total,'invalid GPU memory readings')
    budget=min(cap,free-reserve)
    require(budget>0,'insufficient free VRAM')
    return budget


def policy(c):
    require(c['policy']=='endava-r6-preflight-v2' and c['decisions']==[f'OPT-{i}' for i in range(55,76)],'policy mismatch')
    require(c['gpu_reserve_mib']==512 and c['gpu_cap_mib']==5120 and c['new_cv_fits']==0,'resource/fit policy mismatch')
    require(c['gpu_attempts']==[{'micro_batch':b,'gradient_accumulation':32//b,'checkpointing':k} for b,k in [(8,False),(4,False),(2,False),(2,True)]],'GPU fallback policy mismatch')
    require(c['inventory_counts']=={'EC':32,'EU':33,'ET':1} and len(set(c['decision_candidates']))==8,'inventory policy mismatch')
    require(c['targets']['category_macro']==c['targets']['urgency_macro']==.72 and c['targets']['u0_oracle_recall']==c['targets']['u0_end_to_end_recall']==.8,'target mismatch')


def evidence(root, c):
    policy(c)
    manifests={run:manifest(root,run,h) for run,h in c['runs'].items()}
    for name,h in c['sources'].items(): verified(root,name,h)
    train=train_index(verified(root,c['train_path'],c['train_sha256']),c)
    folds, ng=folds_index(verified(root,c['fold_path'],c['fold_sha256']),train)
    rr=c['registry_run']; rows=load(verified(root,rr+'/registry.json',manifests[rr]['registry.json'])); byid={r['id']:r for r in rows}
    summary=registry_summary(rows,c); inventory=[]
    def inspect(id,serving=None):
        r=byid[id]; run=r['run']; name='candidates/'+id+'/predictions.csv'; files=manifests[run]
        require(name in files,'prediction file absent from pinned manifest: '+id)
        record='candidates/'+id+'/candidate.json'
        require(record in files,'candidate metadata absent: '+id)
        meta=load(verified(root,run+'/'+record,files[record]))
        # The global comparative registry adds fields, so compare its stable core.
        require(all(meta.get(k)==r[k] for k in ('id','spec','metrics','fingerprint','run','status')),'candidate metadata parity: '+id)
        return score_inventory(verified(root,run+'/'+name,files[name]),{**r,**({'score_semantics':meta['score_semantics']} if 'score_semantics' in meta else {})},train,folds,c,serving)
    gate_report, gate_labels=inspect(c['gate'])
    serving={i for i,p in gate_labels.items() if p=='0'} if len(gate_labels)==len(train) else None
    for id in sorted(r['id'] for r in rows if r['spec']['task'] in ('EC','EU')):
        report,_=inspect(id,serving); inventory.append(report)
    inventory.append(gate_report)
    require(Counter(x['task'] for x in inventory)==c['inventory_counts'],'inventory scope mismatch')
    require(sum(x['active_reference'] for x in inventory)==8,'active reference scope mismatch')
    gate=[]
    for run,files in manifests.items():
        if 'conditional_metrics.json' not in files: continue
        for x in load(verified(root,run+'/conditional_metrics.json',files['conditional_metrics.json'])):
            if x['chain'].startswith(c['gate']+'+') and x['chain'].split('+')[-1] in byid:
                mat=x['outcome']['confusion_matrix']; require(x['outcome']['labels']==['U0','U1','U2','N/A'] and sum(mat[0])==1171,'conditional scope mismatch')
                gate.append({'run':run,'chain':x['chain'],'u0_tp':mat[0][0],'u0_fn':sum(mat[0][1:]),'gate_lost_u0':mat[0][3],'u0_recall':mat[0][0]/1171,'u0_precision':x['outcome']['per_class'][0]['precision'],'conditional_macro':x['outcome']['macro']})
    # Cross-check newly reconstructed end-to-end counts when historical reports exist.
    reports={x['id']:x for x in inventory}
    for x in gate:
        y=reports.get(x['chain'].split('+')[-1],{}).get('u0_end_to_end')
        if y:
            require(y['tp']==x['u0_tp'] and y['gate_lost_u0']==x['gate_lost_u0'],'conditional recall parity')
            if y['complete_serving_hard_labels'] and x['u0_precision'] is not None:
                require(y['precision'] is not None and math.isclose(y['precision'],x['u0_precision'],abs_tol=1e-12),'conditional precision parity')
    return {'manifest_count':len(manifests),'manifest_file_checks':sum(map(len,manifests.values())),'source_checks':len(c['sources']),'train_rows':len(train),'fold_groups':ng,'fold_counts':dict(Counter(folds.values())),'category_support':dict(Counter(y[0] for y in train.values())),'urgency_support':dict(Counter(y[2] for y in train.values())),'registry':summary,'score_inventory':inventory,'inventory_counts':dict(Counter(x['task'] for x in inventory)),'inventory_status_counts':dict(Counter(x['status'] for x in inventory)),'gate_diagnostics':gate,'fixed_gate':{'hard_labels_verified':serving is not None,'predicted_applicable_rows':len(serving) if serving is not None else None,'false_positive_rows':sum(train[i][1]=='1' for i in serving) if serving is not None else None},'taxonomy':c['taxonomy'],'targets':c['targets'],'threshold_research_ready':False,'score_review_required':True,'score_verified_candidates':sum(x['usable_scores'] for x in inventory),'active_oracle_score_verified':sum(x['active_reference'] and x['oracle_scores_usable'] for x in inventory),'active_urgency_serving_verified':sum(x['active_reference'] and x['task']=='EU' and x['serving_scores_usable'] for x in inventory),'score_inventory_note':'No threshold fit or selection. Uncalibrated scores remain uncalibrated; unknown semantics or missing coverage requires review.'}
