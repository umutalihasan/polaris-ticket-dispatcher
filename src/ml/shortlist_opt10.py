"""OPT-10: selection-only policy, preserving the 9.7 experiment chain."""
from dataclasses import replace
from pathlib import Path

import numpy as np

from src.ml import optimization_runs as legacy
from src.ml.baseline96 import ROOT, PINS, LABELS, safe, require, digest, read_json, read_csv, write_json, new_run
from src.ml.cv_protocol import TASKS
from src.ml.optimization import Candidate, BUDGET, shortlist, task_metrics, combination_metrics
from src.ml.profiles import POLARIS, ENDAVA, select_scope

POLICY = 'opt10-hard-label-equivalence-v1'
POLICY_SOURCES = ('src/ml/shortlist_opt10.py', 'scripts/run_praktikum09_opt10.py')
COUNTS = dict(PD=13, PP=13, EC=21, ET=13, EU=21)


def policy_hashes(root):
    return {p: digest(safe(root, p)) for p in POLICY_SOURCES}


def aligned_oof(root, row, plan, labels):
    path = safe(root, row['run'] + '/candidates/' + row['id'] + '/predictions.csv')
    d = read_csv(path)
    require({'id', 'fold', 'predicted'} <= set(d.columns), 'Missing OOF columns')
    require(d.id.is_unique and set(d.id) == set(plan.id), 'OOF ID mismatch: ' + row['id'])
    d = d.set_index('id').loc[plan.id]
    require(d.fold.tolist() == plan.fold.astype(str).tolist(), 'OOF fold mismatch: ' + row['id'])
    require(set(d.predicted) <= set(labels), 'OOF label mismatch: ' + row['id'])
    return d.predicted, digest(path)


def select_equivalent(rows, predictions, prediction_hashes):
    """Collapse only N00/N01 counterparts with identical aligned hard labels.

    N00 is the representative. Keep other ranking/Pareto rules unchanged.
    A differing pair stays in the pool; no metric-only equivalence.
    """
    by_id = {r['id']: r for r in rows}
    require(len(by_id) == len(rows), 'Duplicate candidate ID')
    excluded = set()
    evidence = []
    for r in sorted(rows, key=lambda x: x['id']):
        c = Candidate(**r['spec'])
        if c.norm != 'N01' or r['status'] != 'completed':
            continue
        original = replace(c, norm='N00').id
        require(original in by_id and by_id[original]['status'] == 'completed', 'Missing normalization reference')
        a, b = predictions[original], predictions[c.id]
        require(a.index.is_unique and b.index.is_unique and set(a.index) == set(b.index) and len(a) > 0,
                'Normalization ID mismatch')
        changed = int((a != b.loc[a.index]).sum())
        if changed == 0:
            require(by_id[original]['metrics'] == r['metrics'] and by_id[original]['fold_summary'] == r['fold_summary'],
                    'Equivalent labels but inconsistent metrics')
            excluded.add(c.id)
        evidence.append(dict(reference=original, challenger=c.id, records=len(a), changed_predictions=changed,
                             identical_predictions=len(a)-changed, agreement=(len(a)-changed)/len(a),
                             reference_sha256=prediction_hashes[original], challenger_sha256=prediction_hashes[c.id],
                             representative=original if changed==0 else None,
                             reason='historical_N00_equal_oof_hard_labels' if changed==0 else 'different_oof_hard_labels'))
    representatives = [r for r in rows if r['id'] not in excluded]
    chosen, reasons = shortlist(representatives)
    require(len(chosen) <= 10 and all(sum(r['spec']['task']==t for r in chosen) in (1,2) for t in TASKS), 'Shortlist budget')
    return chosen, reasons, dict(policy=POLICY, original_count=len(rows), representative_count=len(representatives),
                                 excluded_ids=sorted(excluded), groups=evidence,
                                 equivalence_scope='aligned OOF hard labels only; no score or unseen-data equivalence')


