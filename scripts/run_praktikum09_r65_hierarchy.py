"""Manual R6.5 controller. Only --run may start six approved classifier fits."""
import argparse
from collections import Counter
import csv
from importlib import metadata
import json
import os
from pathlib import Path
import sys

for _name in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[_name] = '1'
sys.dont_write_bytecode = True
import numpy as np
import pandas as pd

from scripts import run_praktikum09_r6_hybrid as hybrid
from scripts import run_praktikum09_r6_neural as neural
from scripts import audit_praktikum09_r6_hybrid as audit
from src.ml.research_r6_hybrid import id_hash, validate_array
from src.ml.research_r6_preflight import require, safe, verified, digest, load, manifest
from src.ml.research_r6_neural import evaluate, joint
from src.ml.research_r65_hierarchy import (
    POLICY, NODES, POLICIES, FIT_BUDGET, Budget, scopes,
    compose, evaluate_policy, canonical_scores, pipeline_contract, fit_worker,
)

ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'configs/praktikum09-r65-hierarchy.json'
PREFIX = 'p097r65hier'
CLAIM = 'runs/p097r65hier-claim-v1.json'
COMPLETION = 'runs/p097r65hier-completion-v1.json'
SOURCES = (
    CONFIG, 'scripts/run_praktikum09_r65_hierarchy.py', 'src/ml/research_r65_hierarchy.py',
    'scripts/audit_praktikum09_r6_hybrid.py', 'scripts/run_praktikum09_r6_hybrid.py',
    'scripts/run_praktikum09_r6_neural.py', 'src/ml/optimization.py', 'src/ml/classifiers.py',
    'src/ml/research_r4.py', 'src/ml/resource_profile.py', 'src/ml/research_r6_neural.py',
    'src/ml/research_r6_preflight.py', 'src/ml/research_r6_preflight_fix.py',
    'src/ml/research_r6_decision.py', 'src/text.py',
)


def source_hashes():
    return {n: digest(safe(ROOT, n)) for n in SOURCES}


def config():
    c = load(safe(ROOT, CONFIG))
    require(c['policy'] == POLICY and c['proposal_id'] == 'P-HIER-LR', 'unknown experiment')
    require(c['nodes'] == list(NODES) and c['policies'] == list(POLICIES)
            and c['classifier_fit_budget'] == FIT_BUDGET == 6 and c['encoder_fit_budget'] == 0,
            'candidate or fit budget drift')
    require(c['folds'] == 3 and c['threshold'] == .5 and c['anchor'] == 'R4-EU04'
            and c['features'] == 'EU-F05-W03-R00-M00-N00 plus unsupervised S02-J02, multiplier 1'
            and c['threads'] == 1 and c['timeout_seconds'] == 180
            and c['rss_limit_bytes'] == 2 * 1024**3, 'fixed experiment policy drift')
    require(c['historical_completed_97_fits'] == 355 and c['unused_nested_inner_fits'] == 24,
            'historical accounting drift')
    require(c['hybrid_run'] == audit.RUN and c['hybrid_manifest_sha256'] == audit.PIN,
            'historical H pin drift')
    require(c['cache_run'] == 'runs/p097r3cache-20261127T071944Z-680a154c'
            and c['cache_manifest_sha256'] == '90619210c015e4695ca66f384799dae681d19992c3693f0220020964548add40',
            'pretrained cache pin drift')
    for name, historical in (('r4', audit.REFERENCES[0]), ('r63', audit.REFERENCES[1])):
        require((c[name+'_run'], c[name+'_manifest_sha256']) == historical[:2], 'reference pin drift')
    require(c['audit_report'] == 'reports/praktikum09-r6-hybrid-audit-20261127.json'
            and c['audit_sha256'] == 'c38a6f7f2eab66be82e1f43932bdafa57a79d28e4009f93d4453659efe984022',
            'audit pin drift')
    require(c['cpu_python'] == '3.15.2' and c['cpu_packages'] ==
            {'numpy':'2.5.5','pandas':'3.1.1','scikit-learn':'1.9.1'}, 'CPU version contract drift')
    require(sys.version.split()[0] == c['cpu_python'], 'use original .venv Python 3.15.2')
    installed = {k: metadata.version(k) for k in c['cpu_packages']}
    require(installed == c['cpu_packages'], 'CPU dependency mismatch; do not install or upgrade')
    hybrid.config()
    neural.config()
    return c, dict(python=sys.version.split()[0], packages=installed,
                   scipy=metadata.version('scipy'), threads=1)


