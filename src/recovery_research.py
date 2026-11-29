"""Endava R7: evidence и изолированный zero-fit feature probe по явной команде."""
from __future__ import annotations

from collections import Counter, defaultdict
import ast
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import statistics
import struct

from src.artifact_bundle import archived_source, decode, encode, identifier, read, require, safe_path, sha, stamp, write_new

CONFIG = 'configs/praktikum09-endava-recovery.json'
CONFIG_SHA = '09d830f3e887f96425f95ffe39819567798216070952e25d36954732109de10a'
FORMAT = 'endava-recovery-evidence/1.0.0'
IMPLEMENTATION = ('src/recovery_research.py', 'scripts/project.py')
POLICY = dict(new_fits=0, new_feature_fits=0, calibration_fits=0, encoder_forwards=0,
    model_objects_loaded=0, completed_fits=387, unused_nested_inner_fits=24,
    research_fit_budget_authorized=False, formal_freeze_authorized=False,
    validation_read=False, final_test_read=False, deployable=False, nested_verification='not_run',
    endava_acceptance='acceptance_not_met', overall_dual_profile_acceptance='acceptance_not_met')
SCORE_AUDIT_POLICY = dict(POLICY, completed_fits=396)
URGENCY_REVIEW_POLICY = dict(SCORE_AUDIT_POLICY, completed_fits=402)
SCORE_AUDIT_RUN = 'p097r7a-20261129-category-a-v1'
SCORE_AUDIT_RUN_SHA = 'dc3c4e5dfb5647fc0e4de0a9fe6d1006c2228acb18a0866f9d0a43ea3feee40a'
SCORE_AUDIT_RUNTIME = 'endava-r7-phase-a-runtime-v1'
SCORE_AUDIT_RUNTIME_SHA = '6a5bfe759e84721d52aa373d89476f5b4907f69f976ba325bf323b645ab20903'
URGENCY_AUDIT_PARENT = 'endava-r7-score-audit-v1'
URGENCY_AUDIT_SHA = 'c67c6ee48e9235c11cc2310f12736983e3edd9aabb91d52aed5c3e3427b90484'
URGENCY_PACKAGE_PARENT = 'endava-r7-phase-a-package-v1'
URGENCY_PACKAGE_SHA = 'a924f9d8dfd5cc664d83b5d1f226a82e8a847e1608c96f52fad76f835174b097'
URGENCY_LABELS = ('0', '1', '2')
URGENCY_CONTEXT = ('log_subject_chars', 'log_body_chars', 'empty_subject', 'subject_in_body',
                   'forwarded_marker_heuristic', 'quoted_line_fraction')
URGENCY_SPLIT_RULE = dict(version='r7-urgency-group-hash/1.0.0', seed=9073, inner_group_fraction=.2,
    ranking='SHA256 canonical JSON [version, seed, outer_fold, frozen_group]; lexical group tie-break',
    inner_groups='first ceil(number_of_eligible_groups / 5)', label_stratification=False,
    support_failure='stop_without_resampling', source_order_preserved=True)
URGENCY_READY_PARENT = 'endava-r7-urgency-readiness-v1'
URGENCY_READY_SHA = '91e1544e5b1bb8405a2f68aeec701cf6203a553efbc5ec5ffbd6b7c87ebdce69'
URGENCY_HISTORY_SOURCES = ('src/ml/research_r4.py', 'src/ml/research_r3_contract.py',
                           'src/ml/research_r3_encoder.py', 'src/ml/research_r3_cv.py')
URGENCY_CANDIDATES = ('R7-U00-CONTROL', 'R7-U01-CONTEXT')
URGENCY_CACHE_RUN = 'runs/p097r3cache-20261127T071944Z-680a154c'
URGENCY_REFERENCE_RUN = 'runs/p097r4-20261127T082851Z-71d5ebd9'
URGENCY_GATE_RUN = 'runs/p097-20261126T155058Z-5133410f'
URGENCY_MEASURE_PARENT = 'endava-r7-urgency-measurement-v1-fix1'
URGENCY_MEASURE_SHA = '6c7a0c3e488729b510d4c7f70014fd272a9012c0505d335cf952f8e0c122bbe4'
URGENCY_REVIEW_RUN = 'p097r7u-20261129-oracle-v1'
URGENCY_REVIEW_RUN_SHA = '05a84c6b62c564e0422fa93a8db655cf8c38d084efc6a4b147e4a504e160c3cb'
URGENCY_REVIEW_RUNTIME = 'endava-r7-urgency-runtime-v1'
URGENCY_REVIEW_RUNTIME_SHA = '67325b741e9778ee1752354e907d6d74a91d44ffe7b0826135880fc8a328b300'
P09_FREEZE_BUNDLE = 'polaris-p09-0.1.0-prep.2'
P09_FREEZE_BUNDLE_SHA = 'ff1cc57b5a183efa9f9920b3faeafdb73d70fb74c8019600b5667994fc8e64f5'
P09_FREEZE_TECHNICAL = 'artifacts/praktikum09/reviews/' + P09_FREEZE_BUNDLE + '/technical-01/'
P09_FREEZE_F2_SHA = 'b90a54c9e870ca231d03ad4cf7d0538b68ebf8517a8e89bba9424355b35bb9b9'
P09_FREEZE_F3_SHA = 'f8abaf272ad46e23d68cbfaf1b23094f825ef05692a6dfd23ef4e7794f892a54'
P09_FREEZE_MODELS = dict(department='647444e5d1727739eeb58e51b0d61c5caea7384a1ab042339d5cdf0c02db7806',
                         priority='18a306c2db49a736244646dcd1c87f6a35c71420f1c23395d9e9585c5c686e27')
P09_FREEZE_POLICY = dict(URGENCY_REVIEW_POLICY, formal_freeze_authorized=True,
                         validation_authorized=False, deployment_authorized=False)
P09_FROZEN_EXECUTION = 'p09-f4-20261129T141005-e6d54267'
P09_FROZEN_SHA = 'ec33f2eb33e51da6457fc788a293a273bb57ce65d14a87c7487856691e890bbb'
P09_VALIDATION_CSV = 'data/validation.csv'
P09_VALIDATION_SHA = '2c44d23ba97bd6f9d64faba81c92ce4b4116503c10be1c234266c8f8f146dfcd'
P09_PUBLIC_SUMMARY = 'reports/praktikum09-polaris-artifact-summary-20261128.json'
P09_PUBLIC_SUMMARY_SHA = 'ef50a9f975af0b061cfb5745d08c90adc3eeaf57080792339af3e829d42ca365'
P09_VALIDATION_POLICY = dict(P09_FREEZE_POLICY, validation_authorized=True, validation_read=True,
                             model_objects_loaded=6)
TARGETS = dict(category_macro=.72, type_macro=.72, urgency_macro=.72, oracle_u0_recall=.8, e2e_u0_recall=.8)
TRAIN = 'data/external/endava-real/prepared/train.csv'
FOLDS = 'runs/p097-20261126T130859Z-31a840f3/endava-native-v1-folds.csv'
HEADERS = ['id', 'subject', 'text', 'ticket_type', 'category', 'sub_category1',
           'sub_category2', 'business_service', 'urgency', 'impact']
CATEGORY = ['1', '3', '4', '5', '6', '7', '8', '9', '11', '12']
FROZEN = {TRAIN: '4f493b1f2d95b5420fc14d72b463a2ff3bef3c780adfe812fba89248991357d9',
          FOLDS: 'ca716dfb75823ce1884ffd4d799cd0e744110c8bf307a629aeff4aef497b4715'}
EXPERTS = {'S1_14': dict(positive='1', negatives=['4']),
           'S3_345': dict(positive='3', negatives=['4', '5'])}
FEATURE_RUNTIME = (
    'src/__init__.py', 'src/text.py', 'src/data_pipeline.py', 'src/ml/__init__.py',
    'src/ml/optimization.py', 'src/ml/baseline96.py', 'src/ml/classifiers.py',
    'src/ml/classification_metrics.py', 'src/ml/evaluation.py', 'src/ml/profiles.py',
    'src/ml/cv_protocol.py', 'src/ml/endava_data.py')
FEATURE_PACKAGES = {'scikit-learn': '1.9.1', 'numpy': '2.5.5', 'scipy': '1.18.1',
                    'pandas': '3.1.1', 'joblib': '1.6.0', 'psutil': '7.2.2', 'threadpoolctl': '3.8.0'}
MEASUREMENT_SOURCES = (*IMPLEMENTATION, 'src/process_monitor.py', 'src/artifact_bundle.py',
                       'tests/test_recovery_research.py')
MEASUREMENT_KERNEL_NAMES = ('specialist_cohort', 'specialist_route', 'a02_weight_map', 'probability_rows',
    'cross_entropy_diagnostics', 'task_loss_gap', 'full_category_diagnostics', 'evaluate_specialist_fusion',
    'specialist_screening_gate', 'urgency_context_features', 'urgency_research_design', 'phase_a_measurement_plan')
URGENCY_EXECUTION_SOURCES = (*MEASUREMENT_SOURCES, 'src/__init__.py', 'src/text.py')
URGENCY_SEALED_KERNELS = ('urgency_measurement_recipe', 'urgency_scaled_context', 'urgency_score_diagnostics',
    'urgency_partition_indices', 'urgency_scope_summary', 'urgency_all_type_scopes', 'urgency_training_weights',
    'urgency_runtime_context', 'urgency_context_features', 'urgency_measurement_jobs')


def configuration(root):
    raw = read(root, CONFIG, CONFIG_SHA)
    c = decode(raw)
    require(c['format'] == FORMAT and c['policy'] == POLICY and c['acceptance_targets'] == TARGETS,
            'Research policy/targets changed')
    require({v['path']: v['sha256'] for v in c['frozen_inputs'].values()} == FROZEN,
            'Frozen train/folds allowlist changed')
    require(c['category_labels'] == CATEGORY and c['urgency_labels'] == ['0', '1', '2'], 'Native labels changed')
    return c, raw


def metadata_member(name):
    return name in {'report.json', 'metadata.json', 'plan.json', 'availability.json',
        'category-errors.json', 'duplicates-exact.json', 'duplicates-near.json', 'geometry.json',
        'sampling.json', 'summary.json', 'text-structure.json', 'urgency-errors.json'} or bool(
        re.fullmatch(r'candidates/[A-Za-z0-9_-]+/candidate.json|fold[012]/report.json', name))


def load_context(root):
    """Только pinned JSON/source allowlist. CSV, models и cache не открываются."""
    c, raw = configuration(root)
    pins = {CONFIG: sha(raw)}
    sources = {}
    for item in c['sources']:
        require(re.fullmatch(r'runs/[A-Za-z0-9_-]+', item['run']) is not None, 'Invalid metadata run')
        require(all(metadata_member(n) for n in item['metadata_members']), 'Non-aggregate source member')
        path = item['run'] + '/manifest.json'
        raw = read(root, path, item['manifest_sha256'])
        manifest = decode(raw)
        pins[path] = sha(raw)
        documents = {}
        for name in item['metadata_members']:
            member = item['run'] + '/' + name
            raw = read(root, member, manifest['files'][name])
            documents[name] = decode(raw)
            pins[member] = sha(raw)
        sources[item['id']] = dict(descriptor=item, manifest=manifest, documents=documents)
    for item in c['standalone_metadata']:
        require(re.fullmatch(r'runs/[A-Za-z0-9_-]+/failure.json', item['path']) is not None,
                'Unlisted failed-attempt metadata')
        pins[item['path']] = sha(read(root, item['path'], item['sha256']))
    for item in c['source_evidence']:
        require(item['path'] in {'src/ml/endava_data.py', 'src/ml/cv_protocol.py',
                                'contracts/internal-ml-v2.openapi.yaml'}, 'Unlisted source evidence')
        pins[item['path']] = sha(read(root, item['path'], item['sha256']))
    registry = c['registry']
    require(registry['path'] == 'runs/p097r5fix-20261127T103157Z-9d7d67e0/registry.json', 'Registry allowlist')
    raw = read(root, registry['path'], registry['sha256'])
    pins[registry['path']] = sha(raw)
    for path in IMPLEMENTATION:
        pins[path] = sha(read(root, path))
    return dict(config=c, sources=sources, registry=decode(raw), input_sha256=pins)


def numeric_metrics(value):
    """Не переносить row IDs, тексты или arbitrary strings из старых reports."""
    if type(value) in (int, float):
        require(math.isfinite(value), 'Nonfinite historical metric')
        return value
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, list):
        return [numeric_metrics(v) for v in value]
    if isinstance(value, dict):
        result = {}
        for key, v in value.items():
            if key in ('label', 'labels'):
                labels = v if isinstance(v, list) else [v]
                require(all(isinstance(n, str) and (n == 'N/A' or re.fullmatch(r'[A-Za-z0-9_-]{1,64}', n)) for n in labels),
                        'Unexpected metric label')
                result[key] = v
            elif not isinstance(v, str):
                result[key] = numeric_metrics(v)
        return result
    return None


def macro_of(metrics):
    if not isinstance(metrics, dict):
        return None
    if 'macro' in metrics:
        return metrics['macro']
    for key in ('oracle', 'metrics'):
        if key in metrics:
            return macro_of(metrics[key])
    return None


def fold_fingerprints(folds):
    result = []
    for row in folds or []:
        if not isinstance(row, dict):
            continue
        fingerprints = {k: row[k] for k in ('train_ids', 'eval_ids', 'train_sha256', 'fold_sha256')
                        if isinstance(row.get(k), str) and re.fullmatch('[0-9a-f]{64}', row[k])}
        result.append(dict(fold=row.get('fold'), recorded_fingerprints=fingerprints,
                           raw_IDs_exported=False, scope_verified_from_rows=False))
    return result


def candidate(row, source, scope='outer_adaptive_train_OOF'):
    metrics = row.get('metrics', {})
    return dict(id=row['id'], task=row['task'], scope=scope, metrics=numeric_metrics(metrics),
        macro=macro_of(metrics), source=source, status=row.get('status', 'recorded'),
        selection_representative=row.get('selection_representative', True),
        spec=row.get('spec'), folds=fold_fingerprints(row.get('folds')),
        independent_acceptance=False, row_level_comparability_revalidated=False)


def reconcile(context):
    c = context['config']
    registry = context['registry']
    require(len({r['id'] for r in registry}) == len(registry) == 104, 'Registry duplication/count mismatch')
    counts = Counter(r['spec']['task'] for r in registry)
    require(counts == dict(EC=32, ET=13, EU=33, PD=13, PP=13), 'Historical task counts changed')
    require(all(r['status'] == 'completed' for r in registry), 'Non-completed registry entry')
    rows = [candidate(dict(r, task=r['spec']['task']), c['registry']['path']) for r in registry
            if r['spec']['task'] in ('EC', 'ET', 'EU')]
    stage_records, gaps = [], []
    for key, source in context['sources'].items():
        item, docs = source['descriptor'], source['documents']
        if item['kind'] != 'post_r5':
            continue
        report = docs.get('report.json', {})
        actual = next((report[k] for k in ('new_completed_fits', 'new_cv_fits', 'completed_new_classifier_fits')
                       if k in report), None)
        if actual is not None:
            require(actual == item['new_completed_fits'], 'Stage fit accounting mismatch: ' + key)
        else:
            gaps.append(dict(code='fit_count_not_in_report', stage=key))
        stage_records.append(dict(stage=key, completed_fits=item['new_completed_fits'],
                                  report_fit_count=actual, run=item['run']))
        if key in ('C02', 'C03', 'D01'):
            require(len(report['folds']) == 3 and {f['fold'] for f in report['folds']} == {0, 1, 2},
                    'Incomplete inner screening folds: ' + key)
            views = {'C02': [('selected_MLP', 'MLP_inner'), ('reference_LR', 'LR_inner')],
                     'C03': [('selected_MLP', 'C03_inner')],
                     'D01': [('direct', 'direct_inner'), ('hybrid', 'hybrid_inner')]}[key]
            for view, field in views:
                inner = [dict(fold=f['fold'], metrics=numeric_metrics(f[field])) for f in report['folds']]
                macros = [macro_of(f['metrics']) for f in inner]
                require(all(type(v) in (int, float) for v in macros), 'Missing inner metric: ' + key)
                rows.append(dict(id=key + ':' + view, historical_candidate_id=None,
                    id_origin='report_view_not_new_or_renamed_candidate', task='EC',
                    scope='overlapping_inner_holdout_screening', inner=inner, macro=statistics.mean(macros),
                    source=item['run'] + '/report.json', independent_acceptance=False,
                    row_level_comparability_revalidated=False))
            continue
        found = [v for n, v in docs.items() if n.endswith('/candidate.json')]
        if not found:
            found = report.get('candidates', [])
            if isinstance(found, dict):
                task = 'EU' if key == 'hierarchy' else 'EC'
                found = [dict(v, id=n, task=task) for n, v in found.items()]
        if key == 'C01':
            found = [dict(id=report['candidate'], task='EC', metrics=report['metrics'], folds=report['folds'])]
        expected = {'asymmetric': 6, 'encoder': 4, 'hybrid': 2, 'hierarchy': 2, 'balanced': 2, 'C01': 1}[key]
        require(len(found) == expected, 'Incomplete candidate coverage: ' + key)
        for r in found:
            r = dict(r, task=r.get('task') or r.get('spec', {}).get('task'))
            require(r['task'] in ('EC', 'ET', 'EU'), 'Unexpected profile in Endava stage')
            entry = candidate(r, item['run'])
            if key == 'asymmetric' and r['task'] == 'EU':
                chains = [v for v in report['conditional']
                          if v['chain'] == 'ET-F03-W04-R00-M01-N00+' + r['id']]
                require(len(chains) == 1, 'Missing fixed-gate urgency evidence')
                entry['fixed_gate_outcome'] = numeric_metrics(chains[0]['outcome'])
                entry['fixed_gate_id'] = 'ET-F03-W04-R00-M01-N00'
                entry['outcome_macro_is_not_oracle_urgency_macro'] = True
            rows.append(entry)
    require(len({r['id'] for r in rows}) == len(rows), 'Duplicate candidate/view ID')
    require(len(rows) == 100, 'Incomplete candidate/view inventory')
    added = sum(s['completed_fits'] for s in stage_records)
    ledger = c['ledger']
    require(added == ledger['post_r5_endava_fits'] == 66, 'Post-R5 accounting changed')
    require(104 * 3 == ledger['r5_cv_fits'] == 312, 'CV accounting changed')
    require(312 + ledger['r5_benchmark_fits'] + added + ledger['polaris_F0_fits'] == 387,
            'Project accounting changed')
    gaps.extend([dict(code='full_fit_receipt_reconciliation_not_performed'),
                 dict(code='OOF_row_group_ancestry_not_revalidated'),
                 dict(code='historical_resource_enforcement_not_revalidated')])
    return dict(stage='9.7.R7.0', status='evidence_prepared_with_gaps', policy=POLICY,
        train_data_read=False, completed_fit_accounting=dict(project=387, endava=78 * 3 + 7 + added,
            polaris=26 * 3 + 2, basis='registry_and_sealed_aggregate_reports',
            full_fit_receipt_reconciliation_complete=False),
        candidates=rows, stage_fit_ledger=stage_records, historical_task_counts=dict(counts),
        failed_attempts=dict(preserved=True, completed_fit_count_contribution=0,
                            pinned_records=c['standalone_metadata']),
        candidate_metrics_are_not_independent_acceptance=True, gaps=gaps,
        acceptance_targets=TARGETS, next_experiment_authorized=False)


def read_csv_bytes(raw, headers):
    require(b'\x00' not in raw, 'NUL in frozen CSV')
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''))
    require(reader.fieldnames == headers, 'Frozen CSV schema mismatch')
    previous = csv.field_size_limit(8 * 1024 ** 2)
    try:
        result = list(reader)
    finally:
        csv.field_size_limit(previous)
    require(all(None not in row and all(v is not None for v in row.values()) for row in result), 'Malformed CSV row')
    return result


def frozen_rows(root):
    result, pins = {}, {}
    for name, pin in FROZEN.items():
        p = safe_path(root, name)
        require(p.is_file() and p.stat().st_nlink == 1 and p.stat().st_size <= 256 * 1024 ** 2,
                'Missing/oversized/hardlinked frozen input')
        raw = p.read_bytes()
        require(sha(raw) == pin, 'Frozen input fingerprint mismatch')
        result[name] = read_csv_bytes(raw, HEADERS if name == TRAIN else ['id', 'fold', 'group'])
        pins[name] = pin
    return result[TRAIN], result[FOLDS], pins


def validate_rows(rows, folds):
    require(len(rows) == len(folds) and bool(rows), 'Train/folds row count mismatch')
    require(len({r['id'] for r in rows}) == len(rows) and all(r['id'] for r in rows), 'Duplicate/empty row ID')
    groups = {}
    for row, assignment in zip(rows, folds, strict=True):
        require(row['id'] == assignment['id'], 'Train/folds ID order mismatch')
        require(assignment['fold'] in ('0', '1', '2') and bool(assignment['group']), 'Invalid fold/group')
        group, fold = assignment['group'], assignment['fold']
        require(group not in groups or groups[group] == fold, 'Frozen group crosses folds')
        groups[group] = fold
        require(row['ticket_type'] in ('0', '1'), 'Unknown native ticket type')
        require((row['ticket_type'] == '0' and row['urgency'] in ('0', '1', '2')) or
                (row['ticket_type'] == '1' and row['urgency'] == '3'), 'Native urgency/type policy mismatch')
    require(set(groups.values()) == {'0', '1', '2'}, 'Missing frozen fold')
    return groups


def entropy(counts):
    total = sum(counts)
    return -sum((n / total) * math.log2(n / total) for n in counts if n) if total else 0.


def native_context(rows):
    oracle = [r for r in rows if r['ticket_type'] == '0']
    joint = Counter((r['category'], r['urgency']) for r in oracle)
    categories = Counter(r['category'] for r in oracle)
    urgency = Counter(r['urgency'] for r in oracle)
    conditional = sum(n / len(oracle) * entropy([joint[(category, u)] for u in ('0', '1', '2')])
                      for category, n in categories.items()) if oracle else 0.
    base = entropy(urgency.values())
    return dict(scope='true_type_0_train_descriptive_only', n=len(oracle),
        contingency=[dict(category=c, urgency=u, rows=n) for (c, u), n in sorted(joint.items())],
        urgency_entropy_bits=base, urgency_given_native_category_entropy_bits=conditional,
        plugin_mutual_information_bits=base - conditional,
        runtime_true_category_allowed=False, predicted_category_gain_estimated=False,
        rare_cell_bias_not_corrected=True, generalization_evidence=False)


def distribution(values):
    if not values:
        return dict(n=0, median=None, p10=None, p90=None)
    ordered = sorted(values)
    return dict(n=len(ordered), median=statistics.median(ordered),
                p10=ordered[math.floor(.1 * (len(ordered) - 1))],
                p90=ordered[math.floor(.9 * (len(ordered) - 1))])


def text_diagnostics(rows):
    normalize = lambda value: ' '.join(value.casefold().split())
    patterns = {name: re.compile(pattern, re.I) for name, pattern in {
        'forwarded': r'\b(?:forwarded|original message)\b|\b(?:from|sent|to|subject)\s*:',
        'resolution': r'\b(?:resolved|resolution|closed|completed)\b',
        'approval': r'\b(?:approval|approved|approver)\b'}.items()}
    flags, lengths = Counter(), defaultdict(list)
    duplicate_views = {name: defaultdict(list) for name in ('subject', 'body', 'joined')}
    for row in rows:
        subject, body = normalize(row['subject']), normalize(row['text'])
        joined = subject + '\n' + body
        flags['empty_subject'] += not bool(subject)
        flags['empty_body'] += not bool(body)
        flags['subject_equals_body_nonempty'] += bool(subject) and subject == body
        flags['subject_contained_in_body_nonempty'] += bool(subject) and subject in body
        for name, pattern in patterns.items():
            flags[name] += bool(pattern.search(joined))
        for name, text in [('subject', subject), ('body', body), ('joined', joined)]:
            if text.strip():
                duplicate_views[name][sha(text.encode('utf-8'))].append(row)
        lengths[row['urgency']].append(len(row['text']))
    duplicate_counts = {}
    for view, buckets in duplicate_views.items():
        repeated = [records for records in buckets.values() if len(records) > 1]
        duplicate_counts[view] = dict(repeated_buckets=len(repeated), rows_in_repeated_buckets=sum(map(len, repeated)),
            category_conflict_buckets=sum(len({r['category'] for r in g}) > 1 for g in repeated),
            urgency_conflict_buckets=sum(len({r['urgency'] for r in g}) > 1 for g in repeated))
    return dict(scope='new_casefold_whitespace_only_audit_not_historical_normalizer',
        flags=dict(flags), exact_normalized_views=duplicate_counts,
        raw_body_length_by_native_urgency={k: distribution(v) for k, v in sorted(lengths.items())},
        near_duplicate_analysis='historical_evidence_only_not_recomputed',
        patterns_are_unvalidated_heuristics=True, temporal_availability_verified=False,
        no_detected_pattern_is_not_proof_of_no_leakage=True, row_IDs_or_text_exported=False)


def support_by_label(rows, folds, field, predicate=lambda row: True):
    grouped = defaultdict(lambda: dict(rows=0, groups=set(), folds=Counter()))
    for row, assignment in zip(rows, folds, strict=True):
        if predicate(row):
            item = grouped[row[field]]
            item['rows'] += 1
            item['groups'].add(assignment['group'])
            item['folds'][assignment['fold']] += 1
    return {label: dict(rows=v['rows'], unique_groups=len(v['groups']), by_fold=dict(v['folds']))
            for label, v in sorted(grouped.items())}


def decision_matrix():
    weights = [.30, .25, .20, .15, .10]
    scores = {'category_confuser_specialists': [4, 4, 5, 3, 4], 'category_OVR': [3, 4, 4, 4, 4],
        'category_prototypes': [2, 4, 4, 4, 4], 'category_retrieval': [2, 4, 4, 3, 2],
        'category_fusion': [3, 2, 4, 2, 3], 'urgency_text_context': [3, 4, 4, 4, 5],
        'urgency_binary': [3, 4, 4, 3, 4], 'urgency_category_conditioned': [3, 3, 4, 3, 3],
        'urgency_chains': [3, 3, 4, 2, 3], 'urgency_stacking': [3, 2, 5, 1, 2]}
    swot = {
        'category_confuser_specialists': ('Локальный decision boundary', 'Неполное покрытие остальных классов',
            'Проверить пары 1/4 и 3/5', 'Повтор D00/D01 без новой гипотезы; mining leakage', 'medium_high'),
        'category_OVR': ('Class-specific cost', 'Может повторять существующий OvR',
            'Отдельная политика rare experts', 'Рост false positives', 'medium'),
        'category_prototypes': ('Объяснимые reference points', 'Мало независимых rare groups',
            'Исследовать разные подтипы', 'Template memorization', 'low_medium'),
        'category_retrieval': ('Похожие примеры для объяснения', 'Слабые rare-class neighbors',
            'Group-aware reference policy', 'Majority density и latency', 'medium'),
        'category_fusion': ('Сохранение general model', 'Ошибки expert могут ухудшать общий результат',
            'Использовать подтверждённую complementarity', 'Threshold overfit', 'high'),
        'urgency_text_context': ('Текущие runtime inputs', 'Новый сигнал может быть слабым',
            'Структура и контекст текста', 'Post-resolution leakage', 'medium'),
        'urgency_binary': ('Отдельные U0/U1 и U0/U2 ошибки', 'Нужна согласованная fusion',
            'FN-specific discrimination', 'Повтор R65 и рост FP', 'medium_high'),
        'urgency_category_conditioned': ('Task context', 'Category errors распространяются',
            'Category-specific urgency', 'True-label leakage', 'medium_high'),
        'urgency_chains': ('Связи между targets', 'Порядок и error propagation',
            'Predicted type/category context', 'Teacher forcing mismatch', 'high'),
        'urgency_stacking': ('Model complementarity', 'Сложная lineage',
            'Разные независимые ошибки', 'Outer contamination и скрытые upstream fits', 'very_high')}
    alternatives = []
    for name, values in scores.items():
        strength, weakness, opportunity, threat, cost = swot[name]
        alternatives.append(dict(id=name, scores=values,
            weighted_score=round(sum(w * v for w, v in zip(weights, values, strict=True)), 2),
            swot=dict(strength=strength, weakness=weakness, opportunity=opportunity, threat=threat),
            implementation_cost=cost, expected_metric_gain='unknown_not_measured'))
    return dict(status='proposal_not_approved_experiment', performance_forecast=False,
        criteria=['evidence', 'isolation_auditability', 'diagnostic_value', 'implementation_ease', 'operation'],
        weights=weights, alternatives=alternatives, availability_and_isolation_are_hard_gates=True,
        fit_budget_allocated=0, nested_reserve_used=0)


def historical_findings(context):
    reports = {key: context['sources'][key]['documents']['report.json'] for key in ('C02', 'C03', 'D01')}
    fields = {'C02': ['mean_LR_inner_macro', 'mean_selected_MLP_inner_macro', 'MLP_partial_fit_calls',
                      'MLP_training_initializations', 'LR_fit_calls'],
        'C03': ['mean_C03_inner_macro', 'mean_C02_inner_macro', 'mean_C02_inner_CE_without_L2',
                'mean_C03_inner_CE_without_L2', 'mean_C02_CE_gap', 'mean_C03_CE_gap', 'LR_fit_calls'],
        'D01': ['mean_direct_inner_macro', 'mean_hybrid_inner_macro', 'mean_C03_inner_macro',
                 'sampling_and_auxiliary_loss_effects_are_combined']}
    return dict(scope='recorded_inner_screening_not_outer_OOF',
        recorded={key: {field: reports[key][field] for field in names} for key, names in fields.items()},
        hypotheses=[
            dict(id='regularization', status='supported_on_recorded_inner_screening', evidence=['C02', 'C03']),
            dict(id='repeat_D01_configuration', status='not_supported', evidence=['D01', 'D02A', 'D02B']),
            dict(id='same_hierarchy_or_more_oversampling', status='not_a_new_hypothesis', evidence=['hierarchy', 'balanced']),
            dict(id='rare_class_specialist', status='open_requires_matched_confuser_evidence', evidence=['Aplus', 'D02A', 'D02B']),
            dict(id='universal_subject_or_body_only_fix', status='not_supported', evidence=['D02D']),
            dict(id='native_category_context', status='descriptive_only_predicted_context_gain_unknown', evidence=['R7.1'])],
        causal_sampling_vs_loss_effect_identified=False, independent_acceptance=False)


def investigate(context, rows, folds):
    groups = validate_rows(rows, folds)
    c = context['config']
    require(len(rows) == c['frozen_train_rows'] and len(groups) == c['frozen_groups'], 'Frozen population changed')
    support = support_by_label(rows, folds, 'category')
    urgency = support_by_label(rows, folds, 'urgency', lambda r: r['ticket_type'] == '0')
    require(sum(v['rows'] for k, v in support.items() if k in CATEGORY) == 33986, 'Category eligibility changed')
    require(set(support) <= set(CATEGORY) | {'0', '2', '10'}, 'Unknown native Category')
    require({label: (support[label]['rows'], support[label]['unique_groups']) for label in ('1', '3', '12')}
            == {'1': (51, 48), '3': (97, 97), '12': (32, 27)}, 'Frozen rare-class support changed')
    require({k: v['rows'] for k, v in urgency.items()} == {'0': 1171, '1': 4744, '2': 3798}, 'Oracle supports changed')
    provenance = context['sources']['D02C']
    report = provenance['documents']['report.json']
    require(report['AI_review_performed'] is False and report['human_verification_performed'] is False,
            'D02C provenance changed; reconcile separately')
    return dict(stage='9.7.R7.1', status='diagnostics_prepared_with_open_questions', policy=POLICY,
        train_data_read=True, rows=len(rows), groups=len(groups), category_support=support,
        category_exclusions=dict(rows=9, labels=['0', '2', '10'], excluded_from_urgency=False,
                                 labels_or_folds_changed=False),
        oracle_urgency_support=urgency, native_context=native_context(rows), text=text_diagnostics(rows),
        feature_availability=[dict(fields=['subject', 'text'], runtime_input=True,
                                   pre_resolution_snapshot_verified=False),
            dict(fields=['true_category', 'true_urgency', 'true_type', 'impact'], runtime_feature_allowed=False),
            dict(fields=['business_service', 'sub_category1', 'sub_category2'], availability='not_verified',
                 runtime_feature_allowed=False),
            dict(fields=['predicted_category', 'predicted_type'], runtime_feature_allowed=False,
                 research_requires='outer_local_cross_fitting_of_complete_upstream_pipelines')],
        native_label_semantics='not_verified_no_AI_relabelling',
        D02C_provenance=dict(sealed_review_status=provenance['manifest']['review_status'],
            AI_review_performed=False, human_verification_performed=False,
            later_conversation_observations='separate_provenance_not_reconciled'),
        historical_diagnostics=[dict(stage=k, run=context['sources'][k]['descriptor']['run'],
            manifest_sha256=context['sources'][k]['descriptor']['manifest_sha256'],
            replayed=False, is_new_accuracy_evidence=False) for k in ('Aplus', 'D02A', 'D02B', 'D02C', 'D02D')],
        historical_findings=historical_findings(context), decisions=decision_matrix(), open_questions=[
            'Native business meaning of labels 1/3 and field creation chronology remain unverified.',
            'Matched-fold embedding ancestry and expert complementarity require separate quantitative review.',
            'D02 results do not establish a learnability ceiling or independent generalization.',
            'True-category contingency is descriptive; predicted-category gain has not been measured.',
            'Sampling and auxiliary loss effects in D01 are confounded.',
            'Research budget, nested outer refits and business FN/FP costs require separate decisions.'],
        acceptance_targets=TARGETS, next_experiment_authorized=False)


def stage_paths(root, execution, stage):
    identifier(execution)
    require(stage in ('reconciliation', 'investigation', 'lineage', 'specialists-design',
                      'feature-compatibility', 'phase-a-package', 'phase-a-runtime', 'phase-a-score-audit',
                      'urgency-readiness', 'urgency-measurement', 'urgency-runtime', 'urgency-review'), 'Unknown research stage')
    base = safe_path(root, 'artifacts/praktikum09/endava-r7/' + execution)
    return safe_path(base, stage), safe_path(base, stage + '-receipt.json')


def research_stage_policy(stage):
    if stage == 'urgency-review':
        return URGENCY_REVIEW_POLICY
    return SCORE_AUDIT_POLICY if stage in ('phase-a-score-audit', 'urgency-readiness', 'urgency-measurement', 'urgency-runtime') else POLICY


def write_stage(root, execution, stage, result, pins):
    policy = research_stage_policy(stage)
    require(result['policy'] == policy and result['acceptance_targets'] == TARGETS,
            'Research report policy mismatch')
    folder, receipt = stage_paths(root, execution, stage)
    require(not folder.exists() and not receipt.exists(), 'Research stage ID exists; no overwrite/retry')
    folder.mkdir(parents=True)
    raw = encode(result)
    write_new(folder / 'report.json', raw)
    manifest = encode(dict(format=FORMAT, execution=execution, stage=stage,
        lifecycle='evidence_preparation_not_freeze_or_acceptance', policy=policy,
        files={'report.json': sha(raw)}, input_sha256=pins, timestamp=stamp()))
    write_new(folder / 'manifest.json', manifest)
    write_new(receipt, encode(dict(format=FORMAT, execution=execution, stage=stage,
                                  manifest_sha256=sha(manifest), policy=policy)))
    return dict(stage=stage, status=result['status'], execution=execution,
                manifest_sha256=sha(manifest), report=str(folder / 'report.json'), policy=policy)


def verify_stage(root, execution, stage):
    policy = research_stage_policy(stage)
    folder, receipt = stage_paths(root, execution, stage)
    external = decode(read(receipt.parent, receipt.name))
    require(external['format'] == FORMAT and external['execution'] == execution
            and external['stage'] == stage and external['policy'] == policy, 'Research receipt mismatch')
    manifest = decode(read(folder, 'manifest.json', external['manifest_sha256']))
    require(manifest['format'] == FORMAT and manifest['execution'] == execution
            and manifest['stage'] == stage and manifest['policy'] == policy
            and manifest['lifecycle'] == 'evidence_preparation_not_freeze_or_acceptance'
            and set(manifest['files']) == {'report.json'}, 'Research manifest scope mismatch')
    require(manifest['input_sha256'][CONFIG] == CONFIG_SHA, 'Research configuration drift')
    report = decode(read(folder, 'report.json', manifest['files']['report.json']))
    require(report['policy'] == policy and report['acceptance_targets'] == TARGETS, 'Research report policy mismatch')
    identities = {'reconciliation': ('9.7.R7.0', 'evidence_prepared_with_gaps'),
                  'investigation': ('9.7.R7.1', 'diagnostics_prepared_with_open_questions'),
                  'lineage': ('9.7.R7.1.E1', 'lineage_reviewed_with_limitations'),
                  'specialists-design': ('9.7.R7.2.DESIGN', 'proposal_prepared_not_authorized'),
                  'feature-compatibility': ('9.7.R7.2.COMPAT', 'features_compatible_training_not_authorized'),
                  'phase-a-package': ('9.7.R7.2.A.PREP', 'measurement_package_prepared_not_authorized'),
                  'phase-a-runtime': ('9.7.R7.2.A.RUNTIME', 'runtime_prepared_not_authorized'),
                  'phase-a-score-audit': ('9.7.R7.2.A.AUDIT', 'saved_score_audit_completed_no_policy_change'),
                  'urgency-readiness': ('9.7.R7.3.PREP', 'urgency_scopes_and_fields_prepared_with_gaps'),
                  'urgency-measurement': ('9.7.R7.3.MEASURE.PREP', 'urgency_measurement_specification_prepared_not_authorized'),
                  'urgency-runtime': ('9.7.R7.3.RUNTIME', 'urgency_runtime_prepared_not_authorized'),
                  'urgency-review': ('9.7.R7.3.REVIEW', 'urgency_matched_review_completed_no_policy_change')}
    identity, expected_status = identities[stage]
    require(report['stage'] == identity, 'Research stage identity mismatch')
    require(report['status'] == expected_status, 'Research lifecycle status mismatch')
    return manifest, report


class EvidenceFiles:
    """Только members уже pinned manifests; никаких directory scans или loaders."""
    def __init__(self, root, context):
        self.root = root
        self.context = context
        self.pins = dict(context['input_sha256'])
        self.by_run = {s['descriptor']['run']: s for s in context['sources'].values()}
        self.binary_hashes = 0

    def member(self, tag, name):
        require(not any(re.search(r'(^|[-_.])(validation|final_test|holdout|test)([-_.]|$)', p.lower())
                        for p in name.split('/')), 'Closed split member')
        source = self.context['sources'].get(tag) or self.by_run.get(tag)
        require(source is not None, 'Run outside metadata allowlist')
        require(name in source['manifest']['files'], 'Member absent from sealed manifest: ' + name)
        path = source['descriptor']['run'] + '/' + name
        pin = source['manifest']['files'][name]
        require(re.fullmatch('[0-9a-f]{64}', pin) is not None, 'Invalid member pin')
        return path, pin

    def raw(self, tag, name):
        path, pin = self.member(tag, name)
        require(Path(name).suffix in ('.json', '.csv'), 'Only structured metadata/prediction bytes')
        p = safe_path(self.root, path)
        require(p.is_file() and p.stat().st_nlink == 1 and p.stat().st_size <= 64 * 1024 ** 2,
                'Missing/oversized/hardlinked evidence')
        raw = p.read_bytes()
        require(sha(raw) == pin, 'Evidence fingerprint mismatch: ' + path)
        self.pins[path] = pin
        return raw

    def json(self, tag, name):
        require(name.endswith('.json'), 'Expected JSON metadata')
        return decode(self.raw(tag, name))

    def binary(self, tag, name):
        path, pin = self.member(tag, name)
        require(Path(name).suffix in ('.npy', '.joblib', '.safetensors'), 'Unlisted binary type')
        p = safe_path(self.root, path)
        require(p.is_file() and p.stat().st_nlink == 1 and p.stat().st_size <= 1024 ** 3,
                'Missing/oversized/hardlinked binary evidence')
        with p.open('rb') as stream:
            actual = hashlib.file_digest(stream, 'sha256').hexdigest()
        require(actual == pin, 'Binary evidence fingerprint mismatch: ' + path)
        self.pins[path] = pin
        self.binary_hashes += 1
        return p


def ids_sha(ids):
    return sha(json.dumps(ids, ensure_ascii=True, separators=(',', ':')).encode())


def npy_shape(stream):
    """Без numpy/pickle: ограниченный literal header и только float32 matrix."""
    require(stream.read(6) == b'\x93NUMPY', 'Invalid NPY magic')
    version = stream.read(2)
    require(version in (b'\x01\x00', b'\x02\x00', b'\x03\x00'), 'Unsupported NPY header')
    size_bytes = stream.read(2 if version == b'\x01\x00' else 4)
    require(len(size_bytes) == (2 if version == b'\x01\x00' else 4), 'Truncated NPY header size')
    size = struct.unpack('<H' if version == b'\x01\x00' else '<I', size_bytes)[0]
    require(0 < size <= 16384, 'Oversized NPY header')
    raw = stream.read(size)
    require(len(raw) == size, 'Truncated NPY header')
    header = ast.literal_eval(raw.decode('utf-8' if version == b'\x03\x00' else 'latin1').strip())
    require(set(header) == {'descr', 'fortran_order', 'shape'} and header['descr'] == '<f4'
            and header['fortran_order'] is False, 'Object/non-FP32/non-C NPY rejected')
    shape = header['shape']
    require(isinstance(shape, tuple) and len(shape) == 2 and all(type(v) is int and v > 0 for v in shape),
            'Invalid embedding matrix shape')
    return shape, stream.tell()


def scope_check(scope, fold, truth, native, groups):
    tr, iv = scope['train_ids'], scope['inner_ids']
    require(tr and iv and len(set(tr)) == len(tr) and len(set(iv)) == len(iv)
            and not set(tr) & set(iv), 'Inner train/evaluation IDs overlap')
    eligible = {i for i in truth if truth[i] in CATEGORY and native[i] != fold}
    require(set(tr) | set(iv) == eligible, 'Inner scope includes outer evaluation or misses rows')
    require(not {groups[i] for i in tr} & {groups[i] for i in iv}, 'Inner group leakage')
    return tr, iv


def saved_predictions(raw, truth, native, *, scope, fold=None, expected=None):
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''))
    headers = reader.fieldnames
    require(headers and len(set(headers)) == len(headers), 'Duplicate prediction columns')
    score_columns = [name for name in headers if name.startswith('score_') and name != 'score_semantics']
    classes = [name[6:] for name in score_columns]
    require(len(classes) == 10 and set(classes) == set(CATEGORY), 'Prediction class ordering/coverage')
    require({'id', 'predicted', 'confidence', 'score_semantics'} <= set(headers), 'Prediction contract missing')
    if scope == 'inner_holdout':
        require({'outer_fold', 'native_fold', 'scope'} <= set(headers), 'Missing inner fold identities')
        fold_key = 'outer_fold'
    else:
        found = [name for name in ('fold', 'outer_fold') if name in headers]
        require(len(found) == 1, 'Ambiguous outer prediction fold')
        fold_key = found[0]
    allowed = {'id', 'predicted', 'confidence', 'score_semantics', 'fold', 'outer_fold', 'native_fold',
               'scope', 'truth', 'y_true'} | set(score_columns)
    require(set(headers) <= allowed, 'Unexpected prediction fields')
    result = {}
    for row in reader:
        require(None not in row and all(v is not None for v in row.values()), 'Malformed prediction CSV')
        i = row['id']
        require(i in truth and i not in result, 'Unknown/duplicate prediction ID')
        recorded_fold = int(row[fold_key])
        if scope == 'inner_holdout':
            require(recorded_fold == fold and int(row['native_fold']) == native[i]
                    and native[i] != fold and row['scope'] == scope, 'Inner prediction fold/scope mismatch')
        else:
            require(recorded_fold == native[i] and (fold is None or recorded_fold == fold),
                    'Outer prediction fold mismatch')
            if 'native_fold' in row:
                require(int(row['native_fold']) == native[i], 'Native prediction fold mismatch')
            if 'scope' in row:
                require(row['scope'] in ('outer_oof', 'outer_evaluation', 'outer_eval', 'oof'), 'Outer scope mismatch')
        for field in ('truth', 'y_true'):
            if field in row:
                require(row[field] == truth[i], 'Stored/native label conflict')
        require(row['score_semantics'] in ('raw_probability', 'raw_probability_not_calibrated'),
                'Margin/logit cannot be interpreted as probability')
        values = [float(row[name]) for name in score_columns]
        require(all(math.isfinite(v) and 0 <= v <= 1 for v in values)
                and abs(math.fsum(values) - 1) <= 1e-6, 'Invalid stored probabilities')
        predicted = classes[max(range(10), key=values.__getitem__)]
        require(row['predicted'] == predicted and math.isfinite(float(row['confidence']))
                and abs(float(row['confidence']) - max(values)) <= 1e-12, 'Stored score/prediction misalignment')
        result[i] = dict(predicted=predicted, scores=dict(zip(classes, values, strict=True)))
    if expected is not None:
        require(list(result) == list(expected), 'Stored inner prediction ID order/coverage mismatch')
    require(bool(result), 'Empty prediction evidence')
    return result


def category_metrics(predictions, truth, ids):
    require(set(predictions) >= set(ids), 'Missing category prediction coverage')
    cm = [[0] * 10 for _ in CATEGORY]
    for i in ids:
        cm[CATEGORY.index(truth[i])][CATEGORY.index(predictions[i]['predicted'])] += 1
    per = []
    for j, label in enumerate(CATEGORY):
        tp = cm[j][j]; support = sum(cm[j]); fp = sum(row[j] for row in cm) - tp; fn = support - tp
        per.append(dict(label=label, support=support, tp=tp, fp=fp, fn=fn,
                        f1=2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.))
    return dict(n=len(ids), labels=CATEGORY, confusion_matrix=cm, per_class=per,
                macro=math.fsum(v['f1'] for v in per) / 10)


def confuser_review(predictions, truth, groups, ids):
    result = []
    for rare, common in [('1', '4'), ('3', '5')]:
        rare_ids = [i for i in ids if truth[i] == rare]
        common_ids = [i for i in ids if truth[i] == common]
        result.append(dict(rare=rare, confuser=common, rare_rows=len(rare_ids), confuser_rows=len(common_ids),
            rare_unique_groups=len({groups[i] for i in rare_ids}),
            rare_to_confuser=sum(predictions[i]['predicted'] == common for i in rare_ids),
            confuser_to_rare=sum(predictions[i]['predicted'] == rare for i in common_ids),
            rare_probability_difference=distribution([predictions[i]['scores'][rare] - predictions[i]['scores'][common]
                                                       for i in rare_ids]),
            confuser_probability_difference=distribution([predictions[i]['scores'][rare] - predictions[i]['scores'][common]
                                                           for i in common_ids]),
            differences_are_within_model_uncalibrated_scores=True))
    return result


def paired_confusers(left, right, truth, groups, ids):
    result = []
    for label in ('1', '3', '4', '5', '12'):
        cohort = [i for i in ids if truth[i] == label]
        counts = Counter()
        for i in cohort:
            a, b = left[i]['predicted'] == label, right[i]['predicted'] == label
            counts['both_correct' if a and b else 'left_only_correct' if a else
                   'right_only_correct' if b else 'both_wrong'] += 1
        result.append(dict(label=label, rows=len(cohort), unique_groups=len({groups[i] for i in cohort}),
            **{key: counts[key] for key in ('both_correct', 'left_only_correct', 'right_only_correct', 'both_wrong')}))
    return dict(cohorts=result, oracle_correctness_is_not_serving_fusion=True,
                fusion_rule_fitted=False, thresholds_selected=False, independent_acceptance=False)


def verify_epoch_receipts(files, tag, fold, result, *, encoder=False):
    completed = result['completed_epochs']
    require(type(completed) is int and completed > 0, 'Invalid completed epoch count')
    source = files.context['sources'][tag]
    base = 'fold' + str(fold)
    for epoch in range(1, completed + 1):
        directory = base + ('/epoch' + str(epoch) if encoder else '/epoch' + str(epoch).zfill(2))
        receipt = files.json(tag, directory + '/receipt.json')
        require(receipt['status'] == 'committed' and receipt['epoch'] == epoch, 'Uncommitted epoch receipt')
        expected = {'state.json', 'training-state.safetensors'} if encoder else {'state.json', 'model.joblib'}
        require(set(receipt['files']) == expected, 'Epoch receipt inventory')
        for name, pin in receipt['files'].items():
            require(source['manifest']['files'][directory + '/' + name] == pin, 'Receipt/manifest fingerprint mismatch')
        files.json(tag, directory + '/state.json')
    selected = result['selected_epoch']
    require(type(selected) is int and 1 <= selected <= completed, 'Selected checkpoint epoch invalid')
    if not encoder:
        path = base + '/epoch' + str(selected).zfill(2) + '/model.joblib'
        require(source['manifest']['files'][path] == result['selected_model_sha256'], 'Selected MLP receipt identity')
        files.binary(tag, path)
    return dict(epoch_receipts=completed, counted_as_fits=1, selected_epoch=selected,
                runtime_resume_performed=False, all_epoch_binary_payloads_rehashed=False)


def fit_evidence(files, context, rows, assignments):
    records = []
    native = {v['id']: int(v['fold']) for v in assignments}
    def add(key, stage, fold, evidence, level):
        records.append(dict(fit_key=key, stage=stage, fold=fold, evidence=evidence, evidence_level=level))
    for row in context['registry']:
        task = row['spec']['task']
        if task not in ('EC', 'ET', 'EU'):
            continue
        tag, base = row['run'], 'candidates/' + row['id']
        metrics = files.json(tag, base + '/fold_metrics.json')
        resources = files.json(tag, base + '/resources.json')
        require(len(metrics) == 3 and {v['fold'] for v in metrics} == {0, 1, 2}, 'Incomplete historical CV folds')
        require(len(resources) == 3 and {v['fold'] for v in resources} == {0, 1, 2}, 'Incomplete historical CV resources')
        for item in metrics:
            fold = item['fold']
            expected_n = sum(native[v['id']] == fold and (task != 'EC' or v['category'] in CATEGORY)
                             and (task != 'EU' or v['ticket_type'] == '0') for v in rows)
            if 'n' in item:
                require(item['n'] == expected_n, 'Historical CV evaluation population mismatch')
            resource = next(v for v in resources if v['fold'] == fold)
            require(resource.get('status', 'ok') in ('ok', 'completed'), 'Historical fit resource status failed')
            add(row['id'] + '/fold' + str(fold), 'R5-CV', fold,
                [tag + '/' + base + '/fold_metrics.json', tag + '/' + base + '/resources.json'],
                'fold_aggregate_no_separate_fit_receipt')
    benchmark = files.json('history-1', 'fit_resources.json')
    require(len(benchmark) == 7 and len({v['id'] for v in benchmark}) == 7
            and all(v['status'] == 'ok' for v in benchmark), 'Benchmark fit accounting mismatch')
    endava = {v['id'] for v in context['registry'] if v['spec']['task'] in ('EC', 'ET', 'EU')}
    for item in benchmark:
        require(item['id'] in endava, 'Non-Endava benchmark allocation')
        files.binary('history-1', 'artifacts/' + item['id'] + '.joblib')
        add(item['id'] + '/benchmark-full-train', 'R5-benchmark', None,
            ['fit_resources.json', 'artifacts/' + item['id'] + '.joblib'], 'fit_resource_and_artifact_hash')
    for index in range(1, 7):
        cid = 'R6-A' + str(index).zfill(2)
        values = files.json('asymmetric', 'candidates/' + cid + '/fold_metrics.json')
        require(len(values) == 3 and {v['fold'] for v in values} == {0, 1, 2}, 'Incomplete asymmetric folds')
        for item in values:
            add(cid + '/fold' + str(item['fold']), 'asymmetric', item['fold'],
                ['candidates/' + cid + '/fold_metrics.json'], 'fold_aggregate_no_separate_fit_receipt')
    families = {'encoder': ['R6-FT01', 'R6-FT02', 'R6-FT03', 'R6-FT04'], 'hybrid': ['R6-H01', 'R6-H02']}
    for tag, ids in families.items():
        for cid in ids:
            for fold in range(3):
                base = 'candidates/' + cid + '/fold' + str(fold)
                attempt = files.json(tag, base + '/attempt.json')
                result = files.json(tag, base + '/result.json')
                require(result['status'] == 'completed' and result['fold'] == fold, 'Incomplete encoder/hybrid result')
                add(cid + '/fold' + str(fold), tag, fold, [base + '/attempt.json', base + '/result.json'],
                    'attempt_and_completed_result')
    for fold in range(3):
        for node in ('A_U0_REST', 'B_U1_U2'):
            base = 'folds/fold' + str(fold) + '/' + node
            files.json('hierarchy', base + '/attempt.json')
            require(files.json('hierarchy', base + '/result.json')['status'] == 'completed', 'Incomplete hierarchy node')
            add('R65/' + node + '/fold' + str(fold), 'hierarchy', fold,
                [base + '/attempt.json', base + '/result.json'], 'shared_node_fit_not_two_policy_fits')
        for stage in ('encoder', 'hybrid'):
            base = 'fold' + str(fold) + '/' + stage
            files.json('balanced', base + '-attempt.json')
            result = files.json('balanced', base + '-result.json')
            require(result['status'] == 'completed' and result['fold'] == fold, 'Incomplete balanced result/fold')
            add('BR1/' + stage + '/fold' + str(fold), 'balanced', fold,
                [base + '-attempt.json', base + '-result.json'], 'attempt_and_completed_result')
        files.json('C01', 'fold' + str(fold) + '/fit-started.json')
        require(files.json('C01', 'fold' + str(fold) + '/result.json')['status'] == 'completed', 'Incomplete C01 result')
        add('C01/fold' + str(fold), 'C01', fold, ['fit-started.json', 'result.json'], 'started_and_completed_result')
        for tag, stages in [('C02', ('lr', 'mlp')), ('C03', ('mlp',)), ('D01', ('encoder', 'hybrid'))]:
            for stage in stages:
                base = 'fold' + str(fold) + '/' + stage
                ticket = files.json(tag, base + '-ticket.json')
                require(ticket['fold'] == fold, 'Fit ticket fold mismatch')
                files.json(tag, base + ('-started.json' if tag == 'D01' else '-fit-started.json'))
                result = files.json(tag, base + '-result.json')
                require(result['status'] == 'completed' and result['fold'] == fold, 'Incomplete recent fit result')
                receipt = None
                if stage == 'mlp' or (tag == 'D01' and stage == 'encoder'):
                    receipt = verify_epoch_receipts(files, tag, fold, result, encoder=stage == 'encoder')
                add(tag + '/' + stage + '/fold' + str(fold), tag, fold,
                    [base + '-ticket.json', base + '-result.json'],
                    'ticket_result_epoch_receipts' if receipt else 'ticket_and_completed_result')
                if receipt:
                    records[-1]['epoch_evidence'] = receipt
    expected = {'R5-CV': 234, 'R5-benchmark': 7, 'asymmetric': 18, 'encoder': 12, 'hybrid': 6,
                'hierarchy': 6, 'balanced': 6, 'C01': 3, 'C02': 6, 'C03': 3, 'D01': 6}
    require(Counter(v['stage'] for v in records) == expected and len({v['fit_key'] for v in records}) == 307,
            'Endava fit evidence accounting mismatch')
    return dict(mapped_completed_fits=307, by_stage=expected, records=records,
        full_fit_receipt_reconciliation_complete=False, missing_legacy_receipts_reconstructed=False,
        legacy_fold_aggregate_records=252, historical_resource_enforcement_verified=False,
        failed_parent_preserved_not_counted=True)


def cache_lineage(files, context, truth, native, groups, train_ids):
    require(files.json('history-5', 'ids.json') == train_ids, 'Frozen E0 cache row ordering mismatch')
    path = files.binary('history-5', 'S02-J02.npy')
    with path.open('rb') as stream:
        shape, offset = npy_shape(stream)
    require(shape == (33995, 768) and path.stat().st_size == offset + math.prod(shape) * 4, 'E0 cache layout mismatch')
    plan = context['sources']['D01']['documents']['plan.json']
    # Source review anchors row order without executing historical GPU code.
    for name in ('src/ml/research_r66_d01_fix1_gpu.py', 'src/ml/research_r66_d01_fix1_run.py'):
        require(name in plan['sources'], 'Missing historical extraction source pin')
        raw = archived_source(files.root, name, plan['sources'][name])
        files.pins[name] = sha(raw)
    result = []
    for fold in range(3):
        base = 'fold' + str(fold)
        scope = files.json('D01', base + '/scope.json')
        tr, iv = scope_check(scope, fold, truth, native, groups)
        feature = files.json('C02', base + '/features.json')
        reused = files.json('C03', base + '/features.json')
        er = files.json('D01', base + '/encoder-result.json')
        extraction = files.json('D01', base + '/extraction-result.json')
        hybrid = files.json('D01', base + '/hybrid-result.json')
        p = next(v for v in plan['folds'] if v['fold'] == fold)
        th, ih = ids_sha(tr), ids_sha(iv)
        require(feature['feature_fit_scope'] == reused['feature_fit_scope'] == 'inner_train_only'
                and feature['fit_ids_sha256'] == reused['fit_ids_sha256'] == p['fit_id_sha256'] == th
                and feature['inner_ids_sha256'] == reused['inner_ids_sha256'] == p['inner_id_sha256'] == ih,
                'Inner feature fit/evaluation ancestry mismatch')
        require(reused['new_feature_fits'] == 0
                and reused['reused_from'] == context['sources']['C02']['descriptor']['run'] + '/' + base + '/features.joblib'
                and reused['reused_from_manifest_sha256'] == context['sources']['C02']['descriptor']['manifest_sha256'],
                'C03 feature reuse provenance mismatch')
        feature_pin = files.member('C02', base + '/features.joblib')[1]
        require(feature['features_sha256'] == reused['features_sha256'] == hybrid['features_sha256'] == feature_pin,
                'C02/C03/D01 sparse feature fingerprint mismatch')
        require(extraction['fit_id_sha256'] == th and extraction['inner_id_sha256'] == ih
                and extraction['outer_rows_extracted'] == 0 and extraction['new_fits'] == 0
                and extraction['rows'] == len(tr) + len(iv), 'D01 extraction scope mismatch')
        require(files.member('D01', base + '/checkpoint.safetensors')[1] == er['checkpoint_sha256']
                == extraction['checkpoint_sha256'], 'D01 encoder/checkpoint/cache linkage')
        require(files.member('D01', base + '/embeddings.npy')[1] == extraction['array_sha256'], 'D01 cache fingerprint linkage')
        files.binary('D01', base + '/checkpoint.safetensors')
        path = files.binary('D01', base + '/embeddings.npy')
        with path.open('rb') as stream:
            shape, offset = npy_shape(stream)
        require(shape == (len(tr) + len(iv), 768) and path.stat().st_size == offset + math.prod(shape) * 4,
                'D01 cache layout mismatch')
        result.append(dict(fold=fold, train_rows=len(tr), inner_rows=len(iv),
            fit_ids_sha256=th, inner_ids_sha256=ih, groups_disjoint=True, outer_evaluation_excluded=True,
            C03_feature_reuse_verified=True, cache_checkpoint_bytes_hashed=True,
            cache_row_order_basis='recorded_scope_train_then_inner_and_reviewed_extraction_source',
            new_runtime_checkpoint_restoration=False, global_OOF_stacking_reuse_allowed=False,
            selected_encoder_checkpoint_used_inner_labels=True,
            inner_scores_are_adaptive_screening_not_independent_acceptance=True))
    return dict(E0=dict(shape=[33995, 768], ordered_IDs_verified=True,
                        basis='frozen_pretrained_cache_not_pretraining_corpus_audit'), folds=result)


def compare_confusers(files, context, parent_report, truth, native, groups):
    eligible = [i for i in truth if truth[i] in CATEGORY]
    outer = {}
    specifications = [('R6-A02', 'asymmetric', ['candidates/R6-A02/predictions.csv']),
        ('R6-H01', 'hybrid', ['candidates/R6-H01/fold' + str(f) + '/predictions.csv' for f in range(3)]),
        ('R66-BR1-S5A-HYBRID', 'balanced', ['fold' + str(f) + '/hybrid-predictions.csv' for f in range(3)]),
        ('R66-C01-MLP64', 'C01', ['fold' + str(f) + '/predictions.csv' for f in range(3)])]
    models = []
    for cid, tag, members in specifications:
        predictions = {}
        for index, name in enumerate(members):
            part = saved_predictions(files.raw(tag, name), truth, native, scope='outer',
                                     fold=None if len(members) == 1 else index)
            require(not set(part) & set(predictions), 'Duplicate outer prediction across folds')
            predictions.update(part)
        require(set(predictions) in (set(eligible), set(truth)), 'Outer prediction coverage mismatch')
        current = category_metrics(predictions, truth, eligible)
        stored = next(v for v in parent_report['candidates'] if v['id'] == cid)['metrics']
        stored = stored.get('oracle', stored)
        require(stored['labels'] == CATEGORY and stored['n'] == len(eligible)
                and current['confusion_matrix'] == stored['confusion_matrix']
                and abs(current['macro'] - stored['macro']) <= 1e-12, 'Outer persisted metrics mismatch')
        outer[cid] = predictions
        models.append(dict(id=cid, scope='historical_adaptive_outer_OOF', metrics=current,
                           confusers=confuser_review(predictions, truth, groups, eligible)))
    baseline = outer['R6-A02']
    pairs = [dict(left='R6-A02', right=name, **paired_confusers(baseline, values, truth, groups, eligible))
             for name, values in outer.items() if name != 'R6-A02']
    inner, seen = [], set()
    for fold in range(3):
        scope = files.json('D01', 'fold' + str(fold) + '/scope.json')
        tr, iv = scope_check(scope, fold, truth, native, groups)
        seen.update(iv)
        predictions, measured = {}, {}
        for name, tag, member in [('C03', 'C03', 'mlp-inner-predictions.csv'),
                                  ('D01', 'D01', 'hybrid-inner-predictions.csv')]:
            predictions[name] = saved_predictions(files.raw(tag, 'fold' + str(fold) + '/' + member),
                truth, native, scope='inner_holdout', fold=fold, expected=iv)
            measured[name] = category_metrics(predictions[name], truth, iv)
            stored_fold = next(v for v in context['sources'][tag]['documents']['report.json']['folds'] if v['fold'] == fold)
            stored = stored_fold['C03_inner' if tag == 'C03' else 'hybrid_inner']['metrics']
            require(stored['labels'] == CATEGORY and stored['n'] == len(iv)
                    and measured[name]['confusion_matrix'] == stored['confusion_matrix']
                    and abs(measured[name]['macro'] - stored['macro']) <= 1e-12,
                    'Inner persisted metrics mismatch')
        inner.append(dict(fold=fold, rows=len(iv),
            recorded_inner_metrics_reproduced=measured,
            models={name: confuser_review(value, truth, groups, iv) for name, value in predictions.items()},
            paired=paired_confusers(predictions['C03'], predictions['D01'], truth, groups, iv)))
    return dict(outer_models=models, outer_pairs=pairs, inner_fold_reviews=inner,
        inner_unique_rows=len(seen), inner_occurrences=sum(v['rows'] for v in inner),
        overlapping_inner_rows_not_pooled_as_independent_OOF=True,
        expert_or_fusion_trained=False, new_predictions_generated=False,
        fold_columns_do_not_prove_complete_upstream_training_ancestry=True,
        results_are_posthoc_diagnostics_not_independent_acceptance=True)


def lineage_context(root, parent):
    context = load_context(root)
    parents = {stage: verify_stage(root, parent, stage) for stage in ('reconciliation', 'investigation')}
    original = parents['reconciliation'][0]['input_sha256']
    current = context['input_sha256']
    require(set(current) == set(original) and all(current[k] == original[k] for k in current
            if k != 'src/recovery_research.py'), 'Parent evidence/config/CLI changed')
    inv = parents['investigation'][0]['input_sha256']
    require(inv == dict(original, **FROZEN), 'Parent investigation source linkage mismatch')
    for stage in parents:
        folder, receipt = stage_paths(root, parent, stage)
        for name in ('manifest.json', 'report.json'):
            path = (folder / name).relative_to(root).as_posix()
            current[path] = sha(read(root, path))
        path = receipt.relative_to(root).as_posix()
        current[path] = sha(read(root, path))
    return context, parents['reconciliation'][1], dict(parent=parent,
        parent_implementation_sha256=original['src/recovery_research.py'],
        current_implementation_sha256=current['src/recovery_research.py'],
        CLI_source_unchanged=True, original_outputs_mutated=False)


def lineage(root, execution, parent):
    require(execution != parent, 'Fresh lineage execution ID required; parent remains immutable')
    context, parent_report, linkage = lineage_context(root, parent)
    folder, receipt = stage_paths(root, execution, 'lineage')
    base = folder.parent
    attempt = safe_path(base, 'lineage-attempt.json')
    require(not folder.exists() and not receipt.exists() and not attempt.exists(), 'Lineage ID exists; no overwrite/retry')
    write_new(attempt, encode(dict(stage='9.7.R7.1.E1', parent=parent, execution=execution,
                                  timestamp=stamp(), policy=POLICY)))
    try:
        rows, assignments, pins = frozen_rows(root)
        partition = validate_rows(rows, assignments)
        require(len(rows) == 33995 and len(partition) == 32443, 'Frozen population changed')
        context['input_sha256'].update(pins)
        context['input_sha256'][attempt.relative_to(root).as_posix()] = sha(read(attempt.parent, attempt.name))
        files = EvidenceFiles(root, context)
        print('R7_LINEAGE_HISTORICAL_FIT_EVIDENCE', flush=True)
        fits = fit_evidence(files, context, rows, assignments)
        truth = {v['id']: v['category'] for v in rows}
        native = {v['id']: int(v['fold']) for v in assignments}
        groups = {v['id']: v['group'] for v in assignments}
        print('R7_LINEAGE_CACHE_HASHES_NO_MODEL_LOADING', flush=True)
        caches = cache_lineage(files, context, truth, native, groups, list(truth))
        print('R7_LINEAGE_MATCHED_CONFUSER_REVIEW_NO_NEW_PREDICTIONS', flush=True)
        comparisons = compare_confusers(files, context, parent_report, truth, native, groups)
        report = dict(stage='9.7.R7.1.E1', status='lineage_reviewed_with_limitations', policy=POLICY,
            acceptance_targets=TARGETS, parent_linkage=linkage, train_data_read=True,
            optimizer_objects_created=0, optimizer_steps=0, inference_calls=0,
            fit_evidence=fits, cache_lineage=caches, confuser_review=comparisons,
            binary_files_hashed_without_deserialization=files.binary_hashes,
            stacking=dict(global_historical_OOF_direct_reuse_allowed=False,
                required='outer_local_cross_fitting_of_all_learned_upstream_stages',
                actual_cross_fitting_executed=False, new_research_budget_required=True),
            remaining_gaps=['Legacy fold aggregates do not create missing per-fit receipts.',
                'Historical memory enforcement remains unverified.',
                'Cache byte/header checks are not a new runtime checkpoint restoration.',
                'Native label semantics and field chronology remain unverified.',
                'No specialist, fusion, threshold or independent generalization has been evaluated.'])
        result = write_stage(root, execution, 'lineage', report, files.pins)
        result.update(mapped_Endava_fits=fits['mapped_completed_fits'], binary_files_hashed=files.binary_hashes,
                      outer_models=len(comparisons['outer_models']), remaining_gaps=report['remaining_gaps'])
        return result
    except Exception as exc:
        write_new(safe_path(base, 'lineage-failure.json'), encode(dict(status='failed', error=str(exc),
                                                                   policy=POLICY, timestamp=stamp())))
        raise


def verify_lineage(root, execution):
    manifest, report = verify_stage(root, execution, 'lineage')
    parent = report['parent_linkage']['parent']
    for stage in ('reconciliation', 'investigation'):
        verify_stage(root, parent, stage)
        folder, receipt = stage_paths(root, parent, stage)
        for path in (folder / 'report.json', folder / 'manifest.json', receipt):
            name = path.relative_to(root).as_posix()
            read(root, name, manifest['input_sha256'][name])
    folder, receipt = stage_paths(root, execution, 'lineage')
    path = folder.parent / 'lineage-attempt.json'
    name = path.relative_to(root).as_posix()
    attempt = decode(read(root, name, manifest['input_sha256'][name]))
    require(attempt['parent'] == parent and attempt['execution'] == execution and attempt['policy'] == POLICY,
            'Lineage attempt identity mismatch')
    return report


def specialist_cohort(native_labels, full_A02_weights, expert):
    """Только sidecar binary target; исходные labels и веса не меняются."""
    require(expert in EXPERTS and len(native_labels) == len(full_A02_weights), 'Expert cohort alignment')
    require(all(v in CATEGORY for v in native_labels), 'Category eligibility must be applied before expert cohort')
    require(all(type(v) in (int, float) and math.isfinite(v) and v > 0 for v in full_A02_weights),
            'Invalid absolute A02 weights')
    definition = EXPERTS[expert]
    indices = [i for i, label in enumerate(native_labels)
               if label in [definition['positive'], *definition['negatives']]]
    targets = [int(native_labels[i] == definition['positive']) for i in indices]
    require(set(targets) == {0, 1}, 'Expert must have both binary classes')
    return dict(indices=indices, binary_targets=targets,
                sample_weights=[full_A02_weights[i] for i in indices],
                local_weight_renormalization=False, native_labels_modified=False)


def specialist_route(base_label, expert_scores, enabled=('S1_14', 'S3_345')):
    """Предложенная offline policy. Только predicted label и raw expert scores."""
    require(base_label in CATEGORY and len(set(enabled)) == len(enabled)
            and set(enabled) <= set(EXPERTS), 'Invalid specialist routing contract')
    routed = [name for name in enabled if base_label in EXPERTS[name]['negatives']]
    require(set(expert_scores) == set(routed), 'Missing/unexpected routed expert scores')
    require(all(type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 1
                for v in expert_scores.values()), 'Invalid raw expert probability')
    fired = [name for name in routed if expert_scores[name] > .5]
    if len(fired) == 1:
        label, reason = EXPERTS[fired[0]]['positive'], 'specialist_rescue'
    else:
        label, reason = base_label, 'expert_conflict_base_preserved' if fired else 'base_preserved'
    return dict(label=label, reason=reason, routed_experts=routed, fused_confidence=None,
                confidence_semantics='no_global_probability_for_experimental_fused_label',
                threshold_selection_performed=False, runtime_true_category_used=False)


def specialist_proposal(lineage_report, A02_spec, C02_plan):
    require(A02_spec['factors'] == {'1': 4., '3': 4.} and A02_spec['anchor'] == 'R4-EC04',
            'A02 reference configuration changed')
    parameters = dict(C=3., class_weight=None, max_iter=500, random_state=42, solver='lbfgs')
    require(len(C02_plan['folds']) == 3 and {v['fold'] for v in C02_plan['folds']} == {0, 1, 2}
            and all(v['LR_params'] == parameters for v in C02_plan['folds']), 'Historical LR parameter/fold drift')
    baseline = next(v for v in lineage_report['confuser_review']['outer_models'] if v['id'] == 'R6-A02')['metrics']
    reachability = []
    for name, definition in EXPERTS.items():
        j = CATEGORY.index(definition['positive'])
        row = baseline['confusion_matrix'][j]
        reachable = sum(row[CATEGORY.index(v)] for v in definition['negatives'])
        support, tp = sum(row), row[j]
        reachability.append(dict(expert=name, native_class=definition['positive'], support=support,
            base_TP=tp, additional_FN_inside_gate=reachable, optimistic_TP=tp + reachable,
            optimistic_gate_recall=(tp + reachable) / support,
            requires_perfect_experts_and_no_conflicts=True, measured_expert_performance=False))
    return dict(stage='9.7.R7.2.DESIGN', status='proposal_prepared_not_authorized',
        policy=POLICY, acceptance_targets=TARGETS, approval_state='proposal_only', training_ready=False,
        candidate='R7-S01-LOCAL-RESCUE', proposal_version='1.0.0', train_data_read=False,
        model_or_cache_bytes_read=False, optimizer_steps=0, inference_calls=0,
        baseline=dict(id='R6-A02', spec=A02_spec, historical_outer_macro=baseline['macro']),
        experts=EXPERTS, classifier=dict(kind='LogisticRegression', parameters=parameters,
            sample_weight='fold-local W03 then A02 factors {1:4,3:4}; normalize on complete general training scope; subset for expert',
            class_weight=None, expert_local_weight_renormalization=False, oversampling=False,
            all_eligible_local_rows_exposed_once_in_objective=True, native_label_changes=False,
            confound='binary objective and training cohort change; equal C is not proof of equal effective regularization'),
        features=dict(reference='R4-EC04 / R2-EC01 sparse + E0 S02-J02, multiplier1, N00',
            runtime_fields=['subject', 'text'], workflow_features_allowed=False,
            inner_feature_reuse='exact C02 fold features with E1-proven train/inner fingerprints',
            feature_reuse_failure='stop; no automatic feature refit',
            new_encoder_fits=0, new_encoder_forwards=0, supervised_D01_cache_reuse=False),
        fusion=dict(primary_policy='P3_both',
            diagnostic_ablations=['P0_A02', 'P1_S1_only', 'P2_S3_only', 'P3_both'],
            automatically_choose_best_ablation=False, strict_threshold=.5, threshold_search=False,
            gate='general predicted 4: S1 and S3; predicted5: S3; all others preserve general label',
            conflict='preserve general label; never compare raw scores across expert heads',
            existing_rare_predictions_preserved=True, existing_rare_false_positives_cannot_be_removed=True,
            fused_global_probability_available=False, live_OpenAPI_or_ADR_changed=False,
            default_general_relabel_veto=False, runtime_true_category_allowed=False),
        screening=dict(scope='existing three fold-specific inner splits; overlapping adaptive screening',
            control='new inner A02 with factors4; C02 R4 LR is not a matched A02 control',
            stored_outer_A02_predictions_allowed_for_inner_routing=False,
            all_derived_targets_weights_features_fit_inside_inner_train=True,
            gate=dict(mean_macro_delta_gt=0., macro_positive_folds_at_least=2,
                rare_TP_gain_folds_at_least_each=2, mean_rare_F1_delta_min=0.,
                F1_delta_min_each_fold_for_classes_4_5_12=0.),
            report=['all-class confusion and F1', 'rare TP/FP/FN, precision, recall, FPR',
                'promotion and conflict counts', 'new FP origins', 'unique group coverage',
                'natural and weighted CE on matched scopes', 'group support and resource measurements'],
            business_FP_cost_weights_assigned=False, operational_acceptance_assessed=False,
            thresholds_or_hyperparameters_selected_from_outer=False),
        loss_monitoring=dict(global_A02='train/inner natural and weighted multiclass CE without L2 on matched 10-class scopes',
            experts='train/inner natural and weighted binary CE without L2 on each local cohort',
            evaluation_weights='computed from inner-train native frequencies only; sum-weight denominator recorded',
            compare_losses_only_within_same_task_scope_and_weight_definition=True,
            fused_label_CE=None, fused_label_has_no_global_probability_vector=True,
            per_epoch_curves_available=False, report_final_CE_gap_n_iter_and_convergence_warning=True,
            overfit_absence_proven=False, inner_holdout_is_not_closed_validation=True),
        proposed_cost=dict(allocated_fits=0, approved_fits=0,
            phase_A=dict(new_inner_A02_controls=3, specialist_fits=6, classifier_fits=9,
                         new_feature_fits=0, existing_feature_objects_reused=3, approved=False),
            phase_B=dict(specialist_outer_fits=6, general_outer_refits=0,
                         historical_A02_outer_predictions_reused=True, new_feature_fits=3,
                         requires_successful_A_and_separate_authorization=True, approved=False),
            A_plus_B_classifier_fits_if_separately_approved=15,
            A_plus_B_feature_fits_if_separately_approved=3,
            calibration_fits=0, encoder_fits=0, nested_inner_reserve_consumed=0,
            nested_outer_refits='separate_not_in_15', full_train_delivery_refits='separate_R7.6_not_authorized'),
        resources=dict(cpu_threads=1, worker_timeout_seconds=180, sampled_tree_RSS_stop_bytes=2 * 1024 ** 3,
            sampled_RSS_is_not_hard_physical_cap=True, ownership='existing Job/PID monitor',
            real_specialist_memory_feasibility_verified=False, automatic_retry=False,
            convergence_warning='stop review; do not silently increase max_iter or repeat returned fit'),
        optimistic_gate_reachability=reachability, expected_metric_gain='unknown_not_measured',
        outer_evaluation=dict(scope='adaptive historical train OOF, not independent validation',
            Class1_3_specialists_do_not_solve_Urgency=True, category_target=.72,
            urgency_targets_and_dual_profile_acceptance_unchanged=True),
        remaining_gates=['No experiment budget is approved.',
            'Feature deserialization/transform compatibility is not verified by this design-only stage.',
            'Native semantics and field chronology remain unverified.',
            'One-way rescue cannot reduce the original rare-class FP baseline.',
            'Screening gates are a proposed go/no-go rule, not independent acceptance.',
            'Nested verification, formal freeze, validation and final test remain unauthorized.'])


def snapshot_source(root, name):
    require(name in (*MEASUREMENT_SOURCES, CONFIG, *FEATURE_RUNTIME), 'Unlisted source snapshot')
    raw = read(root, name)
    pin = sha(raw)
    relative = 'artifacts/praktikum09/source-snapshots/' + pin + '/' + name
    destination = safe_path(root, relative)
    if destination.exists():
        require(read(root, relative, pin) == raw, 'Existing source snapshot differs')
    else:
        write_new(destination, raw)
    return relative, pin


def specialist_design(root, execution, parent):
    require(execution not in (parent, 'endava-r7-evidence-v1'), 'Fresh specialist design ID required')
    configuration(root)
    lineage_report = verify_lineage(root, parent)
    manifest, previous = verify_stage(root, parent, 'lineage')
    destination, design_receipt = stage_paths(root, execution, 'specialists-design')
    require(not destination.exists() and not design_receipt.exists(), 'Design ID exists; no overwrite/retry')
    folder, receipt = stage_paths(root, parent, 'lineage')
    pins = {CONFIG: CONFIG_SHA}
    for path in (folder / 'report.json', folder / 'manifest.json', receipt, folder.parent / 'lineage-attempt.json'):
        name = path.relative_to(root).as_posix()
        pins[name] = sha(read(root, name))
    a02 = 'runs/p097r6asym-20261127T140238Z-2f5743fb/candidates/R6-A02/candidate.json'
    c02 = 'runs/p097r66c02-20261128T052259Z-bc07dca7/plan.json'
    documents = {}
    for name in (a02, c02):
        raw = read(root, name, manifest['input_sha256'][name])
        pins[name] = sha(raw); documents[name] = decode(raw)
    for name in IMPLEMENTATION:
        pins[name] = sha(read(root, name))
    require(pins['scripts/project.py'] == manifest['input_sha256']['scripts/project.py'], 'CLI changed after E1')
    snapshots = {}
    for name in (*IMPLEMENTATION, CONFIG):
        relative, pin = snapshot_source(root, name)
        pins[relative] = pin
        snapshots[name] = dict(path=relative, sha256=pin, provenance='captured_current_design_source')
    for key in ('parent_implementation_sha256', 'current_implementation_sha256'):
        pin = lineage_report['parent_linkage'][key]
        name = 'artifacts/praktikum09/source-snapshots/' + pin + '/src/recovery_research.py'
        read(root, name, pin)
        pins[name] = pin
        snapshots[key] = dict(path=name, sha256=pin,
            provenance='earlier_bytes_recovered_against_sealed_hash_not_an_original_run_snapshot')
    report = specialist_proposal(lineage_report, documents[a02]['spec'], documents[c02])
    report['source_snapshots'] = snapshots
    report['parent_linkage'] = dict(parent=parent, lineage_manifest_sha256=sha(read(folder, 'manifest.json')),
        executed_E1_implementation_sha256=lineage_report['parent_linkage']['current_implementation_sha256'],
        current_design_implementation_sha256=pins['src/recovery_research.py'], original_outputs_mutated=False)
    result = write_stage(root, execution, 'specialists-design', report, pins)
    result.update(candidate=report['candidate'], allocated_fits=0, proposed_classifier_fits_A=9,
                  proposed_classifier_fits_B=6, training_ready=False)
    return result


def verify_specialist_design(root, execution):
    manifest, report = verify_stage(root, execution, 'specialists-design')
    require(report['approval_state'] == 'proposal_only' and report['training_ready'] is False
            and report['proposed_cost']['allocated_fits'] == report['proposed_cost']['approved_fits'] == 0,
            'Specialist proposal must not grant training permission')
    parent = report['parent_linkage']['parent']
    verify_lineage(root, parent)
    folder, receipt = stage_paths(root, parent, 'lineage')
    for path in (folder / 'report.json', folder / 'manifest.json', receipt, folder.parent / 'lineage-attempt.json'):
        name = path.relative_to(root).as_posix()
        read(root, name, manifest['input_sha256'][name])
    for snapshot in report['source_snapshots'].values():
        require(manifest['input_sha256'][snapshot['path']] == snapshot['sha256'], 'Source snapshot receipt linkage')
        read(root, snapshot['path'], snapshot['sha256'])
    return report


def feature_environment_contract(actual, expected_executable):
    require(actual['executable'] == str(expected_executable)
            and actual['runtime'] == dict(os='Windows', machine='AMD64', implementation='CPython',
                                          python='3.15.2', bits=64)
            and actual['packages'] == FEATURE_PACKAGES, 'C02 feature runtime/dependency drift; no upgrade')
    return actual


def feature_environment(root):
    import importlib.metadata
    import platform
    import sys
    actual = dict(executable=str(Path(sys.executable).resolve()),
        runtime=dict(os=platform.system(), machine=platform.machine().upper(),
                     implementation=platform.python_implementation(), python=platform.python_version(),
                     bits=struct.calcsize('P') * 8),
        packages={name: importlib.metadata.version(name) for name in FEATURE_PACKAGES})
    return feature_environment_contract(actual, (root / '.venv/Scripts/python.exe').resolve())


def feature_descriptor_check(value):
    expected = dict(kind='FeatureUnion', n_jobs=1, transformer_weights={'branch0': .5, 'branch1': 1.},
        branches=[dict(name='branch' + str(i), steps=['textinput', 'tfidfvectorizer'],
            field=field, policy='N00', analyzer='word', ngram_range=[1, 2], min_df=2, max_features=cap)
            for i, (field, cap) in enumerate((('subject', 30000), ('body', 60000)))])
    require(value == expected, 'Loaded feature object differs from C02 R2-EC01 contract')
    return value


def disable_feature_fits(classes, counter):
    def forbidden(*args, **kwargs):
        counter['fit_attempts'] += 1
        raise PermissionError('Fit/fit_transform/partial_fit disabled in zero-fit feature probe')
    for cls in classes:
        for method in ('fit', 'fit_transform', 'partial_fit'):
            if hasattr(cls, method):
                setattr(cls, method, forbidden)


def csr_feature_fingerprint(matrix):
    """Тот же порядок bytes, что в sealed C02 csr_fingerprint; без numpy import."""
    require(matrix.format == 'csr' and str(matrix.dtype) == 'float64', 'CSR dtype/format drift')
    matrix.sort_indices()
    digest = hashlib.sha256()
    digest.update(str(matrix.shape).encode())
    digest.update(str(matrix.dtype).encode())
    for array in (matrix.data, matrix.indices, matrix.indptr):
        digest.update(str(array.dtype).encode())
        digest.update(array.tobytes())
    return digest.hexdigest()


def check_feature_matrix(matrix, rows, columns, expected):
    require(matrix.shape == (rows, columns) and 768 < columns <= 90768, 'Feature dimensions/row order drift')
    actual = csr_feature_fingerprint(matrix)
    require(actual == expected, 'Historical feature matrix parity failed; no automatic refit')
    return dict(rows=rows, columns=columns, dtype='float64', nnz=int(matrix.nnz),
                sha256=actual, historical_byte_parity=True)


def feature_cohort_audit(tr, iv, truth, groups, historical_weights):
    counts = Counter(truth[i] for i in tr)
    require(set(counts) == set(CATEGORY), 'Missing general inner-train class')
    raw = {c: (len(tr) / (len(counts) * counts[c])) ** .75 for c in counts}
    scale = sum(raw[c] * counts[c] for c in counts) / len(tr)
    weights = {c: raw[c] / scale for c in counts}
    require(set(historical_weights) == set(CATEGORY) and all(
        math.isclose(weights[c], historical_weights[c], rel_tol=1e-12, abs_tol=1e-12) for c in counts),
        'Historical W03 weight definition drift')
    adjusted = [weights[truth[i]] * (4. if truth[i] in ('1', '3') else 1.) for i in tr]
    average = sum(adjusted) / len(adjusted)
    adjusted = [v / average for v in adjusted]
    result = {}
    for name, definition in EXPERTS.items():
        eligible = {definition['positive'], *definition['negatives']}
        local = specialist_cohort([truth[i] for i in tr], adjusted, name)
        fit_ids = [tr[j] for j in local['indices']]
        inner_ids = [i for i in iv if truth[i] in eligible]
        inner_counts = Counter(truth[i] for i in inner_ids)
        require(inner_counts[definition['positive']] > 0
                and sum(inner_counts[c] for c in definition['negatives']) > 0,
                'Missing expert inner positive/negative cohort')
        require(not {groups[i] for i in fit_ids} & {groups[i] for i in inner_ids}, 'Expert group leakage')
        result[name] = dict(train_rows=len(fit_ids), inner_rows=len(inner_ids),
            train_native_support={c: counts[c] for c in sorted(eligible)},
            inner_native_support={c: inner_counts[c] for c in sorted(eligible)},
            unique_train_groups=len({groups[i] for i in fit_ids}),
            unique_inner_groups=len({groups[i] for i in inner_ids}),
            local_weight_sum=sum(local['sample_weights']), full_general_A02_weight_mean=sum(adjusted) / len(adjusted),
            local_weight_renormalization=False, oversampling=False, labels_mutated=False)
    return result


def feature_probe_contract(payload, fold):
    require(payload['fold'] == fold and payload['feature_objects_loaded'] == 1
            and payload['classifier_objects_loaded'] == payload['fit_attempts'] == 0
            and payload['feature_transform_calls'] == 2 and payload['offline_loading'] is True
            and payload['input_fields'] == ['subject', 'text']
            and payload['train_data_read'] is True and payload['outer_evaluation_excluded'] is True
            and payload['new_fits'] == payload['new_feature_fits'] == payload['encoder_forwards'] == 0,
            'Feature probe scope/counters mismatch')
    require(payload['validation_read'] is False and payload['final_test_read'] is False,
            'Closed data access cannot be accepted')
    feature_descriptor_check(payload['feature_descriptor'])
    for scope in ('training', 'inner'):
        row = payload[scope]
        require(row['historical_byte_parity'] is True and row['dtype'] == 'float64'
                and 0 < row['rows'] and 768 < row['columns'] <= 90768
                and re.fullmatch('[0-9a-f]{64}', row['sha256']) is not None, 'Incomplete matrix parity evidence')
    require(payload['training']['columns'] == payload['inner']['columns'], 'Feature column layout differs by scope')


def feature_compatibility_worker(request_name, request_sha, token):
    """CPU process: zero-fit probe либо отдельно разрешённый одиночный Phase A fit."""
    import os
    import sys
    from src.process_monitor import handshake
    from src.artifact_bundle import inference_guard, verified_deserialize
    handshake(token)
    root = Path(__file__).resolve().parents[1]
    request_path = safe_path(root, request_name)
    compatibility_path = (request_path.name in ('request-fold0.json', 'request-fold1.json', 'request-fold2.json')
                          and request_path.parent.parent == safe_path(root, 'artifacts/praktikum09/endava-r7'))
    training_path = re.fullmatch(r'runs/p097r7a-[A-Za-z0-9-]{1,60}/jobs/A-f[012]-(?:A02|S1_14|S3_345)/request.json', request_name)
    require(compatibility_path or training_path,
            'Feature worker request outside allowlist')
    request = decode(read(root, request_name, request_sha))
    training = request.get('mode') == 'phase_a_fit'
    require(bool(training_path) == training and request['root'] == str(root), 'Feature worker request mode/identity')
    job = phase_a_worker_authority(root, request, request_path) if training else None
    require(training or request['policy'] == POLICY, 'Feature worker zero-fit policy identity')
    request['request_sha256'] = request_sha
    require(set(request['execution_sources']) == {*IMPLEMENTATION, 'src/artifact_bundle.py', 'src/process_monitor.py'},
            'Feature worker execution source allowlist')
    for name, pin in request['execution_sources'].items():
        read(root, name, pin)
    fold = request['fold']
    require(type(fold) is int and fold in (0, 1, 2)
            and (training or request_path.name == f'request-fold{fold}.json'),
            'Feature worker fold identity')
    design = verify_specialist_design(root, request['parent'])
    feature_environment(root)
    context = load_context(root)
    files = EvidenceFiles(root, context)
    plan = context['sources']['C02']['documents']['plan.json']
    feature = files.json('C02', f'fold{fold}/features.json')
    scope = files.json('D01', f'fold{fold}/scope.json')
    cache_ids = files.json('history-5', 'ids.json')
    source_pins = request['runtime_sources']
    require(set(source_pins) == set(FEATURE_RUNTIME), 'Feature runtime allowlist changed')
    # Only anchors recorded in the old plan are claimed as historical source parity.
    for name in ('src/ml/optimization.py', 'src/text.py'):
        expected = plan['input_sha256'].get(name, plan['historical_source_sha256'].get(name))
        require(source_pins[name] == expected, 'C02 TextInput/normalization source drift')
    scratch = request_path.parent / ('scratch' if training else f'worker-fold{fold}')
    require(not scratch.exists(), 'Feature worker scratch exists; no resume')
    scratch.mkdir()
    runtime = scratch / 'runtime'
    for name, pin in source_pins.items():
        raw = read(root, name, pin)
        write_new(safe_path(runtime, name), raw)
    cache = files.binary('history-5', 'S02-J02.npy')
    with cache.open('rb') as stream:
        shape, offset = npy_shape(stream)
    require(shape == (33995, 768) and cache.stat().st_size == offset + math.prod(shape) * 4,
            'Frozen E0 shape/size drift')
    feature_path = files.binary('C02', f'fold{fold}/features.joblib')
    feature_bytes = feature_path.read_bytes()
    require(sha(feature_bytes) == feature['features_sha256'], 'C02 feature metadata fingerprint drift')
    rows, assignments, _ = frozen_rows(root)
    validate_rows(rows, assignments)
    truth = {row['id']: row['category'] for row in rows}
    native = {row['id']: int(row['fold']) for row in assignments}
    groups = {row['id']: row['group'] for row in assignments}
    tr, iv = scope_check(scope, fold, truth, native, groups)
    lineage_fold = next(v for v in verify_lineage(root, design['parent_linkage']['parent'])['cache_lineage']['folds']
                        if v['fold'] == fold)
    require(cache_ids == list(truth) and ids_sha(tr) == feature['fit_ids_sha256'] == lineage_fold['fit_ids_sha256']
            and ids_sha(iv) == feature['inner_ids_sha256'] == lineage_fold['inner_ids_sha256']
            and feature['fold'] == fold and feature['feature_fit_scope'] == 'inner_train_only', 'C02 scope drift')
    require(len(tr) == lineage_fold['train_rows'] and len(iv) == lineage_fold['inner_rows'], 'C02 row count drift')
    cohorts = feature_cohort_audit(tr, iv, truth, groups, feature['weights'])
    os.environ.update(MPLCONFIGDIR=str(scratch / 'mpl'), MPLBACKEND='Agg')
    import src
    require('src.ml' not in sys.modules, 'ML imports occurred before runtime isolation')
    src.__path__ = [str(runtime / 'src')]
    allowed = [Path(sys.prefix), Path(sys.base_prefix), scratch]
    if os.name == 'nt':
        allowed.append(Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts')
        allowed.extend(Path.home() / ('AppData/' + part + '/Microsoft/Windows/Fonts') for part in ('Local', 'Roaming'))
    inference_guard(allowed, [cache, *(root / n for n in ('src/recovery_research.py',
        'src/artifact_bundle.py', 'src/process_monitor.py'))], scratch)
    import joblib
    import numpy as np
    import pandas as pd
    from scipy.sparse import csr_matrix, hstack
    from sklearn.base import BaseEstimator
    from sklearn.exceptions import InconsistentVersionWarning
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import FeatureUnion, Pipeline
    from sklearn.preprocessing import LabelEncoder
    from threadpoolctl import threadpool_limits
    import src.ml.optimization as optimization
    import warnings
    require(Path(optimization.__file__).resolve() == runtime / 'src/ml/optimization.py', 'Unisolated feature source')
    counter = dict(fit_attempts=0)
    classes = {BaseEstimator}
    pending = [BaseEstimator]
    while pending:
        for cls in pending.pop().__subclasses__():
            if cls not in classes:
                classes.add(cls)
                pending.append(cls)
    authorized_lr_fit = LogisticRegression.fit if training else None
    # LR's internal target LabelEncoder is part of one classifier fit, not a text feature fit.
    disable_feature_fits(classes - {LabelEncoder} if training else classes, counter)
    matrices = {}
    with warnings.catch_warnings(), threadpool_limits(limits=1):
        warnings.simplefilter('error', InconsistentVersionWarning)
        features = verified_deserialize(feature_bytes, feature['features_sha256'], joblib.load)
        require(type(features) is FeatureUnion and len(features.transformer_list) == 2, 'Unexpected feature object')
        branches = []
        for name, branch in features.transformer_list:
            require(type(branch) is Pipeline and len(branch.steps) == 2, 'Unexpected feature branch')
            selector, vectorizer = (v for _, v in branch.steps)
            require(type(selector) is optimization.TextInput and type(vectorizer) is TfidfVectorizer,
                    'Classifier/custom estimator in feature graph')
            branches.append(dict(name=name, steps=[n for n, _ in branch.steps], field=selector.field,
                policy=selector.policy, analyzer=vectorizer.analyzer, ngram_range=list(vectorizer.ngram_range),
                min_df=vectorizer.min_df, max_features=vectorizer.max_features))
        descriptor = feature_descriptor_check(dict(kind='FeatureUnion', n_jobs=features.n_jobs,
            transformer_weights=features.transformer_weights, branches=branches))
        embeddings = np.load(cache, mmap_mode='r', allow_pickle=False)
        require(embeddings.dtype == np.float32 and embeddings.shape == (33995, 768), 'Frozen E0 dtype drift')
        positions = {value: i for i, value in enumerate(cache_ids)}
        data = {row['id']: row for row in rows}
        measured = {}
        for label, ids in (('training', tr), ('inner', iv)):
            frame = pd.DataFrame([{'subject': data[i]['subject'], 'text': data[i]['text']} for i in ids],
                                 columns=['subject', 'text'])
            dense = np.asarray(embeddings[[positions[i] for i in ids]])
            sparse = features.transform(frame)
            norms = np.linalg.norm(dense, axis=1)
            require(np.isfinite(sparse.data).all() and (sparse.data >= 0).all()
                    and np.isfinite(dense).all() and np.all((norms == 0) | np.isclose(norms, 1, atol=2e-5)),
                    'Feature finite/normalization contract')
            matrix = hstack((sparse, csr_matrix(dense * 1.0)), format='csr', dtype=sparse.dtype)
            require(np.isfinite(matrix.data).all(), 'Nonfinite fused features')
            measured[label] = check_feature_matrix(matrix, len(ids), feature['feature_count'],
                feature['train_matrix_sha256' if label == 'training' else 'inner_matrix_sha256'])
            if training:
                require(feature['features_sha256'] == job['feature_sha256'] and matrix.shape[1] == job['feature_columns']
                        and measured[label]['sha256'] == job['train_matrix_sha256' if label == 'training' else 'inner_matrix_sha256'],
                        'Approved job feature/matrix drift')
                matrices[label] = matrix
            del matrix, sparse, dense, frame
        if training:
            payload = phase_a_fit_payload(root, request, scratch, matrices, tr, iv, truth, native, groups,
                                          authorized_lr_fit, counter)
            print(json.dumps(dict(kind='result', token=token, payload=payload), allow_nan=False), flush=True)
            return
    payload = dict(fold=fold, features_sha256=feature['features_sha256'], feature_descriptor=descriptor,
        feature_objects_loaded=1, classifier_objects_loaded=0, fit_attempts=counter['fit_attempts'],
        feature_transform_calls=2, input_fields=['subject', 'text'], offline_loading=True,
        train_data_read=True, outer_evaluation_excluded=True, new_fits=0, new_feature_fits=0,
        encoder_forwards=0, validation_read=False, final_test_read=False, **measured)
    payload['expert_cohorts'] = cohorts
    feature_probe_contract(payload, fold)
    print(json.dumps(dict(kind='result', token=token, payload=payload), allow_nan=False), flush=True)


def feature_compatibility(root, execution, parent):
    import sys
    import uuid
    from src.artifact_bundle import child_environment
    from src.process_monitor import MonitorError, run_worker
    configuration(root)
    design = verify_specialist_design(root, parent)
    context = load_context(root)
    environment = feature_environment(root)
    design_manifest, _ = verify_stage(root, parent, 'specialists-design')
    require(sha(read(root, 'scripts/project.py')) == design_manifest['input_sha256']['scripts/project.py'],
            'CLI changed after specialist design')
    folder, receipt = stage_paths(root, execution, 'feature-compatibility')
    base = folder.parent
    require(execution not in (parent, design['parent_linkage']['parent']) and not base.exists(),
            'Fresh compatibility ID required; no overwrite/retry')
    base.mkdir(parents=True)
    pins = {CONFIG: CONFIG_SHA}
    runtime_sources = {}
    snapshots = {}
    evidence = {}
    def record(name, value):
        raw = encode(value)
        path = safe_path(base, name)
        write_new(path, raw)
        relative = path.relative_to(root).as_posix()
        pins[relative] = evidence[relative] = sha(raw)
        return relative, sha(raw)
    record('compatibility-attempt.json', dict(stage='9.7.R7.2.COMPAT', parent=parent, execution=execution,
                                            timestamp=stamp(), policy=POLICY, environment=environment))
    folds = []
    try:
        for name in ('manifest.json', 'report.json'):
            path = 'artifacts/praktikum09/endava-r7/' + parent + '/specialists-design/' + name
            pins[path] = sha(read(root, path))
        path = 'artifacts/praktikum09/endava-r7/' + parent + '/specialists-design-receipt.json'
        pins[path] = sha(read(root, path))
        for name in (*FEATURE_RUNTIME, *IMPLEMENTATION, 'src/artifact_bundle.py', 'src/process_monitor.py'):
            relative, pin = snapshot_source(root, name)
            snapshots[name] = dict(path=relative, sha256=pin)
            pins[relative] = pin
            if name in FEATURE_RUNTIME:
                runtime_sources[name] = pin
        for tag, members in (('C02', ['plan.json', 'worker-source.txt']),
                             ('history-5', ['ids.json', 'S02-J02.npy'])):
            source = context['sources'][tag]
            for name in members:
                path, pin = EvidenceFiles(root, context).member(tag, name)
                if name.endswith(('.json', '.txt')):
                    read(root, path, pin)
                pins[path] = pin
            pins[source['descriptor']['run'] + '/manifest.json'] = source['descriptor']['manifest_sha256']
        for fold in range(3):
            print('R7_FEATURE_COMPATIBILITY_FOLD', fold, 'NO_FIT', flush=True)
            for tag, name in (('C02', f'fold{fold}/features.json'), ('C02', f'fold{fold}/features.joblib'),
                              ('D01', f'fold{fold}/scope.json')):
                path, pin = EvidenceFiles(root, context).member(tag, name)
                pins[path] = pin
                source = context['sources'][tag]
                pins[source['descriptor']['run'] + '/manifest.json'] = source['descriptor']['manifest_sha256']
            request, pin = record(f'request-fold{fold}.json', dict(root=str(root), parent=parent,
                fold=fold, runtime_sources=runtime_sources, policy=POLICY,
                execution_sources={n: snapshots[n]['sha256'] for n in (*IMPLEMENTATION, 'src/artifact_bundle.py',
                                                                                     'src/process_monitor.py')}))
            temporary = base / f'temp-fold{fold}'
            temporary.mkdir()
            token = uuid.uuid4().hex
            code = ('import sys;sys.path.insert(0,sys.argv[1]);'
                    'from src.recovery_research import feature_compatibility_worker;'
                    'feature_compatibility_worker(*sys.argv[2:])')
            environment_child = child_environment(temporary)
            environment_child.update(NUMEXPR_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
            result = run_worker([sys.executable, '-B', '-I', '-c', code, str(root), request, pin, token],
                cwd=temporary, env=environment_child, token=token, backend='job',
                timeout=180, rss_limit=2 * 1024 ** 3)
            feature_probe_contract(result['payload'], fold)
            record(f'probe-fold{fold}.json', result)
            folds.append(result)
        pins.update(FROZEN)
        report = dict(stage='9.7.R7.2.COMPAT', status='features_compatible_training_not_authorized',
            policy=POLICY, acceptance_targets=TARGETS, parent=parent,
            parent_manifest_sha256=sha(read(root, 'artifacts/praktikum09/endava-r7/' + parent
                                          + '/specialists-design/manifest.json')),
            training_ready=False, allocated_fits=0, environment=environment,
            feature_objects_loaded=3, classifier_objects_loaded=0, feature_transform_calls=6,
            model_objects_loaded_definition='classifier_or_encoder_objects_excludes_feature_transformers',
            train_data_read=True, classifier_inference_calls=0, optimizer_steps=0, folds=folds,
            execution_evidence=evidence, source_snapshots=snapshots,
            source_scope='C02 optimization/text anchors match historical pins; other support source bytes captured now',
            limitations=['Feature transform compatibility only; no specialist quality or overfit evidence.',
                'E0 is a frozen pretrained cache; pretraining corpus leakage was not investigated.',
                'Historical resource enforcement and native semantics gaps remain open.',
                'Sampling RSS is not a hard physical memory cap; new monitor evidence does not repair old runs.',
                'Phase A budget9 is proposed only; nested verification, freeze, validation and final remain closed.'])
        return write_stage(root, execution, 'feature-compatibility', report, pins)
    except Exception as exc:
        write_new(base / 'compatibility-failure.json', encode(dict(status='failed', error=str(exc),
            monitor=exc.report if isinstance(exc, MonitorError) else None, policy=POLICY, timestamp=stamp())))
        raise


def verify_feature_compatibility(root, execution):
    manifest, report = verify_stage(root, execution, 'feature-compatibility')
    require(report['training_ready'] is False and report['allocated_fits'] == 0
            and report['feature_objects_loaded'] == 3 and report['classifier_objects_loaded'] == 0
            and report['feature_transform_calls'] == 6 and report['classifier_inference_calls'] == 0
            and report['optimizer_steps'] == 0 and report['train_data_read'] is True,
            'Compatibility report cannot grant training permission')
    verify_specialist_design(root, report['parent'])
    parent_folder, parent_receipt = stage_paths(root, report['parent'], 'specialists-design')
    for path in (parent_folder / 'manifest.json', parent_folder / 'report.json', parent_receipt):
        name = path.relative_to(root).as_posix()
        read(root, name, manifest['input_sha256'][name])
    require(report['parent_manifest_sha256'] == manifest['input_sha256'][(parent_folder / 'manifest.json').relative_to(root).as_posix()],
            'Compatibility parent manifest mismatch')
    base = stage_paths(root, execution, 'feature-compatibility')[0].parent
    expected = {'compatibility-attempt.json', *(f'{prefix}-fold{f}.json' for prefix in ('request', 'probe') for f in range(3))}
    evidence = report['execution_evidence']
    require(set(evidence) == {(base / name).relative_to(root).as_posix() for name in expected},
            'Compatibility execution evidence scope mismatch')
    documents = {}
    for name, pin in evidence.items():
        require(pin == manifest['input_sha256'][name], 'Compatibility execution seal mismatch')
        documents[Path(name).name] = decode(read(root, name, pin))
    attempt = documents['compatibility-attempt.json']
    require(attempt['stage'] == report['stage'] and attempt['parent'] == report['parent']
            and attempt['execution'] == execution and attempt['policy'] == POLICY
            and attempt['environment'] == report['environment'], 'Compatibility attempt identity mismatch')
    expected_sources = {*FEATURE_RUNTIME, *IMPLEMENTATION, 'src/artifact_bundle.py', 'src/process_monitor.py'}
    require(set(report['source_snapshots']) == expected_sources, 'Incomplete compatibility source snapshots')
    require(len(report['folds']) == 3, 'Incomplete compatibility folds')
    for fold, result in enumerate(report['folds']):
        request = documents[f'request-fold{fold}.json']
        require(request['root'] == str(root) and request['parent'] == report['parent']
                and request['fold'] == fold and request['policy'] == POLICY
                and request['runtime_sources'] == {n: report['source_snapshots'][n]['sha256'] for n in FEATURE_RUNTIME}
                and request['execution_sources'] == {n: report['source_snapshots'][n]['sha256']
                    for n in (*IMPLEMENTATION, 'src/artifact_bundle.py', 'src/process_monitor.py')},
                'Compatibility worker request identity mismatch')
        feature_probe_contract(result['payload'], fold)
        require(result == documents[f'probe-fold{fold}.json'] and result['monitor']['status'] == 'passed'
                and result['monitor']['backend'] == 'job'
                and result['monitor']['cleanup_verified_for_observed_processes'] is True,
                'Compatibility monitor/probe linkage mismatch')
    for entry in report['source_snapshots'].values():
        require(entry['sha256'] == manifest['input_sha256'][entry['path']], 'Compatibility source snapshot mismatch')
        read(root, entry['path'], entry['sha256'])
    return report


def a02_weight_map(native_training_labels):
    counts = Counter(native_training_labels)
    require(set(counts) == set(CATEGORY), 'A02 weights require all ten inner-training native classes')
    n = len(native_training_labels)
    raw = {c: (n / (10 * counts[c])) ** .75 for c in counts}
    normalizer = sum(raw[c] * counts[c] for c in counts) / n
    adjusted = {c: raw[c] / normalizer * (4. if c in ('1', '3') else 1.) for c in counts}
    normalizer = sum(adjusted[c] * counts[c] for c in counts) / n
    return {c: adjusted[c] / normalizer for c in counts}


def probability_rows(scores, classes, expected):
    require(len(classes) == len(set(classes)) and set(classes) == set(expected), 'Probability class ordering/coverage')
    order = [classes.index(label) for label in expected]
    result = []
    for row in scores:
        require(len(row) == len(classes) and all(type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 1 for v in row)
                and math.isclose(sum(row), 1., rel_tol=1e-10, abs_tol=1e-10), 'Invalid probability row')
        result.append([row[j] for j in order])
    require(result, 'Empty probability scope')
    return result


def cross_entropy_diagnostics(native_targets, probabilities, classes, sample_weights, *,
                              task_id, comparison_key, split_scope):
    """Final natural/weighted CE без L2; weights приходят только из training scope."""
    require(len(native_targets) == len(probabilities) == len(sample_weights) and native_targets,
            'CE target/score/weight alignment')
    require(task_id in ('A02', *EXPERTS) and re.fullmatch('[0-9a-f]{64}', comparison_key) is not None
            and split_scope in ('training', 'inner'), 'CE task/cohort linkage is required')
    require(set(classes) == (set(CATEGORY) if task_id == 'A02' else {'0', '1'}), 'CE task/label contract')
    require(all(v in classes for v in native_targets) and all(type(w) in (int, float) and math.isfinite(w) and w > 0
            for w in sample_weights), 'Invalid CE labels/absolute weights')
    scores = probability_rows(probabilities, classes, classes)
    floor = 1e-15
    true_scores = [row[classes.index(label)] for label, row in zip(native_targets, scores, strict=True)]
    losses = [-math.log(max(v, floor)) for v in true_scores]
    denominator = math.fsum(sample_weights)
    return dict(rows=len(losses), labels=list(classes), natural_CE_without_L2=math.fsum(losses) / len(losses),
        weighted_CE_without_L2=math.fsum(w * loss for w, loss in zip(sample_weights, losses, strict=True)) / denominator,
        natural_denominator=len(losses), weighted_denominator=denominator, probability_floor=floor,
        true_probabilities_below_floor=sum(v < floor for v in true_scores),
        task_id=task_id, comparison_key=comparison_key, split_scope=split_scope,
        weights_derived_from_evaluation_labels=False, L2_included=False)


def task_loss_gap(training, inner):
    require(training['labels'] == inner['labels'] and training['L2_included'] is inner['L2_included'] is False
            and training['task_id'] == inner['task_id'] and training['comparison_key'] == inner['comparison_key']
            and training['split_scope'] == 'training' and inner['split_scope'] == 'inner'
            and not training['weights_derived_from_evaluation_labels'] and not inner['weights_derived_from_evaluation_labels'],
            'Loss comparison requires the same task and training-derived weight definition')
    return dict(training=training, inner=inner,
        natural_CE_gap=inner['natural_CE_without_L2'] - training['natural_CE_without_L2'],
        weighted_CE_gap=inner['weighted_CE_without_L2'] - training['weighted_CE_without_L2'],
        per_epoch_curves_available=False, overfit_absence_proven=False,
        interpretation='Final train/inner gap only; no epoch trend or independent validation claim')


def full_category_diagnostics(truth, predicted):
    require(len(truth) == len(predicted) and truth and all(v in CATEGORY for v in (*truth, *predicted)),
            'Category diagnostic scope/label mismatch')
    ids = list(range(len(truth)))
    metrics = category_metrics({i: dict(predicted=v) for i, v in enumerate(predicted)}, dict(enumerate(truth)), ids)
    for row in metrics['per_class']:
        tp, fp, fn = row['tp'], row['fp'], row['fn']
        row.update(tn=len(truth) - tp - fp - fn, precision=tp / (tp + fp) if tp + fp else 0.,
                   recall=tp / (tp + fn) if tp + fn else 0.)
        row['false_positive_rate'] = fp / (fp + row['tn']) if fp + row['tn'] else 0.
    metrics['weighted'] = math.fsum(v['f1'] * v['support'] for v in metrics['per_class']) / len(truth)
    metrics['accuracy'] = sum(a == b for a, b in zip(truth, predicted, strict=True)) / len(truth)
    return metrics


def evaluate_specialist_fusion(native_truth, general_scores, general_classes, expert_positive_scores):
    """Все inner rows, включая true классы вне local expert cohort; никаких thresholds search."""
    scores = probability_rows(general_scores, general_classes, CATEGORY)
    require(len(native_truth) == len(scores) and set(expert_positive_scores) == set(EXPERTS)
            and all(len(v) == len(scores) for v in expert_positive_scores.values()), 'Expert scores must cover the full inner scope')
    require(all(type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 1
                for values in expert_positive_scores.values() for v in values), 'Invalid expert probability')
    original_order = {c: j for j, c in enumerate(general_classes)}
    base = [CATEGORY[max(range(10), key=lambda j: (row[j], -original_order[CATEGORY[j]]))] for row in scores]
    result = {}
    for policy, enabled in [('P0_A02', ()), ('P1_S1_only', ('S1_14',)), ('P2_S3_only', ('S3_345',)),
                             ('P3_both', ('S1_14', 'S3_345'))]:
        predictions, promotions, conflicts = [], Counter(), 0
        for index, label in enumerate(base):
            routed = {name: expert_positive_scores[name][index] for name in enabled if label in EXPERTS[name]['negatives']}
            outcome = specialist_route(label, routed, enabled)
            predictions.append(outcome['label'])
            conflicts += outcome['reason'] == 'expert_conflict_base_preserved'
            if label != outcome['label']:
                promotions[outcome['label']] += 1
        new_FP = {rare: dict(Counter(t for t, b, p in zip(native_truth, base, predictions, strict=True)
                                     if p == rare and b != rare and t != rare)) for rare in ('1', '3')}
        result[policy] = dict(metrics=full_category_diagnostics(native_truth, predictions),
            promotions=dict(promotions), expert_conflicts=conflicts, new_FP_origins=new_FP,
            corrected_errors=sum(b != t and p == t for t, b, p in zip(native_truth, base, predictions, strict=True)),
            introduced_errors=sum(b == t and p != t for t, b, p in zip(native_truth, base, predictions, strict=True)),
            fused_CE=None, fused_confidence=None, threshold=.5, threshold_search=False)
    return dict(primary_policy='P3_both', automatically_choose_best_ablation=False, policies=result,
                runtime_true_category_used=False, evaluated_full_inner_scope=True)


def specialist_screening_gate(folds):
    require(len(folds) == 3 and {v['fold'] for v in folds} == {0, 1, 2}, 'Screening needs three distinct inner folds')
    deltas = []
    for fold in sorted(folds, key=lambda value: value['fold']):
        require(fold['primary_policy'] == 'P3_both' and fold['automatically_choose_best_ablation'] is False,
                'Primary fusion policy changed after screening')
        before, after = (fold['policies'][name]['metrics'] for name in ('P0_A02', 'P3_both'))
        require(before['n'] == after['n'] and before['labels'] == after['labels'] == CATEGORY, 'Screening metric scope drift')
        b = {r['label']: r for r in before['per_class']}
        a = {r['label']: r for r in after['per_class']}
        require(set(b) == set(a) == set(CATEGORY), 'Missing screening class')
        deltas.append(dict(fold=fold['fold'], macro=after['macro'] - before['macro'],
            TP={c: a[c]['tp'] - b[c]['tp'] for c in ('1', '3')},
            F1={c: a[c]['f1'] - b[c]['f1'] for c in CATEGORY}))
    checks = dict(mean_macro_positive=math.fsum(v['macro'] for v in deltas) / 3 > 0,
        macro_improves_at_least_two_folds=sum(v['macro'] > 0 for v in deltas) >= 2,
        each_rare_TP_improves_at_least_two_folds=all(sum(v['TP'][c] > 0 for v in deltas) >= 2 for c in ('1', '3')),
        mean_rare_F1_not_lower=math.fsum(v['F1'][c] for v in deltas for c in ('1', '3')) / 6 >= 0,
        controls_4_5_12_never_lower=all(v['F1'][c] >= 0 for v in deltas for c in ('4', '5', '12')))
    return dict(passes_proposed_screening_gate=all(checks.values()), checks=checks, fold_deltas=deltas,
        primary_policy='P3_both', mean_rare_F1_definition='equal mean over two rare classes and three folds',
        phase_B_authorized=False, independent_acceptance=False, nested_verification='not_run')


def urgency_context_features(subject, text):
    require(type(subject) is str and type(text) is str, 'Only subject/text strings are allowed')
    normalized_subject = ' '.join(subject.casefold().split())
    normalized_body = ' '.join(text.casefold().split())
    lines = text.splitlines()
    forwarded = bool(re.search(r'(?im)^\s*(?:[- ]*original message[- ]*|begin forwarded message|'
                               r'[- ]*пересылаемое сообщение[- ]*|from\s*:|от\s*:)', text))
    return [math.log1p(len(subject)), math.log1p(len(text)), float(not normalized_subject),
            float(bool(normalized_subject) and normalized_subject in normalized_body), float(forwarded),
            sum(line.lstrip().startswith('>') for line in lines) / max(1, len(lines))]


def urgency_research_design(reconciliation, investigation):
    candidates = []
    for row in reconciliation['candidates']:
        if row['task'] != 'EU' or row.get('macro') is None:
            continue
        metrics = row['metrics'].get('oracle', row['metrics'])
        u0 = next((v for v in metrics.get('per_class', []) if v['label'] in ('0', 'U0')), None)
        require(u0 is not None and u0['support'] == 1171 and metrics['n'] == 9713, 'Urgency oracle scope changed')
        e2e = row['metrics'].get('end_to_end_u0')
        if e2e is None and row.get('fixed_gate_outcome'):
            e2e = next((v for v in row['fixed_gate_outcome']['per_class'] if v['label'] in ('0', 'U0')), None)
        candidates.append(dict(id=row['id'], macro=row['macro'], oracle_u0_recall=u0['recall'],
            oracle_u0_precision=u0['precision'], TP=u0['tp'], FP=u0['fp'], FN=u0['fn'],
            oracle_u0_FPR=u0['fp'] / (9713 - 1171), oracle_u0_AP=row['metrics'].get('oracle_ap'),
            E2E_U0=numeric_metrics(e2e) if e2e is not None else None,
            missing_AP_or_E2E_not_reconstructed=True,
            adaptive_historical_scope=True))
    require(candidates, 'Missing historical urgency candidates')
    context = investigation['native_context']
    matrix = decision_matrix()
    matrix['alternatives'] = [v for v in matrix['alternatives'] if v['id'].startswith('urgency_')]
    return dict(stage='9.7.R7.3.DESIGN', status='proposal_only_no_training_or_budget',
        historical_candidates=candidates, best_macro_reference=max(candidates, key=lambda v: v['macro']),
        highest_recall_reference=max(candidates, key=lambda v: v['oracle_u0_recall']),
        descriptive_native_context=dict(mutual_information_bits=context['plugin_mutual_information_bits'],
            urgency_entropy_bits=context['urgency_entropy_bits'],
            true_Category_U0_support_1_3=sum(v['rows'] for v in context['contingency'] if v['category'] in ('1', '3') and v['urgency'] == '0'),
            predicted_category_gain_estimated=False, runtime_true_category_allowed=False),
        alternatives=matrix, primary_research_hypothesis='subject/body structural context over a matched R4-EU04 inner control',
        context_fields=['log_subject_chars', 'log_body_chars', 'empty_subject', 'subject_in_body',
                        'forwarded_marker_heuristic', 'quoted_line_fraction'],
        native_semantics_verified=False, workflow_field_chronology_verified=False,
        workflow_fields_allowed=False, forwarded_flag_is_native_fact=False,
        proposed_inner_cost=dict(matched_controls=3, context_candidates=3, classifier_fits=6, feature_fits=3,
            encoder_fits=0, allocated_fits=0, approved=False, nested_reserve_consumed=0, outer_refits_not_in_six=True),
        inner_scope_definition='own frozen group-disjoint oracle-Urgency inner scopes, not Category C02 partitions',
        category_feature_objects_reusable=False, Category_excluded_rows_retained_in_Urgency=True,
        cross_fitting=dict(required_for_predicted_Category_or_chain_features=True,
            global_historical_OOF_direct_reuse_allowed=False, teacher_forced_true_labels_allowed=False,
            all_learned_upstream_stages_must_be_outer_local=True, budget_not_in_Category_A9_or_nested24=True),
        completed_methods_not_to_repeat=['R65 U0_REST then U1_U2 hard/soft hierarchy',
                                        'R6 asymmetric weights without a new feature or scope hypothesis'],
        evaluation=['three-class Oracle Macro F1', 'Oracle U0 AP/recall/precision/FPR',
                    'fixed-type-gate E2E U0 recall/precision/FPR and gate lost positives',
                    'all-class confusion/support, raw FN/FP and unassigned business costs'],
        no_automatic_promotion=True, acceptance_targets=TARGETS, expected_gain='unknown_not_measured',
        pending=['Resolve runtime field chronology before operational claims.',
                 'Specify and seal own inner splits, reference weights and feature provenance before any fit.',
                 'Context flags are heuristics; their value and extra leakage risk are not established.',
                 'Separate proposal approval and classifier/feature budget; no Phase B or final-test access.'])


def phase_a_measurement_plan(design, compatibility):
    require(design['candidate'] == 'R7-S01-LOCAL-RESCUE' and design['fusion']['primary_policy'] == 'P3_both'
            and design['experts'] == EXPERTS
            and design['proposed_cost']['phase_A']['classifier_fits'] == 9, 'Specialist design drift')
    require(compatibility['training_ready'] is False and compatibility['allocated_fits'] == 0
            and len(compatibility['folds']) == 3, 'Unverified compatibility/authorization state')
    jobs = []
    for fold in sorted(compatibility['folds'], key=lambda v: v['payload']['fold']):
        probe = fold['payload']
        feature_probe_contract(probe, probe['fold'])
        for role in ('A02', 'S1_14', 'S3_345'):
            local = probe['expert_cohorts'].get(role)
            job_id = f"A-f{probe['fold']}-{role}"
            jobs.append(dict(id=job_id, fold=probe['fold'], role=role,
                parameters=dict(design['classifier']['parameters']), feature_sha256=probe['features_sha256'],
                feature_columns=probe['training']['columns'], train_matrix_sha256=probe['training']['sha256'],
                inner_matrix_sha256=probe['inner']['sha256'],
                fit_rows=local['train_rows'] if local else probe['training']['rows'],
                local_loss_inner_rows=local['inner_rows'] if local else probe['inner']['rows'],
                prediction_rows_for_fusion=probe['inner']['rows'], native_labels_modified=False,
                loss_comparison_key=sha(encode(dict(job=job_id, feature=probe['features_sha256'],
                    fit_matrix=probe['training']['sha256'], absolute_weights='full-inner-train-W03-A02-factors4-normalized'))),
                local_weight_renormalization=False, oversampling=False, new_feature_fits=0))
    require(len({v['id'] for v in jobs}) == 9 and {v['fold'] for v in jobs} == {0, 1, 2}, 'Nine-job ledger mismatch')
    return dict(candidate=design['candidate'], jobs=jobs, execution_order='fold_then_matched_general_then_S1_then_S3',
        proposed_classifier_fits=9, allocated_fits=0, feature_fits=0, existing_feature_objects_reused=3,
        calibration_fits=0, encoder_fits=0, encoder_forwards=0, nested_inner_reserve_consumed=0,
        primary_policy='P3_both', threshold=.5, automatic_ablation_selection=False,
        loss_contract=dict(design['loss_monitoring']), screening_contract=dict(design['screening']['gate']),
        metrics_implementation=['cross_entropy_diagnostics', 'task_loss_gap', 'evaluate_specialist_fusion',
                                'specialist_screening_gate'],
        prediction_scope='all inner rows per expert, including labels outside local training cohorts',
        serialization_scope='save newly fitted inner models and private predictions only after separate execution authorization',
        execution_safety_status='requirements_only_not_executed',
        execution_safety=dict(one_exclusive_package_claim=True, one_fit_ticket_per_job=True,
            completion_receipt_before_diagnostics=True, automatic_retry=False, convergence_warning='record returned fit then stop review',
            ambiguous_worker_failure='preserve claim/artifacts; reconcile attempts before any new authorization'),
        resources=dict(design['resources']), training_ready=False,
        implementation_scope='measurement kernels and sealed job specification; real-data training dispatcher not enabled',
        remaining_execution_work=['After separate budget approval, wire the isolated per-job worker and durable fit ledger.',
            'Training controls must keep feature fit methods disabled while authorizing only the planned LR fit.',
            'Do not reuse global outer A02 scores for inner routing or pool overlapping inner holdouts.'])


def measurement_kernel_fingerprints(raw):
    names = set(MEASUREMENT_KERNEL_NAMES)
    source = raw.decode('utf-8-sig')
    result = {node.name: sha(ast.get_source_segment(source, node).encode()) for node in ast.parse(source).body
              if isinstance(node, ast.FunctionDef) and node.name in names}
    require(set(result) == names, 'Measurement kernel source incomplete')
    return result


def phase_a_package(root, execution, parent):
    configuration(root)
    compatibility = verify_feature_compatibility(root, parent)
    compatibility_manifest, _ = verify_stage(root, parent, 'feature-compatibility')
    design = verify_specialist_design(root, compatibility['parent'])
    design_manifest, _ = verify_stage(root, compatibility['parent'], 'specialists-design')
    folder, receipt = stage_paths(root, execution, 'phase-a-package')
    require(not folder.parent.exists() and execution != parent, 'Fresh measurement package ID required; no overwrite/retry')
    pins = {CONFIG: CONFIG_SHA}
    for stage, identifier_ in (('feature-compatibility', parent), ('specialists-design', compatibility['parent'])):
        previous, external = stage_paths(root, identifier_, stage)
        for path in (previous / 'manifest.json', previous / 'report.json', external):
            name = path.relative_to(root).as_posix()
            pins[name] = sha(read(root, name))
    snapshots = {}
    for name in MEASUREMENT_SOURCES:
        relative, pin = snapshot_source(root, name)
        snapshots[name] = dict(path=relative, sha256=pin)
        pins[relative] = pin
    require(snapshots['scripts/project.py']['sha256'] == design_manifest['input_sha256']['scripts/project.py'], 'CLI source drift')
    evidence_parent = design['parent_linkage']['parent']
    evidence_parent = verify_lineage(root, evidence_parent)['parent_linkage']['parent']
    historical = {}
    for stage in ('reconciliation', 'investigation'):
        manifest, historical[stage] = verify_stage(root, evidence_parent, stage)
        previous, external = stage_paths(root, evidence_parent, stage)
        for path in (previous / 'manifest.json', previous / 'report.json', external):
            name = path.relative_to(root).as_posix()
            pins[name] = sha(read(root, name))
    report = dict(stage='9.7.R7.2.A.PREP', status='measurement_package_prepared_not_authorized',
        policy=POLICY, acceptance_targets=TARGETS, parent=parent,
        parent_manifest_sha256=sha(read(root, 'artifacts/praktikum09/endava-r7/' + parent + '/feature-compatibility/manifest.json')),
        historical_evidence_parent=evidence_parent, source_snapshots=snapshots,
        measurement_kernel_sha256=measurement_kernel_fingerprints(read(root, snapshots['src/recovery_research.py']['path'],
                                                                       snapshots['src/recovery_research.py']['sha256'])),
        category_phase_A=phase_a_measurement_plan(design, compatibility),
        urgency_design=urgency_research_design(historical['reconciliation'], historical['investigation']),
        training_ready=False, allocated_fits=0, new_predictions_generated=False, train_data_read=False,
        model_or_cache_bytes_read=False, classifier_objects_created=0, optimizer_steps=0,
        Polaris_delivery_scope='F1-F3 preserved; freeze/validation authorization is a separate lifecycle decision',
        overall_acceptance='acceptance_not_met')
    return write_stage(root, execution, 'phase-a-package', report, pins)


def verify_phase_a_package(root, execution):
    manifest, report = verify_stage(root, execution, 'phase-a-package')
    require(report['training_ready'] is False and report['allocated_fits'] == 0
            and report['category_phase_A']['allocated_fits'] == 0
            and report['urgency_design']['proposed_inner_cost']['allocated_fits'] == 0
            and report['train_data_read'] is report['model_or_cache_bytes_read'] is report['new_predictions_generated'] is False
            and report['classifier_objects_created'] == report['optimizer_steps'] == 0
            and report['overall_acceptance'] == 'acceptance_not_met',
            'Measurement package cannot authorize training')
    compatibility = verify_feature_compatibility(root, report['parent'])
    design = verify_specialist_design(root, compatibility['parent'])
    require(report['category_phase_A'] == phase_a_measurement_plan(design, compatibility), 'Phase A job/metric contract changed')
    for stage, identifier_ in (('feature-compatibility', report['parent']), ('specialists-design', compatibility['parent']),
                              ('reconciliation', report['historical_evidence_parent']), ('investigation', report['historical_evidence_parent'])):
        previous, external = stage_paths(root, identifier_, stage)
        for path in (previous / 'manifest.json', previous / 'report.json', external):
            name = path.relative_to(root).as_posix()
            read(root, name, manifest['input_sha256'][name])
    require(report['parent_manifest_sha256'] == manifest['input_sha256'][
        'artifacts/praktikum09/endava-r7/' + report['parent'] + '/feature-compatibility/manifest.json'], 'Measurement parent mismatch')
    historical = {stage: verify_stage(root, report['historical_evidence_parent'], stage)[1]
                  for stage in ('reconciliation', 'investigation')}
    require(report['urgency_design'] == urgency_research_design(historical['reconciliation'], historical['investigation']),
            'Urgency proposal changed')
    require(set(report['source_snapshots']) == set(MEASUREMENT_SOURCES), 'Measurement source snapshots incomplete')
    for entry in report['source_snapshots'].values():
        require(manifest['input_sha256'][entry['path']] == entry['sha256'], 'Measurement source snapshot linkage')
        read(root, entry['path'], entry['sha256'])
    source = report['source_snapshots']['src/recovery_research.py']
    require(report['measurement_kernel_sha256'] == measurement_kernel_fingerprints(read(root, source['path'], source['sha256']))
            == measurement_kernel_fingerprints(read(root, 'src/recovery_research.py')),
            'Measurement kernel changed; no silent execution under an old proposal')
    return report


def durable_record(path, value):
    import os
    raw = encode(value)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return sha(raw)


def one_classifier_fit(fit_callback, record, identity):
    """Fit-return receipt записывается до model dump и любых diagnostics."""
    from time import monotonic
    import warnings
    record('fit-started.json', dict(identity=identity, timestamp=stamp(), fit_attempts=1))
    started = monotonic()
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            fit_callback()
    except BaseException as exc:
        record('fit-exception.json', dict(identity=identity, timestamp=stamp(), error_type=type(exc).__name__,
            fit_returned=False, completed_fit_evidence=False, partial_optimizer_work_possible=True))
        raise
    receipt = dict(identity=identity, timestamp=stamp(), status='fit_returned', completed_fits=1,
        fit_seconds=monotonic() - started, warnings=[dict(category=w.category.__name__, message=str(w.message)[:2000]) for w in caught])
    record('fit-returned.json', receipt)
    return receipt


def phase_a_grant_contract(grant, runtime, run, runtime_sha, jobs):
    require(grant.get('format') == 'endava-r7-phase-a-authorization/1.0.0'
            and grant.get('approved') is True and grant.get('actor') == 'user_console'
            and grant.get('assistant_execution_authorized') is False
            and grant.get('runtime') == runtime and grant.get('run') == run
            and grant.get('runtime_manifest_sha256') == runtime_sha,
            'Explicit Category Phase A authorization is required')
    require(grant.get('budget') == dict(classifier_fits=9, feature_fits=0, calibration_fits=0,
            encoder_fits=0, nested_inner_fits=0) and grant.get('job_ids') == [v['id'] for v in jobs]
            and grant.get('starting_completed_fits') == 387 and grant.get('unused_nested_inner_fits') == 24,
            'Authorization budget/job scope mismatch')
    require(grant.get('acceptance_targets') == TARGETS and grant.get('closed_actions') ==
            ['Urgency_training', 'phase_B', 'nested_verification', 'formal_freeze', 'validation', 'final_test', 'deployment']
            and isinstance(grant.get('user_approval_reference'), str) and grant['user_approval_reference'].strip(),
            'Authorization cannot open other research or closed lifecycle stages')


def phase_a_runtime_prepare(root, execution, parent):
    configuration(root)
    package = verify_phase_a_package(root, parent)
    environment = feature_environment(root)
    folder, _ = stage_paths(root, execution, 'phase-a-runtime')
    require(not folder.parent.exists() and execution != parent, 'Fresh runtime ID required; no overwrite/retry')
    pins = {CONFIG: CONFIG_SHA}
    previous, receipt = stage_paths(root, parent, 'phase-a-package')
    for path in (previous / 'manifest.json', previous / 'report.json', receipt):
        name = path.relative_to(root).as_posix()
        pins[name] = sha(read(root, name))
    sources = {}
    for name in MEASUREMENT_SOURCES:
        relative, pin = snapshot_source(root, name)
        sources[name] = dict(path=relative, sha256=pin)
        pins[relative] = pin
    report = dict(stage='9.7.R7.2.A.RUNTIME', status='runtime_prepared_not_authorized', policy=POLICY,
        acceptance_targets=TARGETS, parent=parent, parent_manifest_sha256=sha(read(previous, 'manifest.json')),
        source_snapshots=sources, environment=environment, measurement_kernel_sha256=package['measurement_kernel_sha256'],
        proposed_classifier_fits=9, allocated_fits=0, training_ready=False,
        execution_adapter_implemented=True, real_data_training_executed=False,
        authorization_file_created=False, resource_feasibility_of_real_LR_fits_verified=False,
        safeguards=['package-wide exclusive claim', 'per-job ticket and fsync fit-return receipt before diagnostics',
                    'historical matrix parity before fit', 'one explicit LR fit; feature fits blocked',
                    'Job/PID monitoring; no retry or resume', 'loss gaps and full-inner fusion',
                    'convergence warning stops after preserving returned fit and model'],
        expected_total_if_all_nine_return=396, nested_reserve_consumed=0,
        authorization_scope='Category phase A only; no Phase B/Urgency/nested/freeze/validation/final/deployment')
    return write_stage(root, execution, 'phase-a-runtime', report, pins)


def verify_phase_a_runtime(root, execution, *, current_sources=True):
    manifest, report = verify_stage(root, execution, 'phase-a-runtime')
    package = verify_phase_a_package(root, report['parent'])
    require(report['training_ready'] is False and report['allocated_fits'] == 0
            and report['execution_adapter_implemented'] is True and report['real_data_training_executed'] is False
            and report['authorization_file_created'] is False and report['proposed_classifier_fits'] == 9,
            'Runtime preparation cannot authorize training')
    previous, receipt = stage_paths(root, report['parent'], 'phase-a-package')
    for path in (previous / 'manifest.json', previous / 'report.json', receipt):
        name = path.relative_to(root).as_posix()
        read(root, name, manifest['input_sha256'][name])
    require(report['parent_manifest_sha256'] == manifest['input_sha256'][(previous / 'manifest.json').relative_to(root).as_posix()]
            and report['measurement_kernel_sha256'] == package['measurement_kernel_sha256'], 'Runtime parent/kernel mismatch')
    require(set(report['source_snapshots']) == set(MEASUREMENT_SOURCES), 'Runtime sources incomplete')
    for name, entry in report['source_snapshots'].items():
        require(manifest['input_sha256'][entry['path']] == entry['sha256'], 'Runtime source seal mismatch')
        read(root, entry['path'], entry['sha256'])
        if current_sources:
            read(root, name, entry['sha256'])
    return report, package


def phase_a_authority(root, runtime_id, run, grant_sha):
    # Deny before datasets, model/cache bytes, claims, or worker launch.
    require(isinstance(grant_sha, str) and re.fullmatch('[0-9a-f]{64}', grant_sha) is not None,
            'No training authorization; no workload started')
    require(re.fullmatch(r'p097r7a-[A-Za-z0-9-]{1,60}', run) is not None, 'Invalid Phase A run ID')
    configuration(root)
    runtime, package = verify_phase_a_runtime(root, runtime_id, current_sources=True)
    folder, _ = stage_paths(root, runtime_id, 'phase-a-runtime')
    pin = sha(read(folder, 'manifest.json'))
    grant = decode(read(folder.parent, 'phase-a-authorization.json', grant_sha))
    phase_a_grant_contract(grant, runtime_id, run, pin, package['category_phase_A']['jobs'])
    return runtime, package, grant


def phase_a_worker_authority(root, request, request_path):
    runtime, package, grant = phase_a_authority(root, request['runtime'], request['run'], request['authorization_sha256'])
    job = next((j for j in package['category_phase_A']['jobs'] if j['id'] == request['job']['id']), None)
    require(job == request['job'] and job is not None and request['fold'] == job['fold'], 'Unplanned classifier job')
    require(request_path == safe_path(root, 'runs/' + request['run'] + '/jobs/' + job['id'] + '/request.json'),
            'Training request/job path mismatch')
    previous, _ = stage_paths(root, runtime['parent'], 'phase-a-package')
    claim = decode(read(previous.parent, 'phase-a-execution-claim.json'))
    started = decode(read(root, 'runs/' + request['run'] + '/run-started.json'))
    require(claim['run'] == request['run'] and claim['runtime'] == request['runtime']
            and claim['authorization_sha256'] == request['authorization_sha256']
            and claim['job_ids'] == [v['id'] for v in package['category_phase_A']['jobs']]
            and started['claim_sha256'] == sha(read(previous.parent, 'phase-a-execution-claim.json')),
            'Missing/mismatched package execution claim')
    compatibility = verify_feature_compatibility(root, package['parent'])
    require(request['parent'] == compatibility['parent'], 'Training design parent mismatch')
    ticket = decode(read(request_path.parent, 'ticket.json'))
    require(ticket['job'] == job and ticket['run'] == request['run']
            and ticket['authorization_sha256'] == request['authorization_sha256'], 'Classifier ticket mismatch')
    return job


def binary_diagnostics(truth, probabilities):
    predicted = ['1' if row[1] > .5 else '0' for row in probability_rows(probabilities, ['0', '1'], ['0', '1'])]
    require(len(truth) == len(predicted) and set(truth) <= {'0', '1'}, 'Binary diagnostic scope')
    tp = sum(t == p == '1' for t, p in zip(truth, predicted, strict=True))
    fp = sum(t == '0' and p == '1' for t, p in zip(truth, predicted, strict=True))
    fn = sum(t == '1' and p == '0' for t, p in zip(truth, predicted, strict=True))
    tn = len(truth) - tp - fp - fn
    return dict(rows=len(truth), tp=tp, fp=fp, fn=fn, tn=tn,
        precision=tp / (tp + fp) if tp + fp else 0., recall=tp / (tp + fn) if tp + fn else 0.,
        f1=2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.,
        false_positive_rate=fp / (fp + tn) if fp + tn else 0.)


def phase_a_fit_payload(root, request, scratch, matrices, tr, iv, truth, native, groups, fit_function, counter):
    """Только после worker authority и historical feature parity; ровно один LR fit."""
    import joblib
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    job, role = request['job'], request['job']['role']
    weights = a02_weight_map([truth[i] for i in tr])
    all_weights = [weights[truth[i]] for i in tr]
    if role == 'A02':
        train_indices, inner_indices = list(range(len(tr))), list(range(len(iv)))
        y_train, y_inner = [truth[i] for i in tr], [truth[i] for i in iv]
        fit_weights = all_weights
    else:
        cohort = specialist_cohort([truth[i] for i in tr], all_weights, role)
        train_indices, fit_weights = cohort['indices'], cohort['sample_weights']
        labels = {EXPERTS[role]['positive'], *EXPERTS[role]['negatives']}
        inner_indices = [j for j, i in enumerate(iv) if truth[i] in labels]
        y_train = [str(v) for v in cohort['binary_targets']]
        y_inner = [str(int(truth[iv[j]] == EXPERTS[role]['positive'])) for j in inner_indices]
    require(len(train_indices) == job['fit_rows'] and len(inner_indices) == job['local_loss_inner_rows']
            and len(iv) == job['prediction_rows_for_fusion'], 'Training/diagnostic row count changed')
    train_matrix = matrices['training'] if role == 'A02' else matrices['training'][train_indices]
    inner_matrix = matrices['inner'] if role == 'A02' else matrices['inner'][inner_indices]
    model = LogisticRegression(**job['parameters'])
    identity = dict(run=request['run'], job=job['id'], fold=job['fold'], role=role,
                    authorization_sha256=request['authorization_sha256'], request_sha256=request['request_sha256'])
    def record(name, value):
        return durable_record(scratch / name, value)
    receipt = one_classifier_fit(lambda: fit_function(model, train_matrix, np.asarray(y_train),
        sample_weight=np.asarray(fit_weights, dtype=np.float64)), record, identity)
    # Receipt is already durable even if serialization or later scoring fails.
    model_path = scratch / 'model.joblib'
    with model_path.open('xb') as stream:
        joblib.dump(model, stream, compress=3)
        stream.flush()
        import os
        os.fsync(stream.fileno())
    with model_path.open('rb') as stream:
        model_sha = hashlib.file_digest(stream, 'sha256').hexdigest()
    result = dict(job=job, identity=identity, status='fit_returned', completed_fits=1, feature_objects_loaded=1,
        classifier_objects_loaded=0, classifier_objects_created=1, new_feature_fits=0, calibration_fits=0,
        encoder_forwards=0, blocked_fit_attempts=counter['fit_attempts'], model_sha256=model_sha,
        model_bytes=model_path.stat().st_size, n_iter=model.n_iter_.tolist(), warnings=receipt['warnings'],
        validation_read=False, final_test_read=False, nested_reserve_consumed=0, train_data_read=True)
    if receipt['warnings']:
        result['status'] = 'fit_returned_warning_stop_review'
        record('result.json', result)
        return result
    classes = model.classes_.tolist()
    expected = CATEGORY if role == 'A02' else ['0', '1']
    train_scores = probability_rows(model.predict_proba(train_matrix).tolist(), classes, expected)
    inner_scores = probability_rows(model.predict_proba(inner_matrix).tolist(), classes, expected)
    full_scores = probability_rows(model.predict_proba(matrices['inner']).tolist(), classes, expected)
    inner_weights = [weights[truth[iv[j]]] for j in inner_indices]
    losses = {}
    for name, targets, scores, sample_weights in [('training', y_train, train_scores, fit_weights),
                                                  ('inner', y_inner, inner_scores, inner_weights)]:
        losses[name] = cross_entropy_diagnostics(targets, scores, expected, sample_weights,
            task_id=role, comparison_key=job['loss_comparison_key'], split_scope=name)
    result['losses'] = task_loss_gap(losses['training'], losses['inner'])
    def labels_from(scores):
        priority = {c: j for j, c in enumerate(classes)}
        return [expected[max(range(len(expected)), key=lambda j: (row[j], -priority[expected[j]]))] for row in scores]
    result['training_metrics'] = full_category_diagnostics(y_train, labels_from(train_scores)) if role == 'A02' else binary_diagnostics(y_train, train_scores)
    result['inner_metrics'] = full_category_diagnostics(y_inner, labels_from(inner_scores)) if role == 'A02' else binary_diagnostics(y_inner, inner_scores)
    result['unique_fit_groups'] = len({groups[tr[j]] for j in train_indices})
    result['unique_inner_groups'] = len({groups[iv[j]] for j in inner_indices})
    result['inner_scores_sha256'] = record('inner-scores.json', dict(job=job['id'], fold=job['fold'],
        ids=iv, native_folds=[native[i] for i in iv], native_truth=[truth[i] for i in iv],
        classes=expected, classifier_original_classes=classes, scores=full_scores,
        scope='overlapping_inner_holdout_not_independent_acceptance'))
    result['status'] = 'completed'
    record('result.json', result)
    return result


def phase_a_accounting(root, run, jobs):
    records = []
    for job in jobs:
        scratch = safe_path(root, 'runs/' + run + '/jobs/' + job['id'] + '/scratch')
        started, returned = scratch / 'fit-started.json', scratch / 'fit-returned.json'
        row = dict(job=job['id'], fit_started=started.exists(), fit_returned=returned.exists())
        for path in (started, returned):
            if path.exists():
                value = decode(read(scratch, path.name))
                require(value['identity']['run'] == run and value['identity']['job'] == job['id'], 'Fit receipt identity mismatch')
                if path == returned:
                    require(row['fit_started'] and value['completed_fits'] == 1 and value['status'] == 'fit_returned',
                            'Invalid completed fit receipt')
        row['optimizer_work_unresolved'] = row['fit_started'] and not row['fit_returned']
        records.append(row)
    completed = sum(row['fit_returned'] for row in records)
    return dict(starting_completed_fits=387, new_completed_fits=completed, completed_fits=387 + completed,
        fit_attempts_started=sum(row['fit_started'] for row in records),
        unresolved_attempts=sum(row['optimizer_work_unresolved'] for row in records),
        unused_nested_inner_fits=24, jobs=records, automatic_retry=False, claim_may_be_deleted=False)


def training_monitor_evidence(monitor, fit_returned):
    result = dict(monitor)
    default = result.pop('real_training_executed', None)
    result.update(generic_monitor_default_training_field=default,
        real_training_executed=True if fit_returned else None,
        training_execution_basis='durable fit-return receipt' if fit_returned else 'unresolved; no false zero-fit claim',
        historical_F0_enforcement_verified=False)
    return result


def phase_a_read_fold_scores(root, run, fold, worker_results):
    documents = {}
    for role in ('A02', 'S1_14', 'S3_345'):
        job_id = f'A-f{fold}-{role}'
        payload = worker_results[job_id]['payload']
        require(payload['status'] == 'completed', 'Incomplete classifier diagnostics')
        path = 'runs/' + run + '/jobs/' + job_id + '/scratch/inner-scores.json'
        value = decode(read(root, path, payload['inner_scores_sha256']))
        require(value['job'] == job_id and value['fold'] == fold
                and value['scope'] == 'overlapping_inner_holdout_not_independent_acceptance'
                and len(value['ids']) == len(set(value['ids'])) == len(value['native_folds'])
                    == len(value['native_truth']) == len(value['scores'])
                and all(type(f) is int and f in (0, 1, 2) and f != fold for f in value['native_folds']),
                'Inner score scope/fold coverage mismatch')
        documents[role] = value
    general = documents['A02']
    for role in ('S1_14', 'S3_345'):
        value = documents[role]
        require(all(value[k] == general[k] for k in ('ids', 'native_folds', 'native_truth')),
                'Expert inner ID/truth order differs from matched general control')
    canonical = probability_rows(general['scores'], general['classes'], CATEGORY)
    original = general['classifier_original_classes']
    require(set(original) == set(CATEGORY) and len(original) == 10, 'General original class order')
    reordered = [[row[CATEGORY.index(c)] for c in original] for row in canonical]
    experts = {role: [row[1] for row in probability_rows(documents[role]['scores'], documents[role]['classes'], ['0', '1'])]
               for role in EXPERTS}
    result = evaluate_specialist_fusion(general['native_truth'], reordered, original, experts)
    result['fold'] = fold
    result['ordered_inner_ids_sha256'] = ids_sha(general['ids'])
    return result


def phase_a_run(root, runtime_id, run, grant_sha):
    import sys
    import uuid
    from src.artifact_bundle import child_environment
    from src.process_monitor import MonitorError, run_worker
    runtime, package, grant = phase_a_authority(root, runtime_id, run, grant_sha)
    require(feature_environment(root) == runtime['environment'], 'Runtime changed after technical preflight')
    compatibility = verify_feature_compatibility(root, package['parent'])
    package_folder, _ = stage_paths(root, runtime['parent'], 'phase-a-package')
    runtime_folder, _ = stage_paths(root, runtime_id, 'phase-a-runtime')
    jobs = package['category_phase_A']['jobs']
    base = safe_path(root, 'runs/' + run)
    claim_path = package_folder.parent / 'phase-a-execution-claim.json'
    require(not claim_path.exists() and not base.exists(), 'Phase A package already claimed or run ID exists; no retry/resume')
    claim_sha = durable_record(claim_path, dict(run=run, runtime=runtime_id, authorization_sha256=grant_sha,
        timestamp=stamp(), job_ids=[v['id'] for v in jobs], proposed_classifier_budget=9))
    base.mkdir(parents=True)
    durable_record(base / 'run-started.json', dict(run=run, runtime=runtime_id, authorization_sha256=grant_sha,
        claim_sha256=claim_sha,
        runtime_manifest_sha256=sha(read(runtime_folder, 'manifest.json')), timestamp=stamp(),
        starting_completed_fits=387, unused_nested_inner_fits=24, fit_budget=9,
        validation_read=False, final_test_read=False, formal_freeze_authorized=False))
    results = {}
    runtime_sources = {n: compatibility['source_snapshots'][n]['sha256'] for n in FEATURE_RUNTIME}
    execution_sources = {n: runtime['source_snapshots'][n]['sha256']
                         for n in (*IMPLEMENTATION, 'src/artifact_bundle.py', 'src/process_monitor.py')}
    last_monitor = None
    try:
        for ordinal, job in enumerate(jobs, 1):
            print('FIT', ordinal, '/9', job['id'], flush=True)
            job_base = safe_path(base, 'jobs/' + job['id'])
            durable_record(job_base / 'ticket.json', dict(run=run, job=job, authorization_sha256=grant_sha,
                runtime=runtime_id, timestamp=stamp(), automatic_retry=False))
            request = dict(mode='phase_a_fit', root=str(root), run=run, runtime=runtime_id,
                authorization_sha256=grant_sha, job=job, fold=job['fold'], parent=compatibility['parent'],
                runtime_sources=runtime_sources, execution_sources=execution_sources)
            request_sha = durable_record(job_base / 'request.json', request)
            temporary = job_base / 'temp'
            temporary.mkdir()
            environment = child_environment(temporary)
            environment.update(NUMEXPR_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
            token = uuid.uuid4().hex
            code = ('import sys;sys.path.insert(0,sys.argv[1]);'
                    'from src.recovery_research import feature_compatibility_worker;'
                    'feature_compatibility_worker(*sys.argv[2:])')
            result = run_worker([sys.executable, '-B', '-I', '-c', code, str(root),
                (job_base / 'request.json').relative_to(root).as_posix(), request_sha, token],
                cwd=temporary, env=environment, token=token, backend='job', timeout=180, rss_limit=2 * 1024 ** 3)
            ledger = phase_a_accounting(root, run, jobs)
            returned = next(v['fit_returned'] for v in ledger['jobs'] if v['job'] == job['id'])
            result['monitor'] = training_monitor_evidence(result['monitor'], returned)
            last_monitor = result['monitor']
            require(returned and result['payload']['job'] == job and result['payload']['completed_fits'] == 1
                    and result['payload']['identity']['request_sha256'] == request_sha
                    and result['payload']['identity']['authorization_sha256'] == grant_sha,
                    'Worker result/fit receipt linkage mismatch')
            durable_record(job_base / 'worker-result.json', result)
            durable_record(base / ('ledger-after-' + job['id'] + '.json'), ledger)
            results[job['id']] = result
            require(result['payload']['status'] == 'completed' and result['payload']['blocked_fit_attempts'] == 0,
                    'Returned fit preserved; warning or diagnostics gate requires review, no automatic repeat')
            loss = result['payload']['losses']
            print('R7_PHASE_A_JOB_COMPLETE', job['id'], 'train_CE', loss['training']['natural_CE_without_L2'],
                  'inner_CE', loss['inner']['natural_CE_without_L2'], 'gap', loss['natural_CE_gap'],
                  'train_weighted_CE', loss['training']['weighted_CE_without_L2'],
                  'inner_weighted_CE', loss['inner']['weighted_CE_without_L2'], 'weighted_gap', loss['weighted_CE_gap'],
                  'n_iter', result['payload']['n_iter'], flush=True)
        folds = [phase_a_read_fold_scores(root, run, f, results) for f in range(3)]
        accounting = phase_a_accounting(root, run, jobs)
        require(accounting['new_completed_fits'] == 9 and accounting['unresolved_attempts'] == 0, 'Completed fit ledger mismatch')
        report = dict(format='endava-r7-phase-a-execution/1.0.0', stage='9.7.R7.2.A', run=run,
            status='completed_inner_screening_not_acceptance', runtime=runtime_id, parent_package=runtime['parent'],
            authorization_sha256=grant_sha, accounting=accounting, folds=folds,
            proposed_gate=specialist_screening_gate(folds),
            job_diagnostics={k: {n: v['payload'][n] for n in ('losses', 'training_metrics', 'inner_metrics', 'n_iter',
                'warnings', 'unique_fit_groups', 'unique_inner_groups', 'model_sha256')} for k, v in results.items()},
            resources={k: v['monitor'] for k, v in results.items()},
            policy=dict(POLICY, new_fits=9, completed_fits=396, research_fit_budget_authorized=True),
            new_feature_fits=0, feature_objects_loaded=9, classifier_objects_created=9,
            model_objects_loaded_definition='classifier/encoder deserialization; feature objects counted separately',
            adaptive_inner_not_independent=True, pooled_inner_OOF_allowed=False, overfit_absence_proven=False,
            Phase_B_authorized=False, Urgency_training_authorized=False, endava_acceptance='acceptance_not_met',
            overall_dual_profile_acceptance='acceptance_not_met', acceptance_targets=TARGETS)
        durable_record(base / 'report.json', report)
        names = ['run-started.json', 'report.json']
        for job in jobs:
            names.append('ledger-after-' + job['id'] + '.json')
            prefix = 'jobs/' + job['id'] + '/'
            names.extend(prefix + n for n in ('ticket.json', 'request.json', 'worker-result.json',
                'scratch/fit-started.json', 'scratch/fit-returned.json', 'scratch/model.joblib',
                'scratch/inner-scores.json', 'scratch/result.json'))
        files = {}
        for name in names:
            with safe_path(base, name).open('rb') as stream:
                files[name] = hashlib.file_digest(stream, 'sha256').hexdigest()
        manifest_sha = durable_record(base / 'manifest.json', dict(format=report['format'], run=run, files=files,
            runtime=runtime_id, runtime_manifest_sha256=sha(read(runtime_folder, 'manifest.json')),
            authorization_sha256=grant_sha, timestamp=stamp()))
        durable_record(runtime_folder.parent / 'phase-a-run-receipt.json',
            dict(run=run, manifest_sha256=manifest_sha, authorization_sha256=grant_sha))
        return dict(run=run, manifest_sha256=manifest_sha, accounting=accounting,
            passes_proposed_screening_gate=report['proposed_gate']['passes_proposed_screening_gate'],
            Phase_B_authorized=False, validation_read=False, final_test_read=False)
    except BaseException as exc:
        try:
            accounting = phase_a_accounting(root, run, jobs)
        except Exception as accounting_error:
            accounting = dict(starting_completed_fits=387, completed_fits=None, new_completed_fits=None,
                error=str(accounting_error), requires_manual_receipt_reconciliation=True,
                unused_nested_inner_fits=24, automatic_retry=False)
        if isinstance(exc, MonitorError):
            returned = any(v['job'] == job['id'] and v['fit_returned'] for v in accounting.get('jobs', []))
            last_monitor = training_monitor_evidence(exc.report, returned)
        durable_record(base / 'failure.json', dict(run=run, error=str(exc), monitor=last_monitor,
            accounting=accounting, automatic_retry=False, preserve_claim=True, timestamp=stamp()))
        raise


def verify_phase_a_run(root, runtime_id, run, *, model_bytes=True):
    require(re.fullmatch(r'p097r7a-[A-Za-z0-9-]{1,60}', run) is not None, 'Invalid Phase A run ID')
    configuration(root)
    runtime, package = verify_phase_a_runtime(root, runtime_id, current_sources=False)
    folder, _ = stage_paths(root, runtime_id, 'phase-a-runtime')
    external = decode(read(folder.parent, 'phase-a-run-receipt.json'))
    require(external['run'] == run, 'Training run receipt mismatch')
    # Historical verification reads the sealed execution source, not the edited checkout.
    # Live training still uses phase_a_authority with current_sources=True.
    grant = decode(read(folder.parent, 'phase-a-authorization.json', external['authorization_sha256']))
    phase_a_grant_contract(grant, runtime_id, run, sha(read(folder, 'manifest.json')), package['category_phase_A']['jobs'])
    base = safe_path(root, 'runs/' + run)
    manifest = decode(read(base, 'manifest.json', external['manifest_sha256']))
    require(manifest['format'] == 'endava-r7-phase-a-execution/1.0.0' and manifest['run'] == run
            and manifest['runtime'] == runtime_id and manifest['runtime_manifest_sha256'] == sha(read(folder, 'manifest.json'))
            and manifest['authorization_sha256'] == external['authorization_sha256'], 'Execution manifest identity mismatch')
    expected = {'run-started.json', 'report.json'}
    jobs = package['category_phase_A']['jobs']
    for job in jobs:
        expected.add('ledger-after-' + job['id'] + '.json')
        expected.update('jobs/' + job['id'] + '/' + name for name in ('ticket.json', 'request.json', 'worker-result.json',
            'scratch/fit-started.json', 'scratch/fit-returned.json', 'scratch/model.joblib', 'scratch/inner-scores.json', 'scratch/result.json'))
    require(set(manifest['files']) == expected, 'Execution manifest member allowlist mismatch')
    skipped = 0
    for name, pin in manifest['files'].items():
        if name.endswith('.joblib') and not model_bytes:
            skipped += 1
            continue
        path = safe_path(base, name)
        require(path.is_file() and path.stat().st_nlink == 1 and path.stat().st_size <= 1024 ** 3, 'Invalid execution artifact')
        with path.open('rb') as stream:
            require(hashlib.file_digest(stream, 'sha256').hexdigest() == pin, 'Execution artifact hash mismatch: ' + name)
    report = decode(read(base, 'report.json', manifest['files']['report.json']))
    started = decode(read(base, 'run-started.json', manifest['files']['run-started.json']))
    package_folder, _ = stage_paths(root, runtime['parent'], 'phase-a-package')
    read(package_folder.parent, 'phase-a-execution-claim.json', started['claim_sha256'])
    require(report['accounting'] == phase_a_accounting(root, run, jobs)
            and report['accounting']['new_completed_fits'] == 9 and report['Phase_B_authorized'] is False
            and report['Urgency_training_authorized'] is False
            and report['policy'] == dict(POLICY, new_fits=9, completed_fits=396, research_fit_budget_authorized=True)
            and report['acceptance_targets'] == TARGETS, 'Execution accounting/promotion mismatch')
    for job in jobs:
        prefix = 'jobs/' + job['id'] + '/'
        worker = decode(read(base, prefix + 'worker-result.json', manifest['files'][prefix + 'worker-result.json']))
        require(worker['payload']['job'] == job and worker['payload']['status'] == 'completed'
                and worker['payload']['model_sha256'] == manifest['files'][prefix + 'scratch/model.joblib']
                and worker['payload']['inner_scores_sha256'] == manifest['files'][prefix + 'scratch/inner-scores.json']
                and worker['monitor']['real_training_executed'] is True
                and worker['monitor']['cleanup_verified_for_observed_processes'] is True,
                'Execution model/score/monitor linkage mismatch')
    return dict(run=run, manifest_sha256=external['manifest_sha256'], verified_files=len(expected) - skipped,
        model_byte_files_skipped=skipped, historical_sources_verified_from_snapshots=True,
        completed_fits=report['accounting']['completed_fits'], new_fits_this_invocation=0,
        verification_scope=('sealed_artifact_byte_hashes_no_model_deserialization_or_prediction_replay' if model_bytes else
                            'sealed_JSON_and_source_hashes_no_model_bytes_or_prediction_replay'),
        validation_read=False, final_test_read=False)


class PhaseAScoreInputs:
    """Закрытый allowlist завершённого A9 run; только JSON, без model/cache bytes."""
    def __init__(self, root, run):
        require(run == SCORE_AUDIT_RUN, 'Score audit accepts only the pinned completed Category run')
        self.root, self.run = root, run
        self.base = 'runs/' + run
        self.pins = {CONFIG: CONFIG_SHA}
        runtime_folder, runtime_receipt = stage_paths(root, SCORE_AUDIT_RUNTIME, 'phase-a-runtime')
        relative = (runtime_folder / 'manifest.json').relative_to(root).as_posix()
        self.pins[relative] = sha(read(root, relative, SCORE_AUDIT_RUNTIME_SHA))
        self.pins[self.base + '/manifest.json'] = sha(read(root, self.base + '/manifest.json', SCORE_AUDIT_RUN_SHA))
        self.manifest = decode(read(root, self.base + '/manifest.json', SCORE_AUDIT_RUN_SHA))
        self.verification = verify_phase_a_run(root, SCORE_AUDIT_RUNTIME, run, model_bytes=False)
        require(self.verification['verified_files'] == 74 and self.verification['model_byte_files_skipped'] == 9
                and self.verification['completed_fits'] == 396, 'Score input verification/accounting mismatch')
        for name, pin in self.manifest['files'].items():
            if name.endswith('.json'):
                self.pins[self.base + '/' + name] = pin
        runtime_manifest, self.runtime = verify_stage(root, SCORE_AUDIT_RUNTIME, 'phase-a-runtime')
        for path in (runtime_folder / 'report.json', runtime_receipt, runtime_folder.parent / 'phase-a-run-receipt.json',
                     runtime_folder.parent / 'phase-a-authorization.json'):
            relative = path.relative_to(root).as_posix()
            self.pins[relative] = sha(read(root, relative))
        for entry in self.runtime['source_snapshots'].values():
            self.pins[entry['path']] = sha(read(root, entry['path'], entry['sha256']))
        package_folder, package_receipt = stage_paths(root, self.runtime['parent'], 'phase-a-package')
        for path in (package_folder / 'manifest.json', package_folder / 'report.json', package_receipt,
                     package_folder.parent / 'phase-a-execution-claim.json'):
            relative = path.relative_to(root).as_posix()
            self.pins[relative] = sha(read(root, relative))
        self.report = self.json('report.json')
        require(self.report['accounting']['completed_fits'] == 396 and self.report['accounting']['new_completed_fits'] == 9
                and self.report['accounting']['unresolved_attempts'] == 0
                and self.report['proposed_gate']['passes_proposed_screening_gate'] is False,
                'Completed failed-screening reference changed')

    def json(self, name):
        # Reject binary, traversal and closed/unlisted members before any IO.
        require(name in self.manifest['files'] and name.endswith('.json') and '..' not in Path(name).parts
                and not re.search(r'(^|/)(validation|final|test|holdout)(/|[._-]|$)', name.lower()),
                'Unlisted/non-JSON/closed score-audit input')
        return decode(read(self.root, self.base + '/' + name, self.manifest['files'][name]))


def average_precision_grouped(targets, scores):
    require(len(targets) == len(scores) and all(type(v) is bool for v in targets)
            and all(type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 1 for v in scores),
            'Invalid ranking targets/scores')
    positives = sum(targets)
    if not positives:
        return None
    groups = defaultdict(lambda: [0, 0])
    for positive, score in zip(targets, scores, strict=True):
        groups[score][0] += int(positive)
        groups[score][1] += 1
    tp, rows, terms = 0, 0, []
    for score in sorted(groups, reverse=True):
        group_tp, group_rows = groups[score]
        tp += group_tp
        rows += group_rows
        terms.append(group_tp / positives * tp / rows)
    return math.fsum(terms)


def score_quantiles(values):
    if not values:
        return None
    ordered = sorted(values)
    def q(value):
        at = (len(ordered) - 1) * value
        left = int(at)
        fraction = at - left
        return ordered[left] * (1 - fraction) + ordered[min(left + 1, len(ordered) - 1)] * fraction
    return dict(min=ordered[0], q25=q(.25), median=q(.5), q75=q(.75), max=ordered[-1])


def audit_scope(native_labels, scores, general_scores, positive_label, weights):
    require(len(native_labels) == len(scores) == len(general_scores)
            and positive_label in ('1', '3') and set(native_labels) <= set(CATEGORY), 'Audit scope alignment')
    require(set(weights) == set(CATEGORY) and all(type(v) in (int, float) and math.isfinite(v) and v > 0 for v in weights.values()),
            'Training-derived weight map required')
    require(all(type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 1 for v in (*scores, *general_scores)),
            'Invalid saved probability')
    targets = [v == positive_label for v in native_labels]
    positives, negatives = sum(targets), len(targets) - sum(targets)
    tp = sum(t and p > .5 for t, p in zip(targets, scores, strict=True))
    fp = sum(not t and p > .5 for t, p in zip(targets, scores, strict=True))
    fn, tn = positives - tp, negatives - fp
    losses = [-math.log(max(p if t else 1 - p, 1e-15)) for t, p in zip(targets, scores, strict=True)]
    weighted_sum = math.fsum(weights[c] * loss for c, loss in zip(native_labels, losses, strict=True))
    denominator = math.fsum(weights[c] for c in native_labels)
    per_class = []
    for label in CATEGORY:
        indices = [j for j, c in enumerate(native_labels) if c == label]
        if not indices:
            continue
        subtotal = math.fsum(weights[label] * losses[j] for j in indices)
        per_class.append(dict(native_class=label, rows=len(indices),
            mean_CE=math.fsum(losses[j] for j in indices) / len(indices),
            weighted_loss_sum=subtotal, weighted_loss_share=subtotal / weighted_sum if weighted_sum else None))
    ap, general_ap = average_precision_grouped(targets, scores), average_precision_grouped(targets, general_scores)
    return dict(rows=len(targets), positives=positives, negatives=negatives,
        prevalence=positives / len(targets) if targets else None, expert_AP=ap, general_rare_score_AP=general_ap,
        AP_delta=ap - general_ap if ap is not None and general_ap is not None else None,
        AP_undefined_reason='no_positive_support' if not positives else None,
        positive_score_quantiles=score_quantiles([p for t, p in zip(targets, scores, strict=True) if t]),
        negative_score_quantiles=score_quantiles([p for t, p in zip(targets, scores, strict=True) if not t]),
        operating_point=dict(threshold=.5, strict_greater=True, tp=tp, fp=fp, fn=fn, tn=tn,
            precision=tp / (tp + fp) if tp + fp else 0., recall=tp / positives if positives else None,
            f1=2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0., false_positive_rate=fp / negatives if negatives else None),
        natural_CE_without_L2=math.fsum(losses) / len(losses) if losses else None,
        weighted_CE_without_L2=weighted_sum / denominator if denominator else None,
        weighted_denominator=denominator, weighted_loss_by_native_class=per_class,
        weights_from_inner_train_only=True, no_operating_threshold_selected=True)


def same_audit_values(actual, expected):
    if type(actual) in (int, float) and type(expected) in (int, float):
        return math.isfinite(actual) and math.isfinite(expected) and math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12)
    if isinstance(actual, dict) and isinstance(expected, dict):
        return set(actual) == set(expected) and all(same_audit_values(actual[k], expected[k]) for k in actual)
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(same_audit_values(a, b) for a, b in zip(actual, expected, strict=True))
    return type(actual) is type(expected) and actual == expected


def validated_saved_score_fold(documents, fold):
    require(set(documents) == {'A02', *EXPERTS}, 'Missing saved score head')
    general = documents['A02']
    require(general['ids'] and len(set(general['ids'])) == len(general['ids'])
            and all(type(i) is str and i for i in general['ids']), 'Invalid/duplicate saved IDs')
    for role, value in documents.items():
        require(value['job'] == f'A-f{fold}-{role}' and value['fold'] == fold
                and value['scope'] == 'overlapping_inner_holdout_not_independent_acceptance'
                and all(value[k] == general[k] for k in ('ids', 'native_folds', 'native_truth'))
                and len(value['scores']) == len(value['ids']) == len(value['native_truth']) == len(value['native_folds'])
                and all(type(f) is int and f in (0, 1, 2) and f != fold for f in value['native_folds'])
                and set(value['native_truth']) <= set(CATEGORY), 'Saved inner identity/scope/fold mismatch')
        if role != 'A02':
            require(len(value['classifier_original_classes']) == 2
                    and set(value['classifier_original_classes']) == {'0', '1'}, 'Expert binary namespace mismatch')
    canonical = probability_rows(general['scores'], general['classes'], CATEGORY)
    original = general['classifier_original_classes']
    require(len(original) == len(set(original)) == 10 and set(original) == set(CATEGORY), 'Missing original class order')
    reordered = [[row[CATEGORY.index(c)] for c in original] for row in canonical]
    expert_scores = {role: [row[1] for row in probability_rows(documents[role]['scores'], documents[role]['classes'], ['0', '1'])]
                     for role in EXPERTS}
    replay = evaluate_specialist_fusion(general['native_truth'], reordered, original, expert_scores)
    replay.update(fold=fold, ordered_inner_ids_sha256=ids_sha(general['ids']))
    base = [original[max(range(10), key=row.__getitem__)] for row in reordered]
    return canonical, base, expert_scores, replay


def saved_score_fold_audit(documents, fold, historical_report):
    canonical, base, heads, replay = validated_saved_score_fold(documents, fold)
    stored = next(v for v in historical_report['folds'] if v['fold'] == fold)
    require(same_audit_values(replay, stored), 'Fixed P3/ablation replay differs from sealed run; stop audit')
    diagnostic = historical_report['job_diagnostics'][f'A-f{fold}-A02']
    support = {v['label']: v['support'] for v in diagnostic['training_metrics']['per_class']}
    require(set(support) == set(CATEGORY) and all(type(v) is int and v > 0 for v in support.values()), 'Missing training support evidence')
    native_training = [c for c in CATEGORY for _ in range(support[c])]
    weights = a02_weight_map(native_training)
    truth = documents['A02']['native_truth']
    experts = {}
    for role, definition in EXPERTS.items():
        positive, local = definition['positive'], {definition['positive'], *definition['negatives']}
        scopes = dict(full_inner=list(range(len(truth))),
            local_native_cohort=[j for j, c in enumerate(truth) if c in local],
            routed_by_general=[j for j, c in enumerate(base) if c in definition['negatives']],
            outside_local_cohort=[j for j, c in enumerate(truth) if c not in local])
        summaries = {}
        for name, indices in scopes.items():
            summaries[name] = audit_scope([truth[j] for j in indices], [heads[role][j] for j in indices],
                [canonical[j][CATEGORY.index(positive)] for j in indices], positive, weights)
        expected = historical_report['job_diagnostics'][f'A-f{fold}-{role}']
        observed = summaries['local_native_cohort']
        for field in ('natural_CE_without_L2', 'weighted_CE_without_L2', 'weighted_denominator', 'rows'):
            require(same_audit_values(observed[field], expected['losses']['inner'][field]), 'Stored local CE reconstruction mismatch')
        for field in ('tp', 'fp', 'fn', 'tn', 'precision', 'recall', 'f1', 'false_positive_rate'):
            require(same_audit_values(observed['operating_point'][field], expected['inner_metrics'][field]),
                    'Stored local operating point reconstruction mismatch')
        training_denominator = math.fsum(weights[c] * support[c] for c in local)
        require(same_audit_values(training_denominator, expected['losses']['training']['weighted_denominator']),
                'Training-derived absolute weights mismatch')
        experts[role] = dict(native_positive_class=positive, inner_train_positives=support[positive],
            scopes=summaries, positive_base_predictions=dict(Counter(base[j] for j, c in enumerate(truth) if c == positive)),
            local_training_recall=expected['training_metrics']['recall'],
            historical_train_inner_losses=expected['losses'],
            routed_head_operating_point_is_before_cross_expert_conflict=True,
            raw_score_scales_between_models_not_compared=True,
            AP_scope='Category rare binary ranking; not Urgency Oracle U0 AP')
    return dict(fold=fold, rows=len(truth), fixed_policy_replay_matches=True,
        ordered_inner_ids_sha256=ids_sha(documents['A02']['ids']), experts=experts)


def phase_a_score_audit(root, execution, run):
    configuration(root)
    folder, receipt = stage_paths(root, execution, 'phase-a-score-audit')
    require(not folder.parent.exists(), 'Fresh score-audit ID required; no overwrite/retry')
    inputs = PhaseAScoreInputs(root, run)
    reviews, all_ids, occurrences = [], set(), 0
    for fold in range(3):
        print('R7_SAVED_SCORE_AUDIT_FOLD', fold, 'NO_FIT', flush=True)
        documents = {role: inputs.json(f'jobs/A-f{fold}-{role}/scratch/inner-scores.json') for role in ('A02', *EXPERTS)}
        reviews.append(saved_score_fold_audit(documents, fold, inputs.report))
        all_ids.update(documents['A02']['ids'])
        occurrences += len(documents['A02']['ids'])
    snapshots = {}
    for name in MEASUREMENT_SOURCES:
        relative, pin = snapshot_source(root, name)
        inputs.pins[relative] = pin
        snapshots[name] = dict(path=relative, sha256=pin)
    report = dict(stage='9.7.R7.2.A.AUDIT', status='saved_score_audit_completed_no_policy_change', policy=SCORE_AUDIT_POLICY,
        acceptance_targets=TARGETS, parent_run=run, parent_manifest_sha256=SCORE_AUDIT_RUN_SHA,
        historical_runtime=SCORE_AUDIT_RUNTIME, historical_runtime_manifest_sha256=SCORE_AUDIT_RUNTIME_SHA,
        parent_JSON_verification=inputs.verification, historical_run_sources=inputs.runtime['source_snapshots'],
        source_snapshots=snapshots, folds=reviews, saved_score_documents=9,
        inner_occurrences=occurrences, distinct_inner_rows=len(all_ids), pooled_independent_metrics_allowed=False,
        group_uncertainty_reestimated=False, group_isolation_basis='previous sealed E1/C02 scope evidence, no new group CSV read',
        raw_IDs_exported=False, train_data_read=True, raw_training_CSV_read=False, saved_inner_scores_read=True,
        model_or_embedding_bytes_read=False,
        model_inference_calls=0, new_model_scores_generated=False, stored_policy_replay=True,
        threshold=.5, threshold_search=False, calibration_performed=False, primary_policy='P3_both',
        historical_screening_gate=inputs.report['proposed_gate'], original_run_mutated=False,
        training_authorization_created=False, remaining_approved_classifier_fits=0,
        warnings=['Descriptive correlated inner folds with very small rare supports; not independent acceptance.',
            'AP integrates ranking only; it does not select an alternative threshold or prove calibration would help.',
            'Routed head metrics precede cross-expert conflict handling; sealed P3 replay remains the actual fused decision.',
            'Low natural CE can hide rare errors; no label changes or human verification inferred.',
            'Historical model bytes were not re-read here; user previously verified83 artifacts.',
            'No automatic primary-policy change, Phase B, new fit budget or validation access.'])
    result = write_stage(root, execution, 'phase-a-score-audit', report, inputs.pins)
    result.update(saved_score_documents=9, model_or_embedding_bytes_read=False, threshold_search=False,
                  remaining_approved_classifier_fits=0)
    return result


def verify_phase_a_score_audit(root, execution):
    manifest, report = verify_stage(root, execution, 'phase-a-score-audit')
    require(report['parent_run'] == SCORE_AUDIT_RUN and report['parent_manifest_sha256'] == SCORE_AUDIT_RUN_SHA
            and report['historical_runtime_manifest_sha256'] == SCORE_AUDIT_RUNTIME_SHA,
            'Score audit parent identity changed')
    for name, pin in (('runs/' + SCORE_AUDIT_RUN + '/manifest.json', SCORE_AUDIT_RUN_SHA),
                     ('artifacts/praktikum09/endava-r7/' + SCORE_AUDIT_RUNTIME + '/phase-a-runtime/manifest.json', SCORE_AUDIT_RUNTIME_SHA)):
        require(manifest['input_sha256'][name] == pin, 'Score audit parent seal mismatch')
        read(root, name, pin)
    require(report['threshold'] == .5 and report['threshold_search'] is False
            and report['calibration_performed'] is False and report['primary_policy'] == 'P3_both'
            and report['remaining_approved_classifier_fits'] == 0 and report['training_authorization_created'] is False
            and report['original_run_mutated'] is False and report['raw_IDs_exported'] is False
            and report['train_data_read'] is True and report['raw_training_CSV_read'] is False
            and report['saved_inner_scores_read'] is True and report['model_or_embedding_bytes_read'] is False
            and report['model_inference_calls'] == 0 and report['new_model_scores_generated'] is False
            and report['stored_policy_replay'] is True and report['saved_score_documents'] == 9,
            'Score audit scope cannot change predictions, thresholds or authorizations')
    require(len(report['folds']) == 3 and {v['fold'] for v in report['folds']} == {0, 1, 2}
            and all(v['fixed_policy_replay_matches'] is True for v in report['folds'])
            and report['historical_screening_gate']['passes_proposed_screening_gate'] is False
            and report['pooled_independent_metrics_allowed'] is False, 'Score audit replay/fold scope mismatch')
    for fold in report['folds']:
        require(fold['rows'] > 0 and set(fold['experts']) == set(EXPERTS), 'Incomplete score-audit fold')
        for expert in fold['experts'].values():
            require(set(expert['scopes']) == {'full_inner', 'local_native_cohort', 'routed_by_general', 'outside_local_cohort'},
                    'Incomplete score-audit cohorts')
            require(expert['scopes']['full_inner']['rows'] == fold['rows'], 'Full-inner audit coverage mismatch')
            for scope in expert['scopes'].values():
                require(scope['operating_point']['threshold'] == .5 and scope['operating_point']['strict_greater'] is True
                        and scope['no_operating_threshold_selected'] is True
                        and scope['rows'] == scope['positives'] + scope['negatives'], 'Score audit operating point changed')
                for ap in (scope['expert_AP'], scope['general_rare_score_AP']):
                    require(ap is None or type(ap) in (int, float) and math.isfinite(ap) and 0 <= ap <= 1, 'Invalid audit AP')
    for sources in (report['source_snapshots'], report['historical_run_sources']):
        require(set(sources) == set(MEASUREMENT_SOURCES), 'Score audit source closure incomplete')
        for entry in sources.values():
            require(manifest['input_sha256'][entry['path']] == entry['sha256'], 'Score audit source snapshot linkage')
            read(root, entry['path'], entry['sha256'])
    return report


def urgency_runtime_context(payload):
    """Только существующие runtime inputs; native labels и workflow сюда не проходят."""
    require(type(payload) is dict and set(payload) == {'subject', 'text'}, 'Urgency context accepts subject/text only')
    return urgency_context_features(payload['subject'], payload['text'])


def urgency_training_weights(support):
    require(set(support) == set(URGENCY_LABELS) and all(type(n) is int and n > 0 for n in support.values()),
            'Urgency inner train must contain all three native classes')
    n = sum(support.values())
    raw = {label: (n / (3 * support[label])) ** .75 for label in URGENCY_LABELS}
    scale = math.fsum(raw[label] * support[label] for label in URGENCY_LABELS) / n
    return {label: raw[label] / scale for label in URGENCY_LABELS}


def urgency_partition_indices(rows, folds, outer_fold):
    """Новый research inner split внутри frozen outer train; без перебора seed/метрик."""
    require(type(outer_fold) is int and outer_fold in (0, 1, 2), 'Invalid Urgency outer fold')
    validate_rows(rows, folds)
    eligible = [i for i, (row, assignment) in enumerate(zip(rows, folds, strict=True))
                if row['ticket_type'] == '0' and int(assignment['fold']) != outer_fold]
    groups = {folds[i]['group'] for i in eligible}
    require(len(groups) >= 5, 'Too few Urgency groups; no resampling allowed')
    def rank(group):
        return (sha(encode([URGENCY_SPLIT_RULE['version'], URGENCY_SPLIT_RULE['seed'], outer_fold, group])), group)
    inner_groups = set(sorted(groups, key=rank)[:(len(groups) + 4) // 5])
    training = [i for i in eligible if folds[i]['group'] not in inner_groups]
    inner = [i for i in eligible if folds[i]['group'] in inner_groups]
    require(training and inner and not {folds[i]['group'] for i in training} & inner_groups,
            'Urgency inner group overlap')
    for indices in (training, inner):
        require({rows[i]['urgency'] for i in indices} == set(URGENCY_LABELS),
                'Missing Urgency class after fixed split; stop without resampling')
    return training, inner


def urgency_scope_summary(rows, folds, indices):
    require(indices and len(set(indices)) == len(indices), 'Empty/repeated Urgency membership')
    require(all(rows[i]['ticket_type'] == '0' for i in indices), 'Non-Oracle row in Urgency scope')
    support = Counter(rows[i]['urgency'] for i in indices)
    require(set(support) == set(URGENCY_LABELS), 'Missing native Urgency support')
    return dict(rows=len(indices), groups=len({folds[i]['group'] for i in indices}),
        support=dict(sorted(support.items())),
        groups_by_class={label: len({folds[i]['group'] for i in indices if rows[i]['urgency'] == label})
                         for label in URGENCY_LABELS},
        ordered_ids_sha256=ids_sha([rows[i]['id'] for i in indices]),
        sorted_groups_sha256=ids_sha(sorted({folds[i]['group'] for i in indices})),
        membership_sha256=sha(encode([[rows[i]['id'], folds[i]['fold'], folds[i]['group'], rows[i]['urgency']]
                                     for i in indices])),
        category_excluded_rows_retained=sum(rows[i]['category'] not in CATEGORY for i in indices))


def urgency_field_audit(rows, indices):
    """Описательная статистика на train-only inner scopes; сырые строки не экспортируются."""
    def summarize(values):
        values = sorted(values)
        def quantile(q):
            position = (len(values) - 1) * q
            lower = math.floor(position)
            return values[lower] + (values[math.ceil(position)] - values[lower]) * (position - lower)
        return dict(n=len(values), p10=quantile(.1), median=quantile(.5), p90=quantile(.9))
    grouped = {label: [] for label in URGENCY_LABELS}
    for i in indices:
        row = rows[i]
        grouped[row['urgency']].append(urgency_runtime_context(dict(subject=row['subject'], text=row['text'])))
    result = {}
    for label, vectors in grouped.items():
        require(vectors, 'Empty Urgency context cohort')
        result[label] = dict(rows=len(vectors), features={
            name: summarize([v[j] for v in vectors]) for j, name in enumerate(URGENCY_CONTEXT)},
            empty_subject_rows=sum(v[2] == 1 for v in vectors),
            subject_in_body_rows=sum(v[3] == 1 for v in vectors),
            forwarded_marker_rows=sum(v[4] == 1 for v in vectors))
    return result


def urgency_readiness_plan(rows, folds):
    groups = validate_rows(rows, folds)
    oracle = [i for i, row in enumerate(rows) if row['ticket_type'] == '0']
    plans = []
    for outer_fold in range(3):
        training, inner = urgency_partition_indices(rows, folds, outer_fold)
        a, b = (urgency_scope_summary(rows, folds, ids) for ids in (training, inner))
        weights = urgency_training_weights(a['support'])
        plans.append(dict(outer_fold=outer_fold, training=a, inner=b,
            eligible_outer_train_rows=a['rows'] + b['rows'], eligible_outer_train_groups=a['groups'] + b['groups'],
            excluded_outer_rows=sum(folds[i]['fold'] == str(outer_fold) for i in oracle),
            group_overlap=0, outer_rows_in_inner_scopes=0,
            W03_weights=weights, weight_alpha=.75, class_weight=None,
            weights_derived_from='this_inner_train_native_Urgency_support_only',
            same_absolute_weights_for_inner_loss=True, weights_derived_from_inner_holdout_labels=False,
            field_diagnostics=dict(training=urgency_field_audit(rows, training), inner=urgency_field_audit(rows, inner))))
    return dict(rule=dict(URGENCY_SPLIT_RULE), frozen_rows=len(rows), frozen_groups=len(groups),
        oracle_rows=len(oracle), oracle_support=dict(sorted(Counter(rows[i]['urgency'] for i in oracle).items())),
        non_oracle_rows_excluded=len(rows) - len(oracle),
        category_excluded_rows_retained=sum(rows[i]['category'] not in CATEGORY for i in oracle),
        source_labels_groups_folds_splits_modified=False, raw_IDs_or_text_exported=False,
        independent_OOF=False, pooled_inner_metrics_allowed=False,
        split_support_failure_does_not_authorize_new_seed=True, folds=plans)


def urgency_availability_contract():
    return dict(runtime_input_fields=['subject', 'text'], learned_context_transform=False,
        context_feature_order=list(URGENCY_CONTEXT), output_dtype='float64_at_future_matrix_boundary',
        current_preparation_computes='six unscaled statistics only; no model matrix or score',
        raw_schema_mapping=dict(subject='source title', text='source body'), schema_mapping_is_not_chronology=True,
        prediction_time_computability_from_payload=True, native_label_semantics='not_verified',
        historical_creation_time_text_snapshot='not_verified', workflow_field_chronology='not_verified',
        workflow_features_allowed=False, forwarded_marker_is_unvalidated_heuristic=True,
        quoted_fraction_denominator='all body splitlines, including blank lines; minimum denominator 1',
        diagnostic_quantiles='linear interpolation at (n - 1) * q',
        forbidden_runtime_fields=['id', 'category', 'ticket_type', 'urgency', 'impact',
                                  'sub_category1', 'sub_category2', 'business_service', 'fold', 'group'],
        target_columns_used_for='eligibility/support/diagnostics only, never model input',
        absence_of_markers_proves_no_leakage=False, accuracy_or_causal_gain_inferred=False,
        operational_availability_verified=False,
        context_scaling='not_sealed; fixed transformation/scale must be specified before a measurement package',
        predicted_category_or_chain_features_in_this_candidate=False,
        global_historical_OOF_stack_reuse_allowed=False, cross_fitted_upstream_budget_allocated=0)


def urgency_feature_provenance():
    return dict(Category_C02_objects_reusable=False, inherited_Category_A02_classifier_parameters=False,
        new_own_inner_train_feature_fits_required=3,
        control_and_context_share_the_same_future_fitted_text_features=True,
        vocabulary_IDF_fit_scope='own_Oracle_Urgency_inner_train_only',
        frozen_S02_cache='historical reference only; no cache bytes/rows read in this preparation',
        fit_context_scaler_on_inner_holdout_allowed=False, historical_OOF_used_as_runtime_feature=False,
        E2E_type_gate_and_all_type_evaluation_membership='not_sealed_no_E2E_measurement_in_this_stage')


def urgency_readiness_parents(root, parent):
    require(parent == URGENCY_AUDIT_PARENT, 'Urgency preparation requires the completed saved-score audit')
    audit = verify_phase_a_score_audit(root, parent)
    require(audit['policy'] == SCORE_AUDIT_POLICY and audit['remaining_approved_classifier_fits'] == 0,
            'Urgency accounting requires 396 completed fits and no remaining Category budget')
    pins = {CONFIG: CONFIG_SHA}
    for execution, stage, expected in ((parent, 'phase-a-score-audit', URGENCY_AUDIT_SHA),
            (URGENCY_PACKAGE_PARENT, 'phase-a-package', URGENCY_PACKAGE_SHA)):
        folder, receipt = stage_paths(root, execution, stage)
        manifest_path = (folder / 'manifest.json').relative_to(root).as_posix()
        require(sha(read(root, manifest_path)) == expected, 'Urgency parent manifest differs from reviewed evidence')
        for path in (folder / 'manifest.json', folder / 'report.json', receipt):
            name = path.relative_to(root).as_posix()
            pins[name] = sha(read(root, name))
    package = verify_stage(root, URGENCY_PACKAGE_PARENT, 'phase-a-package')[1]
    require(package['urgency_design']['proposed_inner_cost'] == dict(matched_controls=3, context_candidates=3,
            classifier_fits=6, feature_fits=3, encoder_fits=0, allocated_fits=0, approved=False,
            nested_reserve_consumed=0, outer_refits_not_in_six=True), 'Urgency proposal budget drift')
    c, _ = configuration(root)
    descriptor = next(v for v in c['sources'] if v['id'] == 'history-3')
    name = descriptor['run'] + '/manifest.json'
    raw = read(root, name, descriptor['manifest_sha256'])
    pins[name] = sha(raw)
    member = 'candidates/R4-EU04/candidate.json'
    name = descriptor['run'] + '/' + member
    raw = read(root, name, decode(raw)['files'][member])
    pins[name] = sha(raw)
    candidate = decode(raw)
    require(candidate['id'] == 'R4-EU04' and candidate['spec'] == dict(encoder='S02', model='M00', multiplier=1.,
        norm='N00', reg='R00', representation='J02', sparse_anchor='EU-F05-W03-R00-M00-N00', task='EU', weight='W03'),
        'Urgency historical reference spec changed')
    require(package['urgency_design']['best_macro_reference']['id'] == candidate['id'], 'Urgency reference linkage drift')
    return dict(id=candidate['id'], spec=candidate['spec'],
                historical_metrics=package['urgency_design']['best_macro_reference']), pins


def urgency_readiness_contract(report):
    require(report['policy'] == SCORE_AUDIT_POLICY and report['training_ready'] is False
            and report['measurement_package_ready'] is False and report['allocated_fits'] == 0
            and report['training_authorization_created'] is False and report['feature_objects_loaded'] == 0
            and report['model_or_embedding_bytes_read'] is False and report['prediction_artifacts_read'] is False
            and report['train_data_read'] is True and report['threshold_search'] is False,
            'Urgency readiness cannot authorize ML execution or change acceptance')
    require(report['field_availability'] == urgency_availability_contract(), 'Urgency field availability drift')
    require(report['feature_provenance'] == urgency_feature_provenance(), 'Urgency feature provenance drift')
    require(report['proposed_cost'] == dict(classifier_fits=6, feature_fits=3, encoder_forwards=0,
            calibration_fits=0, allocated_fits=0, nested_reserve_consumed=0, outer_refits_included=False),
            'Urgency proposed/allocated costs changed')
    plan = report['scope_plan']
    require(plan['rule'] == URGENCY_SPLIT_RULE and plan['frozen_rows'] == 33995 and plan['frozen_groups'] == 32443
            and plan['oracle_rows'] == 9713 and plan['oracle_support'] == {'0': 1171, '1': 4744, '2': 3798}
            and plan['non_oracle_rows_excluded'] == 24282 and plan['source_labels_groups_folds_splits_modified'] is False
            and plan['raw_IDs_or_text_exported'] is False and plan['independent_OOF'] is False
            and plan['pooled_inner_metrics_allowed'] is False
            and plan['split_support_failure_does_not_authorize_new_seed'] is True, 'Urgency frozen population/scope changed')
    require(len(plan['folds']) == 3 and [v['outer_fold'] for v in plan['folds']] == [0, 1, 2], 'Urgency folds incomplete')
    for fold in plan['folds']:
        require(fold['group_overlap'] == fold['outer_rows_in_inner_scopes'] == 0
                and fold['weight_alpha'] == .75 and fold['class_weight'] is None
                and fold['weights_derived_from'] == 'this_inner_train_native_Urgency_support_only'
                and fold['same_absolute_weights_for_inner_loss'] is True and fold['weights_derived_from_inner_holdout_labels'] is False,
                'Urgency scope isolation or weight provenance drift')
        require(fold['W03_weights'] == urgency_training_weights(fold['training']['support']), 'Urgency W03 weights changed')
        require(fold['training']['rows'] + fold['inner']['rows'] == fold['eligible_outer_train_rows']
                and fold['eligible_outer_train_rows'] + fold['excluded_outer_rows'] == 9713
                and fold['training']['groups'] + fold['inner']['groups'] == fold['eligible_outer_train_groups']
                and fold['inner']['groups'] == (fold['eligible_outer_train_groups'] + 4) // 5,
                'Urgency partition coverage changed')
        for role in ('training', 'inner'):
            scope = fold[role]
            require(scope['rows'] == sum(scope['support'].values()) and 0 < scope['groups'] <= scope['rows']
                    and set(scope['support']) == set(scope['groups_by_class']) == set(URGENCY_LABELS)
                    and all(0 < scope['groups_by_class'][label] <= min(scope['groups'], scope['support'][label])
                            for label in URGENCY_LABELS), 'Urgency support/group counts invalid')
            require(all(re.fullmatch('[0-9a-f]{64}', scope[key]) for key in
                    ('ordered_ids_sha256', 'sorted_groups_sha256', 'membership_sha256')), 'Urgency membership pin invalid')
            for label in URGENCY_LABELS:
                audit = fold['field_diagnostics'][role][label]
                require(audit['rows'] == scope['support'][label] and set(audit['features']) == set(URGENCY_CONTEXT),
                        'Urgency context cohort mismatch')
                for value in audit['features'].values():
                    require(value['n'] == audit['rows'] and all(type(value[k]) in (int, float)
                            and math.isfinite(value[k]) and value[k] >= 0 for k in ('p10', 'median', 'p90'))
                            and value['p10'] <= value['median'] <= value['p90'], 'Invalid Urgency context statistic')
                require(all(type(audit[key]) is int and 0 <= audit[key] <= audit['rows'] for key in
                        ('empty_subject_rows', 'subject_in_body_rows', 'forwarded_marker_rows')),
                        'Invalid Urgency context flag count')


def urgency_readiness(root, execution, parent):
    folder, receipt = stage_paths(root, execution, 'urgency-readiness')
    require(not folder.parent.exists() and execution != parent, 'Fresh Urgency readiness ID required; no overwrite/retry')
    reference, pins = urgency_readiness_parents(root, parent)
    rows, folds, frozen_pins = frozen_rows(root)
    pins.update(frozen_pins)
    snapshots = {}
    for name in (*MEASUREMENT_SOURCES, 'src/ml/optimization.py', 'src/ml/classifiers.py',
                 'src/ml/endava_data.py', 'src/text.py'):
        relative, pin = snapshot_source(root, name)
        snapshots[name] = dict(path=relative, sha256=pin)
        pins[relative] = pin
    report = dict(stage='9.7.R7.3.PREP', status='urgency_scopes_and_fields_prepared_with_gaps',
        policy=SCORE_AUDIT_POLICY, acceptance_targets=TARGETS, parent=parent,
        parent_manifest_sha256=URGENCY_AUDIT_SHA, historical_proposal_manifest_sha256=URGENCY_PACKAGE_SHA,
        source_snapshots=snapshots, reference=reference, scope_plan=urgency_readiness_plan(rows, folds),
        field_availability=urgency_availability_contract(),
        proposed_cost=dict(classifier_fits=6, feature_fits=3, encoder_forwards=0, calibration_fits=0,
            allocated_fits=0, nested_reserve_consumed=0, outer_refits_included=False),
        feature_provenance=urgency_feature_provenance(),
        training_ready=False, measurement_package_ready=False, allocated_fits=0, training_authorization_created=False,
        feature_objects_loaded=0, model_or_embedding_bytes_read=False, prediction_artifacts_read=False,
        train_data_read=True, threshold_search=False, Polaris_F1_F3_preserved=True,
        pending=['Seal the complete matched feature recipe, S02 provenance and context scaling before measurement.',
                 'Native semantics and historical text/workflow chronology remain unverified; no operational claim.',
                 'Specify paired inner screening, all-type E2E membership and fixed type-gate provenance before any fit budget decision.',
                 'No reuse of Category A9 authorization, no Phase B, nested verification, freeze, validation or final access.'])
    urgency_readiness_contract(report)
    return write_stage(root, execution, 'urgency-readiness', report, pins)


def verify_urgency_readiness(root, execution):
    manifest, report = verify_stage(root, execution, 'urgency-readiness')
    urgency_readiness_contract(report)
    require(report['parent'] == URGENCY_AUDIT_PARENT and report['parent_manifest_sha256'] == URGENCY_AUDIT_SHA
            and report['historical_proposal_manifest_sha256'] == URGENCY_PACKAGE_SHA, 'Urgency parent linkage changed')
    reference, parent_pins = urgency_readiness_parents(root, report['parent'])
    require(report['reference'] == reference, 'Urgency historical reference changed')
    for name, pin in parent_pins.items():
        require(manifest['input_sha256'][name] == pin, 'Urgency pinned parent linkage drift')
    for name, pin in FROZEN.items():
        require(manifest['input_sha256'][name] == pin, 'Urgency frozen input pin changed')
    require(set(report['source_snapshots']) == set((*MEASUREMENT_SOURCES, 'src/ml/optimization.py',
            'src/ml/classifiers.py', 'src/ml/endava_data.py', 'src/text.py')), 'Urgency source closure incomplete')
    for entry in report['source_snapshots'].values():
        require(manifest['input_sha256'][entry['path']] == entry['sha256'], 'Urgency source snapshot linkage drift')
        read(root, entry['path'], entry['sha256'])
    return report


def urgency_measurement_recipe():
    return dict(version='r7-urgency-matched-context/1.0.0', candidate_order=list(URGENCY_CANDIDATES),
        reference='R4-EU04', native_classes=list(URGENCY_LABELS),
        sparse=dict(input_fields=['subject', 'text'], input='combine_text, single space, strip; N00',
            vectorizer='CountVectorizer', ngram_range=[1, 2], min_df=2, max_features=60000,
            binary=False, analyzer='word', lowercase=True, token_pattern=r'(?u)\b\w\w+\b',
            strip_accents=None, stop_words=None, vocabulary=None, normalization='row L2', dtype='float64',
            fit_scope='own Oracle Urgency inner train only', Category_C02_reuse=False),
        semantic=dict(encoder='S02', representation='J02', dimensions=768, dtype='float32',
            multiplier=1., signed_values_allowed=True, zero_or_unit_L2_tolerance=2e-5,
            new_encoder_forwards=0, supervised_D01_cache_reuse=False),
        context=dict(order=list(URGENCY_CONTEXT), log_divisors=[math.log1p(256), math.log1p(4096), 1., 1., 1., 1.],
            scaling='fixed divisors, then row L2, then multiplier', multiplier=.25, clipping=False,
            scaler_fits=0, selected_by_threshold_or_scale_search=False),
        fusion=dict(control=['sparse', 'semantic'], challenger=['sparse', 'semantic', 'context'],
            output='CSR float64', global_renormalization=False, existing_blocks_rescaled=False,
            same_fitted_sparse_object_for_control_and_challenger=True, new_feature_fit_objects=3,
            context_and_block_scaling_effects_separately_identified=False),
        classifier=dict(kind='LogisticRegression', parameters=dict(C=1., solver='lbfgs', max_iter=500,
            tol=.0001, fit_intercept=True, class_weight=None, random_state=42, warm_start=False, l1_ratio=0.),
            sample_weight='W03 from the exact own inner train, mean1; same map for inner CE',
            penalty_argument='omitted as in the historical factory; sklearn1.9.1 pinned',
            Category_A02_C3_or_rare_factors_inherited=False, oversampling=False),
        screening=dict(status='proposed_research_screening_not_acceptance', primary='R7-U01-CONTEXT',
            paired_on_same_scopes=True, macro_positive_folds_at_least=2, mean_macro_delta_gt=0.,
            mean_oracle_U0_AP_delta_gt=0., each_fold_U0_FN_increase_allowed=0,
            each_fold_U0_FP_increase_allowed=0, threshold_search=False, ablation_selection=False,
            automatic_promotion=False, E2E_acceptance_inferred=False),
        diagnostics=dict(training_and_inner=['natural CE without L2', 'weighted CE without L2',
            'Macro/weighted F1', 'per-class support/precision/recall/F1/FPR/confusion', 'U0 AP and TP/FP/FN'],
            weight_source='own inner train only', probability_floor=1e-15, per_epoch_curves=False,
            final_gap_required=True, overfit_absence_claim_allowed=False,
            inner_fold_pooling_as_independent_OOF_allowed=False, FN_FP_business_costs='not_assigned'),
        proposed_cost=dict(classifier_fits=6, feature_fits=3, calibration_fits=0, encoder_forwards=0,
            context_scaler_fits=0, allocated_fits=0, nested_reserve_consumed=0),
        inner_E2E=dict(status='not_measurable_under_6_plus_3_budget',
            historical_gate='ET-F03-W04-R00-M01-N00', global_historical_OOF_inner_reuse_allowed=False,
            true_type_as_runtime_gate_allowed=False, E2E_metrics_in_Oracle_screening=None,
            matched_all_type_gate_required=True, upstream_proposal_only=dict(classifier_fits=3, feature_fits=3,
                allocated_fits=0, nested_reserve_consumed=0),
            outer_refits_and_outer_gate_review_are_separate=True),
        resources_proposal=dict(threads=1, timeout_seconds_per_fit=180, sampled_tree_RSS_bytes=2 * 1024**3,
            actual_worker_handshake_required=True, automatic_retry=False),
        native_semantics_verified=False, historical_text_chronology_verified=False,
        formal_freeze_authorized=False, validation_read=False, final_test_read=False)


def urgency_scaled_context(payload):
    raw = urgency_runtime_context(payload)
    spec = urgency_measurement_recipe()['context']
    scaled = [v / divisor for v, divisor in zip(raw, spec['log_divisors'], strict=True)]
    norm = math.sqrt(math.fsum(v * v for v in scaled))
    return [v / norm * spec['multiplier'] if norm else 0. for v in scaled]


def urgency_score_diagnostics(truth, probabilities, training_support, *, task_id, comparison_key, split_scope):
    require(task_id in URGENCY_CANDIDATES and re.fullmatch('[0-9a-f]{64}', comparison_key) is not None
            and split_scope in ('training', 'inner'), 'Urgency diagnostic task/scope linkage required')
    require(truth and len(truth) == len(probabilities) and set(truth) == set(URGENCY_LABELS),
            'Urgency diagnostic needs all native classes and aligned rows')
    weights = urgency_training_weights(training_support)
    if split_scope == 'training':
        require(dict(Counter(truth)) == training_support, 'Urgency training support mismatch')
    scores = probability_rows(probabilities, list(URGENCY_LABELS), list(URGENCY_LABELS))
    predictions = [URGENCY_LABELS[max(range(3), key=row.__getitem__)] for row in scores]
    confusion = [[sum(a == c and b == d for a, b in zip(truth, predictions, strict=True))
                  for d in URGENCY_LABELS] for c in URGENCY_LABELS]
    metrics = []
    for j, label in enumerate(URGENCY_LABELS):
        tp = confusion[j][j]
        fn = sum(confusion[j]) - tp
        fp = sum(row[j] for row in confusion) - tp
        tn = len(truth) - tp - fn - fp
        metrics.append(dict(label=label, support=tp + fn, tp=tp, fn=fn, fp=fp, tn=tn,
            precision=tp / (tp + fp) if tp + fp else 0., recall=tp / (tp + fn),
            f1=2 * tp / (2 * tp + fn + fp) if 2 * tp + fn + fp else 0., false_positive_rate=fp / (fp + tn)))
    losses = [-math.log(max(score[URGENCY_LABELS.index(label)], 1e-15))
              for label, score in zip(truth, scores, strict=True)]
    sample_weights = [weights[label] for label in truth]
    denominator = math.fsum(sample_weights)
    return dict(metrics=dict(n=len(truth), labels=list(URGENCY_LABELS), confusion_matrix=confusion,
            macro=math.fsum(v['f1'] for v in metrics) / 3,
            weighted=math.fsum(v['f1'] * v['support'] for v in metrics) / len(truth), per_class=metrics,
            oracle_U0_AP=average_precision_grouped([v == '0' for v in truth], [row[0] for row in scores]),
            E2E_metrics=None, scope='Oracle three-class train-only'),
        loss=dict(rows=len(truth), labels=list(URGENCY_LABELS), natural_CE_without_L2=math.fsum(losses) / len(truth),
            weighted_CE_without_L2=math.fsum(w * loss for w, loss in zip(sample_weights, losses, strict=True)) / denominator,
            natural_denominator=len(truth), weighted_denominator=denominator, probability_floor=1e-15,
            true_probabilities_below_floor=sum(row[URGENCY_LABELS.index(label)] < 1e-15
                for label, row in zip(truth, scores, strict=True)), task_id=task_id,
            comparison_key=comparison_key, split_scope=split_scope,
            weights_derived_from_evaluation_labels=False, L2_included=False))


def urgency_all_type_scopes(rows, folds, readiness):
    require(len(rows) == readiness['scope_plan']['frozen_rows'], 'Urgency all-type population drift')
    result = []
    for old in readiness['scope_plan']['folds']:
        fold = old['outer_fold']
        training, inner = urgency_partition_indices(rows, folds, fold)
        for role, indices in (('training', training), ('inner', inner)):
            require(urgency_scope_summary(rows, folds, indices) == old[role], 'Urgency Oracle membership replay mismatch')
        def rank(group):
            return (sha(encode([URGENCY_SPLIT_RULE['version'], URGENCY_SPLIT_RULE['seed'], fold, group])), group)
        boundary = max(rank(folds[i]['group']) for i in inner)
        eligible = [i for i, value in enumerate(folds) if value['fold'] != str(fold)]
        all_inner = [i for i in eligible if rank(folds[i]['group']) <= boundary]
        all_training = [i for i in eligible if rank(folds[i]['group']) > boundary]
        require([i for i in all_inner if rows[i]['ticket_type'] == '0'] == inner
                and [i for i in all_training if rows[i]['ticket_type'] == '0'] == training,
                'Oracle membership changed while extending to all ticket types')
        train_groups, inner_groups = ({folds[i]['group'] for i in ids} for ids in (all_training, all_inner))
        require(not train_groups & inner_groups, 'All-type gate group leakage')
        def summary(indices):
            counts = Counter(rows[i]['ticket_type'] for i in indices)
            require(set(counts) == {'0', '1'}, 'Missing type in all-type inner scope')
            return dict(rows=len(indices), groups=len({folds[i]['group'] for i in indices}), type_support=dict(counts),
                ordered_ids_sha256=ids_sha([rows[i]['id'] for i in indices]),
                membership_sha256=sha(encode([[rows[i]['id'], folds[i]['fold'], folds[i]['group'],
                    rows[i]['ticket_type'], rows[i]['urgency']] for i in indices])))
        result.append(dict(outer_fold=fold, training=summary(all_training), inner=summary(all_inner),
            Oracle_membership_matches_readiness=True, group_overlap=0, outer_rows_in_scopes=0,
            rule='extend the fixed Oracle hash-rank boundary to every outer-train group; no label-based reassignment',
            existing_type_predictions_reused=False, E2E_metrics_measured=False))
    return result


def urgency_historical_code(root, name, pin):
    """Читаются только pinned source bytes; импорт, восстановление и execution запрещены."""
    require(name in URGENCY_HISTORY_SOURCES, 'Unlisted Urgency historical source')
    return archived_source(root, name, pin)


def urgency_recipe_evidence(root):
    c, _ = configuration(root)
    pins = {CONFIG: CONFIG_SHA}
    def historical(run):
        matches = [v for v in c['sources'] if v['run'] == run]
        require(len(matches) == 1, 'Missing/ambiguous Urgency recipe source: ' + run)
        descriptor = matches[0]
        base = descriptor['run']
        raw = read(root, base + '/manifest.json', descriptor['manifest_sha256'])
        pins[base + '/manifest.json'] = sha(raw)
        manifest = decode(raw)
        def member(name):
            require(name.endswith('.json') and name in manifest['files'],
                    'Unlisted Urgency recipe metadata: ' + base + '/' + name)
            raw = read(root, base + '/' + name, manifest['files'][name])
            pins[base + '/' + name] = sha(raw)
            return decode(raw)
        return descriptor, manifest, member
    cache, cache_manifest, cache_json = historical(URGENCY_CACHE_RUN)
    r4, _, r4_json = historical(URGENCY_REFERENCE_RUN)
    cache_meta, r4_meta = cache_json('metadata.json'), r4_json('metadata.json')
    require(r4_meta['cache_run'] == cache['run'] and r4_meta['cache_manifest_sha256'] == cache['manifest_sha256']
            and cache_meta['rows'] == 33995 and cache_meta['new_cv_fits'] == 0
            and r4_meta['new_encoder_extractions'] == 0, 'R4/frozen cache metadata provenance mismatch')
    for meta in (cache_meta, r4_meta):
        require(meta['train_sha256'] == FROZEN[TRAIN] and meta['fold_sha256'] == FROZEN[FOLDS]
                and meta['validation_read'] is meta['final_test_read'] is meta['deployable'] is False,
                'Urgency cache/reference scope mismatch')
    snapshot_name = 'runs/p097r3-models/S02/snapshot.json'
    raw = read(root, snapshot_name, cache_meta['encoders']['S02']['snapshot_sha256'])
    pins[snapshot_name] = sha(raw)
    snapshot = decode(raw)
    require(snapshot['model'] == dict(repo='BAAI/bge-small-en-v1.5', revision='5c38ec7c405ec4b44b94cc5a9bb96e735b38267a',
        limit=512, pooling='cls', layers=12), 'Frozen S02 identity mismatch')
    historical_sources = {}
    for name in URGENCY_HISTORY_SOURCES:
        pin = (r4_meta if name.endswith('research_r4.py') else cache_meta)['source_sha256'][name]
        raw = urgency_historical_code(root, name, pin)
        relative = 'artifacts/praktikum09/source-snapshots/' + pin + '/' + name
        if safe_path(root, relative).exists():
            read(root, relative, pin)
        else:
            write_new(safe_path(root, relative), raw)
        pins[relative] = pin
        historical_sources[name] = dict(path=relative, sha256=pin)
    gate, gate_manifest, gate_json = historical(URGENCY_GATE_RUN)
    gate_row = gate_json('candidates/ET-F03-W04-R00-M01-N00/candidate.json')
    require(gate_row['spec'] == dict(feature='F03', model='M01', norm='N00', reg='R00', task='ET', weight='W04')
            and gate_row['status'] == 'completed', 'Historical type gate identity drift')
    return dict(S02=dict(model=snapshot['model'], snapshot_sha256=pins[snapshot_name],
            cache_manifest_sha256=cache['manifest_sha256'], cache_array_sha256=cache_manifest['files']['S02-J02.npy'],
            cache_ids_sha256=cache_manifest['files']['ids.json'], shape=[33995, 768],
            row_order_basis='historical E1 verified ordering; current cache/IDs bytes not read',
            label_training_in_extractor=False, source_basis='pinned eval/requires_grad(False) encoder source',
            pretraining_corpus_leakage_audited=False, binary_integrity_rechecked=False),
        historical_sources=historical_sources,
        type_gate=dict(id=gate_row['id'], run=gate['run'], candidate_sha256=gate_manifest['files'][
            'candidates/ET-F03-W04-R00-M01-N00/candidate.json'], fingerprint=gate_row['fingerprint'],
            inner_reuse_allowed=False, global_OOF_proves_own_inner_training_ancestry=False,
            reason='native-fold OOF is not an own-inner gate and can include the current outer fold in upstream training',
            future_outer_use_requires_complete_matching_ancestry=True, adaptive_historical_selection=True)), pins


def urgency_measurement_jobs(readiness):
    recipe_pin = sha(encode(urgency_measurement_recipe()))
    jobs = []
    for scope in readiness['scope_plan']['folds']:
        fold = scope['outer_fold']
        for name in URGENCY_CANDIDATES:
            job = dict(id=f'U-f{fold}-{name}', outer_fold=fold, candidate=name,
                training_membership_sha256=scope['training']['membership_sha256'],
                inner_membership_sha256=scope['inner']['membership_sha256'], W03_weights=scope['W03_weights'],
                shared_future_sparse_fit=f'U-f{fold}-features', feature_specification_sha256=recipe_pin, allocated_fits=0)
            job['loss_comparison_key'] = sha(encode(job))
            jobs.append(job)
    return jobs


def urgency_measurement_contract(report, readiness):
    require(report['policy'] == SCORE_AUDIT_POLICY and report['recipe'] == urgency_measurement_recipe()
            and report['training_ready'] is False and report['allocated_fits'] == 0
            and report['training_authorization_created'] is False and report['ML_execution_runtime_implemented'] is False
            and report['model_or_embedding_bytes_read'] is False and report['prediction_artifacts_read'] is False
            and report['train_data_read'] is True and report['raw_IDs_or_text_exported'] is False
            and report['threshold_search'] is False, 'Urgency measurement cannot authorize training or access closed scopes')
    require(len(report['all_type_scopes']) == 3 and [v['outer_fold'] for v in report['all_type_scopes']] == [0, 1, 2],
            'Urgency all-type scope coverage mismatch')
    for full, oracle in zip(report['all_type_scopes'], readiness['scope_plan']['folds'], strict=True):
        require(full['Oracle_membership_matches_readiness'] is True and full['group_overlap'] == full['outer_rows_in_scopes'] == 0
                and full['existing_type_predictions_reused'] is full['E2E_metrics_measured'] is False,
                'Urgency all-type isolation/measurement scope drift')
        for role in ('training', 'inner'):
            part = full[role]
            require(set(part['type_support']) == {'0', '1'} and part['rows'] == sum(part['type_support'].values())
                    and part['type_support']['0'] == oracle[role]['rows'] and part['type_support']['1'] > 0
                    and 0 < part['groups'] <= part['rows']
                    and all(re.fullmatch('[0-9a-f]{64}', part[k]) for k in ('ordered_ids_sha256', 'membership_sha256')),
                    'Urgency all-type membership linkage mismatch')
    require(report['evidence']['type_gate']['inner_reuse_allowed'] is False
            and report['evidence']['S02']['binary_integrity_rechecked'] is False
            and report['evidence']['S02']['pretraining_corpus_leakage_audited'] is False,
            'Urgency evidence cannot claim a new binary/pretraining/inner-gate verification')
    require(len(report['jobs']) == 6 and report['jobs'] == urgency_measurement_jobs(readiness),
            'Urgency six-job/scopes/weights/loss-key proposal changed')


def urgency_measurement_prepare(root, execution, parent):
    folder, _ = stage_paths(root, execution, 'urgency-measurement')
    require(not folder.parent.exists(), 'Fresh Urgency measurement ID required; no overwrite/retry')
    require(parent == URGENCY_READY_PARENT, 'Urgency measurement requires the reviewed readiness parent')
    readiness = verify_urgency_readiness(root, parent)
    previous, receipt = stage_paths(root, parent, 'urgency-readiness')
    require(sha(read(root, (previous / 'manifest.json').relative_to(root).as_posix())) == URGENCY_READY_SHA,
            'Urgency readiness parent manifest mismatch')
    evidence, pins = urgency_recipe_evidence(root)
    for path in (previous / 'manifest.json', previous / 'report.json', receipt):
        name = path.relative_to(root).as_posix()
        pins[name] = sha(read(root, name))
    rows, folds, frozen = frozen_rows(root)
    pins.update(frozen)
    all_types = urgency_all_type_scopes(rows, folds, readiness)
    sources = {}
    for name in (*MEASUREMENT_SOURCES, 'src/ml/optimization.py', 'src/ml/classifiers.py', 'src/text.py'):
        relative, pin = snapshot_source(root, name)
        sources[name] = dict(path=relative, sha256=pin)
        pins[relative] = pin
    report = dict(stage='9.7.R7.3.MEASURE.PREP', status='urgency_measurement_specification_prepared_not_authorized',
        policy=SCORE_AUDIT_POLICY, acceptance_targets=TARGETS, parent=parent, parent_manifest_sha256=URGENCY_READY_SHA,
        recipe=urgency_measurement_recipe(), jobs=urgency_measurement_jobs(readiness), evidence=evidence, all_type_scopes=all_types,
        source_snapshots=sources, training_ready=False, allocated_fits=0, training_authorization_created=False,
        ML_execution_runtime_implemented=False, model_or_embedding_bytes_read=False, prediction_artifacts_read=False,
        train_data_read=True, raw_IDs_or_text_exported=False, threshold_search=False, Polaris_F1_F3_preserved=True,
        pending=['Own-inner E2E needs separately authorized upstream gate work; 6+3 is an Oracle research proposal only.',
                 'Real feature/cache compatibility, resources and execution runtime remain unverified and unauthorized.',
                 'Native semantics and text chronology are unverified; no independent acceptance or automatic promotion.'])
    urgency_measurement_contract(report, readiness)
    return write_stage(root, execution, 'urgency-measurement', report, pins)


def verify_urgency_measurement(root, execution):
    manifest, report = verify_stage(root, execution, 'urgency-measurement')
    require(report['parent'] == URGENCY_READY_PARENT and report['parent_manifest_sha256'] == URGENCY_READY_SHA,
            'Urgency measurement parent changed')
    readiness = verify_urgency_readiness(root, report['parent'])
    previous, receipt = stage_paths(root, report['parent'], 'urgency-readiness')
    for path in (previous / 'manifest.json', previous / 'report.json', receipt):
        name = path.relative_to(root).as_posix()
        raw = read(root, name, manifest['input_sha256'][name])
        if path.name == 'manifest.json':
            require(sha(raw) == URGENCY_READY_SHA, 'Urgency readiness seal changed')
    urgency_measurement_contract(report, readiness)
    for name, pin in FROZEN.items():
        require(manifest['input_sha256'][name] == pin, 'Urgency frozen input pin mismatch')
    require(set(report['source_snapshots']) == set((*MEASUREMENT_SOURCES, 'src/ml/optimization.py',
            'src/ml/classifiers.py', 'src/text.py'))
            and set(report['evidence']['historical_sources']) == set(URGENCY_HISTORY_SOURCES),
            'Urgency measurement source closure incomplete')
    for sources in (report['source_snapshots'], report['evidence']['historical_sources']):
        for entry in sources.values():
            require(manifest['input_sha256'][entry['path']] == entry['sha256'], 'Urgency recipe source linkage mismatch')
            read(root, entry['path'], entry['sha256'])
    allowed_metadata = {key: pin for key, pin in manifest['input_sha256'].items()
        if key.startswith('runs/') and key.endswith('.json')}
    required_metadata = {'runs/p097r3-models/S02/snapshot.json',
            'runs/p097r3cache-20261127T071944Z-680a154c/manifest.json',
            'runs/p097r3cache-20261127T071944Z-680a154c/metadata.json',
            'runs/p097r4-20261127T082851Z-71d5ebd9/manifest.json',
            'runs/p097r4-20261127T082851Z-71d5ebd9/metadata.json',
            'runs/p097-20261126T155058Z-5133410f/manifest.json',
            'runs/p097-20261126T155058Z-5133410f/candidates/ET-F03-W04-R00-M01-N00/candidate.json'}
    require(set(allowed_metadata) == required_metadata, 'Unlisted/missing Urgency verification metadata')
    metadata = {key: decode(read(root, key, pin)) for key, pin in allowed_metadata.items()}
    cache = metadata['runs/p097r3cache-20261127T071944Z-680a154c/manifest.json']
    cache_meta = metadata['runs/p097r3cache-20261127T071944Z-680a154c/metadata.json']
    snapshot = metadata['runs/p097r3-models/S02/snapshot.json']
    s02 = report['evidence']['S02']
    require(s02['model'] == snapshot['model'] and s02['snapshot_sha256']
            == cache_meta['encoders']['S02']['snapshot_sha256'] == allowed_metadata['runs/p097r3-models/S02/snapshot.json']
            and s02['cache_array_sha256'] == cache['files']['S02-J02.npy']
            and s02['cache_ids_sha256'] == cache['files']['ids.json']
            and s02['cache_manifest_sha256'] == allowed_metadata['runs/p097r3cache-20261127T071944Z-680a154c/manifest.json'],
            'Urgency frozen semantic metadata linkage drift')
    gate = report['evidence']['type_gate']
    gate_base = 'runs/p097-20261126T155058Z-5133410f/'
    gate_member = gate_base + 'candidates/ET-F03-W04-R00-M01-N00/candidate.json'
    require(gate['id'] == metadata[gate_member]['id'] and gate['fingerprint'] == metadata[gate_member]['fingerprint']
            and gate['run'] == gate_base.rstrip('/') and gate['candidate_sha256'] == allowed_metadata[gate_member],
            'Urgency historical gate metadata linkage drift')
    return report


def urgency_units(package):
    units = []
    for fold in range(3):
        units.append(dict(id=f'U-f{fold}-FEATURE', kind='feature', outer_fold=fold))
        jobs = [v for v in package['jobs'] if v['outer_fold'] == fold]
        require([v['candidate'] for v in jobs] == list(URGENCY_CANDIDATES), 'Urgency paired classifier jobs changed')
        units.extend(dict(id=v['id'], kind='classifier', outer_fold=fold, classifier_job=v) for v in jobs)
    return units


def urgency_kernel_pins(raw):
    source = raw.decode('utf-8-sig')
    result = {node.name: sha(ast.get_source_segment(source, node).encode()) for node in ast.parse(source).body
              if isinstance(node, ast.FunctionDef) and node.name in URGENCY_SEALED_KERNELS}
    require(set(result) == set(URGENCY_SEALED_KERNELS), 'Urgency sealed kernel closure incomplete')
    return result


def urgency_file_hash(path, maximum=192 * 1024**2):
    require(path.is_file() and path.stat().st_nlink == 1 and path.stat().st_size <= maximum,
            'Missing/oversized/hardlinked Urgency artifact')
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def urgency_cache_check(root, package, rows):
    evidence = package['evidence']['S02']
    ids_path = URGENCY_CACHE_RUN + '/ids.json'
    ids = decode(read(root, ids_path, evidence['cache_ids_sha256']))
    require(ids == [v['id'] for v in rows], 'Frozen Urgency cache ID ordering mismatch')
    name = URGENCY_CACHE_RUN + '/S02-J02.npy'
    path = safe_path(root, name)
    require(urgency_file_hash(path) == evidence['cache_array_sha256'], 'Frozen Urgency cache byte fingerprint mismatch')
    with path.open('rb') as stream:
        shape, offset = npy_shape(stream)
    require(shape == (33995, 768) and path.stat().st_size == offset + 33995 * 768 * 4,
            'Frozen Urgency cache shape/dtype/size mismatch')
    return dict(array_path=name, array_sha256=evidence['cache_array_sha256'], ids_path=ids_path,
        ids_sha256=evidence['cache_ids_sha256'], shape=[33995, 768], dtype='float32',
        bytes_verified=True, row_order_matches_frozen_train=True, numeric_values_revalidated=False,
        model_objects_loaded=0, encoder_forwards=0)


def urgency_runtime_prepare(root, execution, parent):
    require(parent == URGENCY_MEASURE_PARENT, 'Reviewed Urgency measurement package required')
    folder, _ = stage_paths(root, execution, 'urgency-runtime')
    require(not folder.parent.exists(), 'Fresh Urgency runtime ID required; no overwrite/retry')
    package = verify_urgency_measurement(root, parent)
    previous, receipt = stage_paths(root, parent, 'urgency-measurement')
    require(sha(read(previous, 'manifest.json')) == URGENCY_MEASURE_SHA, 'Urgency measurement manifest changed')
    old = package['source_snapshots']['src/recovery_research.py']
    kernels = urgency_kernel_pins(read(root, old['path'], old['sha256']))
    require(kernels == urgency_kernel_pins(read(root, 'src/recovery_research.py')), 'Sealed Urgency measurement kernel drift')
    environment = feature_environment(root)
    rows, folds, frozen = frozen_rows(root)
    require(len(rows) == 33995 and len(validate_rows(rows, folds)) == 32443, 'Frozen Urgency population changed')
    readiness = verify_urgency_readiness(root, URGENCY_READY_PARENT)
    require(urgency_all_type_scopes(rows, folds, readiness) == package['all_type_scopes'], 'Urgency all-type membership drift')
    cache = urgency_cache_check(root, package, rows)
    pins = dict({CONFIG: CONFIG_SHA}, **frozen, **{cache['array_path']: cache['array_sha256'], cache['ids_path']: cache['ids_sha256']})
    for path in (previous / 'manifest.json', previous / 'report.json', receipt):
        name = path.relative_to(root).as_posix()
        pins[name] = sha(read(root, name))
    sources = {}
    for name in URGENCY_EXECUTION_SOURCES:
        path, pin = snapshot_source(root, name)
        sources[name] = dict(path=path, sha256=pin)
        pins[path] = pin
    report = dict(stage='9.7.R7.3.RUNTIME', status='urgency_runtime_prepared_not_authorized',
        policy=SCORE_AUDIT_POLICY, acceptance_targets=TARGETS, parent=parent, parent_manifest_sha256=URGENCY_MEASURE_SHA,
        environment=environment, source_snapshots=sources, measurement_kernel_sha256=kernels,
        units=urgency_units(package), cache_check=cache, train_data_read=True, model_objects_loaded=0,
        proposed_classifier_fits=6, proposed_feature_fits=3, allocated_fits=0, training_ready=False,
        execution_adapter_implemented=True, authorization_file_created=False, real_data_training_executed=False,
        resource_feasibility_of_real_fits_verified=False, inner_E2E_ready=False,
        accounting_definition='global completed_fits counts returned classifiers; text feature fits are a separate ledger',
        expected_classifier_total_if_all_return=402, expected_new_feature_fits_if_all_return=3,
        feature_fit_unit='one CountVectorizer.fit_transform per own inner train; row normalization is fit-free',
        scopes_closed=['type_gate_fit', 'inner_E2E', 'outer_refit', 'calibration', 'nested_verification',
                       'formal_freeze', 'validation', 'final_test', 'deployment'],
        safeguards=['separate explicit user grant; package-wide exclusive claim',
            'fsync operation-start/return receipts before serialization or diagnostics',
            'one unbound CountVectorizer fit_transform or one LR fit per owned worker',
            'exact-source/recipe/membership/matrix hashes; no feature fit in classifier workers',
            'Job Object, actual PID handshake, sampled process-tree RSS; no retry/resume',
            'train/inner CE without L2, fixed research screening, no pooled independent OOF'])
    return write_stage(root, execution, 'urgency-runtime', report, pins)


def verify_urgency_runtime(root, execution, *, current_sources=True):
    manifest, report = verify_stage(root, execution, 'urgency-runtime')
    require(report['parent'] == URGENCY_MEASURE_PARENT and report['parent_manifest_sha256'] == URGENCY_MEASURE_SHA,
            'Urgency runtime parent identity mismatch')
    package = verify_urgency_measurement(root, report['parent'])
    previous, receipt = stage_paths(root, report['parent'], 'urgency-measurement')
    for path in (previous / 'manifest.json', previous / 'report.json', receipt):
        name = path.relative_to(root).as_posix()
        raw = read(root, name, manifest['input_sha256'][name])
        if path.name == 'manifest.json':
            require(sha(raw) == URGENCY_MEASURE_SHA, 'Urgency runtime measurement seal mismatch')
    require(report['allocated_fits'] == 0 and report['training_ready'] is False
            and report['execution_adapter_implemented'] is True and report['authorization_file_created'] is False
            and report['real_data_training_executed'] is False and report['inner_E2E_ready'] is False
            and report['units'] == urgency_units(package) and report['expected_classifier_total_if_all_return'] == 402
            and report['expected_new_feature_fits_if_all_return'] == 3
            and report['proposed_classifier_fits'] == 6 and report['proposed_feature_fits'] == 3
            and report['model_objects_loaded'] == 0 and report['resource_feasibility_of_real_fits_verified'] is False
            and report['scopes_closed'] == ['type_gate_fit', 'inner_E2E', 'outer_refit', 'calibration',
                'nested_verification', 'formal_freeze', 'validation', 'final_test', 'deployment'],
            'Urgency runtime cannot allocate or execute fits')
    feature_environment_contract(report['environment'], (root / '.venv/Scripts/python.exe').resolve())
    cache = report['cache_check']
    require(cache['array_path'] == URGENCY_CACHE_RUN + '/S02-J02.npy' and cache['ids_path'] == URGENCY_CACHE_RUN + '/ids.json'
            and cache['array_sha256'] == package['evidence']['S02']['cache_array_sha256']
            and cache['ids_sha256'] == package['evidence']['S02']['cache_ids_sha256']
            and cache['bytes_verified'] is cache['row_order_matches_frozen_train'] is True
            and cache['numeric_values_revalidated'] is False and cache['shape'] == [33995, 768]
            and cache['dtype'] == 'float32' and cache['model_objects_loaded'] == cache['encoder_forwards'] == 0,
            'Urgency cache-check metadata drift')
    for name, pin in dict(FROZEN, **{cache['array_path']: cache['array_sha256'], cache['ids_path']: cache['ids_sha256']}).items():
        require(manifest['input_sha256'][name] == pin, 'Urgency runtime frozen input linkage mismatch')
    require(set(report['source_snapshots']) == set(URGENCY_EXECUTION_SOURCES), 'Urgency runtime source closure incomplete')
    for name, entry in report['source_snapshots'].items():
        require(manifest['input_sha256'][entry['path']] == entry['sha256'], 'Urgency runtime source seal mismatch')
        read(root, entry['path'], entry['sha256'])
        if current_sources:
            read(root, name, entry['sha256'])
    old = package['source_snapshots']['src/recovery_research.py']
    current = report['source_snapshots']['src/recovery_research.py']
    require(report['measurement_kernel_sha256'] == urgency_kernel_pins(read(root, old['path'], old['sha256']))
            == urgency_kernel_pins(read(root, current['path'], current['sha256'])), 'Urgency runtime measurement kernel mismatch')
    return report, package


def urgency_grant_contract(grant, runtime_id, runtime_sha, run, units):
    require(grant.get('format') == 'endava-r7-urgency-authorization/1.0.0' and grant.get('approved') is True
            and grant.get('actor') == 'user_console' and grant.get('assistant_execution_authorized') is False
            and grant.get('runtime') == runtime_id and grant.get('runtime_manifest_sha256') == runtime_sha
            and grant.get('run') == run and grant.get('measurement_manifest_sha256') == URGENCY_MEASURE_SHA,
            'Explicit user Urgency execution authorization required')
    require(grant.get('budget') == dict(classifier_fits=6, feature_fits=3, calibration_fits=0, encoder_fits=0,
            encoder_forwards=0, nested_inner_fits=0) and grant.get('unit_ids') == [u['id'] for u in units]
            and grant.get('starting_completed_fits') == 396 and grant.get('unused_nested_inner_fits') == 24,
            'Urgency authorization unit/budget mismatch')
    require(grant.get('acceptance_targets') == TARGETS and grant.get('closed_actions') ==
            ['type_gate_fit', 'inner_E2E', 'outer_refit', 'calibration', 'nested_verification',
             'formal_freeze', 'validation', 'final_test', 'deployment']
            and isinstance(grant.get('user_approval_reference'), str) and grant['user_approval_reference'].strip(),
            'Urgency authorization cannot open other research or lifecycle stages')


def urgency_authority(root, runtime_id, run, grant_sha):
    require(isinstance(grant_sha, str) and re.fullmatch('[0-9a-f]{64}', grant_sha) is not None,
            'No Urgency authorization; no workload started')
    require(re.fullmatch(r'p097r7u-[A-Za-z0-9-]{1,60}', run) is not None, 'Invalid Urgency run ID')
    folder, _ = stage_paths(root, runtime_id, 'urgency-runtime')
    grant = decode(read(folder.parent, 'urgency-authorization.json', grant_sha))
    runtime, package = verify_urgency_runtime(root, runtime_id, current_sources=True)
    urgency_grant_contract(grant, runtime_id, sha(read(folder, 'manifest.json')), run, runtime['units'])
    require(feature_environment(root) == runtime['environment'], 'Urgency runtime environment drift')
    return runtime, package, grant


def urgency_operation(callback, record, identity, kind):
    require(kind in ('feature', 'classifier'), 'Unknown Urgency operation')
    from time import monotonic
    import warnings
    record('operation-started.json', dict(identity=identity, kind=kind, timestamp=stamp()))
    started = monotonic()
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            value = callback()
    except BaseException as exc:
        record('operation-exception.json', dict(identity=identity, kind=kind, error_type=type(exc).__name__,
            fit_returned=False, partial_work_possible=True, timestamp=stamp()))
        raise
    result = dict(identity=identity, kind=kind, status='fit_returned', completed_operation_units=1,
        fit_seconds=monotonic() - started, timestamp=stamp(),
        warnings=[dict(category=w.category.__name__, message=str(w.message)[:2000]) for w in caught])
    record('operation-returned.json', result)
    return value, result


def urgency_accounting(root, run, units):
    records = []
    for unit in units:
        base = safe_path(root, 'runs/' + run + '/jobs/' + unit['id'] + '/scratch')
        started = (base / 'operation-started.json').exists()
        returned = (base / 'operation-returned.json').exists()
        require(not returned or started, 'Urgency return receipt without operation start')
        for name, present in (('operation-started.json', started), ('operation-returned.json', returned)):
            if present:
                value = decode(read(base, name))
                require(value['identity']['run'] == run and value['identity']['unit'] == unit['id']
                        and value['kind'] == unit['kind'], 'Urgency operation receipt identity mismatch')
                if name == 'operation-returned.json':
                    require(value['completed_operation_units'] == 1 and value['status'] == 'fit_returned',
                            'Invalid Urgency return receipt')
        records.append(dict(unit=unit['id'], kind=unit['kind'], started=started, returned=returned,
                            unresolved=started and not returned))
    classifiers = sum(v['returned'] for v in records if v['kind'] == 'classifier')
    features = sum(v['returned'] for v in records if v['kind'] == 'feature')
    require(classifiers <= 6 and features <= 3, 'Urgency fit budget exceeded')
    return dict(starting_completed_fits=396, new_completed_classifier_fits=classifiers, completed_fits=396 + classifiers,
        new_completed_feature_fits=features, fit_attempts_started=sum(v['started'] for v in records),
        unresolved_attempts=sum(v['unresolved'] for v in records), units=records,
        unused_nested_inner_fits=24, automatic_retry=False, claim_may_be_deleted=False)


def urgency_fit_guard(base, target_encoder, vectorizer_class, classifier_class):
    """Разрешённые unbound methods остаются только у вызывающего planned operation."""
    originals = dict(feature=vectorizer_class.fit_transform, classifier=classifier_class.fit)
    classes, pending = {base}, [base]
    while pending:
        for cls in pending.pop().__subclasses__():
            if cls not in classes:
                classes.add(cls)
                pending.append(cls)
    counter = dict(fit_attempts=0)
    disable_feature_fits(classes - {target_encoder}, counter)
    return originals, counter


def urgency_worker_authority(root, request, request_path):
    runtime, package, grant = urgency_authority(root, request['runtime'], request['run'], request['authorization_sha256'])
    unit = next((u for u in runtime['units'] if u['id'] == request['unit']['id']), None)
    require(unit is not None and unit == request['unit'] and request['root'] == str(root)
            and request.get('mode') == 'urgency_fit'
            and request_path == safe_path(root, 'runs/' + request['run'] + '/jobs/' + unit['id'] + '/request.json'),
            'Unplanned Urgency worker unit/request')
    package_folder, _ = stage_paths(root, runtime['parent'], 'urgency-measurement')
    claim_raw = read(package_folder.parent, 'urgency-execution-claim.json')
    claim = decode(claim_raw)
    started = decode(read(root, 'runs/' + request['run'] + '/run-started.json'))
    ticket = decode(read(request_path.parent, 'ticket.json'))
    require(claim['run'] == request['run'] and claim['runtime'] == request['runtime']
            and claim['authorization_sha256'] == request['authorization_sha256']
            and claim['unit_ids'] == [u['id'] for u in runtime['units']]
            and started['claim_sha256'] == sha(claim_raw) and ticket['unit'] == unit
            and ticket['run'] == request['run'] and ticket['runtime'] == request['runtime']
            and ticket['authorization_sha256'] == request['authorization_sha256']
            and request['source_sha256'] == {n: e['sha256'] for n, e in runtime['source_snapshots'].items()},
            'Missing/mismatched Urgency claim, ticket or source closure')
    return runtime, package, unit


def urgency_fusion_contract(control, context, rows):
    require(control.shape[0] == context.shape[0] == rows and 768 < control.shape[1] <= 60768
            and context.shape[1] == control.shape[1] + 6, 'Urgency fused matrix shape drift')
    require(csr_feature_fingerprint(context[:, :control.shape[1]]) == csr_feature_fingerprint(control),
            'Context fusion changed an existing control block')


def urgency_worker(request_name, request_sha, token):
    import os
    import sys
    from src.process_monitor import handshake
    from src.artifact_bundle import inference_guard
    handshake(token)
    root = Path(__file__).resolve().parents[1]
    require(re.fullmatch(r'runs/p097r7u-[A-Za-z0-9-]{1,60}/jobs/U-f[012]-(?:FEATURE|R7-U00-CONTROL|R7-U01-CONTEXT)/request.json',
                        request_name) is not None, 'Urgency worker request outside allowlist')
    request_path = safe_path(root, request_name)
    request = decode(read(root, request_name, request_sha))
    runtime, package, unit = urgency_worker_authority(root, request, request_path)
    rows, folds, _ = frozen_rows(root)
    training, inner = urgency_partition_indices(rows, folds, unit['outer_fold'])
    readiness = verify_urgency_readiness(root, URGENCY_READY_PARENT)
    expected = readiness['scope_plan']['folds'][unit['outer_fold']]
    for role, indices in (('training', training), ('inner', inner)):
        require(urgency_scope_summary(rows, folds, indices) == expected[role], 'Urgency worker membership drift')
    scratch = request_path.parent / 'scratch'
    require(not scratch.exists(), 'Urgency worker scratch exists; no retry/resume')
    scratch.mkdir()
    feature = None
    matrix_paths = {}
    exact_reads = [root / name for name in URGENCY_EXECUTION_SOURCES]
    if unit['kind'] == 'feature':
        cache = urgency_cache_check(root, package, rows)
        exact_reads.append(safe_path(root, cache['array_path']))
    else:
        feature_base = safe_path(root, f'runs/{request["run"]}/jobs/U-f{unit["outer_fold"]}-FEATURE')
        feature_result = decode(read(feature_base, 'worker-result.json', request['feature_result_sha256']))
        feature = feature_result['payload']
        require(feature['unit']['id'] == f'U-f{unit["outer_fold"]}-FEATURE' and feature['unit']['kind'] == 'feature'
                and feature['status'] == 'completed' and feature['blocked_fit_attempts'] == 0
                and feature['identity']['run'] == request['run']
                and feature['identity']['authorization_sha256'] == request['authorization_sha256'],
                'Unverified Urgency shared feature operation')
        variant = 'control' if unit['classifier_job']['candidate'] == URGENCY_CANDIDATES[0] else 'context'
        for role, indices in (('training', training), ('inner', inner)):
            name = role + '-' + variant + '.npz'
            path = safe_path(feature_base / 'scratch', name)
            require(feature['matrices'][role]['ordered_ids_sha256'] == ids_sha([rows[i]['id'] for i in indices])
                    and urgency_file_hash(path) == feature['artifacts'][name], 'Urgency shared matrix bytes/membership drift')
            exact_reads.append(path)
            matrix_paths[role] = path
    from src.text import combine_text
    os.environ.update(MPLBACKEND='Agg', MPLCONFIGDIR=str(scratch / 'mpl'))
    inference_guard([Path(sys.prefix), Path(sys.base_prefix), scratch], exact_reads, scratch)
    import numpy as np
    import joblib
    from scipy.sparse import csr_matrix, hstack, load_npz, save_npz
    from sklearn.base import BaseEstimator
    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import LabelEncoder, normalize
    from threadpoolctl import threadpool_limits
    originals, counter = urgency_fit_guard(BaseEstimator, LabelEncoder, CountVectorizer, LogisticRegression)
    identity = dict(run=request['run'], unit=unit['id'], runtime=request['runtime'],
        request_sha256=request_sha, authorization_sha256=request['authorization_sha256'])
    artifacts = {}
    def record(name, value):
        pin = durable_record(safe_path(scratch, name), value)
        artifacts[name] = pin
        return pin
    def binary(name, writer):
        path = safe_path(scratch, name)
        require(not path.exists(), 'Urgency artifact exists; no overwrite')
        writer(path)
        artifacts[name] = urgency_file_hash(path)
    payload = dict(unit=unit, identity=identity, status='completed', artifacts=artifacts,
        feature_fits=1 if unit['kind'] == 'feature' else 0,
        classifier_fits=1 if unit['kind'] == 'classifier' else 0,
        unique_fit_groups=len({folds[i]['group'] for i in training}),
        unique_inner_groups=len({folds[i]['group'] for i in inner}), encoder_forwards=0,
        validation_read=False, final_test_read=False, inner_E2E_metrics=None)
    with threadpool_limits(limits=1):
        if unit['kind'] == 'feature':
            spec = package['recipe']['sparse']
            vectorizer = CountVectorizer(ngram_range=tuple(spec['ngram_range']), min_df=spec['min_df'],
                max_features=spec['max_features'], binary=False, analyzer='word', lowercase=True,
                token_pattern=spec['token_pattern'], strip_accents=None, stop_words=None)
            texts = [combine_text(rows[i]['subject'], rows[i]['text']) for i in training]
            counts, returned = urgency_operation(lambda: originals['feature'](vectorizer, texts), record, identity, 'feature')
            binary('vectorizer.joblib', lambda path: joblib.dump(vectorizer, path, compress=3))
            require(not returned['warnings'], 'Feature operation returned with warnings; preserved, no retry')
            embeddings = np.load(safe_path(root, cache['array_path']), mmap_mode='r', allow_pickle=False)
            require(embeddings.shape == (33995, 768) and embeddings.dtype == np.float32, 'Frozen embedding layout drift')
            matrix_metadata = {}
            for role, indices in (('training', training), ('inner', inner)):
                lexical = counts if role == 'training' else vectorizer.transform(
                    [combine_text(rows[i]['subject'], rows[i]['text']) for i in indices])
                lexical = normalize(lexical.astype(np.float64), norm='l2', copy=False)
                dense = np.asarray(embeddings[indices])
                norms = np.linalg.norm(dense, axis=1)
                require(np.isfinite(dense).all() and np.all((norms == 0) | np.isclose(norms, 1, atol=2e-5))
                        and np.isfinite(lexical.data).all() and (lexical.data >= 0).all()
                        and 0 < lexical.shape[1] <= 60000, 'Urgency sparse/dense feature contract')
                control = hstack((lexical, csr_matrix(dense)), format='csr', dtype=np.float64)
                context = np.asarray([urgency_scaled_context(dict(subject=rows[i]['subject'], text=rows[i]['text']))
                                      for i in indices], dtype=np.float64)
                challenger = hstack((control, csr_matrix(context)), format='csr', dtype=np.float64)
                urgency_fusion_contract(control, challenger, len(indices))
                matrix_metadata[role] = dict(rows=len(indices), columns=control.shape[1],
                    ordered_ids_sha256=ids_sha([rows[i]['id'] for i in indices]),
                    control_sha256=csr_feature_fingerprint(control), context_sha256=csr_feature_fingerprint(challenger))
                binary(role + '-control.npz', lambda path, value=control: save_npz(path, value))
                binary(role + '-context.npz', lambda path, value=challenger: save_npz(path, value))
            payload.update(matrices=matrix_metadata, warnings=returned['warnings'], feature_columns=len(vectorizer.vocabulary_))
        else:
            job = unit['classifier_job']
            require(job['W03_weights'] == urgency_training_weights(expected['training']['support']), 'Urgency W03 drift')
            matrices = {}
            for role, indices in (('training', training), ('inner', inner)):
                matrix = load_npz(matrix_paths[role])
                descriptor = feature['matrices'][role]
                columns = descriptor['columns'] + (6 if variant == 'context' else 0)
                require(matrix.shape == (len(indices), columns) and np.isfinite(matrix.data).all()
                        and csr_feature_fingerprint(matrix) == descriptor[variant + '_sha256'], 'Urgency shared CSR content drift')
                matrices[role] = matrix
            labels = [rows[i]['urgency'] for i in training]
            weights = np.asarray([job['W03_weights'][v] for v in labels], dtype=np.float64)
            model = LogisticRegression(**package['recipe']['classifier']['parameters'])
            _, returned = urgency_operation(lambda: originals['classifier'](model, matrices['training'], labels,
                sample_weight=weights), record, identity, 'classifier')
            binary('model.joblib', lambda path: joblib.dump(model, path, compress=3))
            require(model.classes_.tolist() == list(URGENCY_LABELS), 'Urgency classifier native class ordering drift')
            diagnostics, saved = {}, {}
            for role, indices in (('training', training), ('inner', inner)):
                scores = model.predict_proba(matrices[role]).tolist()
                truth = [rows[i]['urgency'] for i in indices]
                diagnostics[role] = urgency_score_diagnostics(truth, scores, expected['training']['support'],
                    task_id=job['candidate'], comparison_key=job['loss_comparison_key'], split_scope=role)
                saved[role] = dict(ids=[rows[i]['id'] for i in indices], truth=truth, scores=scores,
                    native_folds=[folds[i]['fold'] for i in indices], classes=list(URGENCY_LABELS))
            record('scores.json', dict(scope='Oracle overlapping inner research only', **saved))
            payload.update(training_metrics=diagnostics['training']['metrics'], inner_metrics=diagnostics['inner']['metrics'],
                losses=task_loss_gap(diagnostics['training']['loss'], diagnostics['inner']['loss']),
                n_iter=model.n_iter_.tolist(), warnings=returned['warnings'], model_sha256=artifacts['model.joblib'])
            require(not returned['warnings'], 'Classifier returned with warnings; artifacts preserved, no retry')
    require(counter['fit_attempts'] == 0, 'Unexpected fit method attempted; receipts preserved')
    payload['blocked_fit_attempts'] = counter['fit_attempts']
    durable_record(scratch / 'result.json', payload)
    print(json.dumps(dict(kind='result', token=token, payload=payload), allow_nan=False), flush=True)


def urgency_research_screening(results):
    deltas = []
    for fold in range(3):
        pair = [results[f'U-f{fold}-{name}']['payload']['inner_metrics'] for name in URGENCY_CANDIDATES]
        a, b = pair
        require(a['labels'] == b['labels'] == list(URGENCY_LABELS) and a['n'] == b['n']
                and [v['support'] for v in a['per_class']] == [v['support'] for v in b['per_class']],
                'Urgency paired screening scope mismatch')
        deltas.append(dict(fold=fold, macro=b['macro'] - a['macro'], AP=b['oracle_U0_AP'] - a['oracle_U0_AP'],
            U0_FN=b['per_class'][0]['fn'] - a['per_class'][0]['fn'],
            U0_FP=b['per_class'][0]['fp'] - a['per_class'][0]['fp']))
    checks = dict(mean_macro_positive=statistics.mean(v['macro'] for v in deltas) > 0,
        macro_positive_folds=sum(v['macro'] > 0 for v in deltas) >= 2,
        mean_AP_positive=statistics.mean(v['AP'] for v in deltas) > 0,
        no_extra_U0_FN=all(v['U0_FN'] <= 0 for v in deltas), no_extra_U0_FP=all(v['U0_FP'] <= 0 for v in deltas))
    return dict(passes_proposed_screening_gate=all(checks.values()), checks=checks, deltas=deltas,
        scope='paired overlapping Oracle inner research; not independent acceptance',
        automatic_promotion=False, inner_E2E_measured=False)


def urgency_monitor_evidence(monitor, ledger, unit):
    operation = next(v for v in ledger['units'] if v['unit'] == unit['id'])
    real_training = (None if operation['unresolved'] else operation['returned']) if unit['kind'] == 'classifier' else False
    return dict(monitor, real_training_executed=real_training,
        classifier_fit_invocation_started=unit['kind'] == 'classifier' and operation['started'],
        feature_fit_invocation_started=unit['kind'] == 'feature' and operation['started'],
        completed_operation_confirmed=operation['returned'], unresolved_work_possible=operation['unresolved'],
        historical_F0_enforcement_verified=False)


def urgency_run(root, runtime_id, run, grant_sha):
    import sys
    import uuid
    from src.artifact_bundle import child_environment
    from src.process_monitor import MonitorError, run_worker
    runtime, package, grant = urgency_authority(root, runtime_id, run, grant_sha)
    package_folder, _ = stage_paths(root, runtime['parent'], 'urgency-measurement')
    runtime_folder, _ = stage_paths(root, runtime_id, 'urgency-runtime')
    claim = package_folder.parent / 'urgency-execution-claim.json'
    base = safe_path(root, 'runs/' + run)
    require(not claim.exists() and not base.exists(), 'Urgency package claimed or run exists; no retry/resume')
    claim_sha = durable_record(claim, dict(run=run, runtime=runtime_id, authorization_sha256=grant_sha,
        unit_ids=[u['id'] for u in runtime['units']], timestamp=stamp(), automatic_retry=False))
    base.mkdir(parents=True)
    durable_record(base / 'run-started.json', dict(run=run, runtime=runtime_id, authorization_sha256=grant_sha,
        claim_sha256=claim_sha, timestamp=stamp(), starting_completed_fits=396, unused_nested_inner_fits=24))
    results, last_monitor = {}, None
    try:
        for ordinal, unit in enumerate(runtime['units'], 1):
            print('R7_URGENCY_OPERATION', ordinal, '/9', unit['kind'], unit['id'], flush=True)
            job_base = safe_path(base, 'jobs/' + unit['id'])
            durable_record(job_base / 'ticket.json', dict(run=run, runtime=runtime_id, unit=unit,
                authorization_sha256=grant_sha, timestamp=stamp()))
            request = dict(mode='urgency_fit', root=str(root), run=run, runtime=runtime_id,
                unit=unit, authorization_sha256=grant_sha,
                source_sha256={n: e['sha256'] for n, e in runtime['source_snapshots'].items()})
            if unit['kind'] == 'classifier':
                feature_result = safe_path(base, f'jobs/U-f{unit["outer_fold"]}-FEATURE/worker-result.json')
                request['feature_result_sha256'] = urgency_file_hash(feature_result)
            request_sha = durable_record(job_base / 'request.json', request)
            temporary = job_base / 'temp'
            temporary.mkdir()
            environment = child_environment(temporary)
            environment.update(NUMEXPR_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
            token = uuid.uuid4().hex
            code = ('import sys;sys.path.insert(0,sys.argv[1]);'
                    'from src.recovery_research import urgency_worker;urgency_worker(*sys.argv[2:])')
            result = run_worker([sys.executable, '-B', '-I', '-c', code, str(root),
                (job_base / 'request.json').relative_to(root).as_posix(), request_sha, token],
                cwd=temporary, env=environment, token=token, backend='job', timeout=180, rss_limit=2 * 1024**3)
            ledger = urgency_accounting(root, run, runtime['units'])
            result['monitor'] = urgency_monitor_evidence(result['monitor'], ledger, unit)
            last_monitor = result['monitor']
            payload = result['payload']
            operation = next(v for v in ledger['units'] if v['unit'] == unit['id'])
            require(operation['returned'] and not operation['unresolved']
                    and payload['unit'] == unit and payload['identity']['request_sha256'] == request_sha
                    and payload['identity']['authorization_sha256'] == grant_sha and payload['status'] == 'completed'
                    and payload['blocked_fit_attempts'] == 0
                    and payload['classifier_fits'] == int(unit['kind'] == 'classifier')
                    and payload['feature_fits'] == int(unit['kind'] == 'feature'), 'Urgency worker/operation linkage mismatch')
            durable_record(job_base / 'worker-result.json', result)
            durable_record(base / ('ledger-after-' + unit['id'] + '.json'), ledger)
            results[unit['id']] = result
            if unit['kind'] == 'classifier':
                loss = payload['losses']
                print('R7_URGENCY_CLASSIFIER_COMPLETE', unit['id'],
                    'train_CE', loss['training']['natural_CE_without_L2'], 'inner_CE', loss['inner']['natural_CE_without_L2'],
                    'gap', loss['natural_CE_gap'], 'train_weighted_CE', loss['training']['weighted_CE_without_L2'],
                    'inner_weighted_CE', loss['inner']['weighted_CE_without_L2'], 'weighted_gap', loss['weighted_CE_gap'],
                    'inner_macro', payload['inner_metrics']['macro'], 'inner_U0_AP', payload['inner_metrics']['oracle_U0_AP'],
                    'inner_U0_recall', payload['inner_metrics']['per_class'][0]['recall'], 'n_iter', payload['n_iter'], flush=True)
        accounting = urgency_accounting(root, run, runtime['units'])
        require(accounting['new_completed_classifier_fits'] == 6 and accounting['new_completed_feature_fits'] == 3
                and accounting['unresolved_attempts'] == 0, 'Urgency completed operation ledger mismatch')
        report = dict(format='endava-r7-urgency-execution/1.0.0', stage='9.7.R7.3.INNER', run=run, runtime=runtime_id,
            status='completed_Oracle_inner_research_not_acceptance', accounting=accounting,
            authorization_sha256=grant_sha, parent_measurement=runtime['parent'],
            proposed_gate=urgency_research_screening(results),
            diagnostics={u['id']: {k: results[u['id']]['payload'][k] for k in
                ('training_metrics', 'inner_metrics', 'losses', 'n_iter', 'unique_fit_groups', 'unique_inner_groups')}
                for u in runtime['units'] if u['kind'] == 'classifier'},
            resources={key: value['monitor'] for key, value in results.items()},
            policy=dict(SCORE_AUDIT_POLICY, new_fits=6, new_feature_fits=3, completed_fits=402,
                        research_fit_budget_authorized=True), acceptance_targets=TARGETS,
            inner_E2E_measured=False, outer_refits_authorized=False, independent_acceptance=False,
            raw_predictions_scope='private Oracle train/inner only; no global OOF stacking')
        durable_record(base / 'report.json', report)
        names = ['run-started.json', 'report.json']
        for unit in runtime['units']:
            prefix = 'jobs/' + unit['id'] + '/'
            names.extend([prefix + n for n in ('ticket.json', 'request.json', 'worker-result.json', 'scratch/result.json')])
            names.extend(prefix + 'scratch/' + name for name in results[unit['id']]['payload']['artifacts'])
            names.append('ledger-after-' + unit['id'] + '.json')
        require(len(names) == len(set(names)), 'Duplicate Urgency output artifact')
        files = {name: urgency_file_hash(safe_path(base, name)) for name in names}
        digest = durable_record(base / 'manifest.json', dict(format=report['format'], run=run, runtime=runtime_id,
            runtime_manifest_sha256=sha(read(runtime_folder, 'manifest.json')), authorization_sha256=grant_sha, files=files))
        durable_record(runtime_folder.parent / 'urgency-run-receipt.json',
            dict(run=run, manifest_sha256=digest, authorization_sha256=grant_sha))
        return dict(run=run, manifest_sha256=digest, accounting=accounting, proposed_gate=report['proposed_gate'],
            inner_E2E_measured=False, validation_read=False, final_test_read=False)
    except BaseException as exc:
        try:
            ledger = urgency_accounting(root, run, runtime['units'])
        except Exception as accounting_error:
            ledger = dict(completed_fits=None, new_completed_classifier_fits=None, new_completed_feature_fits=None,
                requires_receipt_reconciliation=True, error=str(accounting_error), unused_nested_inner_fits=24)
        if isinstance(exc, MonitorError) and 'units' in ledger:
            last_monitor = urgency_monitor_evidence(exc.report, ledger, unit)
        durable_record(base / 'failure.json', dict(error=str(exc), accounting=ledger, monitor=last_monitor,
            automatic_retry=False, preserve_claim=True, timestamp=stamp()))
        raise


def verify_urgency_run(root, runtime_id, run, *, artifact_bytes=True):
    require(re.fullmatch(r'p097r7u-[A-Za-z0-9-]{1,60}', run) is not None, 'Invalid Urgency run ID')
    runtime, package = verify_urgency_runtime(root, runtime_id, current_sources=False)
    folder, _ = stage_paths(root, runtime_id, 'urgency-runtime')
    external = decode(read(folder.parent, 'urgency-run-receipt.json'))
    require(external['run'] == run, 'Urgency run receipt mismatch')
    base = safe_path(root, 'runs/' + run)
    manifest = decode(read(base, 'manifest.json', external['manifest_sha256']))
    grant = decode(read(folder.parent, 'urgency-authorization.json', manifest['authorization_sha256']))
    urgency_grant_contract(grant, runtime_id, sha(read(folder, 'manifest.json')), run, runtime['units'])
    require(manifest['format'] == 'endava-r7-urgency-execution/1.0.0' and manifest['run'] == run
            and manifest['runtime'] == runtime_id and manifest['runtime_manifest_sha256'] == sha(read(folder, 'manifest.json'))
            and manifest['authorization_sha256'] == external['authorization_sha256'], 'Urgency run manifest identity drift')
    measurement_folder, _ = stage_paths(root, runtime['parent'], 'urgency-measurement')
    claim_raw = read(measurement_folder.parent, 'urgency-execution-claim.json')
    claim = decode(claim_raw)
    started = decode(read(base, 'run-started.json'))
    require(claim['run'] == run and claim['runtime'] == runtime_id
            and claim['authorization_sha256'] == manifest['authorization_sha256']
            and claim['unit_ids'] == [u['id'] for u in runtime['units']]
            and started['claim_sha256'] == sha(claim_raw), 'Urgency historical execution claim mismatch')
    expected = {'run-started.json', 'report.json'}
    for unit in runtime['units']:
        prefix = 'jobs/' + unit['id'] + '/'
        scratch = {'operation-started.json', 'operation-returned.json', 'result.json'}
        scratch |= ({'vectorizer.joblib', 'training-control.npz', 'training-context.npz', 'inner-control.npz', 'inner-context.npz'}
                    if unit['kind'] == 'feature' else {'model.joblib', 'scores.json'})
        expected |= {prefix + n for n in ('ticket.json', 'request.json', 'worker-result.json')}
        expected |= {prefix + 'scratch/' + n for n in scratch}
        expected.add('ledger-after-' + unit['id'] + '.json')
    require(set(manifest['files']) == expected, 'Urgency run artifact scope mismatch')
    verified, skipped = 0, 0
    for name, pin in manifest['files'].items():
        if not artifact_bytes and Path(name).suffix in ('.joblib', '.npz'):
            skipped += 1
            continue
        require(urgency_file_hash(safe_path(base, name)) == pin, 'Urgency output artifact fingerprint mismatch: ' + name)
        verified += 1
    for unit in runtime['units']:
        prefix = 'jobs/' + unit['id'] + '/'
        ticket = decode(read(base, prefix + 'ticket.json'))
        request = decode(read(base, prefix + 'request.json'))
        worker = decode(read(base, prefix + 'worker-result.json'))
        returned = decode(read(base, prefix + 'scratch/operation-returned.json'))
        require(ticket['unit'] == request['unit'] == worker['payload']['unit'] == unit
                and ticket['run'] == request['run'] == run and ticket['runtime'] == request['runtime'] == runtime_id
                and ticket['authorization_sha256'] == request['authorization_sha256'] == manifest['authorization_sha256']
                and worker['payload']['identity'] == returned['identity']
                and returned['identity']['request_sha256'] == manifest['files'][prefix + 'request.json']
                and worker['payload']['blocked_fit_attempts'] == 0, 'Urgency historical unit/receipt linkage mismatch')
    accounting = urgency_accounting(root, run, runtime['units'])
    report = decode(read(base, 'report.json', manifest['files']['report.json']))
    require(report['accounting'] == accounting and accounting['new_completed_classifier_fits'] == 6
            and accounting['new_completed_feature_fits'] == 3 and accounting['unresolved_attempts'] == 0
            and report['inner_E2E_measured'] is report['independent_acceptance'] is False
            and report['acceptance_targets'] == TARGETS
            and report['policy'] == dict(SCORE_AUDIT_POLICY, new_fits=6, new_feature_fits=3, completed_fits=402,
                research_fit_budget_authorized=True), 'Urgency report/accounting or acceptance drift')
    return dict(run=run, manifest_sha256=external['manifest_sha256'], verified_files=verified, skipped_binary_files=skipped, accounting=accounting,
        new_fits_this_invocation=0, verification_scope=('sealed_artifact_byte_hashes_no_deserialization_or_prediction_replay'
            if artifact_bytes else 'sealed_JSON_only_no_binary_stat_open_deserialization_or_prediction_replay'),
        validation_read=False, final_test_read=False)


class UrgencyReviewInputs:
    """Завершённый pinned run: JSON only, без model/matrix/cache bytes."""
    def __init__(self, root, parent):
        require(parent == URGENCY_REVIEW_RUN, 'Urgency review requires the completed Oracle run')
        self.root = root
        self.pins = {CONFIG: CONFIG_SHA}
        run_manifest = 'runs/' + parent + '/manifest.json'
        raw = read(root, run_manifest, URGENCY_REVIEW_RUN_SHA)
        self.pins[run_manifest] = sha(raw)
        self.manifest = decode(raw)
        require(self.manifest['runtime'] == URGENCY_REVIEW_RUNTIME
                and self.manifest['runtime_manifest_sha256'] == URGENCY_REVIEW_RUNTIME_SHA, 'Urgency review runtime mismatch')
        folder, receipt = stage_paths(root, URGENCY_REVIEW_RUNTIME, 'urgency-runtime')
        name = (folder / 'manifest.json').relative_to(root).as_posix()
        raw = read(root, name, URGENCY_REVIEW_RUNTIME_SHA)
        self.pins[name] = sha(raw)
        runtime_manifest = decode(raw)
        self.verification = verify_urgency_run(root, URGENCY_REVIEW_RUNTIME, parent, artifact_bytes=False)
        require(self.verification['verified_files'] == 71 and self.verification['skipped_binary_files'] == 21,
                'Urgency review JSON/binary scope mismatch')
        self.pins.update({'runs/' + parent + '/' + name: pin for name, pin in self.manifest['files'].items()
                          if name.endswith('.json')})
        self.report = decode(read(root, 'runs/' + parent + '/report.json', self.manifest['files']['report.json']))
        runtime_report = (folder / 'report.json').relative_to(root).as_posix()
        raw = read(root, runtime_report, runtime_manifest['files']['report.json'])
        self.pins[runtime_report] = sha(raw)
        self.runtime = decode(raw)
        self.pins.update({entry['path']: entry['sha256'] for entry in self.runtime['source_snapshots'].values()})
        self.jobs = [u['classifier_job'] for u in self.runtime['units'] if u['kind'] == 'classifier']
        for path in (receipt, folder.parent / 'urgency-run-receipt.json', folder.parent / 'urgency-authorization.json',
                stage_paths(root, URGENCY_MEASURE_PARENT, 'urgency-measurement')[0].parent / 'urgency-execution-claim.json'):
            name = path.relative_to(root).as_posix()
            self.pins[name] = sha(read(root, name))
        require(self.report['accounting']['completed_fits'] == 402
                and self.report['accounting']['new_completed_classifier_fits'] == 6
                and self.report['accounting']['new_completed_feature_fits'] == 3
                and self.report['accounting']['unresolved_attempts'] == 0
                and self.report['proposed_gate']['passes_proposed_screening_gate'] is False,
                'Urgency review requires the completed failed screening, with no unused fit budget')

    def scores(self, fold, candidate):
        require(type(fold) is int and fold in (0, 1, 2) and candidate in URGENCY_CANDIDATES,
                'Unlisted Urgency saved-score member')
        name = f'jobs/U-f{fold}-{candidate}/scratch/scores.json'
        require(name in self.manifest['files'], 'Missing sealed Urgency scores')
        return decode(read(self.root, 'runs/' + URGENCY_REVIEW_RUN + '/' + name, self.manifest['files'][name]))


def urgency_text_keys(row):
    require(type(row['subject']) is type(row['text']) is str, 'Urgency text review requires strings')
    subject, body = (' '.join(row[name].casefold().split()) for name in ('subject', 'text'))
    joined = subject + '\n' + body
    masked = re.sub(r'https?://\S+', '<url>', joined)
    masked = re.sub(r'[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}', '<email>', masked)
    masked = re.sub(r'\b[0-9a-f]{8}-[0-9a-f-]{20,}\b', '<identifier>', masked)
    masked = re.sub(r'\b\d+(?:[./:-]\d+)*\b', '<number>', masked)
    return dict(exact_joined=sha(joined.encode()), masked_template_joined=sha(' '.join(masked.split()).encode()))


def urgency_review_cohort(rows, folds, training_index, indices, control, context):
    score_position = {i: j for j, i in enumerate(indices['all_inner'])}
    selected = indices['cohort']
    values = [urgency_runtime_context(dict(subject=rows[i]['subject'], text=rows[i]['text'])) for i in selected]
    references = {}
    for view in ('exact_joined', 'masked_template_joined'):
        matched, mixed, disagreeing, unsupported = 0, 0, 0, 0
        reference_groups = set()
        for i in selected:
            found = training_index[view].get(urgency_text_keys(rows[i])[view], [])
            labels = {rows[j]['urgency'] for j in found}
            matched += bool(found)
            mixed += len(labels) > 1
            disagreeing += bool(labels - {rows[i]['urgency']})
            unsupported += bool(found) and rows[i]['urgency'] not in labels
            reference_groups.update(folds[j]['group'] for j in found)
        references[view] = dict(queries_with_training_reference=matched, queries_with_mixed_training_labels=mixed,
            queries_with_different_native_reference=disagreeing, queries_without_same_native_label_reference=unsupported,
            distinct_reference_groups=len(reference_groups), reference_scope='own inner train only')
    return dict(rows=len(selected), unique_groups=len({folds[i]['group'] for i in selected}),
        native_support=dict(sorted(Counter(rows[i]['urgency'] for i in selected).items())),
        log_subject_chars=distribution([v[0] for v in values]), log_body_chars=distribution([v[1] for v in values]),
        empty_subject_rows=sum(v[2] == 1 for v in values), subject_in_body_rows=sum(v[3] == 1 for v in values),
        forwarded_heuristic_rows=sum(v[4] == 1 for v in values), quoted_line_rows=sum(v[5] > 0 for v in values),
        U0_score=dict(control=score_quantiles([control[score_position[i]][0] for i in selected]),
                      context=score_quantiles([context[score_position[i]][0] for i in selected])),
        training_text_references=references)


def urgency_review_fold(rows, folds, fold, documents, jobs, original):
    training, inner = urgency_partition_indices(rows, folds, fold)
    require(set(documents) == set(URGENCY_CANDIDATES), 'Urgency review needs the matched two candidates')
    require(not {folds[i]['group'] for i in training} & {folds[i]['group'] for i in inner}, 'Urgency review group overlap')
    support = dict(Counter(rows[i]['urgency'] for i in training))
    replay, canonical = {}, {}
    for candidate in URGENCY_CANDIDATES:
        job_id = f'U-f{fold}-{candidate}'
        job = next(v for v in jobs if v['id'] == job_id)
        require(job['outer_fold'] == fold and job['W03_weights'] == urgency_training_weights(support)
                and job['training_membership_sha256'] == urgency_scope_summary(rows, folds, training)['membership_sha256']
                and job['inner_membership_sha256'] == urgency_scope_summary(rows, folds, inner)['membership_sha256'],
                'Urgency saved-score job/membership/weight mismatch')
        doc = documents[candidate]
        require(set(doc) == {'scope', 'training', 'inner'} and doc['scope'] == 'Oracle overlapping inner research only',
                'Urgency saved-score scope mismatch')
        diagnostics = {}
        for role, source in (('training', training), ('inner', inner)):
            value = doc[role]
            require(set(value) == {'ids', 'truth', 'scores', 'native_folds', 'classes'}
                    and value['ids'] == [rows[i]['id'] for i in source]
                    and value['truth'] == [rows[i]['urgency'] for i in source]
                    and value['native_folds'] == [folds[i]['fold'] for i in source]
                    and value['classes'] == list(URGENCY_LABELS), 'Urgency score ID/truth/native-fold/class alignment mismatch')
            diagnostics[role] = urgency_score_diagnostics(value['truth'], value['scores'], support,
                task_id=candidate, comparison_key=job['loss_comparison_key'], split_scope=role)
        stored = original['diagnostics'][job_id]
        require(all(same_audit_values(diagnostics[role]['metrics'], stored[role + '_metrics']) for role in ('training', 'inner'))
                and same_audit_values(task_loss_gap(diagnostics['training']['loss'], diagnostics['inner']['loss']), stored['losses']),
                'Urgency stored-score diagnostics replay differs from sealed run')
        replay[job_id] = dict(payload=dict(inner_metrics=diagnostics['inner']['metrics']))
        canonical[candidate] = probability_rows(doc['inner']['scores'], list(URGENCY_LABELS), list(URGENCY_LABELS))
    control, context = (canonical[name] for name in URGENCY_CANDIDATES)
    before, after = ([URGENCY_LABELS[max(range(3), key=score.__getitem__)] for score in values] for values in (control, context))
    cohorts = {name: [] for name in ('unchanged_correct', 'context_rescue', 'context_harm', 'changed_both_wrong',
        'unchanged_wrong', 'rescued_U0', 'lost_U0', 'new_U0_false_alarm', 'removed_U0_false_alarm', 'U1_U2_prediction_change')}
    transitions = [[0] * 3 for _ in range(3)]
    changed = set()
    for i, a, b in zip(inner, before, after, strict=True):
        y = rows[i]['urgency']
        transitions[int(a)][int(b)] += 1
        name = ('unchanged_correct' if a == b == y else 'context_rescue' if a != y and b == y else
                'context_harm' if a == y and b != y else 'changed_both_wrong' if a != b else 'unchanged_wrong')
        cohorts[name].append(i)
        for label, condition in [('rescued_U0', y == '0' and a != '0' and b == '0'),
                ('lost_U0', y == '0' and a == '0' and b != '0'),
                ('new_U0_false_alarm', y != '0' and a != '0' and b == '0'),
                ('removed_U0_false_alarm', y != '0' and a == '0' and b != '0'),
                ('U1_U2_prediction_change', {a, b} == {'1', '2'})]:
            if condition:
                cohorts[label].append(i)
        if a != b:
            changed.add(rows[i]['id'])
    a, b = [replay[f'U-f{fold}-{name}']['payload']['inner_metrics']['per_class'][0] for name in URGENCY_CANDIDATES]
    require(len(cohorts['rescued_U0']) - len(cohorts['lost_U0']) == b['tp'] - a['tp']
            and len(cohorts['new_U0_false_alarm']) - len(cohorts['removed_U0_false_alarm']) == b['fp'] - a['fp'],
            'Urgency paired U0 event accounting mismatch')
    index = {view: defaultdict(list) for view in ('exact_joined', 'masked_template_joined')}
    for i in training:
        for view, key in urgency_text_keys(rows[i]).items():
            index[view][key].append(i)
    summaries = {name: urgency_review_cohort(rows, folds, index, dict(all_inner=inner, cohort=values), control, context)
                 for name, values in cohorts.items()}
    return dict(fold=fold, rows=len(inner), unique_groups=len({folds[i]['group'] for i in inner}),
        training_membership_sha256=urgency_scope_summary(rows, folds, training)['membership_sha256'],
        inner_membership_sha256=urgency_scope_summary(rows, folds, inner)['membership_sha256'],
        fixed_policy_replay_matches=True, prediction_transition_labels=list(URGENCY_LABELS),
        prediction_transition_matrix=transitions, changed_occurrences=len(changed), cohorts=summaries,
        cohort_counts_are_overlapping=True, raw_IDs_or_text_exported=False), replay, changed, {rows[i]['id'] for i in inner}


def urgency_matched_review(root, execution, parent):
    folder, _ = stage_paths(root, execution, 'urgency-review')
    require(not folder.parent.exists(), 'Fresh Urgency review ID required; no overwrite/retry')
    configuration(root)
    inputs = UrgencyReviewInputs(root, parent)
    rows, folds, frozen = frozen_rows(root)
    require(len(rows) == 33995 and len(validate_rows(rows, folds)) == 32443, 'Urgency review frozen population mismatch')
    inputs.pins.update(frozen)
    reviews, replay, changed, inner_ids = [], {}, set(), set()
    for fold in range(3):
        documents = {name: inputs.scores(fold, name) for name in URGENCY_CANDIDATES}
        result, local_replay, local_changed, local_inner = urgency_review_fold(rows, folds, fold, documents, inputs.jobs, inputs.report)
        reviews.append(result)
        replay.update(local_replay)
        changed.update(local_changed)
        inner_ids.update(local_inner)
        print('R7_URGENCY_MATCHED_REVIEW_FOLD', fold, 'changed', result['changed_occurrences'], 'NO_FIT', flush=True)
    require(same_audit_values(urgency_research_screening(replay), inputs.report['proposed_gate']),
            'Urgency review cannot alter the historical failed screening')
    sources = {}
    for name in MEASUREMENT_SOURCES:
        relative, pin = snapshot_source(root, name)
        sources[name] = dict(path=relative, sha256=pin)
        inputs.pins[relative] = pin
    report = dict(stage='9.7.R7.3.REVIEW', status='urgency_matched_review_completed_no_policy_change',
        policy=URGENCY_REVIEW_POLICY, acceptance_targets=TARGETS, parent_run=parent,
        parent_manifest_sha256=URGENCY_REVIEW_RUN_SHA, historical_runtime=URGENCY_REVIEW_RUNTIME,
        historical_runtime_manifest_sha256=URGENCY_REVIEW_RUNTIME_SHA,
        source_snapshots=sources, historical_run_sources=inputs.runtime['source_snapshots'],
        historical_JSON_verification=inputs.verification, folds=reviews,
        historical_screening_gate=inputs.report['proposed_gate'], stored_policy_replay=True,
        inner_occurrences=sum(v['rows'] for v in reviews), distinct_inner_rows=len(inner_ids),
        changed_occurrences=sum(v['changed_occurrences'] for v in reviews), distinct_changed_rows=len(changed),
        distinct_changed_IDs_sha256=ids_sha(sorted(changed)), pooled_independent_metrics_allowed=False,
        train_data_read=True, saved_score_documents_read=6, model_or_embedding_bytes_read=False,
        model_inference_calls=0, encoder_forwards=0, new_model_scores_generated=False,
        threshold_search=False, raw_IDs_or_text_exported=False, historical_run_mutated=False,
        remaining_approved_classifier_fits=0, remaining_approved_feature_fits=0, new_authorization_created=False,
        native_semantics_verified=False, creation_time_field_availability_verified=False,
        observations_provenance='automated string heuristics, not human/native verification or ground truth',
        exact_normalization_version='casefold-whitespace-subject-newline-body/1.0.0',
        template_mask_version='casefold-whitespace-url-email-uuid-number/1.0.0',
        information_missing_or_irreducible_error_proven=False,
        warnings=['Paired overlapping inner cohorts; distinct counts are not independent pooled evidence.',
            'Exact and masked-template matches are separate; masking may remove meaningful incident details.',
            'Mixed labels under a masked template do not prove wrong native labels or an accuracy ceiling.',
            'Only own inner-train references; no labels, folds, decision rules or acceptance targets change.',
            'Creation-time chronology and native semantics remain unresolved; absent markers do not prove no leakage.'])
    return write_stage(root, execution, 'urgency-review', report, inputs.pins)


def verify_urgency_matched_review(root, execution):
    manifest, report = verify_stage(root, execution, 'urgency-review')
    require(report['parent_run'] == URGENCY_REVIEW_RUN and report['parent_manifest_sha256'] == URGENCY_REVIEW_RUN_SHA
            and report['historical_runtime'] == URGENCY_REVIEW_RUNTIME
            and report['historical_runtime_manifest_sha256'] == URGENCY_REVIEW_RUNTIME_SHA, 'Urgency review parent identity drift')
    for name, pin in (('runs/' + URGENCY_REVIEW_RUN + '/manifest.json', URGENCY_REVIEW_RUN_SHA),
            ('artifacts/praktikum09/endava-r7/' + URGENCY_REVIEW_RUNTIME + '/urgency-runtime/manifest.json', URGENCY_REVIEW_RUNTIME_SHA)):
        require(manifest['input_sha256'][name] == pin, 'Urgency review parent seal mismatch')
        read(root, name, pin)
    old_run = decode(read(root, 'runs/' + URGENCY_REVIEW_RUN + '/manifest.json', URGENCY_REVIEW_RUN_SHA))
    old_report_name = 'runs/' + URGENCY_REVIEW_RUN + '/report.json'
    require(manifest['input_sha256'][old_report_name] == old_run['files']['report.json'], 'Urgency review report linkage drift')
    old_report = decode(read(root, old_report_name, old_run['files']['report.json']))
    require(same_audit_values(report['historical_screening_gate'], old_report['proposed_gate'])
            and old_report['accounting']['completed_fits'] == 402, 'Urgency review historical decision changed')
    runtime_name = 'artifacts/praktikum09/endava-r7/' + URGENCY_REVIEW_RUNTIME + '/urgency-runtime/'
    old_runtime = decode(read(root, runtime_name + 'manifest.json', URGENCY_REVIEW_RUNTIME_SHA))
    require(manifest['input_sha256'][runtime_name + 'report.json'] == old_runtime['files']['report.json'],
            'Urgency review historical runtime report linkage drift')
    old_runtime_report = decode(read(root, runtime_name + 'report.json', old_runtime['files']['report.json']))
    require(report['historical_run_sources'] == old_runtime_report['source_snapshots'], 'Urgency review historical source identity drift')
    require(report['model_or_embedding_bytes_read'] is False and report['model_inference_calls'] == report['encoder_forwards'] == 0
            and report['new_model_scores_generated'] is report['threshold_search'] is report['raw_IDs_or_text_exported'] is False
            and report['historical_run_mutated'] is report['new_authorization_created'] is False
            and report['remaining_approved_classifier_fits'] == report['remaining_approved_feature_fits'] == 0
            and report['saved_score_documents_read'] == 6 and report['stored_policy_replay'] is True
            and report['historical_JSON_verification']['verified_files'] == 71
            and report['historical_JSON_verification']['skipped_binary_files'] == 21
            and report['pooled_independent_metrics_allowed'] is report['native_semantics_verified'] is False
            and report['creation_time_field_availability_verified'] is report['information_missing_or_irreducible_error_proven'] is False,
            'Urgency review cannot authorize training or claim native verification/independent acceptance')
    require(len(report['folds']) == 3 and [v['fold'] for v in report['folds']] == [0, 1, 2]
            and all(v['fixed_policy_replay_matches'] is True for v in report['folds'])
            and report['historical_screening_gate']['passes_proposed_screening_gate'] is False,
            'Urgency review fold/replay mismatch')
    for fold in report['folds']:
        partition = ('unchanged_correct', 'context_rescue', 'context_harm', 'changed_both_wrong', 'unchanged_wrong')
        matrix = fold['prediction_transition_matrix']
        require(set(fold['cohorts']) == {*partition, 'rescued_U0', 'lost_U0', 'new_U0_false_alarm', 'removed_U0_false_alarm', 'U1_U2_prediction_change'}
                and sum(fold['cohorts'][name]['rows'] for name in partition) == fold['rows']
                and fold['prediction_transition_labels'] == list(URGENCY_LABELS)
                and len(matrix) == 3 and all(len(row) == 3 and all(type(v) is int and v >= 0 for v in row) for row in matrix)
                and sum(sum(row) for row in matrix) == fold['rows']
                and sum(matrix[i][j] for i in range(3) for j in range(3) if i != j) == fold['changed_occurrences']
                and sum(fold['cohorts'][name]['rows'] for name in ('context_rescue', 'context_harm', 'changed_both_wrong'))
                    == fold['changed_occurrences']
                and fold['raw_IDs_or_text_exported'] is False, 'Urgency review cohort accounting mismatch')
        for cohort in fold['cohorts'].values():
            n = cohort['rows']
            require(type(n) is int and 0 <= cohort['unique_groups'] <= n
                    and sum(cohort['native_support'].values()) == n and set(cohort['native_support']) <= set(URGENCY_LABELS)
                    and all(0 <= cohort[name] <= n for name in
                        ('empty_subject_rows', 'subject_in_body_rows', 'forwarded_heuristic_rows', 'quoted_line_rows')),
                    'Urgency review cohort statistics invalid')
            for view in cohort['training_text_references'].values():
                require(all(0 <= view[key] <= n for key in ('queries_with_training_reference', 'queries_with_mixed_training_labels',
                        'queries_with_different_native_reference', 'queries_without_same_native_label_reference'))
                        and view['reference_scope'] == 'own inner train only', 'Urgency training reference scope drift')
    require(report['inner_occurrences'] == sum(v['rows'] for v in report['folds'])
            and report['changed_occurrences'] == sum(v['changed_occurrences'] for v in report['folds'])
            and 0 <= report['distinct_changed_rows'] <= report['changed_occurrences']
            and 0 < report['distinct_inner_rows'] <= report['inner_occurrences'], 'Urgency review overlapping-scope counts invalid')
    for name, pin in FROZEN.items():
        require(manifest['input_sha256'][name] == pin, 'Urgency review frozen input pin drift')
    for sources, expected in ((report['source_snapshots'], MEASUREMENT_SOURCES),
                              (report['historical_run_sources'], URGENCY_EXECUTION_SOURCES)):
        require(set(sources) == set(expected), 'Urgency review source closure incomplete')
        for entry in sources.values():
            require(manifest['input_sha256'][entry['path']] == entry['sha256'], 'Urgency review snapshot linkage mismatch')
            read(root, entry['path'], entry['sha256'])
    return report


def p09_freeze_folder(root, execution):
    identifier(execution)
    return safe_path(root, 'artifacts/praktikum09/closure/' + P09_FREEZE_BUNDLE + '/' + execution)


def p09_freeze_grant_contract(grant, execution):
    require(grant.get('format') == 'polaris-freeze-authorization/1.0.0'
            and grant.get('approved') is True and grant.get('actor') == 'user_console'
            and grant.get('assistant_execution_authorized') is False
            and grant.get('approval_phrase') == 'FREEZE_POLARIS_ONLY'
            and isinstance(grant.get('user_approval_reference'), str) and grant['user_approval_reference'].strip()
            and grant.get('execution') == execution and grant.get('bundle_id') == P09_FREEZE_BUNDLE
            and grant.get('manifest_sha256') == P09_FREEZE_BUNDLE_SHA
            and grant.get('F2_manifest_sha256') == P09_FREEZE_F2_SHA
            and grant.get('F3_review_sha256') == P09_FREEZE_F3_SHA,
            'Explicit console authorization for this Polaris F4 is required')
    require(grant.get('budget') == dict(classifier_fits=0, feature_fits=0, calibration_fits=0, nested_inner_fits=0)
            and grant.get('completed_fits') == 402 and grant.get('unused_nested_inner_fits') == 24
            and grant.get('nested_decision') == 'deferred_for_P09_closure_not_run'
            and grant.get('closed_actions') == ['new_fit', 'feature_fit', 'calibration', 'nested_verification',
                'validation', 'final_test', 'model_inference', 'deployment']
            and grant.get('endava_acceptance') == grant.get('overall_dual_profile_acceptance') == 'acceptance_not_met',
            'F4 cannot open fits, validation, nested work or change acceptance')
    sources = grant.get('execution_source_sha256', {})
    require(set(sources) == set(MEASUREMENT_SOURCES)
            and all(isinstance(v, str) and re.fullmatch('[0-9a-f]{64}', v) for v in sources.values()),
            'F4 execution source closure required')


def p09_freeze_report_contract(report):
    from src.artifact_bundle import CLASSES, TARGETS as delivery_targets
    require(report['format'] == 'polaris-artifact-freeze/1.0.0' and report['stage'] == '9.7.F4'
            and report['status'] == 'frozen_with_recorded_limitations'
            and report['bundle_id'] == P09_FREEZE_BUNDLE and report['manifest_sha256'] == P09_FREEZE_BUNDLE_SHA
            and report['F2_manifest_sha256'] == P09_FREEZE_F2_SHA and report['F3_review_sha256'] == P09_FREEZE_F3_SHA
            and report['model_fingerprints'] == P09_FREEZE_MODELS and report['classes'] == CLASSES,
            'F4 artifact identity or class ordering changed')
    require(report['policy'] == P09_FREEZE_POLICY and report['acceptance_targets'] == delivery_targets
            and report['artifact_scope'] == 'polaris-support-v1' and report['project_acceptance_scope'] == 'dual_profile'
            and report['historical_bundle_policy']['completed_fits'] == 387
            and report['historical_bundle_policy']['formal_freeze_authorized'] is False
            and report['nested_verification'] == 'not_run'
            and report['nested_decision'] == 'deferred_for_P09_closure_not_run'
            and report['historical_resource_enforcement_verified'] is False
            and report['original_bundle_mutated'] is report['inference_performed'] is False
            and report['full_bundle_byte_verification_completed'] is True
            and report['verified_bundle_payload_files'] == 36,
            'F4 cannot rewrite historical policy, acceptance or unperformed checks')


def p09_freeze(root, execution, authorization_sha):
    require(isinstance(authorization_sha, str) and re.fullmatch('[0-9a-f]{64}', authorization_sha),
            'F4 authorization SHA is required; nothing started')
    folder = p09_freeze_folder(root, execution)
    grant = decode(read(folder, 'freeze-authorization.json', authorization_sha))
    p09_freeze_grant_contract(grant, execution)
    require(not (folder / 'freeze-started.json').exists() and not (folder / 'freeze.json').exists()
            and not (folder / 'freeze-receipt.json').exists(), 'F4 execution already claimed; no overwrite/retry')
    for name, pin in grant['execution_source_sha256'].items():
        read(root, name, pin)
    durable_record(folder / 'freeze-started.json', dict(stage='9.7.F4', execution=execution,
        authorization_sha256=authorization_sha, timestamp=stamp(), automatic_retry=False))
    try:
        from src.artifact_bundle import verify_bundle, TARGETS as delivery_targets
        _, bundle, manifest, meta, digest = verify_bundle(root, P09_FREEZE_BUNDLE)
        require(digest == P09_FREEZE_BUNDLE_SHA, 'F4 requires the reviewed prepared bundle')
        pins = {'artifacts/praktikum09/bundles/' + P09_FREEZE_BUNDLE + '/manifest.json': digest}
        metadata_name = 'artifacts/praktikum09/bundles/' + P09_FREEZE_BUNDLE + '/metadata.json'
        pins[metadata_name] = manifest['files']['metadata.json']['sha256']
        read(root, metadata_name, pins[metadata_name])
        def historical(name, pin):
            raw = read(root, name, pin)
            pins[name] = pin
            return decode(raw)
        f2_manifest = historical(P09_FREEZE_TECHNICAL + 'execution-manifest.json', P09_FREEZE_F2_SHA)
        for name, pin in f2_manifest['files'].items():
            require(re.fullmatch('[A-Za-z0-9-]+[.]json', name) is not None, 'F4 only reads sealed F2 JSON members')
            historical(P09_FREEZE_TECHNICAL + name, pin)
        f2 = decode(read(root, P09_FREEZE_TECHNICAL + 'result.json', f2_manifest['files']['result.json']))
        f3 = historical(P09_FREEZE_TECHNICAL + 'review.json', P09_FREEZE_F3_SHA)
        require(f2_manifest['stage'] == '9.7.F2' and f2_manifest['status'] == 'completed'
                and f2['status'] == 'passed' and f3['status'] == 'reviewed_with_limitations'
                and f2_manifest['manifest_sha256'] == f2['manifest_sha256'] == f3['manifest_sha256'] == digest
                and f3['F2_execution_manifest_sha256'] == P09_FREEZE_F2_SHA
                and f3['nested_defer_or_waiver_decision'] == 'pending'
                and f3['historical_resource_enforcement_verified'] is False,
                'F4 technical evidence linkage or limitations drift')
        current_manifest = historical('runs/' + URGENCY_REVIEW_RUN + '/manifest.json', URGENCY_REVIEW_RUN_SHA)
        current_report = historical('runs/' + URGENCY_REVIEW_RUN + '/report.json', current_manifest['files']['report.json'])
        require(current_report['accounting']['completed_fits'] == 402
                and current_report['accounting']['unused_nested_inner_fits'] == 24
                and current_report['accounting']['unresolved_attempts'] == 0, 'F4 accounting drift')
        sources = {}
        for name, pin in grant['execution_source_sha256'].items():
            relative, actual = snapshot_source(root, name)
            require(actual == pin, 'F4 source changed after console approval')
            sources[name] = dict(path=relative, sha256=pin)
            pins[relative] = pin
        report = dict(format='polaris-artifact-freeze/1.0.0', stage='9.7.F4', status='frozen_with_recorded_limitations',
            execution=execution, bundle_id=P09_FREEZE_BUNDLE, manifest_sha256=digest,
            F2_manifest_sha256=P09_FREEZE_F2_SHA, F3_review_sha256=P09_FREEZE_F3_SHA,
            model_fingerprints={k: v['model_sha256'] for k, v in meta['models'].items()},
            classes={k: v['classes'] for k, v in meta['models'].items()},
            artifact_scope='polaris-support-v1', project_acceptance_scope='dual_profile',
            policy=P09_FREEZE_POLICY, historical_bundle_policy=meta['policy'], acceptance_targets=delivery_targets,
            nested_verification='not_run', nested_decision=grant['nested_decision'],
            historical_resource_enforcement_verified=False, original_bundle_mutated=False, inference_performed=False,
            full_bundle_byte_verification_completed=True, verified_bundle_payload_files=len(manifest['files']),
            source_snapshots=sources, input_sha256=pins, authorization_sha256=authorization_sha, timestamp=stamp())
        p09_freeze_report_contract(report)
        raw = encode(report)
        write_new(folder / 'freeze.json', raw)
        durable_record(folder / 'freeze-receipt.json', dict(stage='9.7.F4', execution=execution,
            freeze_sha256=sha(raw), authorization_sha256=authorization_sha, policy=P09_FREEZE_POLICY, timestamp=stamp()))
        return dict(stage='9.7.F4', status=report['status'], execution=execution, freeze_sha256=sha(raw),
            bundle_id=P09_FREEZE_BUNDLE, policy=P09_FREEZE_POLICY, model_objects_loaded=0, validation_authorized=False)
    except BaseException as exc:
        if not (folder / 'failure.json').exists():
            durable_record(folder / 'failure.json', dict(stage='9.7.F4', error=str(exc),
                automatic_retry=False, preserve_started_record=True, timestamp=stamp()))
        raise


def p09_freeze_verify(root, execution):
    folder = p09_freeze_folder(root, execution)
    receipt = decode(read(folder, 'freeze-receipt.json'))
    require(receipt['stage'] == '9.7.F4' and receipt['execution'] == execution
            and receipt['policy'] == P09_FREEZE_POLICY, 'F4 receipt mismatch')
    report = decode(read(folder, 'freeze.json', receipt['freeze_sha256']))
    grant = decode(read(folder, 'freeze-authorization.json', receipt['authorization_sha256']))
    p09_freeze_grant_contract(grant, execution)
    p09_freeze_report_contract(report)
    started = decode(read(folder, 'freeze-started.json'))
    require(report['execution'] == execution and report['authorization_sha256'] == receipt['authorization_sha256']
            and started['execution'] == execution and started['authorization_sha256'] == receipt['authorization_sha256']
            and set(report['source_snapshots']) == set(MEASUREMENT_SOURCES), 'F4 execution/source seal mismatch')
    fixed = {'artifacts/praktikum09/bundles/' + P09_FREEZE_BUNDLE + '/manifest.json': P09_FREEZE_BUNDLE_SHA,
             P09_FREEZE_TECHNICAL + 'execution-manifest.json': P09_FREEZE_F2_SHA,
             P09_FREEZE_TECHNICAL + 'review.json': P09_FREEZE_F3_SHA,
             'runs/' + URGENCY_REVIEW_RUN + '/manifest.json': URGENCY_REVIEW_RUN_SHA}
    bundle_manifest = decode(read(root, next(k for k in fixed if k.startswith('artifacts/praktikum09/bundles/')), P09_FREEZE_BUNDLE_SHA))
    fixed['artifacts/praktikum09/bundles/' + P09_FREEZE_BUNDLE + '/metadata.json'] = bundle_manifest['files']['metadata.json']['sha256']
    f2_manifest = decode(read(root, P09_FREEZE_TECHNICAL + 'execution-manifest.json', P09_FREEZE_F2_SHA))
    fixed.update({P09_FREEZE_TECHNICAL + name: pin for name, pin in f2_manifest['files'].items()
                  if re.fullmatch('[A-Za-z0-9-]+[.]json', name)})
    current_manifest = decode(read(root, 'runs/' + URGENCY_REVIEW_RUN + '/manifest.json', URGENCY_REVIEW_RUN_SHA))
    fixed['runs/' + URGENCY_REVIEW_RUN + '/report.json'] = current_manifest['files']['report.json']
    for name, entry in report['source_snapshots'].items():
        require(entry['sha256'] == grant['execution_source_sha256'][name]
                and entry['path'] == 'artifacts/praktikum09/source-snapshots/' + entry['sha256'] + '/' + name,
                'F4 source/grant fingerprint or snapshot path mismatch')
        fixed[entry['path']] = entry['sha256']
    require(report['input_sha256'] == fixed, 'F4 metadata verification scope mismatch')
    for name, pin in fixed.items():
        read(root, name, pin)
    return dict(stage='9.7.F4', status=report['status'], execution=execution, freeze_sha256=receipt['freeze_sha256'],
        policy=P09_FREEZE_POLICY, new_fits_this_invocation=0, model_objects_loaded=0,
        verification_scope='sealed_freeze_grant_metadata_and_source_snapshots_no_model_or_dataset_reread')


def p09_validation_grant_contract(grant, execution):
    require(grant.get('format') == 'polaris-validation-authorization/1.0.0'
            and grant.get('approved') is True and grant.get('actor') == 'user_console'
            and grant.get('assistant_execution_authorized') is False
            and grant.get('approval_phrase') == 'VALIDATE_FROZEN_POLARIS_ONLY'
            and isinstance(grant.get('user_approval_reference'), str) and grant['user_approval_reference'].strip()
            and grant.get('execution') == execution and grant.get('bundle_id') == P09_FREEZE_BUNDLE
            and grant.get('manifest_sha256') == P09_FREEZE_BUNDLE_SHA
            and grant.get('freeze_execution') == P09_FROZEN_EXECUTION and grant.get('freeze_sha256') == P09_FROZEN_SHA,
            'Separate console authorization for frozen Polaris G1/G2 is required')
    require(grant.get('validation_input') == dict(path=P09_VALIDATION_CSV, sha256=P09_VALIDATION_SHA, rows=4000)
            and grant.get('budget') == dict(classifier_fits=0, feature_fits=0, calibration_fits=0, nested_inner_fits=0)
            and grant.get('completed_fits') == 402 and grant.get('unused_nested_inner_fits') == 24
            and grant.get('permitted_actions') == ['G1_frozen_validation_once', 'G2_same_record_reload_and_error_analysis']
            and grant.get('closed_actions') == ['train_data', 'endava_validation', 'final_test', 'new_fit',
                'feature_fit', 'calibration', 'threshold_search', 'model_selection', 'nested_verification', 'deployment']
            and grant.get('endava_acceptance') == grant.get('overall_dual_profile_acceptance') == 'acceptance_not_met',
            'G1/G2 cannot change frozen data, fit budget, selection or acceptance scope')
    sources = grant.get('execution_source_sha256', {})
    require(set(sources) == set(MEASUREMENT_SOURCES)
            and all(isinstance(v, str) and re.fullmatch('[0-9a-f]{64}', v) for v in sources.values()),
            'G1/G2 source closure required')


def p09_validation_authority(root, execution, grant_sha):
    require(isinstance(grant_sha, str) and re.fullmatch('[0-9a-f]{64}', grant_sha),
            'G1/G2 authorization SHA required; no model or validation access')
    folder = p09_freeze_folder(root, execution)
    grant = decode(read(folder, 'validation-authorization.json', grant_sha))
    p09_validation_grant_contract(grant, execution)
    for name, pin in grant['execution_source_sha256'].items():
        read(root, name, pin)
    frozen = p09_freeze_verify(root, P09_FROZEN_EXECUTION)
    require(frozen['freeze_sha256'] == P09_FROZEN_SHA, 'G1/G2 freeze identity mismatch')
    return folder, grant


def p09_validation_rows(raw, expected_rows=4000):
    from src.artifact_bundle import CLASSES
    required = ['id', 'subject', 'text', 'department', 'priority']
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    require(reader.fieldnames is not None and len(reader.fieldnames) == len(set(reader.fieldnames))
            and set(required) <= set(reader.fieldnames), 'Polaris validation headers mismatch')
    values = list(reader)
    require(len(values) == expected_rows and all(None not in row for row in values), 'Polaris validation row count/layout mismatch')
    rows = [{k: row[k] for k in required} for row in values]
    require(all(all(isinstance(v, str) for v in row.values()) and row['id'].strip()
            and (row['subject'] + ' ' + row['text']).strip() for row in rows)
            and len({row['id'] for row in rows}) == len(rows), 'Polaris validation empty/duplicate ID or text')
    for task in ('department', 'priority'):
        require({row[task] for row in rows} == set(CLASSES[task]), 'Polaris validation native label coverage mismatch')
    return rows


def p09_validation_metrics(truth, predicted, classes):
    require(truth and len(truth) == len(predicted) and len(classes) == len(set(classes))
            and set(truth) | set(predicted) <= set(classes), 'Polaris metric scope/class mismatch')
    matrix = [[sum(a == c and b == d for a, b in zip(truth, predicted, strict=True)) for d in classes] for c in classes]
    metrics = []
    for j, label in enumerate(classes):
        tp = matrix[j][j]
        fn, fp = sum(matrix[j]) - tp, sum(row[j] for row in matrix) - tp
        tn = len(truth) - tp - fn - fp
        metrics.append(dict(label=label, support=tp + fn, tp=tp, fn=fn, fp=fp, tn=tn,
            precision=tp / (tp + fp) if tp + fp else 0., recall=tp / (tp + fn) if tp + fn else None,
            f1=2 * tp / (2 * tp + fn + fp) if 2 * tp + fn + fp else 0.,
            false_positive_rate=fp / (fp + tn) if fp + tn else None))
    return dict(n=len(truth), labels=list(classes), confusion_matrix=matrix, per_class=metrics,
        macro=math.fsum(v['f1'] for v in metrics) / len(classes),
        weighted=math.fsum(v['f1'] * v['support'] for v in metrics) / len(truth),
        accuracy=sum(a == b for a, b in zip(truth, predicted, strict=True)) / len(truth),
        critical=next((v for v in metrics if v['label'] == 'critical'), None))


def p09_validation_losses(truth, scores, classes, weights, semantics):
    require(truth and len(truth) == len(scores) and len(classes) == len(set(classes))
            and set(truth) <= set(classes) and set(weights) == set(classes)
            and all(type(v) in (int, float) and math.isfinite(v) and v > 0 for v in weights.values()),
            'Polaris loss alignment or historical training weights mismatch')
    require(all(len(row) == len(classes) and all(type(v) in (int, float) and math.isfinite(v) for v in row) for row in scores),
            'Polaris loss score shape/finiteness mismatch')
    if semantics == 'raw_probability_not_calibrated':
        require(all(all(0 <= v <= 1 for v in row) and math.isclose(sum(row), 1, abs_tol=1e-8, rel_tol=0) for row in scores),
                'Polaris LR raw probability contract')
        values = [-math.log(max(row[classes.index(y)], 1e-15)) for y, row in zip(truth, scores, strict=True)]
        names = ('unweighted_CE_without_L2', 'weighted_CE_without_L2')
    else:
        require(semantics == 'raw_margin_confidence_null', 'Unlisted Polaris native score semantics')
        values = [math.fsum(max(0., 1 - (1 if label == y else -1) * v) ** 2 for label, v in zip(classes, row, strict=True))
                  for y, row in zip(truth, scores, strict=True)]
        names = ('unweighted_mean_OvR_squared_hinge_sum_over_classes_without_L2',
                 'weighted_mean_OvR_squared_hinge_sum_over_classes_without_L2')
    denominator = math.fsum(weights[y] for y in truth)
    return {names[0]: math.fsum(values) / len(values),
            names[1]: math.fsum(weights[y] * v for y, v in zip(truth, values, strict=True)) / denominator,
            'weights_scope': 'frozen_full_train_metadata_not_validation_labels', 'L2_included': False,
            'optimizer_objective_or_epoch_loss_claimed': False}


def p09_error_case(rows, predictions):
    require(set(predictions) == {'department', 'priority'}
            and all(len(v) == len(rows) for v in predictions.values()), 'Polaris error case alignment')
    rules = [('priority', 'critical_false_negative', lambda row, guess: row['priority'] == 'critical' and guess != 'critical'),
             ('priority', 'critical_false_alarm', lambda row, guess: row['priority'] != 'critical' and guess == 'critical'),
             ('priority', 'priority_mismatch', lambda row, guess: row['priority'] != guess),
             ('department', 'routing_mismatch', lambda row, guess: row['department'] != guess)]
    effects = dict(critical_false_negative='Критическая заявка может задержаться в очереди.',
        critical_false_alarm='Ложная тревога отвлекает оператора от других заявок.',
        priority_mismatch='Заявка получает неверное место в очереди.', routing_mismatch='Заявку придётся перенаправить другому подразделению.')
    for task, kind, condition in rules:
        for i, row in enumerate(rows):
            guess = predictions[task][i]
            if condition(row, guess):
                return dict(case_available=True, source='selected_frozen_model_authorized_validation', task=task, kind=kind,
                    id=row['id'], subject=row['subject'], text=row['text'], truth=row[task], predicted=guess,
                    consequence=effects[kind], operator_action='Проверить заявку и при необходимости изменить рекомендацию.',
                    cause='Причина по одному прогнозу не установлена; требуется анализ контекста.',
                    cause_human_verified=False, automated_observation_not_ground_truth=True, record_level_content_local_only=True)
    return dict(case_available=False, reason='Zero priority and department errors on this frozen validation output.',
        no_error_fabricated=True, record_level_content_local_only=True)


def p09_validation_output_contract(g1, g2, report, files):
    from src.artifact_bundle import CLASSES, TARGETS as delivery_targets
    require(g1['stage'] == '9.7.G1' and g1['status'] == 'completed_frozen_development_validation'
            and g2['stage'] == '9.7.G2' and g2['status'] == 'completed'
            and report['stage'] == '9.7.G1-G2' and report['status'] == 'completed_frozen_validation_and_reload'
            and g1['execution'] == g2['execution'] == report['execution']
            and g1['freeze_sha256'] == g2['freeze_sha256'] == report['freeze_sha256'] == P09_FROZEN_SHA
            and g1['manifest_sha256'] == report['manifest_sha256'] == P09_FREEZE_BUNDLE_SHA
            and report['freeze_execution'] == P09_FROZEN_EXECUTION
            and report['bundle_id'] == P09_FREEZE_BUNDLE, 'G1/G2 stage or frozen artifact identity drift')
    require(g1['rows'] == 4000 and report['validation_input'] == g1['validation_input']
            == dict(path=P09_VALIDATION_CSV, sha256=P09_VALIDATION_SHA, rows=4000)
            and g1['acceptance_targets'] == report['acceptance_targets'] == delivery_targets
            and report['policy'] == P09_VALIDATION_POLICY
            and g1['policy'] == dict(P09_VALIDATION_POLICY, model_objects_loaded=2)
            and g2['policy'] == dict(P09_VALIDATION_POLICY, model_objects_loaded=4)
            and g1['independent_final_acceptance'] is g1['selection_or_threshold_tuning'] is False
            and report['original_bundle_mutated'] is report['selection_or_threshold_tuning']
                is report['independent_final_acceptance'] is report['independent_peer_verification'] is False
            and g2['independent_peer_verification'] is g2['historical_pre_save_validation_evidence_created'] is False
            and g1['model_fingerprints'] == P09_FREEZE_MODELS
            and report['native_score_types'] == g1['native_score_types']
                == dict(department='raw_probability_not_calibrated', priority='raw_margin_confidence_null'),
            'G1/G2 data, policy or evidence scope drift')
    require(report['models'] == g1['models'] and set(g1['models']) == set(g2['models']) == set(CLASSES)
            and g2['G1_report_sha256'] == files['g1.json'] and g2['G1_predictions_sha256'] == files['predictions.csv']
            and g2['error_case_sha256'] == files['error-case.json']
            and g2['original_artifact_reload_matches'] == g2['fresh_save_load_matches']
                == report['original_artifact_reload_matches'] == report['fresh_save_load_matches'] == 2
            and g2['error_case_available'] == report['error_case_available'], 'G1/G2 artifact linkage drift')
    for task in CLASSES:
        diagnostic, parity = g1['models'][task], g2['models'][task]
        require(diagnostic['metrics']['n'] == 4000 and diagnostic['metrics']['labels'] == CLASSES[task]
                and diagnostic['overfitting_absence_proven'] is False
                and diagnostic['losses']['weights_scope'] == 'frozen_full_train_metadata_not_validation_labels'
                and diagnostic['losses']['L2_included'] is False and parity['model_sha256'] == P09_FREEZE_MODELS[task]
                and parity['original_artifact_reload_matches_saved_G1'] is True
                and parity['score_atol'] == 1e-12 and parity['score_rtol'] == 0
                and parity['fresh_save_load']['status'] == 'passed'
                and parity['fresh_save_load']['formal_validation_check'] is True
                and parity['fresh_save_load']['historical_pre_save_evidence_created']
                    is parity['fresh_save_load']['original_artifact_mutated'] is False,
                'G1/G2 model diagnostics, semantics or serialization evidence drift')
    critical = g1['models']['priority']['metrics']['critical']
    passed = all(v['metrics']['macro'] >= .72 for v in g1['models'].values()) and critical['recall'] is not None and critical['recall'] >= .8
    require(g1['passes_Polaris_development_targets'] == report['passes_Polaris_development_targets'] == passed,
            'Polaris development target decision drift')


def p09_saved_predictions_contract(raw, g1, first, g2, case):
    from src.artifact_bundle import CLASSES
    headers = ['id', 'department_truth', 'priority_truth', 'department_predicted', 'priority_predicted',
               'department_probability', 'priority_confidence']
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    rows = list(reader)
    require(reader.fieldnames == headers and len(rows) == 4000
            and len({row['id'] for row in rows}) == 4000 and all(row['id'] for row in rows)
            and all(set(row) == set(headers) and row['priority_confidence'] == '' for row in rows),
            'Saved G1 CSV row/ID/null-confidence mismatch')
    for row in rows:
        try:
            probability = float(row['department_probability'])
        except (TypeError, ValueError):
            raise ValueError('Saved LR probability is missing or invalid') from None
        require(math.isfinite(probability) and 0 <= probability <= 1, 'Saved LR probability range mismatch')
    require(ids_sha([row['id'] for row in rows]) == g1['ordered_IDs_sha256']
            and sha(rows[0]['id'].encode()) == first['id_sha256'] == g2['first_validation_ID_sha256'],
            'Saved G1/G2 ID ordering mismatch')
    predictions = {}
    for task in CLASSES:
        truth = [row[task + '_truth'] for row in rows]
        predictions[task] = [row[task + '_predicted'] for row in rows]
        require(same_audit_values(p09_validation_metrics(truth, predictions[task], CLASSES[task]), g1['models'][task]['metrics']),
                'Saved G1 metrics do not replay from predictions')
        snapshot = first['models'][task]
        require(snapshot['classes'] == CLASSES[task] and snapshot['labels'] == [predictions[task][0]]
                and snapshot['semantics'] == g1['native_score_types'][task]
                and len(snapshot['scores']) == 1 and len(snapshot['scores'][0]) == len(CLASSES[task])
                and all(type(v) in (int, float) and math.isfinite(v) for v in snapshot['scores'][0])
                and CLASSES[task][max(range(len(CLASSES[task])), key=snapshot['scores'][0].__getitem__)] == snapshot['labels'][0],
                'Saved first-record native semantics mismatch')
        if task == 'department':
            probability_rows(snapshot['scores'], snapshot['classes'], CLASSES[task])
            require(math.isclose(max(snapshot['scores'][0]), float(rows[0]['department_probability']), rel_tol=0, abs_tol=1e-12),
                    'Saved first-record LR probability mismatch')
    expected_case = p09_error_case([dict(id=row['id'], subject='', text='',
        department=row['department_truth'], priority=row['priority_truth']) for row in rows], predictions)
    require(case['case_available'] == g2['error_case_available'] == expected_case['case_available'], 'Saved error-case availability mismatch')
    if case['case_available']:
        require(all(case[k] == expected_case[k] for k in ('id', 'task', 'kind', 'truth', 'predicted'))
                and case['cause_human_verified'] is False and case['record_level_content_local_only'] is True,
                'Saved error case is not the declared frozen-model error')


def p09_validation_worker(request_relative, request_sha, token):
    import os
    import sys
    from src.process_monitor import handshake
    from src.artifact_bundle import (verify_bundle, check_runtime_zip, execution_environment,
        inference_guard, verified_deserialize, compare_snapshots, reserialization_check, CLASSES, TARGETS as delivery_targets)
    handshake(token)
    root = Path(__file__).resolve().parents[1]
    require(isinstance(request_relative, str) and request_relative.startswith(
        'artifacts/praktikum09/closure/' + P09_FREEZE_BUNDLE + '/')
        and request_relative.endswith('/validation-request.json'), 'Unlisted G1/G2 worker request')
    request = decode(read(root, request_relative, request_sha))
    folder, grant = p09_validation_authority(root, request['execution'], request['authorization_sha256'])
    require(request_relative == (folder / 'validation-request.json').relative_to(root).as_posix()
            and request['root'] == str(root) and request['mode'] == 'p09_frozen_validation_G1_G2'
            and request['source_sha256'] == grant['execution_source_sha256'], 'G1/G2 worker authority mismatch')
    _, bundle, manifest, meta, digest = verify_bundle(root, P09_FREEZE_BUNDLE)
    require(digest == P09_FREEZE_BUNDLE_SHA, 'Frozen validation bundle drift')
    environment = decode(read(bundle, 'environment/training-environment.json'))
    config = decode(read(bundle, 'configuration.json'))
    execution_environment(config, dict(environment=environment), technical_dependencies=False)
    scratch = safe_path(folder, 'validation-worker')
    require(not scratch.exists(), 'G1/G2 worker scratch already exists; no retry')
    scratch.mkdir()
    files = {}
    def record(name, value):
        raw = value if isinstance(value, bytes) else encode(value)
        write_new(safe_path(scratch, name), raw)
        files[name] = sha(raw)
    record('inference-started.json', dict(stage='9.7.G1-G2', request_sha256=request_sha,
        authorization_sha256=request['authorization_sha256'], timestamp=stamp(), new_fits=0))
    model_bytes = {task: read(bundle, 'models/' + task + '.joblib', pin) for task, pin in P09_FREEZE_MODELS.items()}
    summary = decode(read(root, P09_PUBLIC_SUMMARY, P09_PUBLIC_SUMMARY_SHA))
    rows = p09_validation_rows(read(root, P09_VALIDATION_CSV, P09_VALIDATION_SHA))
    runtime = scratch / 'runtime'
    for name, raw in check_runtime_zip(read(bundle, 'runtime/source.zip'), decode(read(bundle, 'runtime/source-manifest.json'))).items():
        write_new(safe_path(runtime, name), raw)
    os.environ.update(MPLCONFIGDIR=str(scratch / 'mpl'), MPLBACKEND='Agg', OMP_NUM_THREADS='1',
        OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', NUMEXPR_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
    import src
    require(not any(name == 'src.ml' or name.startswith('src.ml.') for name in sys.modules),
            'ML modules imported before frozen runtime isolation')
    src.__path__ = [str(runtime / 'src')]
    sys.path = [str(runtime)] + [p for p in sys.path if p and Path(p).resolve() != root]
    allowed = [Path(sys.prefix), Path(sys.base_prefix), scratch]
    if os.name == 'nt':
        allowed.append(Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts')
        allowed.extend(Path.home() / ('AppData/' + part + '/Microsoft/Windows/Fonts') for part in ('Local', 'Roaming'))
    inference_guard(allowed, [root / name for name in ('src/recovery_research.py', 'src/artifact_bundle.py', 'src/process_monitor.py')], scratch)
    import joblib
    import numpy as np
    import pandas as pd
    from threadpoolctl import threadpool_limits
    from sklearn.base import BaseEstimator
    from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline, FeatureUnion
    from sklearn.svm import LinearSVC
    import src.ml.optimization as optimization
    import src.ml.cv_protocol as cv
    import src.ml.baseline96 as baseline
    require(Path(optimization.__file__).resolve().is_relative_to(runtime), 'Validation loaded checkout model source')
    blocked = dict(fit_attempts=0)
    estimators, pending = {BaseEstimator}, [BaseEstimator]
    while pending:
        for cls in pending.pop().__subclasses__():
            if cls not in estimators:
                estimators.add(cls)
                pending.append(cls)
    disable_feature_fits(estimators | {Pipeline, FeatureUnion, CountVectorizer, TfidfVectorizer,
                                     LogisticRegression, LinearSVC, optimization.TextInput}, blocked)
    def no_training(*args, **kwargs):
        blocked['fit_attempts'] += 1
        raise PermissionError('Training and dataset loaders disabled in frozen validation')
    optimization.pipeline_factory = cv.load_split = baseline.load = no_training
    frame = pd.DataFrame([{key: row[key] for key in ('subject', 'text')} for row in rows], columns=['subject', 'text'])
    loaded = 0
    def load_model(task):
        nonlocal loaded
        model = verified_deserialize(model_bytes[task], P09_FREEZE_MODELS[task], joblib.load)
        loaded += 1
        return model
    def snapshot(model, data, task):
        classes = [str(v) for v in model.classes_]
        require(classes == CLASSES[task], 'Frozen validation class ordering drift')
        labels = model.predict(data).tolist()
        scores = model.predict_proba(data) if task == 'department' else model.decision_function(data)
        require(scores.shape == (len(data), len(classes)) and np.isfinite(scores).all()
                and labels == [classes[int(i)] for i in scores.argmax(axis=1)], 'Frozen validation native score/label mismatch')
        return dict(classes=classes, labels=labels, scores=scores.tolist(), semantics=meta['models'][task]['score_semantics'])
    predictions, first, diagnostics, department_probability = {}, {}, {}, []
    with threadpool_limits(limits=1):
        for task, historical_key in [('department', 'PD'), ('priority', 'PP')]:
            model = load_model(task)
            value = snapshot(model, frame, task)
            predictions[task] = value['labels']
            if task == 'department':
                department_probability = [max(score) for score in value['scores']]
            first[task] = dict(classes=value['classes'], labels=value['labels'][:1], scores=value['scores'][:1], semantics=value['semantics'])
            truth = [row[task] for row in rows]
            metrics = p09_validation_metrics(truth, value['labels'], value['classes'])
            losses = p09_validation_losses(truth, value['scores'], value['classes'], meta['models'][task]['class_weights'], value['semantics'])
            reference = summary['models'][historical_key]
            require(reference['model_sha256'] == P09_FREEZE_MODELS[task], 'G1 train diagnostic artifact reference mismatch')
            train_losses = reference['train_loss_diagnostic']
            diagnostics[task] = dict(metrics=metrics, losses=losses, historical_train_losses=train_losses,
                validation_minus_train_losses={k: v - train_losses[k] for k, v in losses.items()
                    if k in train_losses and type(v) in (int, float) and type(train_losses[k]) in (int, float)},
                train_macro=reference['apparent_generalization_gap']['train_macro'],
                train_minus_validation_macro=reference['apparent_generalization_gap']['train_macro'] - metrics['macro'],
                comparison_scope='same_frozen_full_train_artifact_final_diagnostics_not_epoch_curves', overfitting_absence_proven=False)
            del model
        csv_stream = io.StringIO(newline='')
        columns = ['id', 'department_truth', 'priority_truth', 'department_predicted', 'priority_predicted',
                   'department_probability', 'priority_confidence']
        writer = csv.DictWriter(csv_stream, fieldnames=columns, lineterminator='\n')
        writer.writeheader()
        for i, row in enumerate(rows):
            writer.writerow(dict(id=row['id'], department_truth=row['department'], priority_truth=row['priority'],
                department_predicted=predictions['department'][i], priority_predicted=predictions['priority'][i],
                department_probability=department_probability[i], priority_confidence=''))
        record('predictions.csv', csv_stream.getvalue().encode('utf-8'))
        record('first-scores.json', dict(id_sha256=sha(rows[0]['id'].encode()), models=first))
        critical = diagnostics['priority']['metrics']['critical']
        g1 = dict(stage='9.7.G1', status='completed_frozen_development_validation', timestamp=stamp(), rows=len(rows),
            execution=request['execution'], freeze_sha256=P09_FROZEN_SHA, manifest_sha256=P09_FREEZE_BUNDLE_SHA,
            validation_input=grant['validation_input'], models=diagnostics, model_fingerprints=P09_FREEZE_MODELS,
            acceptance_targets=delivery_targets, native_score_types=meta['native_score_types'],
            passes_Polaris_development_targets=all(v['metrics']['macro'] >= .72 for v in diagnostics.values())
                and critical['recall'] is not None and critical['recall'] >= .8,
            independent_final_acceptance=False, selection_or_threshold_tuning=False,
            ordered_IDs_sha256=ids_sha([row['id'] for row in rows]),
            policy=dict(P09_VALIDATION_POLICY, model_objects_loaded=2), private_predictions_sha256=files['predictions.csv'])
        record('g1.json', g1)
        saved = list(csv.DictReader(io.StringIO(read(scratch, 'predictions.csv', files['predictions.csv']).decode('utf-8'))))
        require(len(saved) == 4000 and saved[0]['id'] == rows[0]['id'], 'G2 saved G1 row alignment mismatch')
        parity = {}
        for task in ('department', 'priority'):
            expected = first[task]
            require(saved[0][task + '_predicted'] == expected['labels'][0], 'G2 saved G1 prediction mismatch')
            model = load_model(task)
            compare_snapshots(expected, snapshot(model, frame.iloc[[0]], task))
            def restored_loader(stream):
                nonlocal loaded
                value = joblib.load(stream)
                loaded += 1
                return value
            fresh = reserialization_check(model, lambda value: snapshot(value, frame.iloc[[0]], task), joblib.dump, restored_loader)
            fresh.update(scope='fresh_in_memory_save_load_first_authorized_validation_record', formal_validation_check=True)
            parity[task] = dict(original_artifact_reload_matches_saved_G1=True, fresh_save_load=fresh,
                model_sha256=P09_FREEZE_MODELS[task], score_atol=1e-12, score_rtol=0)
            del model
        case = p09_error_case(rows, predictions)
        record('error-case.json', case)
        record('g2.json', dict(stage='9.7.G2', status='completed', timestamp=stamp(), execution=request['execution'],
            freeze_sha256=P09_FROZEN_SHA, G1_report_sha256=files['g1.json'], G1_predictions_sha256=files['predictions.csv'],
            first_validation_ID_sha256=sha(rows[0]['id'].encode()), models=parity,
            original_artifact_reload_matches=2, fresh_save_load_matches=2, historical_pre_save_validation_evidence_created=False,
            error_case_available=case['case_available'], error_case_sha256=files['error-case.json'],
            independent_peer_verification=False, G1_G2_same_monitored_worker=True,
            policy=dict(P09_VALIDATION_POLICY, model_objects_loaded=4)))
    require(loaded == 6 and blocked['fit_attempts'] == 0, 'G1/G2 model/fit ledger mismatch')
    record('inference-completed.json', dict(model_objects_loaded=loaded, blocked_fit_attempts=0,
        validation_rows=len(rows), original_validation_CSV_reads=1, new_fits=0, timestamp=stamp()))
    payload = dict(execution=request['execution'], request_sha256=request_sha, authorization_sha256=request['authorization_sha256'],
        files=files, rows=len(rows), model_objects_loaded=loaded, blocked_fit_attempts=0, new_fits=0,
        new_feature_fits=0, calibration_fits=0, encoder_forwards=0, validation_read=True, final_test_read=False,
        training_data_read=False, Endava_validation_read=False, bundled_source_imports=True, offline_loading=True,
        original_artifacts_mutated=False, G1_completed=True, G2_completed=True, error_case_available=case['case_available'])
    print(json.dumps(dict(kind='result', token=token, payload=payload), allow_nan=False), flush=True)


def p09_validation_run(root, execution, grant_sha):
    import sys
    import uuid
    from src.artifact_bundle import child_environment, TARGETS as delivery_targets
    from src.process_monitor import run_worker
    folder, grant = p09_validation_authority(root, execution, grant_sha)
    require(not (folder / 'validation-started.json').exists() and not (folder / 'validation-manifest.json').exists(),
            'Validation execution already claimed; no retry or overwrite')
    durable_record(folder / 'validation-started.json', dict(stage='9.7.G1-G2', execution=execution,
        authorization_sha256=grant_sha, freeze_sha256=P09_FROZEN_SHA, timestamp=stamp(), automatic_retry=False))
    try:
        sources = {}
        for name, pin in grant['execution_source_sha256'].items():
            relative, actual = snapshot_source(root, name)
            require(actual == pin, 'G1/G2 source changed after console approval')
            sources[name] = dict(path=relative, sha256=pin)
        request = dict(mode='p09_frozen_validation_G1_G2', root=str(root), execution=execution,
            authorization_sha256=grant_sha, source_sha256=grant['execution_source_sha256'])
        request_pin = durable_record(folder / 'validation-request.json', request)
        temporary = safe_path(folder, 'temp')
        temporary.mkdir()
        token = uuid.uuid4().hex
        code = ('import sys;sys.path.insert(0,sys.argv[1]);'
                'from src.recovery_research import p09_validation_worker;p09_validation_worker(*sys.argv[2:])')
        result = run_worker([sys.executable, '-B', '-I', '-c', code, str(root),
            (folder / 'validation-request.json').relative_to(root).as_posix(), request_pin, token],
            cwd=temporary, env=child_environment(temporary), token=token, backend='job', timeout=180, rss_limit=2 * 1024**3)
        payload = result['payload']
        expected = {'inference-started.json', 'predictions.csv', 'first-scores.json', 'g1.json', 'error-case.json', 'g2.json', 'inference-completed.json'}
        require(payload['execution'] == execution and payload['request_sha256'] == request_pin
                and payload['authorization_sha256'] == grant_sha and set(payload['files']) == expected
                and payload['rows'] == 4000 and payload['model_objects_loaded'] == 6
                and all(payload[k] == 0 for k in ('new_fits', 'new_feature_fits', 'calibration_fits', 'encoder_forwards', 'blocked_fit_attempts'))
                and payload['G1_completed'] is payload['G2_completed'] is payload['validation_read'] is True
                and payload['final_test_read'] is payload['training_data_read'] is payload['Endava_validation_read'] is False
                and payload['bundled_source_imports'] is payload['offline_loading'] is True
                and payload['original_artifacts_mutated'] is False, 'G1/G2 worker scope or counters mismatch')
        inventory = {}
        for name, pin in payload['files'].items():
            member = 'validation-worker/' + name
            read(folder, member, pin)
            inventory[member] = pin
        g1 = decode(read(folder, 'validation-worker/g1.json'))
        g2 = decode(read(folder, 'validation-worker/g2.json'))
        require(g1['stage'] == '9.7.G1' and g2['stage'] == '9.7.G2'
                and g1['execution'] == g2['execution'] == execution and g1['freeze_sha256'] == g2['freeze_sha256'] == P09_FROZEN_SHA
                and g2['G1_report_sha256'] == payload['files']['g1.json']
                and g2['G1_predictions_sha256'] == payload['files']['predictions.csv']
                and g2['original_artifact_reload_matches'] == g2['fresh_save_load_matches'] == 2,
                'G1/G2 stage linkage or parity mismatch')
        p09_saved_predictions_contract(read(folder, 'validation-worker/predictions.csv'), g1,
            decode(read(folder, 'validation-worker/first-scores.json')), g2,
            decode(read(folder, 'validation-worker/error-case.json')))
        require(result['monitor']['status'] == 'passed'
                and result['monitor']['cleanup_verified_for_observed_processes'] is True, 'G1/G2 monitor cleanup incomplete')
        inventory['worker-result.json'] = durable_record(folder / 'worker-result.json', result)
        for stage, name in [('9.7.G1', 'g1.json'), ('9.7.G2', 'g2.json')]:
            relative = stage.lower().replace('9.7.', '') + '-receipt.json'
            inventory[relative] = durable_record(folder / relative, dict(stage=stage, execution=execution,
                report_sha256=payload['files'][name], freeze_sha256=P09_FROZEN_SHA, authorization_sha256=grant_sha,
                timestamp=stamp()))
        report = dict(stage='9.7.G1-G2', status='completed_frozen_validation_and_reload', execution=execution,
            freeze_execution=P09_FROZEN_EXECUTION, freeze_sha256=P09_FROZEN_SHA, bundle_id=P09_FREEZE_BUNDLE,
            manifest_sha256=P09_FREEZE_BUNDLE_SHA, validation_input=grant['validation_input'], policy=P09_VALIDATION_POLICY,
            acceptance_targets=delivery_targets, native_score_types=g1['native_score_types'],
            models=g1['models'], passes_Polaris_development_targets=g1['passes_Polaris_development_targets'],
            original_artifact_reload_matches=2, fresh_save_load_matches=2,
            error_case_available=g2['error_case_available'], record_level_content_local_only=True,
            independent_peer_verification=False, independent_final_acceptance=False,
            historical_resource_enforcement_verified=False, source_snapshots=sources,
            original_bundle_mutated=False, selection_or_threshold_tuning=False)
        p09_validation_output_contract(g1, g2, report, payload['files'])
        inventory['report.json'] = durable_record(folder / 'report.json', report)
        for name in ('validation-started.json', 'validation-request.json'):
            inventory[name] = sha(read(folder, name))
        raw = encode(dict(format='polaris-frozen-validation/1.0.0', execution=execution, stage='9.7.G1-G2',
            authorization_sha256=grant_sha, freeze_sha256=P09_FROZEN_SHA, files=inventory,
            policy=P09_VALIDATION_POLICY, source_snapshots=sources, timestamp=stamp()))
        write_new(folder / 'validation-manifest.json', raw)
        durable_record(folder / 'validation-receipt.json', dict(execution=execution, manifest_sha256=sha(raw),
            authorization_sha256=grant_sha, policy=P09_VALIDATION_POLICY, timestamp=stamp()))
        return dict(stage=report['stage'], status=report['status'], execution=execution, manifest_sha256=sha(raw),
            policy=P09_VALIDATION_POLICY, selected_validation={k: dict(macro=v['metrics']['macro'], weighted=v['metrics']['weighted'],
                critical=v['metrics']['critical']) for k, v in report['models'].items()},
            original_artifact_reload_matches=2, fresh_save_load_matches=2, error_case_available=report['error_case_available'],
            private_error_case=str(folder / 'validation-worker/error-case.json'))
    except BaseException as exc:
        if not (folder / 'validation-failure.json').exists():
            durable_record(folder / 'validation-failure.json', dict(error=str(exc), automatic_retry=False,
                preserve_started_and_partial_outputs=True, model_objects_loaded=None, new_fits=0, timestamp=stamp()))
        raise


def p09_validation_verify(root, execution):
    folder = p09_freeze_folder(root, execution)
    receipt = decode(read(folder, 'validation-receipt.json'))
    manifest = decode(read(folder, 'validation-manifest.json', receipt['manifest_sha256']))
    grant = decode(read(folder, 'validation-authorization.json', receipt['authorization_sha256']))
    p09_validation_grant_contract(grant, execution)
    require(receipt['execution'] == manifest['execution'] == execution and receipt['policy'] == manifest['policy'] == P09_VALIDATION_POLICY
            and manifest['format'] == 'polaris-frozen-validation/1.0.0' and manifest['stage'] == '9.7.G1-G2'
            and manifest['authorization_sha256'] == receipt['authorization_sha256']
            and manifest['freeze_sha256'] == P09_FROZEN_SHA, 'G1/G2 output manifest identity drift')
    frozen = p09_freeze_verify(root, P09_FROZEN_EXECUTION)
    require(frozen['freeze_sha256'] == P09_FROZEN_SHA, 'G1/G2 parent freeze drift')
    expected = {'validation-started.json', 'validation-request.json', 'worker-result.json', 'g1-receipt.json', 'g2-receipt.json', 'report.json',
        *('validation-worker/' + name for name in ('inference-started.json', 'predictions.csv', 'first-scores.json',
            'g1.json', 'error-case.json', 'g2.json', 'inference-completed.json'))}
    require(set(manifest['files']) == expected, 'G1/G2 output scope mismatch')
    for name, pin in manifest['files'].items():
        read(folder, name, pin)
    for name, entry in manifest['source_snapshots'].items():
        require(name in MEASUREMENT_SOURCES and entry['sha256'] == grant['execution_source_sha256'][name]
                and entry['path'] == 'artifacts/praktikum09/source-snapshots/' + entry['sha256'] + '/' + name,
                'G1/G2 source snapshot scope drift')
        read(root, entry['path'], entry['sha256'])
    require(set(manifest['source_snapshots']) == set(MEASUREMENT_SOURCES), 'G1/G2 source closure missing')
    report = decode(read(folder, 'report.json'))
    g1 = decode(read(folder, 'validation-worker/g1.json'))
    g2 = decode(read(folder, 'validation-worker/g2.json'))
    worker_files = {name.removeprefix('validation-worker/'): pin for name, pin in manifest['files'].items()
                    if name.startswith('validation-worker/')}
    p09_validation_output_contract(g1, g2, report, worker_files)
    p09_saved_predictions_contract(read(folder, 'validation-worker/predictions.csv'), g1,
        decode(read(folder, 'validation-worker/first-scores.json')), g2,
        decode(read(folder, 'validation-worker/error-case.json')))
    require(report['policy'] == P09_VALIDATION_POLICY and report['validation_input'] == grant['validation_input']
            and report['models'] == g1['models'] and g1['rows'] == 4000
            and g2['G1_report_sha256'] == manifest['files']['validation-worker/g1.json']
            and g2['G1_predictions_sha256'] == manifest['files']['validation-worker/predictions.csv']
            and report['original_artifact_reload_matches'] == report['fresh_save_load_matches'] == 2
            and report['original_bundle_mutated'] is report['selection_or_threshold_tuning'] is report['independent_final_acceptance'] is False,
            'G1/G2 report scope/parity mismatch')
    return dict(execution=execution, status=report['status'], manifest_sha256=receipt['manifest_sha256'],
        policy=P09_VALIDATION_POLICY, new_fits_this_invocation=0, model_objects_loaded_this_invocation=0,
        original_validation_reads_this_invocation=0,
        verification_scope='sealed_output_bytes_sources_and_metadata_no_original_validation_CSV_model_or_inference_replay')


def add_cli(subparsers):
    parser = subparsers.add_parser('research', help='9.7: evidence, разрешённые исследования и Polaris F4/G1/G2 без fit')
    parser.add_argument('action', choices=('preflight', 'reconcile', 'investigate', 'verify',
                                           'lineage-preflight', 'lineage', 'lineage-verify',
                                           'specialists-plan', 'specialists-plan-verify',
                                           'specialists-features', 'specialists-features-verify',
                                           'specialists-phase-a-prepare', 'specialists-phase-a-verify',
                                           'specialists-phase-a-preflight', 'specialists-phase-a-runtime-verify',
                                           'specialists-phase-a-run', 'specialists-phase-a-run-verify',
                                           'specialists-score-audit', 'specialists-score-audit-verify',
                                           'urgency-prepare', 'urgency-prepare-verify',
                                           'urgency-measurement-prepare', 'urgency-measurement-verify',
                                           'urgency-runtime-preflight', 'urgency-runtime-verify', 'urgency-run', 'urgency-run-verify',
                                           'urgency-review', 'urgency-review-verify', 'submission-freeze', 'submission-freeze-verify',
                                           'submission-validate', 'submission-validate-verify'))
    parser.add_argument('--id', default='endava-r7-evidence-v1')
    parser.add_argument('--parent', default='endava-r7-evidence-v1')
    parser.add_argument('--authorization-sha', default=None)


def dispatch(args, root):
    if args.action == 'submission-validate':
        result = p09_validation_run(root, args.id, args.authorization_sha)
        marker = 'P09_G1_G2_COMPLETE_NO_FIT_FINAL_CLOSED'
    elif args.action == 'submission-validate-verify':
        result = p09_validation_verify(root, args.id)
        marker = 'P09_G1_G2_VERIFY_OK_NO_FIT_NO_DATASET_REPLAY'
    elif args.action == 'submission-freeze':
        result = p09_freeze(root, args.id, args.authorization_sha)
        marker = 'P09_F4_FROZEN_NO_FIT_NO_VALIDATION'
    elif args.action == 'submission-freeze-verify':
        result = p09_freeze_verify(root, args.id)
        marker = 'P09_F4_VERIFY_OK_NO_FIT_NO_VALIDATION'
    elif args.action == 'urgency-review':
        result = urgency_matched_review(root, args.id, args.parent)
        result.update(remaining_approved_classifier_fits=0, remaining_approved_feature_fits=0, model_or_embedding_bytes_read=False)
        marker = 'R7_URGENCY_MATCHED_REVIEW_OK_NO_FIT'
    elif args.action == 'urgency-review-verify':
        configuration(root)
        report = verify_urgency_matched_review(root, args.id)
        result = dict(execution=args.id, status=report['status'], policy=URGENCY_REVIEW_POLICY,
            remaining_approved_classifier_fits=0, remaining_approved_feature_fits=0,
            verification_scope='sealed_review_parent_manifests_and_source_snapshots_no_dataset_or_score_replay')
        marker = 'R7_URGENCY_MATCHED_REVIEW_VERIFY_OK_NO_FIT'
    elif args.action == 'urgency-runtime-preflight':
        result = urgency_runtime_prepare(root, args.id, args.parent)
        result.update(proposed_classifier_fits=6, proposed_feature_fits=3, allocated_fits=0, training_ready=False)
        marker = 'R7_URGENCY_RUNTIME_PREFLIGHT_OK_NO_FIT'
    elif args.action == 'urgency-runtime-verify':
        configuration(root)
        report, _ = verify_urgency_runtime(root, args.id)
        result = dict(execution=args.id, status=report['status'], policy=SCORE_AUDIT_POLICY, allocated_fits=0,
            training_ready=False, inner_E2E_ready=False,
            verification_scope='sealed_runtime_sources_and_parent_metadata_no_dataset_cache_replay')
        marker = 'R7_URGENCY_RUNTIME_VERIFY_OK_NO_FIT'
    elif args.action == 'urgency-run':
        result = urgency_run(root, args.parent, args.id, args.authorization_sha)
        marker = 'R7_URGENCY_COMPLETE_ORACLE_INNER_TRAIN_ONLY'
    elif args.action == 'urgency-run-verify':
        result = verify_urgency_run(root, args.parent, args.id)
        marker = 'R7_URGENCY_RUN_VERIFY_OK_NO_FIT'
    elif args.action == 'urgency-measurement-prepare':
        result = urgency_measurement_prepare(root, args.id, args.parent)
        result.update(proposed_classifier_fits=6, proposed_feature_fits=3, allocated_fits=0,
            training_ready=False, inner_E2E_ready=False)
        marker = 'R7_URGENCY_MEASUREMENT_SPEC_OK_NO_FIT'
    elif args.action == 'urgency-measurement-verify':
        configuration(root)
        report = verify_urgency_measurement(root, args.id)
        result = dict(execution=args.id, status=report['status'], policy=SCORE_AUDIT_POLICY, allocated_fits=0,
            training_ready=False, inner_E2E_ready=False,
            verification_scope='sealed_measurement_report_metadata_and_sources_no_dataset_cache_or_score_replay')
        marker = 'R7_URGENCY_MEASUREMENT_VERIFY_OK_NO_FIT'
    elif args.action == 'urgency-prepare':
        result = urgency_readiness(root, args.id, args.parent)
        result.update(allocated_fits=0, training_ready=False, measurement_package_ready=False)
        marker = 'R7_URGENCY_SCOPES_FIELDS_PREPARED_NO_FIT'
    elif args.action == 'urgency-prepare-verify':
        configuration(root)
        report = verify_urgency_readiness(root, args.id)
        result = dict(execution=args.id, status=report['status'], policy=SCORE_AUDIT_POLICY,
            training_ready=False, allocated_fits=0,
            verification_scope='sealed_report_parent_metadata_and_source_snapshots_no_dataset_or_membership_replay')
        marker = 'R7_URGENCY_SCOPES_FIELDS_VERIFY_OK_NO_FIT'
    elif args.action == 'specialists-score-audit':
        result = phase_a_score_audit(root, args.id, args.parent)
        marker = 'R7_SAVED_SCORE_AUDIT_OK_NO_FIT'
    elif args.action == 'specialists-score-audit-verify':
        configuration(root)
        report = verify_phase_a_score_audit(root, args.id)
        result = dict(execution=args.id, status=report['status'],
            verification_scope='sealed_audit_report_parent_manifests_and_source_snapshots_only_no_score_reread',
            policy=SCORE_AUDIT_POLICY, remaining_approved_classifier_fits=0)
        marker = 'R7_SAVED_SCORE_AUDIT_VERIFY_OK_NO_FIT'
    elif args.action == 'specialists-phase-a-preflight':
        result = phase_a_runtime_prepare(root, args.id, args.parent)
        result.update(training_ready=False, allocated_fits=0, proposed_classifier_fits=9)
        marker = 'R7_PHASE_A_RUNTIME_PREFLIGHT_OK_NO_FIT'
    elif args.action == 'specialists-phase-a-runtime-verify':
        configuration(root)
        runtime, package = verify_phase_a_runtime(root, args.id)
        result = dict(execution=args.id, status=runtime['status'], allocated_fits=0, training_ready=False,
                      verification_scope='sealed_runtime_sources_and_parent_links_only', policy=POLICY)
        marker = 'R7_PHASE_A_RUNTIME_VERIFY_OK_NO_FIT'
    elif args.action == 'specialists-phase-a-run':
        result = phase_a_run(root, args.parent, args.id, args.authorization_sha)
        marker = 'R7_PHASE_A_COMPLETE_INNER_TRAIN_ONLY'
    elif args.action == 'specialists-phase-a-run-verify':
        result = verify_phase_a_run(root, args.parent, args.id)
        marker = 'R7_PHASE_A_RUN_VERIFY_OK_NO_FIT'
    elif args.action == 'specialists-phase-a-prepare':
        result = phase_a_package(root, args.id, args.parent)
        result.update(proposed_Category_classifier_fits=9, proposed_Urgency_classifier_fits=6,
                      allocated_fits=0, training_ready=False)
        marker = 'R7_PHASE_A_MEASUREMENT_PACKAGE_OK_NO_FIT'
    elif args.action == 'specialists-phase-a-verify':
        configuration(root)
        report = verify_phase_a_package(root, args.id)
        result = dict(execution=args.id, status=report['status'], allocated_fits=0, training_ready=False,
                      verification_scope='sealed_job_and_Urgency_proposals_only_no_ML_execution', policy=POLICY)
        marker = 'R7_PHASE_A_MEASUREMENT_VERIFY_OK_NO_FIT'
    elif args.action == 'specialists-features':
        result = feature_compatibility(root, args.id, args.parent)
        result.update(training_ready=False, allocated_fits=0, feature_objects_loaded=3, classifier_objects_loaded=0)
        marker = 'R7_FEATURE_COMPATIBILITY_OK_NO_FIT'
    elif args.action == 'specialists-features-verify':
        configuration(root)
        report = verify_feature_compatibility(root, args.id)
        result = dict(execution=args.id, status=report['status'], training_ready=False, allocated_fits=0,
            verification_scope='sealed_compatibility_and_parent_links_only_no_feature_reload', policy=POLICY)
        marker = 'R7_FEATURE_COMPATIBILITY_VERIFY_OK_NO_FIT'
    elif args.action == 'specialists-plan':
        result = specialist_design(root, args.id, args.parent)
        marker = 'R7_SPECIALISTS_DESIGN_PREPARED_NO_FIT'
    elif args.action == 'specialists-plan-verify':
        configuration(root)
        report = verify_specialist_design(root, args.id)
        result = dict(execution=args.id, status=report['status'], training_ready=False,
                      allocated_fits=0, verification_scope='sealed_proposal_and_parent_links_only', policy=POLICY)
        marker = 'R7_SPECIALISTS_DESIGN_VERIFY_OK_NO_FIT'
    elif args.action == 'lineage-preflight':
        context, previous, linkage = lineage_context(root, args.parent)
        result = dict(parent_linkage=linkage, train_data_read=False, policy=POLICY,
                      preflight_scope='parent_seals_and_metadata_only_binary_prediction_checks_in_lineage')
        marker = 'R7_LINEAGE_PREFLIGHT_OK_NO_FIT'
    elif args.action == 'lineage':
        result = lineage(root, args.id, args.parent)
        marker = 'R7_LINEAGE_REVIEW_PREPARED_WITH_GAPS_NO_FIT'
    elif args.action == 'lineage-verify':
        configuration(root)
        report = verify_lineage(root, args.id)
        result = dict(execution=args.id, status=report['status'],
                      verification_scope='sealed_outputs_no_dataset_model_or_cache_reload', policy=POLICY)
        marker = 'R7_LINEAGE_VERIFY_OK_NO_FIT'
    elif args.action == 'verify':
        configuration(root)
        results = {stage: verify_stage(root, args.id, stage)[1]['status']
                   for stage in ('reconciliation', 'investigation')}
        result = dict(execution=args.id, stages=results, verification_scope='sealed_outputs_no_dataset_or_model_reload',
                      policy=POLICY)
        marker = 'R7_EVIDENCE_VERIFY_OK_NO_FIT'
    else:
        context = load_context(root)
        if args.action == 'preflight':
            result = dict(manifests_verified=len(context['sources']), inputs_verified=len(context['input_sha256']),
                          train_data_read=False, policy=POLICY)
            marker = 'R7_PREFLIGHT_OK_NO_FIT'
        elif args.action == 'reconcile':
            report = reconcile(context)
            result = write_stage(root, args.id, 'reconciliation', report, context['input_sha256'])
            result.update(candidate_views=len(report['candidates']), accounting=report['completed_fit_accounting'])
            marker = 'R7_0_EVIDENCE_PREPARED_WITH_GAPS_NO_FIT'
        else:
            manifest, previous = verify_stage(root, args.id, 'reconciliation')
            require(manifest['input_sha256'] == context['input_sha256'], 'Sources changed after reconciliation')
            folder, receipt = stage_paths(root, args.id, 'investigation')
            require(not folder.exists() and not receipt.exists(), 'Research stage ID exists; no overwrite/retry')
            rows, folds, frozen_pins = frozen_rows(root)
            report = investigate(context, rows, folds)
            result = write_stage(root, args.id, 'investigation', report,
                                 dict(context['input_sha256'], **frozen_pins))
            result.update(rows=report['rows'], groups=report['groups'], open_questions=report['open_questions'])
            marker = 'R7_1_TRAIN_DIAGNOSTICS_PREPARED_WITH_GAPS_NO_FIT'
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    print(marker)