def audit_normalization(previous, root=ROOT):
    root = Path(root).resolve()
    prov = legacy.provenance(root)
    prior, meta = legacy.verify(root, previous, 'normalization', prov)
    ancestors = legacy.chain_refs(root, previous)
    for ref in ancestors:
        m = read_json(safe(root, ref+'/metadata.json'))
        require(m['validation_read'] is False and m['final_test_read'] is False, 'Non-train ancestor')
        require(m['preflight'] == meta['preflight'], 'Preflight lineage mismatch')
    registry = legacy.tasks(root)
    frames = {p: legacy.load_split(root, p, 'train') for p in PINS}
    plans, hashes = legacy.load_plans(root, meta, frames, registry, prov)
    rows = read_json(safe(prior, 'registry.json'))
    legacy.verify_registry(root, rows, hashes, prov, ancestors)
    require(len(rows)==sum(COUNTS.values()) and all(r['status']=='completed' for r in rows), 'Expected 81 completed candidates')
    require(all(sum(r['spec']['task']==t for r in rows)==n for t,n in COUNTS.items()), 'Unexpected task counts')
    # Reconstruct the approved stages and check the cumulative evidence at each link.
    accumulated = []
    for ref in reversed(ancestors):
        stage = read_json(safe(root,ref+'/metadata.json'))['stage']
        if stage == 'preflight':
            require(read_json(safe(root,ref+'/registry.json'))==[], 'Nonempty preflight registry')
            continue
        planned = legacy.stage_candidates(stage, accumulated)
        seen = {r['fingerprint'] for r in accumulated}
        matrix = []
        for c in planned:
            fp = c.fingerprint(prov, hashes[TASKS[c.task][0]])
            reused = fp in seen
            matrix.append(dict(candidate=c.id, fingerprint=fp, reused=reused))
            if not reused:
                row = read_json(safe(root,ref+'/candidates/'+c.id+'/candidate.json'))
                require(row['fingerprint']==fp and row['id']==c.id and row['run']==ref and row['status']=='completed', 'Stage candidate mismatch')
                accumulated.append(row); seen.add(fp)
        require(matrix==read_json(safe(root,ref+'/stage_matrix.json')), 'Stage matrix mismatch')
        require(accumulated==read_json(safe(root,ref+'/registry.json')), 'Cumulative registry mismatch')
    require(accumulated==rows, 'Final registry mismatch')
    predictions, pred_hashes = {}, {}
    for r in rows:
        t = r['spec']['task']; p, target = TASKS[t]; plan = plans[p]
        predictions[r['id']], pred_hashes[r['id']] = aligned_oof(root,r,plan,LABELS[target])
        scoped,_ = select_scope(frames[p], registry[p,target]); pred = predictions[r['id']]
        require(task_metrics(t,scoped[target],pred.loc[scoped.id])==r['metrics'], 'Pooled OOF metrics mismatch: '+r['id'])
        fold_metrics = []
        for i in range(3):
            f,_ = select_scope(frames[p].loc[plan.fold.eq(i).to_numpy()],registry[p,target])
            fold_metrics.append(dict(fold=i, **task_metrics(t,f[target],pred.loc[f.id])))
        path = safe(root,r['run']+'/candidates/'+r['id']+'/fold_metrics.json')
        require(read_json(path)==fold_metrics, 'Fold metrics mismatch: '+r['id'])
        m = [f['macro'] for f in fold_metrics]
        summary = dict(macro_mean=float(np.mean(m)),macro_std=float(np.std(m)),macro_min=min(m))
        require(all(np.isclose(v,r['fold_summary'][k],rtol=0,atol=1e-14) for k,v in summary.items()), 'Fold summary mismatch')
    chosen,reasons,evidence=select_equivalent(rows,predictions,pred_hashes)
    evidence.update(source_run=previous,source_manifest_sha256=digest(safe(prior,'manifest.json')),
                    policy_source_sha256=policy_hashes(root),fold_hashes=hashes,verified_oof_candidates=len(rows),
                    verified_stage_count=len(ancestors),new_cv_fits=0,validation_read=False,final_test_read=False)
    cond,joint=combination_metrics(frames,chosen,predictions,registry)
    frozen=dict(candidates=chosen,reasons=reasons,fold_hashes=hashes,validation_read=False)
    return dict(evidence=evidence,shortlist=frozen,conditional_metrics=cond,joint_metrics=joint), rows, meta, frames, plans, registry


def preview(previous, root=ROOT):
    report,*_=audit_normalization(previous,root)
    return report


def freeze(previous, root=ROOT):
    root=Path(root).resolve()
    report,rows,meta,*_=audit_normalization(previous,root)
    out=new_run(root,'runs','p097')
    try:
        write_json(out/'selection_policy.json',report['evidence'])
        for name in ('shortlist','conditional_metrics','joint_metrics'):
            write_json(out/(name+'.json'),report[name])
        write_json(out/'registry.json',rows)
        write_json(out/'metadata.json',dict(stage='freeze',previous=previous,
                   previous_manifest_sha256=report['evidence']['source_manifest_sha256'],preflight=meta['preflight'],
                   provenance=meta['provenance'],selection_policy=POLICY,validation_read=False,final_test_read=False))
        legacy.finish(out)
    except BaseException:
        write_json(out/'status.json',{'status':'failed'}); raise
    return out


def verify_frozen(ref, root=ROOT):
    root=Path(root).resolve()
    out,meta=legacy.verify(root,ref,'freeze',legacy.provenance(root))
    require(meta.get('selection_policy')==POLICY and meta['validation_read'] is False and meta['final_test_read'] is False, 'Wrong freeze policy')
    report,rows,_,frames,plans,registry=audit_normalization(meta['previous'],root)
    require(read_json(safe(out,'registry.json'))==rows,'Frozen registry mismatch')
    for name in ('shortlist','conditional_metrics','joint_metrics'):
        require(read_json(safe(out,name+'.json'))==report[name], 'Frozen '+name+' mismatch')
    require(read_json(safe(out,'selection_policy.json'))==report['evidence'],'Frozen selection policy mismatch')
    return out,meta,report,frames,plans,registry