def historical(c, truth, folds, gate, hm, audited):
    references, scores, reference_pins = {}, {}, {}
    for tag, names in (('r4', ('R4-EU04',)), ('r63', ('R6-A06', 'R6-A02'))):
        run = c[tag+'_run']; pin = c[tag+'_manifest_sha256']
        files = load(verified(ROOT, run+'/manifest.json', pin))['files']
        reference_pins[run] = pin
        for cid in names:
            task = 'EC' if cid == 'R6-A02' else 'EU'
            name = f'candidates/{cid}/predictions.csv'
            q = audit.predictions(run, files, name, task, truth, folds)
            require(set(q) == set(truth), 'historical all-train score coverage')
            q = {i:p for i,p in q.items() if
                 (truth[i][0] in neural.LABELS['EC'] if task == 'EC' else truth[i][1] == '0' or gate[i] == '0')}
            m, pred = evaluate(task, truth, gate, q)
            audit.assert_close(m, audited['metrics'][cid], cid+'/historical metrics')
            references[cid] = pred; scores[cid] = m
    q = {}
    for fold in range(3):
        name = f'candidates/R6-H02/fold{fold}/predictions.csv'
        part = audit.predictions(c['hybrid_run'], hm, name, 'EU', truth, folds)
        require(not set(q) & set(part), 'H reference duplicate IDs')
        q.update(part)
    m, pred = evaluate('EU', truth, gate, q)
    audit.assert_close(m, audited['metrics']['R6-H02'], 'H02 historical metrics')
    references['R6-H02'] = pred; scores['R6-H02'] = m
    return references, scores, reference_pins


def prepare(c, environment):
    old = load(safe(ROOT, 'configs/praktikum09-r6-preflight.json'))
    audited = load(verified(ROOT, c['audit_report'], c['audit_sha256']))
    require(audited['run'] == c['hybrid_run'] and audited['manifest_sha256'] == c['hybrid_manifest_sha256']
            and audited['accounting']['completed_97_fits'] == 355, 'audit lineage')
    verified(ROOT, 'scripts/audit_praktikum09_r6_hybrid.py', audited['source_sha256'])
    hm = manifest(ROOT, c['hybrid_run'], c['hybrid_manifest_sha256'])
    hreport = load(safe(ROOT, c['hybrid_run']+'/report.json'))
    hplan = load(safe(ROOT, c['hybrid_run']+'/plan.json'))
    require(hreport['historical_fit_count'] + hreport['new_cv_fits'] == 355
            and hreport['classical_reserve_remaining'] == 0
            and hreport['deferred_nested_inner_fit_budget'] == 24, 'H completion/accounting')
    for obj in (hreport, hplan):
        require(not any(obj[k] for k in ('validation_read','final_test_read','freeze_authorized','deployable')),
                'historical scope flags')
        for n, pin in obj['source_sha256'].items():
            verified(ROOT, n, pin)
    require(hplan['neural_manifest'] == hybrid.PIN, 'parent neural manifest pin drift')
    neural_run = hybrid.R64
    nm = load(verified(ROOT, neural_run+'/manifest.json', hybrid.PIN))['files']
    nplan = load(verified(ROOT, neural_run+'/plan.json', nm['plan.json']))
    truth, data, folds, groups, gate = neural.input_data(old, nplan['gate_ref'])
    cf = manifest(ROOT, c['cache_run'], c['cache_manifest_sha256'])
    require(set(cf) == {'ids.json','metadata.json','S01-J01.npy','S01-J02.npy','S02-J01.npy','S02-J02.npy'},
            'pretrained cache file set')
    ids = load(safe(ROOT, c['cache_run']+'/ids.json'))
    cm = load(safe(ROOT, c['cache_run']+'/metadata.json'))
    require(ids == list(truth) and cm['rows'] == len(truth) == 33995
            and cm['new_cv_fits'] == 0 and cm['precision'] == 'FP32_TF32_OFF', 'cache provenance/order')
    require(not any(cm[k] for k in ('validation_read','final_test_read','deployable')), 'cache scope')
    for n, pin in cm['source_sha256'].items():
        verified(ROOT, n, pin)
    snapshot = verified(ROOT, 'runs/p097r3-models/S02/snapshot.json', cm['encoders']['S02']['snapshot_sha256'])
    require(load(snapshot)['model']['repo'] == 'BAAI/bge-small-en-v1.5'
            and load(snapshot)['model']['revision'] == '5c38ec7c405ec4b44b94cc5a9bb96e735b38267a', 'model revision')
    array = np.load(safe(ROOT, c['cache_run']+'/S02-J02.npy'), mmap_mode='r', allow_pickle=False)
    validate_array(array, len(ids))
    frame = pd.DataFrame([dict(id=i, subject=data[i]['subject'], text=data[i]['text']) for i in ids]).set_index('id')
    del data
    records = []
    for fold in range(3):
        for node in NODES:
            tr, ev, y = scopes(node, fold, truth, folds, groups, gate)
            _, _, weights, params = pipeline_contract(node, np.asarray(y))
            records.append(dict(node=node, fold=fold, train_rows=len(tr), eval_rows=len(ev),
                                train_ids_sha256=id_hash(tr), eval_ids_sha256=id_hash(ev),
                                train_groups=len({groups[i] for i in tr}), train_support=dict(Counter(y)),
                                weights=weights, classifier_params=params))
    references, metrics, refpins = historical(c, truth, folds, gate, hm, audited)
    plan = dict(policy=POLICY, proposal_id='P-HIER-LR', authorization='user continuation; execution manual only',
                source_sha256=source_hashes(), environment=environment, nodes=records,
                thresholds=dict(hard_u0=.5, branch_tie='U1', soft_tie='U0,U1,U2'),
                planned_classifier_fits=6, planned_encoder_fits=0, planned_nested_inner_fits=0,
                historical_completed_97_fits=355, unused_nested_inner_fits=24,
                train_sha256=old['train_sha256'], fold_sha256=old['fold_sha256'],
                gate_sha256=nplan['gate_ref']['sha256'], cache_run=c['cache_run'],
                cache_manifest_sha256=c['cache_manifest_sha256'], cache_array_sha256=cf['S02-J02.npy'],
                hybrid_manifest_sha256=c['hybrid_manifest_sha256'], reference_manifests=refpins,
                target=dict(macro_f1=.72, oracle_u0_recall=.80, e2e_u0_recall=.80),
                working_goals=dict(oracle_u0_precision=.40, oracle_u0_fpr=.15), **neural.flags())
    return plan, truth, folds, groups, gate, frame, array, references, metrics


