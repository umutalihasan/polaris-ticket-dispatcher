"""Read-only R6.4.H verification and aggregate train-only learnability audit.

No fitting, embedding extraction, threshold search or split creation. Historical
artifacts are immutable. New aggregate reports use exclusive creation.
"""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

for _key in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
    os.environ[_key] = '1'
sys.dont_write_bytecode = True
import numpy as np

from scripts import run_praktikum09_r6_hybrid as hybrid
from scripts import run_praktikum09_r6_neural as neural
from src.ml.research_r6_hybrid import scopes, validate_array, id_hash, R64
from src.ml.research_r6_neural import LABELS, eligible, label, evaluate, metrics, joint
from src.ml.research_r6_preflight import require, safe, digest, verified, load, manifest
from src.text import combine_text

ROOT = Path(__file__).resolve().parents[1]
RUN = 'runs/p097r6hybrid-20261127T153849Z-517c522f'
PIN = '635e03eee52d33d5d659a6522f4574350862bdd7d6e62d9ebb0efb06c385d2ea'
REFERENCES = (
    ('runs/p097r4-20261127T082851Z-71d5ebd9',
     '644102a7c682579842c47022c56bcd0a1d30e00ac136e84175578bc7ad2bfc62',
     (('R4-EC04', 'EC'), ('R4-EU04', 'EU'))),
    ('runs/p097r6asym-20261127T140238Z-2f5743fb',
     '81fbb0697e71a762bc63b72b9535c073583c9df66d305c6dc6966443b3806cc4',
     (('R6-A02', 'EC'), ('R6-A06', 'EU'))),
)
FLAGS = dict(new_cv_fits=0, new_encoder_training=0, new_benchmark_fits=0,
             validation_read=False, final_test_read=False,
             freeze_authorized=False, deployable=False)


def report_destination(name):
    require(name.startswith('reports/') and name.endswith('.json')
            and len(Path(name).parts) == 2 and '\\' not in name and ':' not in name,
            'aggregate destination')
    parent = ROOT / 'reports'
    st = parent.lstat()
    require(stat.S_ISDIR(st.st_mode) and not stat.S_ISLNK(st.st_mode)
            and not getattr(st, 'st_file_attributes', 0) & 0x400
            and parent.resolve() == ROOT / 'reports', 'report parent identity')
    return parent / Path(name).name


def write_report(name, value):
    path = report_destination(name)
    with path.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')
    print('AGGREGATE_REPORT', name, 'SHA256', digest(path), flush=True)


def assert_close(actual, expected, where):
    if isinstance(expected, dict):
        require(set(actual) == set(expected), where + ': keys')
        for key in expected:
            assert_close(actual[key], expected[key], where + '/' + key)
    elif isinstance(expected, list):
        require(len(actual) == len(expected), where + ': length')
        for i, (a, b) in enumerate(zip(actual, expected)):
            assert_close(a, b, where + '/' + str(i))
    elif isinstance(expected, float):
        require(isinstance(actual, (float, int)) and abs(actual - expected) <= 1e-12,
                where + ': numeric mismatch')
    else:
        require(actual == expected, where + ': mismatch')


def predictions(run, files, name, task, truth, folds):
    labs = LABELS[task]
    probabilities = {}
    with verified(ROOT, run + '/' + name, files[name]).open(encoding='utf-8', newline='') as f:
        for row in csv.DictReader(f):
            i = row['id']
            require(i in truth and i not in probabilities and int(row['fold']) == folds[i],
                    'prediction ID/fold identity')
            p = np.asarray([float(row['score_' + x]) for x in labs])
            require(row['score_semantics'] == 'raw_probability' and np.isfinite(p).all()
                    and ((p >= 0) & (p <= 1)).all() and abs(float(p.sum()) - 1) < 1e-6,
                    'raw probability contract')
            require(row['predicted'] == labs[int(p.argmax())]
                    and abs(float(row['confidence']) - float(p.max())) < 1e-12,
                    'prediction argmax/confidence')
            probabilities[i] = p.tolist()
    return probabilities


