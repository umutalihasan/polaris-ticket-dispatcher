"""R6.0 FIX: read-only historical OOF adapter, no model fitting."""
import math
from collections import Counter
from src.ml.research_r6_preflight import (
    require, read_csv, expected_ids, SEMANTICS, policy, manifest, verified,
    train_index, folds_index, load, registry_summary,
)

# Explicit textual meanings only. Unrecognized values are reported verbatim,
# not guessed from model type, confidence or column prefixes.
KINDS = {**SEMANTICS, 'predict_proba':'probability',
         'uncalibrated_probability':'probability', 'uncalibrated_probabilities':'probability',
         'uncalibrated_margin':'margin', 'uncalibrated_logit':'logit'}


def score_inventory(path, candidate, train, folds, c, serving=None):
    h, rows = read_csv(path)
    task=candidate['spec']['task']; labels=candidate['metrics']['labels']
    expected=expected_ids(task,train,c)
    require(task in ('EC','EU','ET'), 'unexpected task')
    require(labels==(c['category_labels'] if task=='EC' else c.get('urgency_labels',['0','1','2']) if task=='EU' else ['0','1']), 'class order mismatch')
    cols=['score_'+label for label in labels]
    base={'id','fold','predicted','confidence','score_semantics',*cols}
    result=dict(id=candidate['id'],task=task,headers=h,rows=len(rows),status='BLOCKED_SCHEMA',usable_scores=False,oracle_scores_usable=False,serving_scores_usable=False,active_reference=candidate['id'] in c.get('decision_candidates',[]),expected_oracle_rows=len(expected))
    if set(h)!=base:
        result['reason']='Unrecognized historical prediction schema; exact header set required.'
        return result,{}
    # Historical exports have no truth column; ground truth comes only from the
    # independently hash-verified train index (never from score/prediction).
    idx={}; aligned={}; matrix=[[0]*len(labels) for _ in labels]
    label_index={v:i for i,v in enumerate(labels)}
    for row in rows:
        key=row['id']; require(key in train and key not in idx,'OOF identity mismatch: '+candidate['id'])
        require(row['fold']==str(folds[key]),'OOF fold mismatch: '+candidate['id'])
        idx[key]=row; pred=row['predicted']
        if key in expected:
            require(pred in label_index,'OOF oracle prediction outside label scope: '+candidate['id'])
            matrix[label_index[expected[key]]][label_index[pred]]+=1
        if pred in label_index: aligned[key]=pred
    require(set(idx)==set(train),'OOF full-train identity coverage mismatch: '+candidate['id'])
    require(matrix==candidate['metrics']['confusion_matrix'],'OOF confusion mismatch: '+candidate['id'])
    result.update(status='HARD_LABELS_VERIFIED',truth_source='verified_frozen_train_id_join',scope_rows=len(expected),all_train_rows=True,fold_provenance='pinned_manifest_source_train_and_fold_identity',score_columns=cols,confusion_matrix_parity=True)
    needed=set(serving) if task=='EU' and serving is not None else None
    if needed is not None:
        require(needed<=set(train),'serving contains foreign ID')
        fp={i for i in needed if train[i][1]=='1'}
        result.update(serving_expected_rows=len(needed),serving_hard_rows=len(needed&aligned.keys()),serving_missing_hard_rows=len(needed-aligned.keys()),gate_false_positive_rows=len(fp),gate_false_positive_hard_rows=len(fp&aligned.keys()))
        n=sum(y[2]=='0' for y in train.values()); lost=sum(i not in needed for i,y in train.items() if y[2]=='0')
        tp=sum(aligned.get(i)=='0' and i in needed for i,y in train.items() if y[2]=='0')
        complete=needed<=aligned.keys()
        # U0 positives all belong to verified oracle scope, so recall is exact
        # even when scores or hard labels for Type 1 serving rows are missing.
        false=sum(aligned[i]=='0' and train[i][2]!='0' for i in needed) if complete else None
        result['u0_end_to_end']=dict(tp=tp,fn=n-tp,recall=tp/n if n else None,gate_lost_u0=lost,precision=tp/(tp+false) if complete and tp+false else None,false_alarms=false,complete_serving_hard_labels=complete)
    elif task=='EU': result['serving_reason']='verified fixed gate unavailable'
    # Validate independently for oracle and serving. Bad serving-only scores
    # must not invalidate valid oracle scores; neither may be silently filled.
    checks={}; raw=Counter(); all_kinds=set()
    for key in set(expected)|(needed or set()):
        row=idx[key]; literal=row['score_semantics']; raw[literal]+=1
        kind=KINDS.get(literal); reason=None; tie=False
        if candidate.get('score_semantics') and candidate['score_semantics']!=literal:
            reason='conflicting_semantics'
        elif kind is None: reason='unknown_semantics'
        elif key not in aligned: reason='missing_or_invalid_prediction'
        else:
            try: vals=[float(row[col]) for col in cols]
            except (ValueError,TypeError): reason='missing_or_invalid_score'
            else:
                if not all(math.isfinite(v) for v in vals): reason='nonfinite_score'
                elif kind=='probability' and (not all(0<=v<=1 for v in vals) or not math.isclose(sum(vals),1,rel_tol=0,abs_tol=1e-6)): reason='invalid_probability'
                else:
                    maximum=max(vals); tie=vals.count(maximum)>1
                    if vals[label_index[aligned[key]]]!=maximum: reason='argmax_mismatch'
        if kind: all_kinds.add(kind)
        checks[key]=(kind,reason,tie,literal)
    def scope(keys):
        errors=Counter(checks[i][1] for i in keys if checks[i][1] is not None)
        kinds={checks[i][0] for i in keys if checks[i][1] is None}
        verified_count=sum(checks[i][1] is None for i in keys)
        return {'rows':len(keys),'verified_rows':verified_count,'errors':dict(errors),'kinds':sorted(kinds),'raw_semantics_counts':dict(Counter(checks[i][3] for i in keys)),'argmax_ties':sum(checks[i][2] and checks[i][1] is None for i in keys),'usable':bool(keys) and not errors and len(kinds)==1}
    oracle=scope(set(expected)); serv=scope(needed) if needed is not None else None
    # The combined union must have one consistent score meaning for a shared policy.
    combined=scope(set(expected)|(needed or set()))
    oracle_ok=oracle['usable']; serving_ok=bool(serv and serv['usable'] and oracle_ok and combined['usable'])
    result.update(score_semantics=sorted(all_kinds),raw_score_semantics_counts=dict(raw),unknown_semantics=sorted(k for k in raw if k not in KINDS),score_argmax_mismatches=combined['errors'].get('argmax_mismatch',0),oracle_verified_score_rows=oracle['verified_rows'],oracle_scores_usable=oracle_ok,serving_scores_usable=serving_ok,usable_scores=oracle_ok,status='SCORE_COLUMNS_VERIFIED' if oracle_ok else 'SCORE_POLICY_REVIEW',oracle_score_audit=oracle,serving_score_audit=serv,score_union_audit=combined)
    if needed is not None:
        result.update(serving_verified_score_rows=serv['verified_rows'],serving_missing_score_rows=len(needed)-serv['verified_rows'],gate_false_positive_verified_score_rows=sum(checks[i][1] is None for i in fp))
    if not oracle_ok: result['reason']='Oracle score semantics/values require review.'
    elif task=='EU' and not serving_ok: result['reason']='Oracle scores verified; serving scope requires review.'
    return result,aligned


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
        report, aligned = score_inventory(verified(root,run+'/'+name,files[name]),{**r,**({'score_semantics':meta['score_semantics']} if 'score_semantics' in meta else {})},train,folds,c,serving)
        report.update(historical_run=run,prediction_sha256=files[name],candidate_metadata_sha256=files[record])
        return report, aligned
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