def paired(truth, pred, ref):
    return dict(scope_n=len(truth),
                corrected=sum(ref[i] != truth[i][2] and pred[i] == truth[i][2] for i in truth),
                regressed=sum(ref[i] == truth[i][2] and pred[i] != truth[i][2] for i in truth),
                changed=sum(ref[i] != pred[i] for i in truth))


def verify_existing(c, requested_pin=None):
    claim = load(safe(ROOT, CLAIM))
    require(claim['budget'] == 6 and claim['policy'] == POLICY, 'claim policy')
    run = neural.ref_path(claim['run'], PREFIX)
    require((run/'manifest.json').is_file(), 'incomplete claim; preserve evidence, do not retry fits')
    if requested_pin is None:
        receipt = load(safe(ROOT, COMPLETION))
        require(receipt['run'] == claim['run'] and receipt['completed_fits'] == 6, 'completion identity')
        requested_pin = receipt['manifest_sha256']
    files = manifest(ROOT, claim['run'], requested_pin)
    expected_files = {'plan.json','report.json'}
    for fold in range(3):
        expected_files |= {f'folds/fold{fold}/predictions.csv', f'folds/fold{fold}/metrics.json'}
        expected_files |= {f'folds/fold{fold}/{node}/{name}.json'
                           for node in NODES for name in ('attempt','result')}
    require(set(files) == expected_files, 'sealed manifest file set')
    report = load(safe(run, 'report.json')); plan = load(safe(run, 'plan.json'))
    require(report['completed_new_classifier_fits'] == 6 and report['new_encoder_fits'] == 0
            and report['cumulative_completed_97_fits'] == 361
            and report['unused_nested_inner_fits'] == 24, 'sealed accounting')
    require(report['source_sha256'] == plan['source_sha256'] == claim['source_sha256'] == source_hashes(),
            'sealed source drift')
    old = load(safe(ROOT, 'configs/praktikum09-r6-preflight.json'))
    nm = load(verified(ROOT, 'runs/p097r6neural-20261127T143259Z-c788347c/manifest.json',
                       'ad982647284f6bdf3d2fec7e46e6a0d4f3d802678a1a61cbba67eb490335f309'))['files']
    np_ = load(verified(ROOT, 'runs/p097r6neural-20261127T143259Z-c788347c/plan.json', nm['plan.json']))
    truth, _, folds, groups, gate = neural.input_data(old, np_['gate_ref'])
    require(plan['train_sha256'] == report['train_sha256'] == old['train_sha256']
            and plan['fold_sha256'] == report['fold_sha256'] == old['fold_sha256']
            and plan['gate_sha256'] == report['gate_sha256'] == np_['gate_ref']['sha256'],
            'sealed data/gate fingerprints')
    raw = {}; attempts = []
    for fold in range(3):
        name = f'folds/fold{fold}/predictions.csv'
        with safe(run, name).open(encoding='utf-8', newline='') as f:
            local = {}
            for row in csv.DictReader(f):
                i = row['id']
                require(i in truth and i not in raw and i not in local and int(row['fold']) == folds[i] == fold,
                        'sealed prediction ID/fold')
                p = float(row['p0']); q = [float(row['q1']), float(row['q2'])]
                soft, hard = compose([p], [q])
                require(row['score_semantics'] == 'raw_probability_uncalibrated'
                        and row['hard_predicted'] == str(int(hard[0]))
                        and row['soft_predicted'] == str(int(soft[0].argmax()))
                        and np.allclose(soft[0], [float(row['score_'+str(j)]) for j in range(3)], atol=1e-12, rtol=0),
                        'sealed decision/probability parity')
                local[i] = [p, *q]
            raw.update(local)
        _, ev, _ = scopes(NODES[0], fold, truth, folds, groups, gate)
        require(list(local) == ev, 'sealed fold scope/order')
        tf = {i:t for i,t in truth.items() if folds[i] == fold}; gf = {i:gate[i] for i in tf}
        fm = load(safe(run, f'folds/fold{fold}/metrics.json'))
        for policy in POLICIES:
            m, _ = evaluate_policy(tf, gf, local, policy)
            audit.assert_close(m, fm[policy], policy+'/sealed fold metrics')
        for node in NODES:
            a = load(safe(run, f'folds/fold{fold}/{node}/attempt.json'))
            result = load(safe(run, f'folds/fold{fold}/{node}/result.json'))
            require(a['node'] == node and a['fold'] == fold and result['status'] == 'completed', 'node completion')
            tr, ev, y = scopes(node, fold, truth, folds, groups, gate)
            expected = next(r for r in plan['nodes'] if (r['node'],r['fold']) == (node,fold))
            require(a['scope'] == result['scope'] == expected
                    and expected['train_ids_sha256'] == id_hash(tr) and expected['eval_ids_sha256'] == id_hash(ev)
                    and expected['train_support'] == dict(Counter(y)), 'sealed node scope/support')
            from src.ml.optimization import class_weights
            audit.assert_close(result['weights'], class_weights(np.asarray(y), .75), 'sealed node weights')
            attempts.append((node, fold))
    require(len(set(attempts)) == 6, 'six unique sealed attempts')
    require(not any(report[k] for k in ('validation_read','final_test_read','freeze_authorized','deployable')), 'sealed scope')
    audited = load(verified(ROOT,c['audit_report'],c['audit_sha256']))
    hm = load(verified(ROOT,c['hybrid_run']+'/manifest.json',c['hybrid_manifest_sha256']))['files']
    refs, refmetrics, _ = historical(c,truth,folds,gate,hm,audited)
    audit.assert_close(refmetrics,report['reference_metrics'],'sealed reference metrics')
    predictions = {}; joint_rows = []
    for policy in POLICIES:
        m, pred = evaluate_policy(truth, gate, raw, policy)
        audit.assert_close(m, report['candidates'][policy]['metrics'], policy+'/sealed aggregate')
        audit.assert_close({cid:paired(truth,pred,refs[cid]) for cid in ('R4-EU04','R6-A06','R6-H02')},
                           report['candidates'][policy]['paired'], policy+'/sealed paired metrics')
        predictions[policy] = pred
        joint_rows.append(dict(category='R6-A02',urgency=policy,**joint(truth,refs['R6-A02'],pred)))
    for cid in ('R4-EU04','R6-A06','R6-H02'):
        joint_rows.append(dict(category='R6-A02',urgency=cid,**joint(truth,refs['R6-A02'],refs[cid])))
    audit.assert_close(joint_rows,report['joint'],'sealed joint metrics')
    audit.assert_close(paired(truth,predictions['R65-HARD'],predictions['R65-SOFT']),
                       report['hard_vs_soft'],'sealed hard/soft comparison')
    print(json.dumps(dict(run=claim['run'], manifest_sha256=requested_pin, verified_files=len(files),
                          completed_new_fits=6, new_fits_this_invocation=0), indent=2))
    print('R65_VERIFY_OK_NO_FIT', flush=True)
    return report