def restore_checkpoints(out):
    # This process does not need even the approved train file.
    data_root = (ROOT / 'data').resolve()
    def deny_data(event, args):
        if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)):
            require(not Path(os.fsdecode(args[0])).resolve().is_relative_to(data_root),
                    'checkpoint restoration cannot read any dataset')
    sys.addaudithook(deny_data)
    hybrid.config()
    hm = load(verified(ROOT, RUN + '/manifest.json', PIN))['files']
    plan = load(verified(ROOT, RUN + '/plan.json', hm['plan.json']))
    ncfg = neural.config()
    neural.snapshot_check(ncfg, 'S02')
    nm = load(verified(ROOT, R64 + '/manifest.json', plan['neural_manifest']))['files']
    from src.ml.research_r3_encoder import Encoder, env_check, offline
    from src.ml.research_r6_hybrid_gpu import restore_encoder
    offline()
    env = env_check()
    enc = Encoder(ROOT, 'S02')
    records = []
    try:
        for rec in plan['folds']:
            checkpoint = rec['checkpoint']
            require(nm[checkpoint] == rec['checkpoint_sha256'], 'checkpoint parent manifest')
            cp = verified(ROOT, R64 + '/' + checkpoint, rec['checkpoint_sha256'])
            restore_encoder(enc, cp, len(LABELS[rec['task']]))
            free = enc.guard()
            require(digest(cp) == rec['checkpoint_sha256'], 'checkpoint changed during restoration')
            records.append(dict(candidate=rec['candidate'], fold=rec['fold'],
                                checkpoint_sha256=rec['checkpoint_sha256'],
                                strict_load=True, frozen=True, finite=True,
                                classes=len(LABELS[rec['task']]), sampled_free_vram_bytes=free,
                                allocated_vram_bytes=enc.t.cuda.memory_allocated(),
                                reserved_vram_bytes=enc.t.cuda.memory_reserved()))
            print('RESTORED', rec['candidate'], rec['fold'], flush=True)
        cap = enc.cap
    finally:
        enc.close()
    require(len(records) == 6, 'six checkpoint restorations required')
    write_report(out, dict(schema='polaris-r64h-restoration-audit-v1', run=RUN,
                          manifest_sha256=PIN, environment=dict(python=env['python'], packages=env['packages']),
                          allocator_cap_bytes=cap, minimum_reserve_bytes=512 * 1024**2,
                          new_encoder_forwards=0, regenerated_caches=0, data_read=False,
                          checkpoints=records, source_sha256=digest(Path(__file__)), **FLAGS))


def quality(truth, data, groups):
    result = {}
    for task in LABELS:
        ids = [i for i in truth if eligible(task, truth[i])]
        exact, normalized, frozen = defaultdict(list), defaultdict(list), defaultdict(list)
        classes = {}
        for i in ids:
            row = data[i]
            exact[(row['subject'], row['text'])].append(i)
            normalized[' '.join(combine_text(row['subject'], row['text']).casefold().split())].append(i)
            frozen[groups[i]].append(i)
        def conflicts(buckets):
            multi = [v for v in buckets.values() if len(v) > 1]
            ambiguous = [v for v in multi if len({label(task, truth[i]) for i in v}) > 1]
            return dict(groups=len(buckets), repeated_groups=len(multi),
                        rows_in_repeated_groups=sum(map(len, multi)),
                        conflicting_groups=len(ambiguous), rows_in_conflicting_groups=sum(map(len, ambiguous)),
                        minority_label_rows=sum(len(v) - max(Counter(label(task, truth[i]) for i in v).values()) for v in ambiguous))
        for lab in LABELS[task]:
            chosen = [i for i in ids if label(task, truth[i]) == lab]
            chars = [len(combine_text(data[i]['subject'], data[i]['text'])) for i in chosen]
            words = [len(combine_text(data[i]['subject'], data[i]['text']).split()) for i in chosen]
            classes[lab] = dict(rows=len(chosen), frozen_groups=len({groups[i] for i in chosen}),
                               missing_subject=sum(not data[i]['subject'].strip() for i in chosen),
                               missing_body=sum(not data[i]['text'].strip() for i in chosen),
                               char_p10_p50_p90=[float(x) for x in np.percentile(chars, [10, 50, 90])],
                               whitespace_word_p10_p50_p90=[float(x) for x in np.percentile(words, [10, 50, 90])])
        result[task] = dict(classes=classes, exact_field_pairs=conflicts(exact),
                            casefold_whitespace_joined=conflicts(normalized), frozen_groups=conflicts(frozen))
    return result


def paired_errors(task, truth, prediction_sets):
    ids = [i for i in truth if eligible(task, truth[i])]
    result = {}
    for lab in LABELS[task]:
        chosen = [i for i in ids if label(task, truth[i]) == lab]
        common = [i for i in chosen if all(p[i] != lab for p in prediction_sets.values())]
        result[lab] = dict(support=len(chosen), all_three_wrong=len(common),
                           any_of_three_correct=len(chosen) - len(common),
                           all_three_same_wrong=sum(len({p[i] for p in prediction_sets.values()}) == 1 for i in common),
                           correct_by_candidate={c: sum(p[i] == lab for i in chosen) for c, p in prediction_sets.items()})
    return result


def neighbours(cid, task, files, truth, folds, groups, gate, pred):
    # Fixed diagnostic: k=5, no tuning. References are only the matching outer-train.
    # Every rare/U0 query is included; controls use deterministic ID hashing.
    result = {}
    labs = LABELS[task]
    query_ids = []
    for lab in labs:
        options = [i for i in truth if eligible(task, truth[i]) and label(task, truth[i]) == lab]
        if task == 'EC' and lab not in ('1', '3', '4', '5'):
            continue
        if (task == 'EC' and lab in ('4', '5')) or (task == 'EU' and lab != '0'):
            n = 100 if task == 'EC' else 200
            options = sorted(options, key=lambda i: hashlib.sha256(('R64H-AUDIT|' + i).encode()).digest())[:n]
        query_ids.extend(options)
        result[lab] = dict(queries=0, top1_same=0, top5_any_same=0, top5_same_label_count=0,
                           hybrid_correct=0, hybrid_wrong_top5_any_same=0,
                           different_label_top1_cosine_ge_099=0, top1_cosine_sum=0.)
    selected = set(query_ids)
    for fold in range(3):
        tr, ev = scopes(task, fold, truth, folds, gate)
        name = f'candidates/{cid}/fold{fold}/embeddings.npy'
        # Manifest was fully verified before reaching this routine.
        arr = np.load(safe(ROOT, RUN + '/' + name), mmap_mode='r', allow_pickle=False)
        require(name in files and arr.shape == (len(tr) + len(ev), 768), 'neighbour cache identity')
        train = arr[:len(tr)]
        ytrain = np.asarray([label(task, truth[i]) for i in tr])
        gtrain = np.asarray([groups[i] for i in tr])
        queries = [(i, j) for j, i in enumerate(ev) if i in selected]
        require(not set(gtrain) & {groups[i] for i in ev}, 'neighbour group leakage')
        for start in range(0, len(queries), 16):
            batch = queries[start:start + 16]
            q = np.asarray(arr[[len(tr) + j for _, j in batch]])
            sims = q @ train.T
            for (i, _), row in zip(batch, sims):
                row[gtrain == groups[i]] = -np.inf
                order = np.argsort(-row, kind='stable')[:5]
                require(len(order) == 5 and np.isfinite(row[order]).all(), 'five isolated neighbours')
                lab = label(task, truth[i]); match = ytrain[order] == lab; stat = result[lab]
                stat['queries'] += 1
                stat['top1_same'] += int(match[0]); stat['top5_any_same'] += int(match.any())
                stat['top5_same_label_count'] += int(match.sum())
                stat['hybrid_correct'] += int(pred[i] == lab)
                stat['hybrid_wrong_top5_any_same'] += int(pred[i] != lab and match.any())
                stat['different_label_top1_cosine_ge_099'] += int(not match[0] and row[order[0]] >= .99)
                stat['top1_cosine_sum'] += float(row[order[0]])
        del train, arr
        print('NEIGHBOUR_AUDIT', cid, fold, 'queries', len(queries), flush=True)
    for stat in result.values():
        n = stat['queries']; require(n > 0, 'empty diagnostic class')
        stat['top1_same_rate'] = stat['top1_same'] / n
        stat['top5_any_same_rate'] = stat['top5_any_same'] / n
        stat['top5_label_purity'] = stat['top5_same_label_count'] / (5 * n)
        stat['mean_top1_cosine'] = stat.pop('top1_cosine_sum') / n
    require(sum(v['queries'] for v in result.values()) == len(query_ids), 'query coverage')
    return dict(k=5, no_fit=True, references='same_outer_fold_training_only',
                controls='sha256 R64H-AUDIT|id, 100 per EC4/5, 200 per EU1/2',
                all_rare_or_u0_included=True, by_class=result)