def execute(c, prepared, writes):
    plan, truth, folds, groups, gate, frame, array, refs, refmetrics = prepared
    require(not (ROOT/CLAIM).exists(), 'claim exists; no repeat experiment')
    run = neural.new_run(PREFIX)
    writes.extend((run.resolve(), (ROOT/CLAIM).resolve(), (ROOT/COMPLETION).resolve()))
    require(not (ROOT/COMPLETION).exists(), 'completion receipt exists; inspect instead of running')
    neural.dump(ROOT/CLAIM, dict(run=run.relative_to(ROOT).as_posix(), budget=6, policy=POLICY,
                               source_sha256=plan['source_sha256']))
    neural.dump(run/'plan.json', plan)
    budget = Budget(); raw = {}; completed = 0
    index = {i:j for j,i in enumerate(truth)}
    from src.ml.resource_profile import supervised
    try:
        for fold in range(3):
            node_scores = {}
            for node in NODES:
                require(source_hashes() == plan['source_sha256'], 'source drift before fit')
                tr, ev, y = scopes(node, fold, truth, folds, groups, gate)
                rec = next(r for r in plan['nodes'] if (r['node'],r['fold']) == (node,fold))
                require(rec['train_ids_sha256'] == id_hash(tr) and rec['eval_ids_sha256'] == id_hash(ev), 'fit scope drift')
                dest = run/f'folds/fold{fold}/{node}'; dest.mkdir(parents=True, exist_ok=False)
                x = frame.loc[tr, ['subject','text']]; evaluation = frame.loc[ev, ['subject','text']]
                a = np.array(array[[index[i] for i in tr]], dtype=np.float32)
                b = np.array(array[[index[i] for i in ev]], dtype=np.float32)
                count = budget.record(node, fold)
                neural.dump(dest/'attempt.json', dict(node=node, fold=fold, attempt=count, scope=rec))
                print('FIT', count, '/6', node, 'fold', fold, flush=True)
                status, value, monitor = supervised(fit_worker,
                    (str(ROOT), node, x, np.asarray(y), evaluation, a, b),
                    c['timeout_seconds'], c['rss_limit_bytes'])
                del a, b, x, evaluation
                require(status == 'ok', 'node failed; no automatic retry: '+str(value) if status != 'ok' else '')
                node_scores[node] = canonical_scores(value, node, len(ev))
                result = {k:v for k,v in value.items() if k not in ('scores','predictions')}
                neural.dump(dest/'result.json', dict(**result, monitor=monitor, status='completed', scope=rec))
                completed += 1
                print('NODE_COMPLETE', node, 'fold', fold, 'seconds', round(value['resources']['fit_seconds'],3), flush=True)
            root = node_scores[NODES[0]][:, 0]; branch = node_scores[NODES[1]]
            soft, hard = compose(root, branch)
            require(not set(raw) & set(ev), 'duplicate outer prediction')
            local = {i:[float(p),float(q[0]),float(q[1])] for i,p,q in zip(ev,root,branch,strict=True)}
            raw.update(local)
            with (run/f'folds/fold{fold}/predictions.csv').open('x', encoding='utf-8', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['id','fold','p0','q1','q2','score_0','score_1','score_2','hard_predicted','soft_predicted','score_semantics'])
                for j,i in enumerate(ev):
                    writer.writerow([i,fold,*local[i],*map(float,soft[j]),int(hard[j]),int(soft[j].argmax()),'raw_probability_uncalibrated'])
            tf = {i:t for i,t in truth.items() if folds[i] == fold}; gf = {i:gate[i] for i in tf}
            fm = {p:evaluate_policy(tf,gf,local,p)[0] for p in POLICIES}
            neural.dump(run/f'folds/fold{fold}/metrics.json', fm)
            print('FOLD_COMPLETE', fold, {p:fm[p]['oracle']['macro'] for p in POLICIES}, flush=True)
        require(len(budget.attempts) == completed == 6, 'fit ledger incomplete')
        require(source_hashes() == plan['source_sha256'], 'source drift at completion')
        candidates = {}; predicted = {}; joint_rows = []
        for policy in POLICIES:
            m, pred = evaluate_policy(truth, gate, raw, policy)
            candidates[policy] = dict(metrics=m, paired={cid:paired(truth,pred,refs[cid])
                                                        for cid in ('R4-EU04','R6-A06','R6-H02')})
            predicted[policy] = pred
            joint_rows.append(dict(category='R6-A02', urgency=policy, **joint(truth,refs['R6-A02'],pred)))
        for cid in ('R4-EU04','R6-A06','R6-H02'):
            joint_rows.append(dict(category='R6-A02', urgency=cid, **joint(truth,refs['R6-A02'],refs[cid])))
        report = dict(policy=POLICY, status='exploratory_not_nested_verified', run=run.relative_to(ROOT).as_posix(),
                      source_sha256=plan['source_sha256'], environment=plan['environment'],
                      attempts=[dict(node=n,fold=f) for n,f in budget.attempts],
                      completed_new_classifier_fits=6, new_encoder_fits=0, new_benchmark_fits=0,
                      cumulative_completed_97_fits=361, historical_completed_97_fits=355,
                      unused_nested_inner_fits=24, classical_reserve_remaining=0,
                      approved_ml_decisions_at_start=131, architectural_adrs=81, new_numbered_opt_assignments=[],
                      trained_hierarchy_families=1, reported_decision_policies=2,
                      candidates=candidates, reference_metrics=refmetrics, joint=joint_rows,
                      hard_vs_soft=paired(truth,predicted['R65-HARD'],predicted['R65-SOFT']),
                      train_sha256=plan['train_sha256'], fold_sha256=plan['fold_sha256'],
                      gate_sha256=plan['gate_sha256'], cache_manifest_sha256=plan['cache_manifest_sha256'],
                      thresholds=plan['thresholds'], target=plan['target'], working_goals=plan['working_goals'],
                      limits=['Train OOF exploratory; no independent/nested claim.',
                              'AP is raw root p0 for both decision policies; probabilities uncalibrated.',
                              'No policy selected by outer OOF, no threshold tuning.',
                              'Cached classifier timings are not API latency.'], **neural.flags())
        pin = neural.publish(run, report)
        neural.dump(ROOT/COMPLETION, dict(run=report['run'], manifest_sha256=pin, completed_fits=6))
        print(json.dumps(dict(run=report['run'], manifest_sha256=pin, completed_fits=6,
              candidates={p:dict(macro=v['metrics']['oracle']['macro'],oracle_ap=v['metrics']['oracle_ap'],
                                e2e_u0=v['metrics']['end_to_end_u0'],targets_pass=v['metrics']['all_urgency_targets_pass'])
                          for p,v in candidates.items()}), indent=2))
        print('R65_COMPLETE_TRAIN_ONLY', flush=True)
        return report
    except BaseException as exc:
        neural.dump(run/'failure.json', dict(status='incomplete_no_automatic_retry', error_type=type(exc).__name__,
                    attempted_fits=len(budget.attempts), completed_fits=completed, **neural.flags()))
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight', action='store_true')
    mode.add_argument('--run', action='store_true')
    mode.add_argument('--verify', action='store_true')
    parser.add_argument('--manifest-sha256')
    args = parser.parse_args()
    old = load(safe(ROOT, 'configs/praktikum09-r6-preflight.json'))
    writes = []
    hybrid.guard(old, writes)
    c, environment = config()
    if (ROOT/CLAIM).exists():
        verify_existing(c, args.manifest_sha256)
        return
    require(not args.verify, 'no R6.5 claim exists')
    require(not (ROOT/COMPLETION).exists(), 'orphan completion receipt; inspect, do not run')
    prepared = prepare(c, environment)
    if args.preflight:
        print(json.dumps(prepared[0], indent=2))
        print('R65_PREFLIGHT_OK_NO_FIT', flush=True)
        return
    execute(c, prepared, writes)


if __name__ == '__main__':
    main()