def audit(out, restoration):
    hybrid.config()
    files = manifest(ROOT, RUN, PIN)
    require(len(files) == 40, 'H manifest cardinality')
    old = load(safe(ROOT, 'configs/praktikum09-r6-preflight.json'))
    nf, np_, nr = hybrid.evidence(old)
    truth, data, folds, groups, gate = neural.input_data(old, np_['gate_ref'])
    records = hybrid.identities(nf, np_, truth, folds, groups, gate)
    plan = load(safe(ROOT, RUN + '/plan.json')); report = load(safe(ROOT, RUN + '/report.json'))
    require(plan['folds'] == records and plan['source_sha256'] == report['source_sha256'] == hybrid.hashes(),
            'H source/scope provenance')
    require(report['historical_fit_count'] + report['new_cv_fits'] == 355
            and report['new_cv_fits'] == 6 and report['classical_reserve_remaining'] == 0
            and report['deferred_nested_inner_fit_budget'] == 24, 'accounting drift')
    require(report['attempts'] == [[c, f] for c in ('R6-H01', 'R6-H02') for f in range(3)], 'completed fit identity')
    for obj in (plan, report):
        require(not any(obj[k] for k in ('validation_read','final_test_read','freeze_authorized','deployable')),
                'historical scope drift')
        require(obj['train_sha256'] == old['train_sha256'] and obj['fold_sha256'] == old['fold_sha256'], 'data fingerprint')
    restoration_path = safe(ROOT, restoration)
    restored = load(restoration_path)
    require(restored['run'] == RUN and restored['manifest_sha256'] == PIN
            and restored['new_encoder_forwards'] == 0 and not restored['data_read'], 'restoration report identity')
    require([(v['candidate'], v['fold'], v['checkpoint_sha256']) for v in restored['checkpoints']]
            == [(v['candidate'], v['fold'], v['checkpoint_sha256']) for v in records], 'restoration checkpoint coverage')
    allpred, candidate_metrics, caches = {}, {}, []
    for cid, task, _, _ in hybrid.CANDIDATES:
        prob = {}; fold_cm = np.zeros((len(LABELS[task]), len(LABELS[task])), dtype=np.int64)
        for f in range(3):
            rec = next(r for r in records if (r['candidate'], r['fold']) == (cid, f))
            base = f'candidates/{cid}/fold{f}/'
            receipt = load(safe(ROOT, RUN + '/' + base + 'extraction.json'))
            require(all(receipt[k] == v for k, v in rec.items()) and not receipt['encoder_training'], 'cache receipt provenance')
            require(files[base + 'embeddings.npy'] == receipt['array_sha256'], 'cache hash receipt')
            tr, ev = scopes(task, f, truth, folds, gate)
            require((id_hash(tr), id_hash(ev)) == (rec['train_ids'], rec['eval_ids']), 'ordered cache identity')
            arr = np.load(safe(ROOT, RUN + '/' + base + 'embeddings.npy'), mmap_mode='r', allow_pickle=False)
            validate_array(arr, len(tr) + len(ev)); del arr
            q = predictions(RUN, files, base + 'predictions.csv', task, truth, folds)
            require(list(q) == ev and not set(q) & set(prob), 'H fold prediction coverage/order')
            prob.update(q)
            ids = [i for i in ev if eligible(task, truth[i])]; labs = LABELS[task]
            m = metrics([labs.index(label(task, truth[i])) for i in ids],
                        [int(np.argmax(q[i])) for i in ids], labs)
            result = load(safe(ROOT, RUN + '/' + base + 'result.json'))
            assert_close(m, result['outer'], cid + '/fold' + str(f))
            require(result['extraction'] == receipt, 'result/cache receipt parity')
            fold_cm += np.asarray(m['confusion_matrix'])
            caches.append(dict(candidate=cid, fold=f, shape=[len(tr)+len(ev), 768],
                               checkpoint_sha256=rec['checkpoint_sha256'], array_sha256=receipt['array_sha256'],
                               selected_epoch=rec['selected_epoch']))
        m, pred = evaluate(task, truth, gate, prob)
        sealed = next(r for r in report['candidates'] if r['id'] == cid)
        assert_close(m, sealed['metrics'], cid + '/aggregate')
        require(np.array_equal(fold_cm, m['oracle']['confusion_matrix']), 'fold/aggregate confusion sum')
        allpred[cid] = pred; candidate_metrics[cid] = m
    # Only four named historical prediction sets are read, each pinned by its parent manifest.
    for run, pin, candidates in REFERENCES:
        ref = load(verified(ROOT, run + '/manifest.json', pin))['files']
        for cid, task in candidates:
            candidate = load(verified(ROOT, run + f'/candidates/{cid}/candidate.json', ref[f'candidates/{cid}/candidate.json']))
            q = predictions(run, ref, f'candidates/{cid}/predictions.csv', task, truth, folds)
            # R4/R6.3 store scores for every train row, including inapplicable rows.
            # R6.4.H stores just oracle/serving union. Verify before restricting scope.
            require(set(q) == set(truth), 'historical all-train score coverage')
            q = {i: p for i, p in q.items() if eligible(task, truth[i]) or (task == 'EU' and gate[i] == '0')}
            m, pred = evaluate(task, truth, gate, q)
            cm = candidate['metrics'].get('oracle', candidate['metrics'])
            assert_close(m['oracle']['macro'], cm['macro'], cid + '/reference macro')
            assert_close(m['oracle']['confusion_matrix'], cm['confusion_matrix'], cid + '/reference confusion')
            allpred[cid] = pred; candidate_metrics[cid] = m
    for rec in report['joint']:
        assert_close(joint(truth, allpred[rec['category']], allpred[rec['urgency']]),
                     {k: rec[k] for k in ('n','correct','accuracy')}, 'joint report')
    paired = {}
    for cid, task, _, anchor in hybrid.CANDIDATES:
        ids = [i for i in truth if eligible(task, truth[i])] if task == 'EC' else list(truth)
        j = 0 if task == 'EC' else 2
        p = dict(corrected=sum(allpred[anchor][i] != truth[i][j] and allpred[cid][i] == truth[i][j] for i in ids),
                 regressed=sum(allpred[anchor][i] == truth[i][j] and allpred[cid][i] != truth[i][j] for i in ids),scope_n=len(ids))
        assert_close(p, next(r for r in report['candidates'] if r['id'] == cid)['paired'], 'paired errors')
        paired[cid] = p
    commons = {task: paired_errors(task, truth, {c: allpred[c] for c in names}) for task, names in
               (('EC', ('R4-EC04','R6-A02','R6-H01')), ('EU', ('R4-EU04','R6-A06','R6-H02')))}
    eu = allpred['R6-H02']; zero_ids = [i for i in truth if truth[i][2] == '0']
    urgency = dict(u0_support=len(zero_ids),
                   u0_false_negatives_by_served_prediction=dict(Counter(eu[i] for i in zero_ids if eu[i] != '0')),
                   u0_false_positives_by_true_urgency=dict(Counter(truth[i][2] for i in truth if eu[i] == '0' and truth[i][2] != '0')))
    nn = {cid: neighbours(cid, task, files, truth, folds, groups, gate, allpred[cid])
          for cid, task in (('R6-H01','EC'), ('R6-H02','EU'))}
    write_report(out, dict(schema='polaris-r64h-train-audit-v1', run=RUN, manifest_sha256=PIN,
                          train_sha256=old['train_sha256'], fold_sha256=old['fold_sha256'],
                          verified_hybrid_files=len(files), verified_neural_files=len(nf),
                          restoration_report=restoration, restoration_sha256=digest(restoration_path),
                          source_sha256=digest(Path(__file__)), caches=caches, metrics=candidate_metrics,
                          paired=paired, joint=report['joint'], shared_errors=commons, urgency_errors=urgency,
                          data_quality=quality(truth, data, groups), neighbours=nn,
                          accounting=dict(completed_97_fits=355, approved_ml_decisions=131, architectural_adrs=81,
                                          classical_reserve_remaining=0, unused_nested_inner_fits=24),
                          limits=['Exploratory train OOF, adaptive historical comparisons, not nested or independent.',
                                  'Nearest-neighbour statistics are diagnostics, not new classifier scores or performance bounds.',
                                  'Text conflicts do not establish mislabelling or irreducible error.',
                                  'Whitespace words are not model tokenizer lengths.'], **FLAGS))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restore-checkpoints', action='store_true')
    parser.add_argument('--output', required=True)
    parser.add_argument('--restoration-report')
    args = parser.parse_args()
    old = load(safe(ROOT, 'configs/praktikum09-r6-preflight.json'))
    hybrid.guard(old, [])
    require(not report_destination(args.output).exists(), 'report already exists; no silent overwrite')
    if args.restore_checkpoints:
        restore_checkpoints(args.output)
    else:
        require(args.restoration_report is not None, 'verified restoration report required')
        audit(args.output, args.restoration_report)
    print('R64H_AUDIT_COMPLETE_ZERO_NEW_FITS', flush=True)


if __name__ == '__main__':
    main()
