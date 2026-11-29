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
                      'urgency-readiness', 'urgency-measurement', 'urgency-runtime', 'urgency-review',
                      'retrieval-core', 'retrieval-inputs', 'retrieval-runtime', 'category-mix', 'category-context',
                      'category-context-runtime', 'category-context-review', 'final-cycle'), 'Unknown research stage')
    base = safe_path(root, 'artifacts/praktikum09/endava-r7/' + execution)
    return safe_path(base, stage), safe_path(base, stage + '-receipt.json')


def research_stage_policy(stage):
    if stage in ('category-context-review', 'final-cycle'):
        return dict(URGENCY_REVIEW_POLICY, completed_fits=420)
    if stage == 'category-context-runtime':
        return dict(URGENCY_REVIEW_POLICY, completed_fits=405, model_objects_loaded=3)
    if stage in ('category-mix', 'category-context'):
        return dict(URGENCY_REVIEW_POLICY, completed_fits=405)
    if stage in ('urgency-review', 'retrieval-core', 'retrieval-inputs', 'retrieval-runtime'):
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
                  'urgency-review': ('9.7.R7.3.REVIEW', 'urgency_matched_review_completed_no_policy_change'),
                  'retrieval-core': ('9.7.R7.2.RETRIEVAL.CORE', 'core_prepared_not_authorized'),
                  'retrieval-inputs': ('9.7.R7.2.RETRIEVAL.INPUTS', 'inputs_verified_not_authorized'),
                  'retrieval-runtime': ('9.7.R7.2.RETRIEVAL.RUNTIME', 'runtime_prepared_not_authorized'),
                  'category-mix': ('9.7.R7.2.C03', 'fixed_score_mix_completed_no_policy_change'),
                  'category-context': ('9.7.R7.3.U02.PREP', 'crossfit_scopes_and_control_inputs_prepared_not_authorized'),
                  'category-context-runtime': ('9.7.R7.3.U02.RUNTIME', 'control_reload_verified_runtime_not_authorized'),
                  'category-context-review': ('9.7.R7.3.U02.REVIEW', 'matched_saved_score_review_completed_no_policy_change'),
                  'final-cycle': ('9.7.R7.FINAL.PREP', 'last_fixed_method_prepared_not_authorized')}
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


def retrieval_core_recipe():
    return dict(version='r7-c02-group-knn5/1.0.0', candidate='R7-C02-GROUP-KNN5',
        classes=list(CATEGORY), embedding_dimensions=768, k_distinct_groups=5, promotion_votes=3,
        routing={'1': ['4'], '3': ['4', '5']}, normalization='nonzero row L2, float64 arithmetic',
        similarity='cosine, exact exhaustive blocked search', query_block_max=64, reference_block_max=2048,
        artifact='SHA-verified NPZ; allow_pickle=False; immutable restored arrays; no refit on load',
        ties='group SHA256 then original-row SHA256; closest original row per group',
        mixed_labels='preserved, never merged or relabelled', zero_query='keep_general',
        zero_reference='exclude_from_bank_only_and_report',
        training_diagnostic='exclude_complete_own_frozen_group; general remains in-sample',
        inner_diagnostic='all_query_groups_disjoint_from_all_fit_groups_including_zero_only',
        confidence=None, fused_probability=None, fused_CE=None, threshold_search=False,
        screening='unchanged Category A conditions; mean Macro>0, gain in2/3 folds, each rare TP gain in2/3, '
                  'mean rare F1 nondecreasing, each fold F1 classes4/5/12 nondecreasing; not acceptance',
        proposed_classifier_fits=3, proposed_feature_fits=0, optimizer_steps=0,
        calibration_fits=0, encoder_forwards=0, nested_reserve_consumed=0)


def retrieval_key(value):
    require(isinstance(value, str) and value, 'Nonempty string identity required')
    return sha(json.dumps(value, ensure_ascii=True, separators=(',', ':')).encode())


def retrieval_vectors(values, dimensions=None):
    import numpy as np
    original = np.asarray(values)
    require(original.ndim == 2 and original.dtype.kind == 'f' and 0 < original.shape[0] <= 33995
            and 0 < original.shape[1] <= 768
            and (dimensions is None or original.shape[1] == dimensions), 'Invalid retrieval vector shape/dtype')
    vectors = np.asarray(original, dtype=np.float64)
    require(np.isfinite(vectors).all(), 'Nonfinite retrieval vectors')
    # Scale first: finite large/small coordinates must not overflow/underflow a norm.
    scale = np.max(np.abs(vectors), axis=1)
    nonzero = scale > 0
    result = np.zeros_like(vectors)
    scaled = vectors[nonzero] / scale[nonzero, None]
    lengths = np.sqrt(np.einsum('ij,ij->i', scaled, scaled, optimize=False))
    result[nonzero] = scaled / lengths[:, None]
    return result, nonzero


def retrieval_route(general_label, neighbors, *, zero_query=False):
    require(general_label in CATEGORY and type(zero_query) is bool, 'Invalid retrieval general label/zero flag')
    require((zero_query and not neighbors) or (not zero_query and len(neighbors) == 5),
            'Five distinct reference groups required for nonzero query')
    require(len({v['group_key'] for v in neighbors}) == len(neighbors)
            and all(v['label'] in CATEGORY and math.isfinite(v['cosine']) and abs(v['cosine']) <= 1 + 1e-12
                    and re.fullmatch('[0-9a-f]{64}', v['group_key'])
                    and re.fullmatch('[0-9a-f]{64}', v['row_key']) for v in neighbors),
            'Invalid/duplicate neighbor group or label')
    votes = {c: sum(v['label'] == c for v in neighbors) for c in ('1', '3')}
    firing = [c for c, routed in (('1', ('4',)), ('3', ('4', '5')))
              if general_label in routed and votes[c] >= 3]
    require(len(firing) <= 1, 'Impossible double majority')
    return dict(predicted=firing[0] if firing else general_label, general=general_label,
        promoted=bool(firing), reason='rare_majority' if firing else ('zero_query' if zero_query else 'keep_general'),
        rare_votes=votes, confidence=None, probability=None, neighbors=neighbors)


class CategoryRetrievalBank:
    """Nonparametric core. Real execution/authorization belongs to a separate runner."""
    VERSION = 'r7-c02-bank/1.0.0'
    ARRAY_NAMES = ('vectors', 'labels', 'group_keys', 'row_keys', 'fit_group_keys')

    def __init__(self, *, query_block=64, reference_block=2048):
        require(type(query_block) is int and 0 < query_block <= 64
                and type(reference_block) is int and 0 < reference_block <= 2048, 'Invalid retrieval block caps')
        self.query_block, self.reference_block = query_block, reference_block
        self.fit_attempted_ = self.fitted_ = False

    def fit(self, vectors, labels, ids, groups):
        import numpy as np
        require(not self.fit_attempted_, 'Reference bank fit already attempted; no retry/refit')
        self.fit_attempted_ = True
        matrix, nonzero = retrieval_vectors(vectors)
        labels, ids, groups = list(labels), list(ids), list(groups)
        require(len(labels) == len(ids) == len(groups) == len(matrix) and set(labels) == set(CATEGORY),
                'Retrieval training alignment or class coverage mismatch')
        labels = [str(v) for v in labels]
        row_keys, group_keys = [retrieval_key(v) for v in ids], [retrieval_key(v) for v in groups]
        require(len(set(ids)) == len(ids) == len(set(row_keys))
                and len(set(groups)) == len(set(group_keys)), 'Duplicate IDs or identity hash collision')
        kept = [int(v) for v in np.flatnonzero(nonzero)]
        require(set(labels[v] for v in kept) == set(CATEGORY), 'Zero references removed an entire training class')
        order = sorted(kept, key=lambda v: (group_keys[v], row_keys[v]))
        self.vectors_ = matrix[order].copy()
        self.labels_ = np.asarray([labels[v] for v in order], dtype='<U2')
        self.group_keys_ = np.asarray([group_keys[v] for v in order], dtype='<U64')
        self.row_keys_ = np.asarray([row_keys[v] for v in order], dtype='<U64')
        self.fit_group_keys_ = np.asarray(sorted(set(group_keys)), dtype='<U64')
        ref_groups = set(self.group_keys_.tolist())
        require(len(ref_groups) >= 5, 'Fewer than five nonzero reference groups')
        mixed = defaultdict(set)
        for g, label in zip(self.group_keys_.tolist(), self.labels_.tolist(), strict=True):
            mixed[g].add(label)
        self.metadata_ = dict(version=self.VERSION, classes=list(CATEGORY), dimensions=matrix.shape[1],
            fit_rows=len(labels), reference_rows=len(order), zero_reference_rows=len(labels) - len(order),
            fit_groups=len(set(groups)), reference_groups=len(ref_groups),
            mixed_label_reference_groups=sum(len(v) > 1 for v in mixed.values()),
            fit_class_counts={c: labels.count(c) for c in CATEGORY},
            reference_class_counts={c: sum(labels[v] == c for v in order) for c in CATEGORY},
            fit_ids_sha256=ids_sha(ids), optimizer_steps=0, classifier_fits=1, new_feature_fits=0)
        self._index()
        return self

    def _index(self):
        import numpy as np
        self.unique_group_keys_, self.group_codes_ = np.unique(self.group_keys_, return_inverse=True)
        self.unique_group_keys_.flags.writeable = self.group_codes_.flags.writeable = False
        self.group_positions_ = {v: j for j, v in enumerate(self.unique_group_keys_.tolist())}
        for name in self.ARRAY_NAMES:
            getattr(self, name + '_').flags.writeable = False
        self.fit_attempted_ = self.fitted_ = True

    def predict(self, vectors, general_labels, *, scope, query_groups=None):
        import numpy as np
        require(self.fitted_, 'Reference bank has not been fitted/restored')
        matrix, nonzero = retrieval_vectors(vectors, self.metadata_['dimensions'])
        general_labels = list(general_labels)
        require(len(general_labels) == len(matrix) and all(isinstance(v, str) and v in CATEGORY for v in general_labels),
                'Retrieval query/general alignment mismatch')
        general_labels = [str(v) for v in general_labels]
        require(scope in ('runtime', 'inner', 'training_group_excluded'), 'Unknown retrieval diagnostic scope')
        if scope == 'runtime':
            require(query_groups is None, 'Runtime cannot require native group input')
            excluded = [None] * len(matrix)
        else:
            require(query_groups is not None and len(query_groups) == len(matrix), 'Query group alignment required')
            keys = [retrieval_key(v) for v in query_groups]
            fitted = set(self.fit_group_keys_.tolist())
            if scope == 'inner':
                require(not set(keys) & fitted, 'Inner query group leakage, including zero-only fit groups')
                excluded = [None] * len(matrix)
            else:
                require(set(keys) <= fitted, 'Training diagnostic has unknown fit group')
                excluded = keys
        results = [None] * len(matrix)
        total_groups, references = len(self.unique_group_keys_), len(self.vectors_)
        for start in range(0, len(matrix), self.query_block):
            end = min(start + self.query_block, len(matrix))
            active = [j for j in range(start, end) if nonzero[j]]
            for j in range(start, end):
                if not nonzero[j]:
                    results[j] = retrieval_route(general_labels[j], [], zero_query=True)
            if not active:
                continue
            query = matrix[active]
            best = np.full((len(active), total_groups), -np.inf, dtype=np.float64)
            row_index = np.full((len(active), total_groups), references, dtype=np.int64)
            for left in range(0, references, self.reference_block):
                right = min(left + self.reference_block, references)
                codes = self.group_codes_[left:right]
                starts = np.r_[0, np.flatnonzero(np.diff(codes)) + 1]
                sizes = np.diff(np.r_[starts, right - left])
                scores = np.einsum('qd,rd->qr', query, self.vectors_[left:right], optimize=False)
                maxima = np.maximum.reduceat(scores, starts, axis=1)
                candidates = np.where(scores == np.repeat(maxima, sizes, axis=1),
                                      np.arange(left, right)[None, :], references)
                indices = np.minimum.reduceat(candidates, starts, axis=1)
                positions = codes[starts]
                old = best[:, positions]
                replace = (maxima > old) | ((maxima == old) & (indices < row_index[:, positions]))
                best[:, positions] = np.where(replace, maxima, old)
                row_index[:, positions] = np.where(replace, indices, row_index[:, positions])
            for local, j in enumerate(active):
                if excluded[j] in self.group_positions_:
                    best[local, self.group_positions_[excluded[j]]] = -np.inf
                require(np.isfinite(best[local]).sum() >= 5, 'Fewer than five groups after whole-group exclusion')
                cutoff = np.partition(best[local], total_groups - 5)[total_groups - 5]
                tied = np.flatnonzero(best[local] >= cutoff).tolist()
                top = sorted(tied, key=lambda g: (-float(best[local, g]), self.unique_group_keys_[g]))[:5]
                neighbors = [dict(group_key=str(self.unique_group_keys_[g]), row_key=str(self.row_keys_[row_index[local, g]]),
                    label=str(self.labels_[row_index[local, g]]), cosine=float(best[local, g])) for g in top]
                results[j] = retrieval_route(general_labels[j], neighbors)
        return results

    def to_bytes(self):
        import numpy as np
        require(self.fitted_, 'Cannot serialize an unfitted reference bank')
        output = io.BytesIO()
        np.savez_compressed(output, allow_pickle=False, metadata=np.frombuffer(encode(self.metadata_), dtype=np.uint8),
                            **{name: getattr(self, name + '_') for name in self.ARRAY_NAMES})
        return output.getvalue()

    @classmethod
    def from_bytes(cls, raw, expected_sha256, *, query_block=64, reference_block=2048):
        import zipfile
        import numpy as np
        require(isinstance(raw, bytes) and len(raw) <= 512 * 1024**2
                and isinstance(expected_sha256, str) and re.fullmatch('[0-9a-f]{64}', expected_sha256)
                and sha(raw) == expected_sha256, 'Reference bank fingerprint mismatch before array loading')
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            entries = archive.infolist()
            require(len(entries) == 6 and {v.filename for v in entries} == {n + '.npy' for n in (*cls.ARRAY_NAMES, 'metadata')}
                    and all(v.file_size <= 512 * 1024**2 and v.external_attr >> 16 & 0o170000 != 0o120000 for v in entries)
                    and sum(v.file_size for v in entries) <= 512 * 1024**2
                    and archive.getinfo('metadata.npy').file_size <= 32768, 'Unlisted/oversized reference bank arrays')
            expected_types = dict(vectors='<f8', labels='<U2', group_keys='<U64', row_keys='<U64',
                                  fit_group_keys='<U64', metadata='|u1')
            for entry in entries:
                name = entry.filename[:-4]
                with archive.open(entry) as stream:
                    require(stream.read(6) == b'\x93NUMPY', 'Invalid bank NPY magic')
                    version = stream.read(2)
                    require(version in (b'\x01\x00', b'\x02\x00', b'\x03\x00'), 'Unsupported bank NPY version')
                    size_bytes = stream.read(2 if version == b'\x01\x00' else 4)
                    require(len(size_bytes) == (2 if version == b'\x01\x00' else 4), 'Truncated bank NPY header size')
                    size = struct.unpack('<H' if version == b'\x01\x00' else '<I', size_bytes)[0]
                    require(0 < size <= 16384, 'Oversized bank NPY header')
                    header_bytes = stream.read(size)
                    require(len(header_bytes) == size, 'Truncated bank NPY header')
                    header = ast.literal_eval(header_bytes.decode('utf-8' if version == b'\x03\x00' else 'latin1').strip())
                    require(set(header) == {'descr', 'fortran_order', 'shape'} and header['fortran_order'] is False
                            and header['descr'] == expected_types[name], 'Object arrays or unsupported bank array dtype')
                    shape = header['shape']
                    require(isinstance(shape, tuple) and len(shape) == (2 if name == 'vectors' else 1)
                            and all(type(v) is int and v > 0 for v in shape)
                            and shape[0] <= (16384 if name == 'metadata' else 33995)
                            and (name != 'vectors' or shape[1] <= 768), 'Invalid bank array shape bounds')
                    require(stream.tell() + math.prod(shape) * np.dtype(expected_types[name]).itemsize == entry.file_size,
                            'Bank NPY header/payload size mismatch')
        with np.load(io.BytesIO(raw), allow_pickle=False, max_header_size=16384) as archive:
            payload = archive['metadata']
            require(payload.dtype == np.uint8 and payload.ndim == 1 and len(payload) <= 16384, 'Invalid bank metadata array')
            metadata = decode(payload.tobytes())
            arrays = {name: archive[name] for name in cls.ARRAY_NAMES}
        bank = cls(query_block=query_block, reference_block=reference_block)
        bank._restore(metadata, arrays)
        return bank

    def _restore(self, metadata, arrays):
        import numpy as np
        counters = ('dimensions', 'fit_rows', 'reference_rows', 'zero_reference_rows', 'fit_groups',
                    'reference_groups', 'mixed_label_reference_groups', 'optimizer_steps', 'classifier_fits', 'new_feature_fits')
        require(isinstance(metadata, dict)
                and set(metadata) == set(counters) | {'version', 'classes', 'fit_class_counts', 'reference_class_counts', 'fit_ids_sha256'}
                and all(type(metadata[name]) is int and metadata[name] >= 0 for name in counters)
                and metadata['version'] == self.VERSION and metadata['classes'] == CATEGORY
                and metadata['optimizer_steps'] == 0 and metadata['classifier_fits'] == 1
                and metadata['new_feature_fits'] == 0, 'Reference bank metadata/policy mismatch')
        matrix = arrays['vectors']
        require(matrix.dtype == np.float64 and matrix.ndim == 2 and 0 < len(matrix) <= 33995
                and 0 < matrix.shape[1] <= 768 and matrix.shape == (metadata['reference_rows'], metadata['dimensions'])
                and np.isfinite(matrix).all()
                and np.allclose(np.einsum('ij,ij->i', matrix, matrix, optimize=False), 1., rtol=0, atol=2e-12),
                'Invalid normalized reference bank vectors')
        for name in ('group_keys', 'row_keys', 'fit_group_keys'):
            values = arrays[name]
            require(values.ndim == 1 and values.dtype == np.dtype('<U64')
                    and all(re.fullmatch('[0-9a-f]{64}', v) for v in values.tolist()), 'Invalid bank identity keys')
        labels = arrays['labels']
        require(labels.ndim == 1 and labels.dtype == np.dtype('<U2') and set(labels.tolist()) == set(CATEGORY)
                and all(len(arrays[n]) == len(matrix) for n in ('labels', 'group_keys', 'row_keys')),
                'Bank row/class alignment mismatch')
        rows, groups, fitted = arrays['row_keys'].tolist(), arrays['group_keys'].tolist(), arrays['fit_group_keys'].tolist()
        require(len(set(rows)) == len(rows) and list(zip(groups, rows, strict=True)) == sorted(zip(groups, rows, strict=True))
                and fitted == sorted(set(fitted)) and set(groups) <= set(fitted) and len(set(groups)) >= 5
                and metadata['fit_groups'] == len(fitted) <= metadata['fit_rows']
                and metadata['reference_groups'] == len(set(groups)) <= len(matrix)
                and len(fitted) - len(set(groups)) <= metadata['zero_reference_rows'],
                'Bank group ordering/coverage mismatch')
        original_counts, reference_counts = metadata['fit_class_counts'], metadata['reference_class_counts']
        require(set(original_counts) == set(reference_counts) == set(CATEGORY)
                and all(type(original_counts[c]) is int and type(reference_counts[c]) is int
                        and original_counts[c] >= reference_counts[c] > 0
                        and reference_counts[c] == labels.tolist().count(c) for c in CATEGORY)
                and sum(original_counts.values()) == metadata['fit_rows'] <= 33995
                and metadata['fit_rows'] - len(matrix) == metadata['zero_reference_rows']
                and isinstance(metadata['fit_ids_sha256'], str)
                and re.fullmatch('[0-9a-f]{64}', metadata['fit_ids_sha256']), 'Bank training coverage metadata mismatch')
        mixed = defaultdict(set)
        for group, label in zip(groups, labels.tolist(), strict=True):
            mixed[group].add(label)
        require(metadata['mixed_label_reference_groups'] == sum(len(v) > 1 for v in mixed.values()),
                'Bank mixed-label evidence changed')
        self.metadata_ = metadata
        for name, value in arrays.items():
            setattr(self, name + '_', value.copy())
        self._index()


def retrieval_screening_gate(folds):
    require(len(folds) == 3 and {v['fold'] for v in folds} == {0, 1, 2}, 'Three distinct retrieval folds required')
    adapted = [dict(fold=v['fold'], primary_policy='P3_both', automatically_choose_best_ablation=False,
        policies={'P0_A02': dict(metrics=v['baseline']), 'P3_both': dict(metrics=v['retrieval'])}) for v in folds]
    result = specialist_screening_gate(adapted)
    result['primary_policy'] = 'R7-C02-GROUP-KNN5'
    return result


def retrieval_core_fingerprints(raw):
    names = {'retrieval_core_recipe', 'retrieval_key', 'retrieval_vectors', 'retrieval_route', 'CategoryRetrievalBank',
             'retrieval_screening_gate', 'specialist_screening_gate'}
    nodes = {v.name: v for v in ast.parse(raw).body if isinstance(v, (ast.FunctionDef, ast.ClassDef)) and v.name in names}
    require(set(nodes) == names, 'Missing retrieval core definition')
    return {name: sha(ast.dump(nodes[name], include_attributes=False).encode()) for name in sorted(names)}


def retrieval_parent_metadata(root):
    parents, pins = {}, {}
    for name, run, manifest_pin, completed in (
            ('Category', SCORE_AUDIT_RUN, SCORE_AUDIT_RUN_SHA, 396),
            ('Urgency', URGENCY_REVIEW_RUN, URGENCY_REVIEW_RUN_SHA, 402)):
        prefix = 'runs/' + run + '/'
        manifest = decode(read(root, prefix + 'manifest.json', manifest_pin))
        report_pin = manifest['files']['report.json']
        report = decode(read(root, prefix + 'report.json', report_pin))
        accounting = report['accounting']
        require(accounting['completed_fits'] == completed and accounting['unresolved_attempts'] == 0
                and accounting['unused_nested_inner_fits'] == 24, 'Retrieval parent accounting changed')
        require((name == 'Category' and accounting['new_completed_fits'] == 9)
                or (name == 'Urgency' and accounting['new_completed_classifier_fits'] == 6
                    and accounting['new_completed_feature_fits'] == 3), 'Retrieval parent fit ledger changed')
        parents[name] = dict(run=run, manifest_sha256=manifest_pin, report_sha256=report_pin,
                             completed_fits=completed, historical_data_replayed=False)
        pins.update({prefix + 'manifest.json': manifest_pin, prefix + 'report.json': report_pin})
    return parents, pins


def retrieval_prepare(root, execution):
    require(identifier(execution).startswith('endava-r7-retrieval-'), 'Explicit fresh retrieval execution ID required')
    folder, receipt = stage_paths(root, execution, 'retrieval-core')
    require(not folder.exists() and not receipt.exists(), 'Retrieval core ID exists; no overwrite/retry')
    configuration(root)
    parents, pins = retrieval_parent_metadata(root)
    pins[CONFIG] = CONFIG_SHA
    sources = {}
    for name in MEASUREMENT_SOURCES:
        path, pin = snapshot_source(root, name)
        pins[path] = pin
        sources[name] = dict(path=path, sha256=pin)
    source = sources['src/recovery_research.py']
    recipe = retrieval_core_recipe()
    report = dict(stage='9.7.R7.2.RETRIEVAL.CORE', status='core_prepared_not_authorized',
        policy=URGENCY_REVIEW_POLICY, acceptance_targets=TARGETS, parent_metadata=parents,
        source_snapshots=sources, core_version=CategoryRetrievalBank.VERSION, recipe=recipe,
        recipe_sha256=sha(encode(recipe)),
        core_ast_sha256=retrieval_core_fingerprints(read(root, source['path'], source['sha256'])),
        proposed_classifier_fits=3, proposed_feature_fits=0, allocated_fits=0,
        training_ready=False, training_runner_implemented=False, real_data_preflight_complete=False,
        train_data_read=False, prediction_artifacts_read=False, model_or_cache_bytes_read=False,
        synthetic_core_provided=True, actual_reference_banks_created=0,
        evidence_scope='source_and_historical_summary_metadata_only_not_ML_execution')
    return write_stage(root, execution, 'retrieval-core', report, pins)


def verify_retrieval_core(root, execution):
    manifest, report = verify_stage(root, execution, 'retrieval-core')
    require(report['core_version'] == CategoryRetrievalBank.VERSION and report['recipe'] == retrieval_core_recipe()
            and report['recipe_sha256'] == sha(encode(report['recipe']))
            and report['allocated_fits'] == 0 and report['proposed_classifier_fits'] == 3
            and report['proposed_feature_fits'] == 0, 'Retrieval recipe or budget mismatch')
    require(all(report[name] is False for name in ('training_ready', 'training_runner_implemented',
        'real_data_preflight_complete', 'train_data_read', 'prediction_artifacts_read', 'model_or_cache_bytes_read'))
        and report['actual_reference_banks_created'] == 0, 'Technical core cannot claim real fit/readiness')
    parents, pins = retrieval_parent_metadata(root)
    require(parents == report['parent_metadata'], 'Retrieval parent metadata drift')
    pins[CONFIG] = CONFIG_SHA
    require(set(report['source_snapshots']) == set(MEASUREMENT_SOURCES), 'Incomplete retrieval source closure')
    for name, entry in report['source_snapshots'].items():
        require(entry['path'] == 'artifacts/praktikum09/source-snapshots/' + entry['sha256'] + '/' + name,
                'Retrieval snapshot path mismatch')
        read(root, entry['path'], entry['sha256'])
        pins[entry['path']] = entry['sha256']
    require(pins == manifest['input_sha256'], 'Retrieval verification allowlist mismatch')
    source = report['source_snapshots']['src/recovery_research.py']
    require(retrieval_core_fingerprints(read(root, source['path'], source['sha256'])) == report['core_ast_sha256'],
            'Retrieval core fingerprint mismatch')
    return dict(execution=execution, status=report['status'], policy=URGENCY_REVIEW_POLICY,
        allocated_fits=0, training_ready=False, actual_reference_banks_created=0,
        verification_scope='sealed_core_sources_and_parent_summary_metadata_no_dataset_cache_or_score_replay')


RETRIEVAL_CORE_PARENT = 'endava-r7-retrieval-core-v1'
RETRIEVAL_CORE_PARENT_SHA = '744946ed5fad7cefb0f240871973591f2abbff2c6c61f9af5940a99ebddeb1b0'
RETRIEVAL_HISTORICAL_RUNS = dict(C02='runs/p097r66c02-20261128T052259Z-bc07dca7',
    D01='runs/p097r66d01fix1-20261128T095434Z-ed2d949f', E0=URGENCY_CACHE_RUN)


def retrieval_binary_pin(root, name, pin):
    require(isinstance(pin, str) and re.fullmatch('[0-9a-f]{64}', pin), 'Invalid retrieval binary pin')
    path = safe_path(root, name)
    require(path.is_file() and path.stat().st_nlink == 1 and path.stat().st_size <= 512 * 1024**2,
            'Missing/oversized/hardlinked retrieval input: ' + name)
    with path.open('rb') as stream:
        actual = hashlib.file_digest(stream, 'sha256').hexdigest()
    require(actual == pin, 'Retrieval binary fingerprint mismatch: ' + name)
    return path


def retrieval_bound_fold(fold, scope, feature, request, score, result, truth, native, groups,
                         model_pin, score_pin):
    tr, iv = scope_check(scope, fold, truth, native, groups)
    job = request['job']
    require(request['mode'] == 'phase_a_fit' and request['fold'] == fold
            and job['id'] == f'A-f{fold}-A02' and job['role'] == 'A02' and job['fold'] == fold
            and job['fit_rows'] == len(tr) and job['prediction_rows_for_fusion'] == len(iv),
            'Retrieval must reuse the exact own-inner A02 control')
    require(feature['fold'] == fold and feature['feature_fit_scope'] == 'inner_train_only'
            and feature['fit_ids_sha256'] == ids_sha(tr) and feature['inner_ids_sha256'] == ids_sha(iv)
            and job['feature_sha256'] == feature['features_sha256']
            and job['feature_columns'] == feature['feature_count']
            and job['train_matrix_sha256'] == feature['train_matrix_sha256']
            and job['inner_matrix_sha256'] == feature['inner_matrix_sha256'], 'C02/D01/request scope or matrix drift')
    require(result['job'] == job and result['status'] == 'completed'
            and result['model_sha256'] == model_pin and result['inner_scores_sha256'] == score_pin,
            'A02 saved model/result/score linkage mismatch')
    require(score['job'] == job['id'] and score['fold'] == fold and score['ids'] == iv
            and score['native_truth'] == [truth[i] for i in iv]
            and score['native_folds'] == [native[i] for i in iv]
            and score['scope'] == 'overlapping_inner_holdout_not_independent_acceptance',
            'A02 saved score ID/truth/native-fold drift')
    probabilities = probability_rows(score['scores'], score['classes'], CATEGORY)
    original = score['classifier_original_classes']
    require(len(original) == len(set(original)) == 10 and set(original) == set(CATEGORY)
            and len(probabilities) == len(iv), 'A02 original probability column order mismatch')
    labels = [CATEGORY[max(range(10), key=lambda j: (row[j], -original.index(CATEGORY[j])))] for row in probabilities]
    metrics = full_category_diagnostics([truth[i] for i in iv], labels)
    require(same_audit_values(metrics, result['inner_metrics']), 'Saved A02 inner metrics replay mismatch')
    require(set(request['runtime_sources']) == set(FEATURE_RUNTIME)
            and all(isinstance(v, str) and re.fullmatch('[0-9a-f]{64}', v) for v in request['runtime_sources'].values()),
            'A02 runtime source allowlist mismatch')
    require(set(truth[i] for i in tr) == set(CATEGORY), 'Missing reference training class')
    return dict(fold=fold, train_rows=len(tr), inner_rows=len(iv),
        train_groups=len({groups[i] for i in tr}), inner_groups=len({groups[i] for i in iv}), group_overlap=0,
        fit_ids_sha256=ids_sha(tr), inner_ids_sha256=ids_sha(iv),
        train_group_set_sha256=ids_sha(sorted({groups[i] for i in tr})),
        inner_group_set_sha256=ids_sha(sorted({groups[i] for i in iv})),
        training_support={c: sum(truth[i] == c for i in tr) for c in CATEGORY},
        inner_support={c: sum(truth[i] == c for i in iv) for c in CATEGORY},
        outer_fold_excluded=True, original_ID_order_preserved=True,
        model_sha256=model_pin, features_sha256=feature['features_sha256'],
        saved_inner_scores_sha256=score_pin, saved_inner_labels_sha256=ids_sha(labels),
        baseline_inner_metrics=metrics, baseline_training_metrics=result['training_metrics'],
        baseline_training_metrics_scope='historical in-sample aggregate; per-row predictions require authorized reload',
        fresh_model_prediction_replay=False, new_fit_performed=False)


def retrieval_inputs_prepare(root, execution, parent):
    require(identifier(execution).startswith('endava-r7-retrieval-inputs-') and parent == RETRIEVAL_CORE_PARENT,
            'Explicit fresh input-preflight ID and pinned core parent required')
    folder, receipt = stage_paths(root, execution, 'retrieval-inputs')
    attempt = folder.parent / 'retrieval-inputs-attempt.json'
    require(not folder.exists() and not receipt.exists() and not attempt.exists(),
            'Retrieval input attempt already exists; no overwrite/retry')
    durable_record(attempt, dict(execution=execution, parent=parent, parent_manifest_sha256=RETRIEVAL_CORE_PARENT_SHA,
        policy=URGENCY_REVIEW_POLICY, source_sha256=sha(read(root, 'src/recovery_research.py')),
        timestamp=stamp(), automatic_retry=False))
    try:
        return retrieval_inputs_bind(root, execution, parent)
    except BaseException as exc:
        durable_record(folder.parent / 'retrieval-inputs-failure.json', dict(execution=execution,
            parent=parent, error=str(exc), policy=URGENCY_REVIEW_POLICY, new_fits=0,
            automatic_retry=False, preserve_attempt_and_partial_outputs=True, timestamp=stamp()))
        raise


def retrieval_inputs_bind(root, execution, parent):
    require(identifier(execution).startswith('endava-r7-retrieval-inputs-') and parent == RETRIEVAL_CORE_PARENT,
            'Explicit fresh input-preflight ID and pinned core parent required')
    folder, receipt = stage_paths(root, execution, 'retrieval-inputs')
    require(not folder.exists() and not receipt.exists(), 'Retrieval inputs ID exists; no overwrite/retry')
    core_folder, core_receipt = stage_paths(root, parent, 'retrieval-core')
    core_name = (core_folder / 'manifest.json').relative_to(root).as_posix()
    core_manifest = decode(read(root, core_name, RETRIEVAL_CORE_PARENT_SHA))
    verify_retrieval_core(root, parent)
    core_report = decode(read(core_folder, 'report.json', core_manifest['files']['report.json']))
    require(retrieval_core_fingerprints(read(root, 'src/recovery_research.py')) == core_report['core_ast_sha256'],
            'Retrieval scientific core changed after preparation')
    config, _ = configuration(root)
    parents, pins = retrieval_parent_metadata(root)
    pins.update({CONFIG: CONFIG_SHA, core_name: RETRIEVAL_CORE_PARENT_SHA})
    attempt_path = folder.parent / 'retrieval-inputs-attempt.json'
    attempt_raw = read(attempt_path.parent, attempt_path.name)
    attempt = decode(attempt_raw)
    require(attempt['execution'] == execution and attempt['parent'] == parent
            and attempt['policy'] == URGENCY_REVIEW_POLICY
            and attempt['parent_manifest_sha256'] == RETRIEVAL_CORE_PARENT_SHA, 'Input attempt identity mismatch')
    pins[attempt_path.relative_to(root).as_posix()] = sha(attempt_raw)
    for path in (core_folder / 'report.json', core_receipt):
        expected = core_manifest['files']['report.json'] if path.name == 'report.json' else None
        pins[path.relative_to(root).as_posix()] = sha(read(path.parent, path.name, expected))
    manifests, descriptors = {}, {}
    for key, run in RETRIEVAL_HISTORICAL_RUNS.items():
        candidates = [item for item in config['sources'] if item['run'] == run]
        require(len(candidates) == 1, 'Missing/duplicate exact historical run: ' + run)
        descriptor = candidates[0]
        path = run + '/manifest.json'
        manifests[key] = decode(read(root, path, descriptor['manifest_sha256']))
        descriptors[key] = dict(run=run, manifest_sha256=descriptor['manifest_sha256'])
        pins[path] = descriptor['manifest_sha256']
    a_run = 'runs/' + SCORE_AUDIT_RUN
    a_manifest = decode(read(root, a_run + '/manifest.json', SCORE_AUDIT_RUN_SHA))
    descriptors['A02'] = dict(run=a_run, manifest_sha256=SCORE_AUDIT_RUN_SHA)
    manifests['A02'] = a_manifest
    def member(key, name, *, binary=False):
        require(name in manifests[key]['files'], 'Missing historical input: ' + descriptors[key]['run'] + '/' + name)
        path, pin = descriptors[key]['run'] + '/' + name, manifests[key]['files'][name]
        pins[path] = pin
        return retrieval_binary_pin(root, path, pin) if binary else decode(read(root, path, pin))
    rows, assignments, frozen_pins = frozen_rows(root)
    validate_rows(rows, assignments)
    pins.update(frozen_pins)
    truth = {row['id']: row['category'] for row in rows}
    native = {row['id']: int(row['fold']) for row in assignments}
    groups = {row['id']: row['group'] for row in assignments}
    cache_ids = member('E0', 'ids.json')
    require(cache_ids == list(truth), 'Frozen E0 cache row order differs from original train')
    cache = member('E0', 'S02-J02.npy', binary=True)
    with cache.open('rb') as stream:
        shape, offset = npy_shape(stream)
    require(shape == (len(rows), 768) and cache.stat().st_size == offset + math.prod(shape) * 4,
            'Frozen E0 float32 header/size mismatch')
    folds, runtime_sources = [], None
    for fold in range(3):
        prefix = f'jobs/A-f{fold}-A02/'
        scope = member('D01', f'fold{fold}/scope.json')
        feature = member('C02', f'fold{fold}/features.json')
        request = member('A02', prefix + 'request.json')
        score = member('A02', prefix + 'scratch/inner-scores.json')
        result = member('A02', prefix + 'scratch/result.json')
        feature_path = member('C02', f'fold{fold}/features.joblib', binary=True)
        model_path = member('A02', prefix + 'scratch/model.joblib', binary=True)
        feature_pin = pins[feature_path.relative_to(root).as_posix()]
        model_pin = pins[model_path.relative_to(root).as_posix()]
        score_pin = pins[a_run + '/' + prefix + 'scratch/inner-scores.json']
        require(feature_pin == feature['features_sha256'], 'C02 feature bytes differ from metadata')
        binding = retrieval_bound_fold(fold, scope, feature, request, score, result,
                                      truth, native, groups, model_pin, score_pin)
        require(runtime_sources is None or runtime_sources == request['runtime_sources'], 'A02 runtime differs across folds')
        runtime_sources = request['runtime_sources']
        folds.append(binding)
        print('R7_RETRIEVAL_INPUTS_FOLD', fold, 'NO_FIT', flush=True)
    sources = {}
    for name in dict.fromkeys((*MEASUREMENT_SOURCES, *FEATURE_RUNTIME)):
        if name in runtime_sources:
            read(root, name, runtime_sources[name])
        relative, pin = snapshot_source(root, name)
        sources[name] = dict(path=relative, sha256=pin)
        pins[relative] = pin
    require(sources['src/recovery_research.py']['sha256'] == attempt['source_sha256'],
            'Input-binding source changed during preflight')
    environment = feature_environment(root)
    report = dict(stage='9.7.R7.2.RETRIEVAL.INPUTS', status='inputs_verified_not_authorized',
        policy=URGENCY_REVIEW_POLICY, acceptance_targets=TARGETS, parent=parent,
        parent_manifest_sha256=RETRIEVAL_CORE_PARENT_SHA, parent_metadata=parents,
        historical_inputs=descriptors, input_sha256=pins, source_snapshots=sources, environment=environment,
        runtime_sources=runtime_sources, core_ast_sha256=core_report['core_ast_sha256'], folds=folds,
        cache=dict(path=cache.relative_to(root).as_posix(), sha256=pins[cache.relative_to(root).as_posix()],
                   ordered_ids_sha256=ids_sha(cache_ids), shape=list(shape), dtype='float32',
                   binary_fingerprint_verified=True, numerical_vectors_revalidated=False, encoder_forwards=0),
        allocated_fits=0, proposed_classifier_fits=3, actual_reference_banks_created=0,
        training_ready=False, training_runner_implemented=False, runtime_deserialization_verified=False,
        original_train_read=True, frozen_groups_folds_unchanged=True, saved_A02_scores_read=True,
        model_and_feature_bytes_hashed_without_loading=True, historical_metrics_replayed_from_saved_scores=True,
        new_model_performance_evidence=False, input_verification_not_model_execution=True)
    return write_stage(root, execution, 'retrieval-inputs', report, pins)


def verify_retrieval_inputs(root, execution):
    manifest, report = verify_stage(root, execution, 'retrieval-inputs')
    require(report['parent'] == RETRIEVAL_CORE_PARENT and report['parent_manifest_sha256'] == RETRIEVAL_CORE_PARENT_SHA
            and report['input_sha256'] == manifest['input_sha256']
            and report['allocated_fits'] == report['actual_reference_banks_created'] == 0
            and report['proposed_classifier_fits'] == 3, 'Retrieval input identity/budget drift')
    require(all(report[name] is False for name in ('training_ready', 'training_runner_implemented',
        'runtime_deserialization_verified', 'new_model_performance_evidence')),
        'Input hashing cannot claim model compatibility, execution or training readiness')
    parent_folder, parent_receipt = stage_paths(root, report['parent'], 'retrieval-core')
    core_manifest = decode(read(parent_folder, 'manifest.json', RETRIEVAL_CORE_PARENT_SHA))
    verify_retrieval_core(root, report['parent'])
    core = decode(read(parent_folder, 'report.json', core_manifest['files']['report.json']))
    require(report['parent_metadata'] == core['parent_metadata'] and report['core_ast_sha256'] == core['core_ast_sha256'],
            'Retrieval input/core parent linkage changed')
    config, _ = configuration(root)
    descriptors = {}
    for key, run in RETRIEVAL_HISTORICAL_RUNS.items():
        entries = [v for v in config['sources'] if v['run'] == run]
        require(len(entries) == 1, 'Missing/duplicate historical metadata source')
        descriptors[key] = dict(run=run, manifest_sha256=entries[0]['manifest_sha256'])
    descriptors['A02'] = dict(run='runs/' + SCORE_AUDIT_RUN, manifest_sha256=SCORE_AUDIT_RUN_SHA)
    require(descriptors == report['historical_inputs'], 'Historical input allowlist drift')
    expected_pins = {CONFIG: CONFIG_SHA, **FROZEN,
        (parent_folder / 'manifest.json').relative_to(root).as_posix(): RETRIEVAL_CORE_PARENT_SHA,
        (parent_folder / 'report.json').relative_to(root).as_posix(): core_manifest['files']['report.json'],
        parent_receipt.relative_to(root).as_posix(): sha(read(parent_receipt.parent, parent_receipt.name))}
    folder, _ = stage_paths(root, execution, 'retrieval-inputs')
    attempt_path = folder.parent / 'retrieval-inputs-attempt.json'
    attempt_raw = read(attempt_path.parent, attempt_path.name)
    attempt = decode(attempt_raw)
    require(attempt['execution'] == execution and attempt['parent'] == report['parent']
            and attempt['parent_manifest_sha256'] == RETRIEVAL_CORE_PARENT_SHA
            and attempt['policy'] == URGENCY_REVIEW_POLICY, 'Retrieval input attempt metadata mismatch')
    expected_pins[attempt_path.relative_to(root).as_posix()] = sha(attempt_raw)
    for item in core['parent_metadata'].values():
        expected_pins.update({'runs/' + item['run'] + '/manifest.json': item['manifest_sha256'],
                              'runs/' + item['run'] + '/report.json': item['report_sha256']})
    historical_manifests = {}
    for key, item in descriptors.items():
        name = item['run'] + '/manifest.json'
        historical_manifests[key] = decode(read(root, name, item['manifest_sha256']))
        expected_pins[name] = item['manifest_sha256']
    members = [('E0', 'ids.json'), ('E0', 'S02-J02.npy')]
    for fold in range(3):
        members.extend([('D01', f'fold{fold}/scope.json'), ('C02', f'fold{fold}/features.json'),
                        ('C02', f'fold{fold}/features.joblib')])
        members.extend(('A02', f'jobs/A-f{fold}-A02/' + tail) for tail in
                       ('request.json', 'scratch/inner-scores.json', 'scratch/result.json', 'scratch/model.joblib'))
    for key, member in members:
        expected_pins[descriptors[key]['run'] + '/' + member] = historical_manifests[key]['files'][member]
    require(len(report['folds']) == 3 and {v['fold'] for v in report['folds']} == {0, 1, 2}
            and all(v['group_overlap'] == 0 and v['outer_fold_excluded'] is True for v in report['folds']),
            'Retrieval input scope metadata drift')
    expected = set((*MEASUREMENT_SOURCES, *FEATURE_RUNTIME))
    require(set(report['source_snapshots']) == expected and set(report['runtime_sources']) == set(FEATURE_RUNTIME),
            'Retrieval input source closure mismatch')
    for name, item in report['source_snapshots'].items():
        require(item['path'] == 'artifacts/praktikum09/source-snapshots/' + item['sha256'] + '/' + name
                and manifest['input_sha256'][item['path']] == item['sha256'], 'Input snapshot fingerprint linkage')
        read(root, item['path'], item['sha256'])
        expected_pins[item['path']] = item['sha256']
        if name in report['runtime_sources']:
            require(item['sha256'] == report['runtime_sources'][name], 'Pinned A02 source changed')
    require(expected_pins == manifest['input_sha256'], 'Retrieval input verification path/pin allowlist mismatch')
    source = report['source_snapshots']['src/recovery_research.py']
    require(source['sha256'] == attempt['source_sha256'], 'Retrieval input attempt/source fingerprint mismatch')
    require(retrieval_core_fingerprints(read(root, source['path'], source['sha256'])) == core['core_ast_sha256'],
            'Scientific core in the prepared inputs differs from the sealed parent')
    return dict(execution=execution, status=report['status'], policy=URGENCY_REVIEW_POLICY,
        allocated_fits=0, training_ready=False, model_objects_loaded_this_invocation=0,
        original_train_reads_this_invocation=0, live_model_cache_or_score_files_rechecked=False,
        verification_scope='sealed_preflight_sources_core_and_historical_manifests_no_original_train_cache_models_or_score_replay')


RETRIEVAL_INPUT_PARENT = 'endava-r7-retrieval-inputs-v1'
RETRIEVAL_INPUT_PARENT_SHA = '146044efb10a73e090d7b32e2de4a7887755ec8b7f914350d676a21817c3d358'


def retrieval_runtime_recipe():
    return dict(version='r7-c02-runtime/1.0.0', real_fit_kind='nonparametric_reference_bank',
        jobs=[dict(id=f'K-f{f}', fold=f) for f in range(3)], classifier_fits=3, feature_fits=0,
        calibration_fits=0, encoder_fits=0, encoder_forwards=0, optimizer_steps=0,
        old_A02_LR_refits=0, nested_reserve_consumed=0, threads=1, backend='job',
        rss_limit=2 * 1024**3, timeout_seconds_per_fold=1800,
        control_load_before_bank_fit=True, saved_inner_score_tolerance=1e-12,
        fresh_bank_save_load_required=True, automatic_retry=False,
        allowed_actions=['verified_A02_C02_loading', 'train_inner_inference', 'three_reference_bank_fits', 'bank_save_load_parity'],
        closed_actions=['Urgency_fit', 'Type_fit', 'feature_refit', 'encoder_forward', 'calibration',
                        'nested', 'validation', 'final_test', 'freeze', 'deployment'])


def retrieval_claim_path(root):
    inputs_folder, _ = stage_paths(root, RETRIEVAL_INPUT_PARENT, 'retrieval-inputs')
    return inputs_folder.parent / 'retrieval-execution-claim.json'


def retrieval_execution_fingerprints(raw):
    names = {'retrieval_runtime_recipe', 'retrieval_grant_contract', 'retrieval_authority', 'retrieval_worker',
             'retrieval_claim_path', 'retrieval_bank_fit', 'retrieval_fit_payload', 'retrieval_predict_chunks', 'retrieval_accounting', 'retrieval_run'}
    nodes = {v.name: v for v in ast.parse(raw).body if isinstance(v, ast.FunctionDef) and v.name in names}
    require(set(nodes) == names, 'Retrieval execution adapter incomplete')
    return {name: sha(ast.dump(nodes[name], include_attributes=False).encode()) for name in sorted(names)}


def retrieval_runtime_prepare(root, execution, parent):
    require(identifier(execution).startswith('endava-r7-retrieval-runtime-') and parent == RETRIEVAL_INPUT_PARENT,
            'Fresh runtime ID and pinned input parent required')
    folder, receipt = stage_paths(root, execution, 'retrieval-runtime')
    require(not folder.exists() and not receipt.exists(), 'Retrieval runtime ID exists; no overwrite/retry')
    require(not retrieval_claim_path(root).exists(), 'Retrieval inputs already claimed; no repeated experiment')
    input_folder, input_receipt = stage_paths(root, parent, 'retrieval-inputs')
    input_manifest = decode(read(input_folder, 'manifest.json', RETRIEVAL_INPUT_PARENT_SHA))
    verify_retrieval_inputs(root, parent)
    inputs = decode(read(input_folder, 'report.json', input_manifest['files']['report.json']))
    environment = feature_environment(root)
    require(environment == inputs['environment'], 'Environment changed after retrieval input binding')
    pins = {CONFIG: CONFIG_SHA}
    for path, pin in ((input_folder / 'manifest.json', RETRIEVAL_INPUT_PARENT_SHA),
                      (input_folder / 'report.json', input_manifest['files']['report.json'])):
        pins[path.relative_to(root).as_posix()] = sha(read(path.parent, path.name, pin))
    pins[input_receipt.relative_to(root).as_posix()] = sha(read(input_receipt.parent, input_receipt.name))
    sources = {}
    for name in MEASUREMENT_SOURCES:
        path, pin = snapshot_source(root, name)
        pins[path] = pin
        sources[name] = dict(path=path, sha256=pin)
    source = read(root, sources['src/recovery_research.py']['path'], sources['src/recovery_research.py']['sha256'])
    require(retrieval_core_fingerprints(source) == inputs['core_ast_sha256'], 'Bank core differs from verified inputs')
    report = dict(stage='9.7.R7.2.RETRIEVAL.RUNTIME', status='runtime_prepared_not_authorized',
        policy=URGENCY_REVIEW_POLICY, acceptance_targets=TARGETS, parent=parent,
        parent_manifest_sha256=RETRIEVAL_INPUT_PARENT_SHA, source_snapshots=sources, environment=environment,
        recipe=retrieval_runtime_recipe(), core_ast_sha256=inputs['core_ast_sha256'],
        execution_ast_sha256=retrieval_execution_fingerprints(source), allocated_fits=0,
        training_ready=False, training_runner_implemented=True, real_models_loaded=False,
        fresh_control_prediction_parity_verified=False, actual_reference_banks_created=0)
    return write_stage(root, execution, 'retrieval-runtime', report, pins)


def verify_retrieval_runtime(root, execution):
    manifest, report = verify_stage(root, execution, 'retrieval-runtime')
    require(report['parent'] == RETRIEVAL_INPUT_PARENT and report['parent_manifest_sha256'] == RETRIEVAL_INPUT_PARENT_SHA
            and report['recipe'] == retrieval_runtime_recipe() and report['allocated_fits'] == 0
            and report['training_ready'] is False and report['training_runner_implemented'] is True
            and report['real_models_loaded'] is report['fresh_control_prediction_parity_verified'] is False
            and report['actual_reference_banks_created'] == 0, 'Retrieval runtime policy/readiness drift')
    parent_folder, parent_receipt = stage_paths(root, report['parent'], 'retrieval-inputs')
    parent_manifest = decode(read(parent_folder, 'manifest.json', RETRIEVAL_INPUT_PARENT_SHA))
    verify_retrieval_inputs(root, report['parent'])
    inputs = decode(read(parent_folder, 'report.json', parent_manifest['files']['report.json']))
    require(report['environment'] == inputs['environment'] and report['core_ast_sha256'] == inputs['core_ast_sha256'],
            'Runtime parent environment/core drift')
    expected = {CONFIG: CONFIG_SHA,
        (parent_folder / 'manifest.json').relative_to(root).as_posix(): RETRIEVAL_INPUT_PARENT_SHA,
        (parent_folder / 'report.json').relative_to(root).as_posix(): parent_manifest['files']['report.json'],
        parent_receipt.relative_to(root).as_posix(): sha(read(parent_receipt.parent, parent_receipt.name))}
    require(set(report['source_snapshots']) == set(MEASUREMENT_SOURCES), 'Runtime source closure mismatch')
    for name, entry in report['source_snapshots'].items():
        require(entry['path'] == 'artifacts/praktikum09/source-snapshots/' + entry['sha256'] + '/' + name,
                'Runtime source snapshot path mismatch')
        read(root, entry['path'], entry['sha256'])
        expected[entry['path']] = entry['sha256']
    source = report['source_snapshots']['src/recovery_research.py']
    raw = read(root, source['path'], source['sha256'])
    require(expected == manifest['input_sha256'] and retrieval_core_fingerprints(raw) == report['core_ast_sha256']
            and retrieval_execution_fingerprints(raw) == report['execution_ast_sha256'], 'Runtime source/kernel seal mismatch')
    return report, inputs


def retrieval_grant_contract(grant, runtime, run, runtime_sha):
    require(re.fullmatch(r'p097r7k-[A-Za-z0-9-]{1,60}', run) is not None, 'Invalid retrieval run ID')
    recipe = retrieval_runtime_recipe()
    budget = grant.get('budget', {})
    require(isinstance(budget, dict) and all(type(v) is int for v in budget.values())
            and type(grant.get('starting_completed_fits')) is int
            and type(grant.get('unused_nested_inner_fits')) is int, 'Retrieval budget counters must be integers')
    require(grant.get('format') == 'endava-r7-retrieval-authorization/1.0.0'
            and grant.get('confirmation') == 'TRAIN_RETRIEVAL_CATEGORY_3_FITS_ONLY'
            and grant.get('runtime_manifest_sha256') == runtime_sha and grant.get('run') == run
            and grant.get('input_manifest_sha256') == RETRIEVAL_INPUT_PARENT_SHA
            and grant.get('budget') == dict(classifier_fits=3, feature_fits=0, encoder_fits=0, calibration_fits=0, nested_inner_fits=0)
            and grant.get('starting_completed_fits') == 402 and grant.get('unused_nested_inner_fits') == 24
            and grant.get('jobs') == recipe['jobs'] and grant.get('closed_actions') == recipe['closed_actions']
            and grant.get('allowed_actions') == recipe['allowed_actions'], 'Explicit exact three-bank Category authorization required')
    require(grant.get('execution_source_sha256') == {n: v['sha256'] for n, v in runtime['source_snapshots'].items()},
            'Retrieval authorization source mismatch')


def retrieval_authorize(root, runtime_id, run, confirmation):
    require(confirmation == 'TRAIN_RETRIEVAL_CATEGORY_3_FITS_ONLY', 'Explicit console confirmation required; no authorization written')
    runtime, _ = verify_retrieval_runtime(root, runtime_id)
    folder, _ = stage_paths(root, runtime_id, 'retrieval-runtime')
    path = folder.parent / 'retrieval-authorization.json'
    require(not path.exists() and not retrieval_claim_path(root).exists(),
            'Retrieval authorization/claim already exists; no replacement')
    grant = dict(format='endava-r7-retrieval-authorization/1.0.0', confirmation=confirmation, runtime=runtime_id,
        run=run, runtime_manifest_sha256=sha(read(folder, 'manifest.json')), input_manifest_sha256=RETRIEVAL_INPUT_PARENT_SHA,
        budget=dict(classifier_fits=3, feature_fits=0, encoder_fits=0, calibration_fits=0, nested_inner_fits=0),
        starting_completed_fits=402, unused_nested_inner_fits=24, jobs=retrieval_runtime_recipe()['jobs'],
        allowed_actions=retrieval_runtime_recipe()['allowed_actions'], closed_actions=retrieval_runtime_recipe()['closed_actions'],
        execution_source_sha256={n: v['sha256'] for n, v in runtime['source_snapshots'].items()}, timestamp=stamp())
    retrieval_grant_contract(grant, runtime, run, grant['runtime_manifest_sha256'])
    pin = durable_record(path, grant)
    return dict(runtime=runtime_id, run=run, authorization_sha256=pin, approved_classifier_fits=3,
                allocated_nested_fits=0, completed_fits=402, training_started=False)


def retrieval_authority(root, runtime_id, run, authorization_sha):
    require(isinstance(authorization_sha, str) and re.fullmatch('[0-9a-f]{64}', authorization_sha),
            'Retrieval authorization SHA required before any data/model access')
    runtime, inputs = verify_retrieval_runtime(root, runtime_id)
    folder, _ = stage_paths(root, runtime_id, 'retrieval-runtime')
    grant = decode(read(folder.parent, 'retrieval-authorization.json', authorization_sha))
    require(grant['runtime'] == runtime_id, 'Authorization/runtime identity mismatch')
    retrieval_grant_contract(grant, runtime, run, sha(read(folder, 'manifest.json')))
    for name, pin in grant['execution_source_sha256'].items():
        read(root, name, pin)
    require(retrieval_execution_fingerprints(read(root, 'src/recovery_research.py')) == runtime['execution_ast_sha256'],
            'Live execution adapter changed after preflight')
    require(feature_environment(root) == runtime['environment'], 'Retrieval environment changed after preflight')
    return runtime, inputs, grant


def retrieval_accounting(root, run):
    jobs = []
    for fold in range(3):
        job = f'K-f{fold}'
        scratch = safe_path(root, f'runs/{run}/jobs/{job}/scratch')
        began, returned = scratch / 'fit-started.json', scratch / 'fit-returned.json'
        require(not returned.exists() or began.exists(), 'Bank return receipt has no start')
        start_identity = None
        for path in (began, returned):
            if path.exists():
                value = decode(read(path.parent, path.name))
                require(value['identity']['run'] == run and value['identity']['job'] == job
                        and value['identity']['fold'] == fold
                        and value['identity']['fit_kind'] == 'nonparametric_reference_bank', 'Bank ledger identity mismatch')
                if path == began:
                    start_identity = value['identity']
                if path == returned:
                    require(value['identity'] == start_identity and value['status'] == 'fit_returned'
                            and value['completed_fits'] == 1 and value['optimizer_steps'] == 0, 'Invalid bank return receipt')
        jobs.append(dict(job=job, fit_started=began.exists(), fit_returned=returned.exists(),
                         bank_work_unresolved=began.exists() and not returned.exists()))
    count = sum(v['fit_returned'] for v in jobs)
    return dict(starting_completed_fits=402, new_completed_fits=count, completed_fits=402 + count,
        fit_attempts_started=sum(v['fit_started'] for v in jobs), unresolved_attempts=sum(v['bank_work_unresolved'] for v in jobs),
        jobs=jobs, new_feature_fits=0, new_LR_fits=0, optimizer_steps=0,
        unused_nested_inner_fits=24, automatic_retry=False, claim_may_be_deleted=False)


def retrieval_bank_fit(callback, record, identity):
    import time
    import warnings
    record('fit-started.json', dict(identity=identity, timestamp=stamp(), fit_attempts=1, optimizer_steps=0))
    started = time.monotonic()
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            callback()
    except BaseException as exc:
        record('fit-exception.json', dict(identity=identity, timestamp=stamp(), error_type=type(exc).__name__,
            fit_returned=False, partial_bank_construction_possible=True, optimizer_steps=0))
        raise
    receipt = dict(identity=identity, timestamp=stamp(), status='fit_returned', completed_fits=1, optimizer_steps=0,
        fit_seconds=time.monotonic() - started,
        warnings=[dict(category=v.category.__name__, message=str(v.message)[:2000]) for v in caught])
    record('fit-returned.json', receipt)
    return receipt


def retrieval_predict_chunks(bank, vectors, general, ids, truth, groups, native, role, scratch):
    require(role in ('training', 'inner') and len(vectors) == len(general) == len(ids), 'Invalid retrieval diagnostic role/rows')
    predicted, promoted = [], 0
    path = scratch / ('predictions-' + role + '.csv')
    with path.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['id', 'native_fold', 'group_key', 'native_truth', 'general', 'predicted', 'promoted'])
        for begin in range(0, len(ids), 256):
            end = min(begin + 256, len(ids))
            output = bank.predict(vectors[begin:end], general[begin:end],
                scope='training_group_excluded' if role == 'training' else 'inner',
                query_groups=[groups[i] for i in ids[begin:end]])
            for i, base, row in zip(ids[begin:end], general[begin:end], output, strict=True):
                predicted.append(row['predicted'])
                promoted += int(row['promoted'])
                writer.writerow([i, native[i], retrieval_key(groups[i]), truth[i], base, row['predicted'], int(row['promoted'])])
            stream.flush()
            with (scratch / 'progress.jsonl').open('a', encoding='utf-8') as progress:
                progress.write(json.dumps(dict(role=role, completed=end, total=len(ids))) + '\n')
    return full_category_diagnostics([truth[i] for i in ids], predicted), promoted


def retrieval_fit_payload(scratch, identity, vectors, ids, truth, groups, native, general, control, counter):
    """Exactly one bank fit; the caller has already restored and checked A02/C02."""
    require(set(vectors) == set(ids) == set(general) == {'training', 'inner'}, 'Bank payload scopes missing')
    tr, iv = ids['training'], ids['inner']
    require(tr and iv and len(set(tr)) == len(tr) and len(set(iv)) == len(iv) and not set(tr) & set(iv)
            and not {groups[i] for i in tr} & {groups[i] for i in iv}
            and all(native[i] != identity['fold'] for i in (*tr, *iv)), 'Bank payload group/outer leakage')
    require(all(len(vectors[role]) == len(ids[role]) == len(general[role]) for role in ids), 'Bank payload row alignment')
    require(counter['fit_attempts'] == 0, 'Unexpected estimator fit before bank construction')
    bank = CategoryRetrievalBank()
    record = lambda name, value: durable_record(scratch / name, value)
    returned = retrieval_bank_fit(lambda: bank.fit(vectors['training'], [truth[i] for i in tr], tr,
                                                  [groups[i] for i in tr]), record, identity)
    if returned['warnings']:
        result = dict(status='fit_returned_warning_stop_review', identity=identity, completed_fits=1,
                      warnings=returned['warnings'], new_feature_fits=0, optimizer_steps=0)
        record('result.json', result)
        return result
    probe_count = min(16, len(iv))
    probe = bank.predict(vectors['inner'][:probe_count], general['inner'][:probe_count], scope='inner',
                         query_groups=[groups[i] for i in iv[:probe_count]])
    pre_save_sha = record('pre-save-probe.json', dict(ids_sha256=ids_sha(iv[:probe_count]), predictions=probe,
        evidence='new bank predictions recorded before this serialization', historical_evidence_created=False))
    raw = bank.to_bytes()
    model_sha = sha(raw)
    with (scratch / 'bank.npz').open('xb') as stream:
        stream.write(raw)
        stream.flush()
        import os
        os.fsync(stream.fileno())
    restored = CategoryRetrievalBank.from_bytes(raw, model_sha)
    replay = restored.predict(vectors['inner'][:probe_count], general['inner'][:probe_count], scope='inner',
                              query_groups=[groups[i] for i in iv[:probe_count]])
    require(same_audit_values(probe, replay), 'Fresh bank save/load prediction parity failed; fit remains counted')
    parity_sha = record('serialization.json', dict(model_sha256=model_sha, pre_save_probe_sha256=pre_save_sha,
        same_probe_predictions=True, refit_performed=False, independent_acceptance=False, evidence_scope='new_inner_bank_only'))
    del restored, raw
    metrics, promotions = {}, {}
    for role in ('training', 'inner'):
        metrics[role], promotions[role] = retrieval_predict_chunks(bank, vectors[role], general[role], ids[role],
                                                                 truth, groups, native, role, scratch)
    require(counter['fit_attempts'] == 0, 'Forbidden feature/classifier fit was attempted')
    result = dict(status='completed', identity=identity, completed_fits=1, bank_metadata=bank.metadata_,
        bank_sha256=model_sha, serialization_sha256=parity_sha, metrics=metrics, promotions=promotions,
        macro_gap=metrics['training']['macro'] - metrics['inner']['macro'],
        control=control, fused_CE=None, confidence=None, probability=None, per_epoch_curves=False,
        training_diagnostic='reference own-group excluded; general A02 remains in-sample',
        new_feature_fits=0, new_LR_fits=0, optimizer_steps=0, encoder_forwards=0, calibration_fits=0,
        blocked_fit_attempts=counter['fit_attempts'], classifier_objects_loaded=2, feature_objects_loaded=1,
        new_classifier_objects_created=1, validation_read=False, final_test_read=False,
        warnings=returned['warnings'])
    record('result.json', result)
    return result


def retrieval_worker(request_name, request_sha, token):
    import os
    import sys
    from src.process_monitor import handshake
    from src.artifact_bundle import inference_guard, verified_deserialize
    handshake(token)
    root = Path(__file__).resolve().parents[1]
    require(re.fullmatch(r'runs/p097r7k-[A-Za-z0-9-]{1,60}/jobs/K-f[012]/request.json', request_name),
            'Retrieval worker request outside the planned run path')
    request = decode(read(root, request_name, request_sha))
    require(request['mode'] == 'retrieval_bank_fit' and request['root'] == str(root), 'Retrieval worker mode/root mismatch')
    runtime, inputs, grant = retrieval_authority(root, request['runtime'], request['run'], request['authorization_sha256'])
    job = next((v for v in runtime['recipe']['jobs'] if v == request['job']), None)
    require(job is not None, 'Unplanned retrieval job')
    fold = job['fold']
    job_base = safe_path(root, f"runs/{request['run']}/jobs/{job['id']}")
    require(job_base / 'request.json' == safe_path(root, request_name), 'Worker job/path mismatch')
    runtime_folder, _ = stage_paths(root, request['runtime'], 'retrieval-runtime')
    claim_path = retrieval_claim_path(root)
    claim_raw = read(claim_path.parent, claim_path.name)
    claim = decode(claim_raw)
    started = decode(read(root, f"runs/{request['run']}/run-started.json"))
    ticket = decode(read(job_base, 'ticket.json'))
    require(claim['run'] == request['run'] and claim['runtime'] == request['runtime']
            and claim['authorization_sha256'] == request['authorization_sha256']
            and claim['jobs'] == runtime['recipe']['jobs'] and started['claim_sha256'] == sha(claim_raw)
            and ticket['job'] == job and ticket['request_sha256'] == request_sha
            and ticket['authorization_sha256'] == request['authorization_sha256'], 'Missing worker claim/start/ticket linkage')
    scratch = job_base / 'scratch'
    require(not scratch.exists(), 'Retrieval worker scratch exists; no retry/resume')
    scratch.mkdir()
    def data(name):
        require(name in inputs['input_sha256'], 'Worker input is outside the sealed allowlist')
        return decode(read(root, name, inputs['input_sha256'][name]))
    paths = inputs['historical_inputs']
    prefix = paths['A02']['run'] + f'/jobs/A-f{fold}-A02/'
    scope = data(paths['D01']['run'] + f'/fold{fold}/scope.json')
    feature = data(paths['C02']['run'] + f'/fold{fold}/features.json')
    old_request = data(prefix + 'request.json')
    score = data(prefix + 'scratch/inner-scores.json')
    old_result = data(prefix + 'scratch/result.json')
    model_name = prefix + 'scratch/model.joblib'
    feature_name = paths['C02']['run'] + f'/fold{fold}/features.joblib'
    model_bytes, feature_bytes = safe_path(root, model_name).read_bytes(), safe_path(root, feature_name).read_bytes()
    require(sha(model_bytes) == inputs['input_sha256'][model_name]
            and sha(feature_bytes) == inputs['input_sha256'][feature_name], 'Model/feature changed after input preflight')
    rows, assignments, _ = frozen_rows(root)
    validate_rows(rows, assignments)
    truth = {v['id']: v['category'] for v in rows}
    native = {v['id']: int(v['fold']) for v in assignments}
    groups = {v['id']: v['group'] for v in assignments}
    bound = retrieval_bound_fold(fold, scope, feature, old_request, score, old_result, truth, native, groups,
                                 inputs['input_sha256'][model_name], inputs['input_sha256'][prefix + 'scratch/inner-scores.json'])
    require(same_audit_values(bound, inputs['folds'][fold]), 'Live worker scope differs from sealed inputs')
    tr, iv = scope_check(scope, fold, truth, native, groups)
    cache_ids = data(paths['E0']['run'] + '/ids.json')
    require(cache_ids == list(truth), 'Worker E0 cache row ordering mismatch')
    cache = retrieval_binary_pin(root, inputs['cache']['path'], inputs['cache']['sha256'])
    source_root = scratch / 'runtime'
    for name, pin in inputs['runtime_sources'].items():
        source = inputs['source_snapshots'][name]
        require(source['sha256'] == pin, 'Unpinned legacy import dependency')
        write_new(safe_path(source_root, name), read(root, source['path'], pin))
    os.environ.update(MPLCONFIGDIR=str(scratch / 'mpl'), MPLBACKEND='Agg')
    import src
    require('src.ml' not in sys.modules, 'ML imports occurred before retrieval runtime isolation')
    src.__path__ = [str(source_root / 'src')]
    allowed = [Path(sys.prefix), Path(sys.base_prefix), scratch]
    if os.name == 'nt':
        allowed.append(Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts')
        allowed.extend(Path.home() / ('AppData/' + part + '/Microsoft/Windows/Fonts') for part in ('Local', 'Roaming'))
    inference_guard(allowed, [cache, *(root / n for n in ('src/recovery_research.py', 'src/artifact_bundle.py', 'src/process_monitor.py'))], scratch)
    import warnings
    import joblib
    import numpy as np
    import pandas as pd
    from scipy.sparse import csr_matrix, hstack
    from sklearn.base import BaseEstimator
    from sklearn.exceptions import InconsistentVersionWarning
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import FeatureUnion, Pipeline
    from threadpoolctl import threadpool_limits
    import src.ml.optimization as optimization
    require(Path(optimization.__file__).resolve() == source_root / 'src/ml/optimization.py', 'Legacy feature source isolation failed')
    classes, pending = {BaseEstimator}, [BaseEstimator]
    while pending:
        for cls in pending.pop().__subclasses__():
            if cls not in classes:
                classes.add(cls)
                pending.append(cls)
    counter = dict(fit_attempts=0)
    disable_feature_fits(classes, counter)
    with warnings.catch_warnings(), threadpool_limits(limits=1):
        warnings.simplefilter('error', InconsistentVersionWarning)
        features = verified_deserialize(feature_bytes, inputs['input_sha256'][feature_name], joblib.load)
        general_model = verified_deserialize(model_bytes, inputs['input_sha256'][model_name], joblib.load)
        require(type(features) is FeatureUnion and len(features.transformer_list) == 2
                and type(general_model) is LogisticRegression and general_model.classes_.tolist() == score['classifier_original_classes'],
                'Unexpected original A02/C02 estimator graph or class order')
        branches = []
        for name, branch in features.transformer_list:
            require(type(branch) is Pipeline and len(branch.steps) == 2, 'Invalid C02 branch')
            selector, vectorizer = [v for _, v in branch.steps]
            require(type(selector) is optimization.TextInput and type(vectorizer) is TfidfVectorizer, 'Unknown C02 feature component')
            branches.append(dict(name=name, steps=[n for n, _ in branch.steps], field=selector.field, policy=selector.policy,
                analyzer=vectorizer.analyzer, ngram_range=list(vectorizer.ngram_range), min_df=vectorizer.min_df,
                max_features=vectorizer.max_features))
        feature_descriptor_check(dict(kind='FeatureUnion', n_jobs=features.n_jobs,
                                     transformer_weights=features.transformer_weights, branches=branches))
        embeddings = np.load(cache, mmap_mode='r', allow_pickle=False)
        require(embeddings.dtype == np.float32 and embeddings.shape == (len(rows), 768), 'Worker E0 shape/dtype mismatch')
        positions, values = {v: j for j, v in enumerate(cache_ids)}, {v['id']: v for v in rows}
        vectors, ids, general, losses, control_metrics = {}, {'training': tr, 'inner': iv}, {}, {}, {}
        weights = a02_weight_map([truth[i] for i in tr])
        original_classes = general_model.classes_.tolist()
        for role, selected in ids.items():
            frame = pd.DataFrame([dict(subject=values[i]['subject'], text=values[i]['text']) for i in selected], columns=['subject', 'text'])
            dense = np.asarray(embeddings[[positions[i] for i in selected]])
            lexical = features.transform(frame)
            norms = np.linalg.norm(dense, axis=1)
            require(np.isfinite(dense).all() and np.isfinite(lexical.data).all() and (lexical.data >= 0).all()
                    and np.all((norms == 0) | np.isclose(norms, 1, atol=2e-5)), 'Legacy feature finite/L2 contract')
            matrix = hstack((lexical, csr_matrix(dense * 1.0)), format='csr', dtype=lexical.dtype)
            check_feature_matrix(matrix, len(selected), feature['feature_count'],
                                 feature['train_matrix_sha256' if role == 'training' else 'inner_matrix_sha256'])
            probabilities = probability_rows(general_model.predict_proba(matrix).tolist(), original_classes, CATEGORY)
            if role == 'inner':
                require(same_audit_values(probabilities, probability_rows(score['scores'], score['classes'], CATEGORY)),
                        'Fresh A02 inner probabilities differ from saved scores; no bank fit allowed')
            labels = [CATEGORY[max(range(10), key=lambda j: (row[j], -original_classes.index(CATEGORY[j])))] for row in probabilities]
            general[role] = labels
            control_metrics[role] = full_category_diagnostics([truth[i] for i in selected], labels)
            require(same_audit_values(control_metrics[role], old_result[role + '_metrics']), 'Original A02 metric replay mismatch')
            losses[role] = cross_entropy_diagnostics([truth[i] for i in selected], probabilities, CATEGORY,
                [weights[truth[i]] for i in selected], task_id='A02', comparison_key=old_request['job']['loss_comparison_key'], split_scope=role)
            vectors[role] = dense
            del frame, lexical, matrix, probabilities
        retrieval_binary_pin(root, inputs['cache']['path'], inputs['cache']['sha256'])
        del embeddings
        control = dict(metrics=control_metrics, losses=task_loss_gap(losses['training'], losses['inner']),
            saved_inner_prediction_parity=True, new_LR_fits=0, feature_fit_calls=0,
            model_sha256=inputs['input_sha256'][model_name], features_sha256=inputs['input_sha256'][feature_name],
            historical_pre_save_evidence_created=False)
        durable_record(scratch / 'control-reload.json', control)
        identity = dict(run=request['run'], job=job['id'], fold=fold, authorization_sha256=request['authorization_sha256'],
                        request_sha256=request_sha, fit_kind='nonparametric_reference_bank')
        result = retrieval_fit_payload(scratch, identity, vectors, ids, truth, groups, native, general, control, counter)
    print(json.dumps(dict(kind='result', token=token, payload=result), allow_nan=False), flush=True)


def retrieval_watch_progress(path, stop, job):
    position = 0
    while not stop.wait(.5):
        if not path.exists():
            continue
        try:
            with path.open('r', encoding='utf-8') as stream:
                stream.seek(position)
                while True:
                    before = stream.tell()
                    line = stream.readline()
                    if not line.endswith('\n'):
                        position = before
                        break
                    value = json.loads(line)
                    if (value.get('role') in ('training', 'inner')
                            and type(value.get('completed')) is int and type(value.get('total')) is int
                            and 0 <= value['completed'] <= value['total'] <= 33995):
                        print('R7_RETRIEVAL_PROGRESS', job, value['role'], value['completed'], '/', value['total'], flush=True)
                    position = stream.tell()
        except (OSError, ValueError):
            # Diagnostic output never retries or changes the monitored workload.
            continue


def retrieval_run(root, runtime_id, run, authorization_sha):
    import os
    import sys
    import threading
    import uuid
    from src.artifact_bundle import child_environment
    from src.process_monitor import run_worker, MonitorError
    runtime, inputs, grant = retrieval_authority(root, runtime_id, run, authorization_sha)
    folder, _ = stage_paths(root, runtime_id, 'retrieval-runtime')
    base = safe_path(root, 'runs/' + run)
    claim = retrieval_claim_path(root)
    require(not claim.exists() and not base.exists(), 'Retrieval runtime/run already claimed; no retry or resume')
    claim_sha = durable_record(claim, dict(run=run, runtime=runtime_id, authorization_sha256=authorization_sha,
        jobs=runtime['recipe']['jobs'], timestamp=stamp(), automatic_retry=False))
    base.mkdir(parents=True)
    runtime_sha = sha(read(folder, 'manifest.json'))
    durable_record(base / 'run-started.json', dict(run=run, runtime=runtime_id, claim_sha256=claim_sha,
        authorization_sha256=authorization_sha, runtime_manifest_sha256=runtime_sha,
        starting_completed_fits=402, classifier_fit_budget=3, unused_nested_inner_fits=24, timestamp=stamp()))
    results, last_monitor = [], None
    try:
        for number, job in enumerate(runtime['recipe']['jobs'], 1):
            print('FIT', number, '/3', job['id'], 'REFERENCE_BANK_ONLY', flush=True)
            job_base = safe_path(base, 'jobs/' + job['id'])
            request = dict(mode='retrieval_bank_fit', root=str(root), runtime=runtime_id, run=run,
                           job=job, authorization_sha256=authorization_sha)
            request_sha = durable_record(job_base / 'request.json', request)
            durable_record(job_base / 'ticket.json', dict(job=job, request_sha256=request_sha,
                authorization_sha256=authorization_sha, automatic_retry=False, timestamp=stamp()))
            temporary = job_base / 'temp'
            temporary.mkdir()
            environment = child_environment(temporary)
            environment.update(NUMEXPR_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
            token = uuid.uuid4().hex
            code = ('import sys;sys.path.insert(0,sys.argv[1]);'
                    'from src.recovery_research import retrieval_worker;retrieval_worker(*sys.argv[2:])')
            stop = threading.Event()
            watcher = threading.Thread(target=retrieval_watch_progress,
                args=(job_base / 'scratch/progress.jsonl', stop, job['id']), daemon=True)
            watcher.start()
            try:
                result = run_worker([sys.executable, '-B', '-I', '-c', code, str(root),
                    (job_base / 'request.json').relative_to(root).as_posix(), request_sha, token],
                    cwd=temporary, env=environment, token=token, backend='job',
                    timeout=runtime['recipe']['timeout_seconds_per_fold'], rss_limit=runtime['recipe']['rss_limit'])
            finally:
                stop.set()
                watcher.join(timeout=2)
            accounting = retrieval_accounting(root, run)
            returned = next(v['fit_returned'] for v in accounting['jobs'] if v['job'] == job['id'])
            result['monitor'] = training_monitor_evidence(result['monitor'], returned)
            last_monitor = result['monitor']
            durable_record(job_base / 'worker-result.json', result)
            durable_record(base / ('ledger-after-' + job['id'] + '.json'), accounting)
            payload = result['payload']
            bound = inputs['folds'][job['fold']]
            require(returned and payload['identity']['run'] == run and payload['identity']['job'] == job['id']
                    and payload['identity']['request_sha256'] == request_sha
                    and payload['identity']['authorization_sha256'] == authorization_sha
                    and payload['status'] == 'completed' and payload['completed_fits'] == 1
                    and payload['blocked_fit_attempts'] == 0 and not payload['warnings']
                    and result['monitor']['cleanup_verified_for_observed_processes'] is True,
                    'Returned bank fit preserved; worker/diagnostic/monitor review required, no automatic retry')
            require(payload['bank_metadata']['fit_ids_sha256'] == bound['fit_ids_sha256']
                    and payload['bank_metadata']['fit_rows'] == bound['train_rows']
                    and payload['bank_metadata']['dimensions'] == 768
                    and payload['metrics']['training']['n'] == bound['train_rows']
                    and payload['metrics']['inner']['n'] == bound['inner_rows']
                    and payload['control']['model_sha256'] == bound['model_sha256']
                    and payload['control']['features_sha256'] == bound['features_sha256']
                    and payload['control']['saved_inner_prediction_parity'] is True
                    and payload['classifier_objects_loaded'] == 2 and payload['feature_objects_loaded'] == 1,
                    'Returned bank/control differs from approved data binding')
            results.append(payload)
            losses = payload['control']['losses']
            print('R7_RETRIEVAL_FOLD_COMPLETE', job['fold'],
                'train_macro', payload['metrics']['training']['macro'], 'inner_macro', payload['metrics']['inner']['macro'],
                'macro_gap', payload['macro_gap'], 'fused_CE', None,
                'A02_train_CE', losses['training']['natural_CE_without_L2'],
                'A02_inner_CE', losses['inner']['natural_CE_without_L2'],
                'A02_train_weighted_CE', losses['training']['weighted_CE_without_L2'],
                'A02_inner_weighted_CE', losses['inner']['weighted_CE_without_L2'],
                'A02_CE_gap', losses['natural_CE_gap'],
                'A02_weighted_CE_gap', losses['weighted_CE_gap'], flush=True)
        accounting = retrieval_accounting(root, run)
        require(accounting['new_completed_fits'] == 3 and accounting['unresolved_attempts'] == 0, 'Three returned bank fits required')
        gate = retrieval_screening_gate([dict(fold=v['identity']['fold'], baseline=v['control']['metrics']['inner'],
                                               retrieval=v['metrics']['inner']) for v in results])
        policy = dict(URGENCY_REVIEW_POLICY, new_fits=3, completed_fits=405,
                      model_objects_loaded=6, research_fit_budget_authorized=True)
        report = dict(format='endava-r7-retrieval-execution/1.0.0', stage='9.7.R7.2.RETRIEVAL',
            status='completed_inner_screening_not_acceptance', run=run, runtime=runtime_id,
            runtime_manifest_sha256=runtime_sha, input_manifest_sha256=RETRIEVAL_INPUT_PARENT_SHA,
            authorization_sha256=authorization_sha, accounting=accounting, policy=policy, acceptance_targets=TARGETS,
            folds=results, proposed_gate=gate, independent_acceptance=False, outer_followup_authorized=False,
            Urgency_training_authorized=False, train_inner_cuts_overlap=True, pooled_independent_OOF_allowed=False,
            feature_objects_loaded=3, new_fitted_classifier_objects=3,
            model_objects_loaded_definition='three original A02 models plus three fresh bank reloads; feature graphs counted separately',
            historical_F0_resource_enforcement_verified=False, validation_read=False, final_test_read=False)
        durable_record(base / 'report.json', report)
        names = ['run-started.json', 'report.json']
        for job in runtime['recipe']['jobs']:
            prefix = 'jobs/' + job['id'] + '/'
            names.extend(prefix + n for n in ('request.json', 'ticket.json', 'worker-result.json'))
            names.extend(prefix + 'scratch/' + n for n in ('fit-started.json', 'fit-returned.json', 'control-reload.json',
                'pre-save-probe.json', 'bank.npz', 'serialization.json', 'predictions-training.csv',
                'predictions-inner.csv', 'progress.jsonl', 'result.json'))
            names.append('ledger-after-' + job['id'] + '.json')
        files = {name: urgency_file_hash(safe_path(base, name), maximum=512 * 1024**2) for name in names}
        manifest_sha = durable_record(base / 'manifest.json', dict(format=report['format'], run=run, runtime=runtime_id,
            runtime_manifest_sha256=runtime_sha, input_manifest_sha256=RETRIEVAL_INPUT_PARENT_SHA,
            authorization_sha256=authorization_sha, files=files))
        durable_record(folder.parent / 'retrieval-run-receipt.json', dict(run=run, runtime=runtime_id,
            manifest_sha256=manifest_sha, authorization_sha256=authorization_sha))
        return dict(run=run, manifest_sha256=manifest_sha, accounting=accounting, proposed_gate=gate,
                    validation_read=False, final_test_read=False)
    except BaseException as exc:
        try:
            accounting = retrieval_accounting(root, run)
        except Exception as ledger_error:
            accounting = dict(completed_fits=None, requires_receipt_reconciliation=True, error=str(ledger_error))
        if isinstance(exc, MonitorError):
            row = next((v for v in accounting.get('jobs', []) if v['job'] == job['id']), {})
            last_monitor = training_monitor_evidence(exc.report, row.get('fit_returned', False))
        durable_record(base / 'failure.json', dict(error=str(exc), accounting=accounting, monitor=last_monitor,
            automatic_retry=False, preserve_claim=True, timestamp=stamp()))
        raise


def verify_retrieval_run(root, runtime_id, run):
    runtime, inputs = verify_retrieval_runtime(root, runtime_id)
    folder, _ = stage_paths(root, runtime_id, 'retrieval-runtime')
    receipt = decode(read(folder.parent, 'retrieval-run-receipt.json'))
    require(receipt['run'] == run and receipt['runtime'] == runtime_id, 'Retrieval execution receipt identity mismatch')
    base = safe_path(root, 'runs/' + run)
    manifest = decode(read(base, 'manifest.json', receipt['manifest_sha256']))
    runtime_sha = sha(read(folder, 'manifest.json'))
    require(manifest['run'] == run and manifest['runtime'] == runtime_id and manifest['runtime_manifest_sha256'] == runtime_sha
            and manifest['authorization_sha256'] == receipt['authorization_sha256']
            and manifest['input_manifest_sha256'] == RETRIEVAL_INPUT_PARENT_SHA, 'Retrieval manifest ancestry drift')
    grant = decode(read(folder.parent, 'retrieval-authorization.json', receipt['authorization_sha256']))
    retrieval_grant_contract(grant, runtime, run, runtime_sha)
    started = decode(read(base, 'run-started.json'))
    claim_path = retrieval_claim_path(root)
    claim = decode(read(claim_path.parent, claim_path.name, started['claim_sha256']))
    require(claim['run'] == started['run'] == run and claim['runtime'] == started['runtime'] == runtime_id
            and claim['authorization_sha256'] == started['authorization_sha256'] == receipt['authorization_sha256']
            and claim['jobs'] == runtime['recipe']['jobs'] and started['runtime_manifest_sha256'] == runtime_sha,
            'Retrieval claim/start/grant linkage mismatch')
    expected = {'run-started.json', 'report.json'}
    for job in runtime['recipe']['jobs']:
        prefix = 'jobs/' + job['id'] + '/'
        expected.update(prefix + n for n in ('request.json', 'ticket.json', 'worker-result.json'))
        expected.update(prefix + 'scratch/' + n for n in ('fit-started.json', 'fit-returned.json', 'control-reload.json',
            'pre-save-probe.json', 'bank.npz', 'serialization.json', 'predictions-training.csv',
            'predictions-inner.csv', 'progress.jsonl', 'result.json'))
        expected.add('ledger-after-' + job['id'] + '.json')
    require(set(manifest['files']) == expected, 'Unexpected/missing retrieval result artifact')
    for name, pin in manifest['files'].items():
        require(urgency_file_hash(safe_path(base, name), maximum=512 * 1024**2) == pin, 'Retrieval result bytes changed: ' + name)
    report = decode(read(base, 'report.json'))
    require(report['accounting'] == retrieval_accounting(root, run) and report['accounting']['completed_fits'] == 405
            and report['policy'] == dict(URGENCY_REVIEW_POLICY, new_fits=3, completed_fits=405,
                                         model_objects_loaded=6, research_fit_budget_authorized=True)
            and report['independent_acceptance'] is report['outer_followup_authorized'] is report['Urgency_training_authorized'] is False,
            'Retrieval final accounting or acceptance scope drift')
    gate = retrieval_screening_gate([dict(fold=v['identity']['fold'], baseline=v['control']['metrics']['inner'],
                                          retrieval=v['metrics']['inner']) for v in report['folds']])
    require(same_audit_values(gate, report['proposed_gate']), 'Retrieval screening report changed')
    for value in report['folds']:
        prefix = 'jobs/' + value['identity']['job'] + '/scratch/'
        job = next((v for v in runtime['recipe']['jobs'] if v['id'] == value['identity']['job']), None)
        require(job is not None and job['fold'] == value['identity']['fold'], 'Invalid result job/fold identity')
        worker = decode(read(base, 'jobs/' + job['id'] + '/worker-result.json'))
        request_path = 'jobs/' + job['id'] + '/request.json'
        bound = inputs['folds'][job['fold']]
        require(same_audit_values(worker['payload'], value) and value['identity']['run'] == run
                and value['identity']['authorization_sha256'] == receipt['authorization_sha256']
                and value['identity']['request_sha256'] == manifest['files'][request_path]
                and value['bank_metadata']['fit_ids_sha256'] == bound['fit_ids_sha256']
                and value['new_LR_fits'] == value['new_feature_fits'] == value['optimizer_steps'] == value['encoder_forwards'] == 0
                and worker['monitor']['cleanup_verified_for_observed_processes'] is True,
                'Retrieval worker/control/scope evidence drift')
        require(value['bank_sha256'] == manifest['files'][prefix + 'bank.npz']
                and value['serialization_sha256'] == manifest['files'][prefix + 'serialization.json'],
                'Retrieval bank/serialization linkage mismatch')
    return dict(run=run, manifest_sha256=receipt['manifest_sha256'], verified_files=len(expected),
        completed_fits=405, new_fits_this_invocation=0, unused_nested_inner_fits=24,
        verification_scope='sealed_result_bytes_and_metadata_no_original_train_cache_model_loading_or_inference',
        validation_read=False, final_test_read=False)


CATEGORY_MIX_IDS = ('R6-A02', 'R4-EC02', 'R2-EC01')
CATEGORY_MIX_RUNS = {
    'R6-A02': 'runs/p097r6asym-20261127T140238Z-2f5743fb',
    'R4-EC02': 'runs/p097r4-20261127T082851Z-71d5ebd9',
    'R2-EC01': 'runs/p097r2-20261127T054620Z-d2ccfaa6'}
CATEGORY_MIX_PARENT = 'p097r7k-20261129-category-v1'
CATEGORY_MIX_PARENT_SHA = '50f8ce3e1eeeb8f383a036a444117e95bf738643c7a53b0d13ded137f38eff11'
CATEGORY_MIX_CLAIM = 'artifacts/praktikum09/endava-r7/category-c03-fixed-mix-claim.json'


def category_mix_recipe():
    return dict(version='r7-c03-fixed-equal-mix/1.0.0', candidate='R7-C03-EQUAL-MIX3',
        candidates=list(CATEGORY_MIX_IDS), weights=[1 / 3] * 3, classes=list(CATEGORY),
        ties='keep R6-A02 prediction if maximal, else first canonical Category label',
        score_semantics='mean_raw_probability_not_calibrated', calibration=False,
        row_alignment='exact complete frozen train order; original unsupported labels preserved',
        scope='outer_adaptive_train_OOF_not_independent_acceptance',
        weight_search=False, threshold_search=False, new_fits=0, new_feature_fits=0,
        encoder_forwards=0, model_objects_loaded=0, nested_reserve_consumed=0)


def category_mix_parent(root):
    prefix = 'runs/' + CATEGORY_MIX_PARENT + '/'
    raw = read(root, prefix + 'manifest.json', CATEGORY_MIX_PARENT_SHA)
    manifest = decode(raw)
    report_raw = read(root, prefix + 'report.json', manifest['files']['report.json'])
    report = decode(report_raw)
    accounting = report['accounting']
    require(manifest['run'] == report['run'] == CATEGORY_MIX_PARENT
            and accounting['completed_fits'] == 405 and accounting['new_completed_fits'] == 3
            and accounting['unresolved_attempts'] == 0 and accounting['unused_nested_inner_fits'] == 24
            and report['validation_read'] is report['final_test_read'] is False,
            'Category mix parent accounting/scope drift')
    return dict(run=CATEGORY_MIX_PARENT, manifest_sha256=CATEGORY_MIX_PARENT_SHA,
        completed_fits=405, scope='sealed_aggregate_links_not_bank_or_fit_receipt_reverification'), {
        prefix + 'manifest.json': sha(raw), prefix + 'report.json': sha(report_raw)}


def category_mix_provenance(meta, cid):
    require(cid in CATEGORY_MIX_IDS, 'Unlisted Category mix candidate')
    require(meta.get('validation_read') is False and meta.get('final_test_read') is False
            and meta.get('deployable') is False, 'Historical model used a closed split')
    if cid == 'R2-EC01':
        train_pin = meta['provenance']['legacy']['train_sha256']['endava-native-v1']
        fold_pin = meta['fold_hashes']['endava-native-v1']
        source_name = 'src/ml/research_r2.py'
        source_pin = meta['provenance']['source_sha256'][source_name]
    else:
        train_pin, fold_pin = meta['train_sha256'], meta['fold_sha256']
        source_name = 'src/ml/research_r6_asymmetric_run.py' if cid == 'R6-A02' else 'src/ml/research_r4.py'
        source_pin = meta['source_sha256'][source_name]
    require(train_pin == FROZEN[TRAIN] and fold_pin == FROZEN[FOLDS], 'Historical train/fold ancestry mismatch')
    require(isinstance(source_pin, str) and re.fullmatch('[0-9a-f]{64}', source_pin), 'Invalid Category training source pin')
    return dict(train_sha256=train_pin, fold_sha256=fold_pin, source=dict(name=source_name, sha256=source_pin))


def category_mix_training_contract(meta, cid, weights, truth, native):
    provenance = category_mix_provenance(meta, cid)
    require(len(weights) == 3 and {v['fold'] for v in weights} == {0, 1, 2}, 'Historical training weight folds missing')
    scopes = []
    for row in sorted(weights, key=lambda v: v['fold']):
        fold = row['fold']
        ids = [i for i in truth if truth[i] in CATEGORY and native[i] != fold]
        labels = [truth[i] for i in ids]
        counts = Counter(labels)
        require(set(counts) == set(CATEGORY), 'Historical training class coverage missing')
        raw = {c: (len(ids) / (10 * counts[c])) ** .75 for c in counts}
        normalizer = math.fsum(raw[c] * counts[c] for c in counts) / len(ids)
        base = {c: raw[c] / normalizer for c in counts}
        if cid == 'R6-A02':
            require(row['support'] == dict(counts) and same_audit_values(row['base'], base)
                    and same_audit_values(row['adjusted'], a02_weight_map(labels)), 'A02 training-only weight ancestry mismatch')
        else:
            require(same_audit_values(row['weights'], base), 'Historical training-only weight ancestry mismatch')
        scopes.append(dict(fold=fold, train_rows=len(ids), fit_ids_sha256=ids_sha(ids),
                           class_support=dict(counts), weights_derived_only_from_outer_train=True))
    return dict(provenance, training_scopes=scopes,
        verification='pinned_metadata_training_weight_and_source_linkage_not_complete_fit_receipt_replay')


def category_mix_read_scores(raw, truth, native):
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''))
    headers = reader.fieldnames
    require(headers and len(headers) == len(set(headers)), 'Duplicate/missing Category score columns')
    columns = [v for v in headers if v.startswith('score_') and v != 'score_semantics']
    classes = [v[6:] for v in columns]
    require(set(headers) == {'id', 'fold', 'predicted', 'confidence', 'score_semantics', *columns}
            and len(classes) == 10 and set(classes) == set(CATEGORY), 'Category mix score schema/class coverage mismatch')
    scores, predicted, semantics = {}, {}, Counter()
    for row in reader:
        require(None not in row and all(v is not None for v in row.values()), 'Malformed Category score row')
        i = row['id']
        require(i in truth and i not in scores and row['fold'] == str(native[i]), 'Category score ID/fold mismatch')
        require(row['score_semantics'] in ('raw_probability', 'raw_probability_not_calibrated'),
                'Category mix accepts explicit raw probabilities only, not margins/logits')
        values = [float(row[c]) for c in columns]
        require(all(math.isfinite(v) and 0 <= v <= 1 for v in values)
                and abs(math.fsum(values) - 1.) <= 1e-6, 'Invalid Category probability vector')
        label = classes[max(range(10), key=values.__getitem__)]
        require(row['predicted'] == label and math.isfinite(float(row['confidence']))
                and abs(float(row['confidence']) - max(values)) <= 1e-12, 'Historical Category argmax/confidence mismatch')
        scores[i] = [values[classes.index(c)] for c in CATEGORY]
        predicted[i] = label
        semantics[row['score_semantics']] += 1
    require(list(scores) == list(truth), 'Category scores must cover complete frozen train in original order')
    return dict(scores=scores, predicted=predicted, raw_semantics_counts=dict(semantics),
                class_order=classes, all_rows_sha256=ids_sha(list(scores)))


def category_mix_probabilities(documents, ids):
    require(set(documents) == set(CATEGORY_MIX_IDS) and ids and len(set(ids)) == len(ids), 'Fixed three-model mix required')
    require(all(list(documents[c]['scores']) == ids and list(documents[c]['predicted']) == ids
                for c in CATEGORY_MIX_IDS), 'Category mix score row alignment changed')
    mixed, predicted = {}, {}
    for i in ids:
        values = [documents[c]['scores'][i] for c in CATEGORY_MIX_IDS]
        require(all(len(v) == 10 and all(type(x) in (int, float) and math.isfinite(x) and 0 <= x <= 1 for x in v)
                    and abs(math.fsum(v) - 1.) <= 1e-6 for v in values), 'Invalid aligned mix probabilities')
        mean = [math.fsum(v[j] for v in values) / 3 for j in range(10)]
        anchor = documents['R6-A02']['predicted'][i]
        require(anchor in CATEGORY, 'Invalid anchor prediction')
        best = max(range(10), key=mean.__getitem__)
        predicted[i] = anchor if mean[CATEGORY.index(anchor)] == mean[best] else CATEGORY[best]
        mixed[i] = mean
    return mixed, predicted


def category_mix_metrics(cm):
    require(len(cm) == 10 and all(len(row) == 10 and all(type(x) is int and x >= 0 for x in row) for row in cm),
            'Invalid Category confusion matrix')
    n = sum(map(sum, cm))
    require(n > 0, 'Empty Category mix evaluation scope')
    per = []
    for j, label in enumerate(CATEGORY):
        tp, support = cm[j][j], sum(cm[j])
        fp, fn = sum(row[j] for row in cm) - tp, support - tp
        tn = n - tp - fp - fn
        per.append(dict(label=label, support=support, tp=tp, fp=fp, fn=fn, tn=tn,
            precision=tp / (tp + fp) if tp + fp else 0., recall=tp / support if support else 0.,
            f1=2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.,
            false_positive_rate=fp / (fp + tn) if fp + tn else 0.))
    return dict(n=n, labels=list(CATEGORY), confusion_matrix=cm, per_class=per,
        macro=math.fsum(v['f1'] for v in per) / 10,
        weighted=math.fsum(v['f1'] * v['support'] for v in per) / n,
        accuracy=sum(cm[j][j] for j in range(10)) / n)


def category_mix_evaluate(truth, native, documents):
    ids = list(truth)
    mixed, predicted = category_mix_probabilities(documents, ids)
    eligible = [i for i in ids if truth[i] in CATEGORY]
    require(eligible and set(native) == set(truth) and set(native.values()) == {0, 1, 2}, 'Category mix native scope mismatch')
    all_predictions = {c: documents[c]['predicted'] for c in CATEGORY_MIX_IDS}
    all_predictions['R7-C03-EQUAL-MIX3'] = predicted
    all_scores = {c: documents[c]['scores'] for c in CATEGORY_MIX_IDS}
    all_scores['R7-C03-EQUAL-MIX3'] = mixed
    weights = {f: a02_weight_map([truth[i] for i in eligible if native[i] != f]) for f in range(3)}
    def metrics(labels, selected):
        cm = [[0] * 10 for _ in CATEGORY]
        for i in selected:
            cm[CATEGORY.index(truth[i])][CATEGORY.index(labels[i])] += 1
        return category_mix_metrics(cm)
    def loss(scores, selected):
        losses = [-math.log(max(scores[i][CATEGORY.index(truth[i])], 1e-15)) for i in selected]
        absolute = [weights[native[i]][truth[i]] for i in selected]
        denominator = math.fsum(absolute)
        return dict(rows=len(selected), natural_CE_without_L2=math.fsum(losses) / len(selected),
            weighted_CE_without_L2=math.fsum(w * v for w, v in zip(absolute, losses, strict=True)) / denominator,
            weighted_denominator=denominator, weights_reference='same outer-training A02 map for all models and mix',
            probability_floor=1e-15, training_CE=None, train_OOF_gap=None, per_epoch_curves=False)
    pooled = {c: dict(metrics=metrics(p, eligible), loss=loss(all_scores[c], eligible)) for c, p in all_predictions.items()}
    folds = []
    for f in range(3):
        selected = [i for i in eligible if native[i] == f]
        require(selected, 'Empty Category outer fold')
        baseline, labels = all_predictions['R6-A02'], predicted
        before = metrics(baseline, selected)
        after = metrics(labels, selected)
        folds.append(dict(fold=f, baseline=before, mixed=after,
            paired=dict(changed=sum(baseline[i] != labels[i] for i in selected),
                rescued=sum(baseline[i] != truth[i] and labels[i] == truth[i] for i in selected),
                harmed=sum(baseline[i] == truth[i] and labels[i] != truth[i] for i in selected)),
            complementarity=dict(baseline_wrong_other_correct=sum(baseline[i] != truth[i] and
                any(documents[c]['predicted'][i] == truth[i] for c in CATEGORY_MIX_IDS[1:]) for i in selected),
                all_three_wrong=sum(all(documents[c]['predicted'][i] != truth[i] for c in CATEGORY_MIX_IDS) for i in selected),
                label_aware_descriptive_counts_not_a_deployable_oracle=True)))
    gate = category_mix_gate(folds)
    minimum = pooled['R7-C03-EQUAL-MIX3']['metrics']['macro'] >= TARGETS['category_macro']
    return dict(pooled=pooled, folds=folds, gate=gate, category_minimum_observed=minimum,
        supports_next_budget_review=minimum and gate['passes_proposed_screening_gate'],
        unsupported_category=dict(rows=len(ids) - len(eligible), counts=dict(Counter(truth[i] for i in ids if truth[i] not in CATEGORY))),
        historical_OOF_adaptive=True, independent_acceptance=False, overfit_absence_proven=False,
        training_metrics_available=False, train_OOF_gap=None, urgency_training_authorized=False,
        nested_authorized=False), mixed, predicted


def category_mix_gate(folds):
    adapted = [dict(fold=v['fold'], primary_policy='P3_both', automatically_choose_best_ablation=False,
        policies={'P0_A02': dict(metrics=v['baseline']), 'P3_both': dict(metrics=v['mixed'])}) for v in folds]
    gate = specialist_screening_gate(adapted)
    gate.update(primary_policy='R7-C03-EQUAL-MIX3', score_scope='outer_adaptive_train_OOF_not_inner_screening')
    return gate


def category_mix_specs():
    return {
        'R6-A02': dict(task='EC', anchor='R4-EC04', factors={'1': 4., '3': 4.},
            r4_spec=dict(encoder='S02', id='R4-EC04', model='M00', multiplier=1., norm='N00',
                         reg='R02', representation='J02', sparse_anchor='R2-EC01', task='EC', weight='W03')),
        'R4-EC02': dict(encoder='S01', model='M00', multiplier=1., norm='N00', reg='R02',
                       representation='J02', sparse_anchor='R2-EC01', task='EC', weight='W03'),
        'R2-EC01': dict(feature='01', model='M00', norm='N00', reg='R02', task='EC', weight='W03')}


def category_mix_history(root, config):
    pins, history = {}, {}
    for cid in CATEGORY_MIX_IDS:
        run = CATEGORY_MIX_RUNS[cid]
        descriptors = [v for v in config['sources'] if v['run'] == run]
        require(len(descriptors) == 1, 'Category mix historical run outside the pinned configuration')
        pin = descriptors[0]['manifest_sha256']
        manifest_raw = read(root, run + '/manifest.json', pin)
        manifest = decode(manifest_raw)
        require(manifest['status'] == 'completed' and manifest['deployable'] is False, 'Incomplete historical Category run')
        pins[run + '/manifest.json'] = pin
        members = {}
        prefix = 'candidates/' + cid + '/'
        for name in ('metadata.json', prefix + 'candidate.json', prefix + 'fold_metrics.json', prefix + 'weights.json'):
            raw = read(root, run + '/' + name, manifest['files'][name])
            pins[run + '/' + name] = sha(raw)
            members[name] = decode(raw)
        candidate = members[prefix + 'candidate.json']
        require(candidate['id'] == cid and candidate['run'] == run and candidate['status'] == 'completed'
                and candidate['attempted_fits'] == 3 and candidate['spec'] == category_mix_specs()[cid]
                and re.fullmatch('[0-9a-f]{64}', candidate['fingerprint'])
                and candidate['metrics']['labels'] == CATEGORY, 'Historical Category candidate identity/spec drift')
        prediction_name = run + '/' + prefix + 'predictions.csv'
        require(prediction_name.endswith('/predictions.csv') and prefix + 'predictions.csv' in manifest['files'],
                'Historical Category score file missing')
        history[cid] = dict(run=run, manifest_sha256=pin, candidate=candidate, metadata=members['metadata.json'],
            fold_metrics=members[prefix + 'fold_metrics.json'], weights=members[prefix + 'weights.json'],
            prediction_path=prediction_name, prediction_sha256=manifest['files'][prefix + 'predictions.csv'])
    registry = config['registry']
    raw = read(root, registry['path'], registry['sha256'])
    pins[registry['path']] = sha(raw)
    entries = decode(raw)
    require(not any(v.get('id') == 'R7-C03-EQUAL-MIX3' for v in entries), 'Fixed Category mix already present in the historical registry')
    for cid in CATEGORY_MIX_IDS[1:]:
        matches = [v for v in entries if v['id'] == cid]
        require(len(matches) == 1 and all(matches[0][k] == history[cid]['candidate'][k]
                for k in ('id', 'run', 'spec', 'fingerprint', 'status', 'metrics')), 'Historical Category registry linkage mismatch')
    return history, pins


def category_mix_run(root, execution):
    require(identifier(execution).startswith('endava-r7-category-mix-'), 'Fresh Category mix execution ID required')
    folder, receipt = stage_paths(root, execution, 'category-mix')
    attempt = folder.parent / 'category-mix-attempt.json'
    claim = safe_path(root, CATEGORY_MIX_CLAIM)
    require(not folder.exists() and not receipt.exists() and not attempt.exists() and not claim.exists(),
            'Category mix already claimed; preserve evidence, no overwrite or automatic retry')
    recipe = category_mix_recipe()
    identity = dict(execution=execution, recipe_sha256=sha(encode(recipe)), timestamp=stamp(), automatic_retry=False)
    claim_sha = durable_record(claim, identity)
    attempt_sha = durable_record(attempt, dict(identity, claim_sha256=claim_sha,
                                               policy=research_stage_policy('category-mix')))
    try:
        config, _ = configuration(root)
        parent, pins = category_mix_parent(root)
        pins.update({CONFIG: CONFIG_SHA, CATEGORY_MIX_CLAIM: claim_sha,
                     attempt.relative_to(root).as_posix(): attempt_sha})
        history, historical_pins = category_mix_history(root, config)
        pins.update(historical_pins)
        rows, assignments, frozen = frozen_rows(root)
        groups = validate_rows(rows, assignments)
        pins.update(frozen)
        truth = {v['id']: v['category'] for v in rows}
        native = {v['id']: int(v['fold']) for v in assignments}
        snapshots, evidence, documents, descriptors = {}, {}, {}, {}
        for name in MEASUREMENT_SOURCES:
            path, pin = snapshot_source(root, name)
            snapshots[name] = dict(path=path, sha256=pin)
            pins[path] = pin
        for cid, item in history.items():
            ancestry = category_mix_training_contract(item['metadata'], cid, item['weights'], truth, native)
            source = ancestry['source']
            raw = archived_source(root, source['name'], source['sha256'])
            path = 'artifacts/praktikum09/source-snapshots/' + source['sha256'] + '/' + source['name']
            destination = safe_path(root, path)
            if destination.exists():
                read(root, path, source['sha256'])
            else:
                write_new(destination, raw)
            pins[path] = source['sha256']
            evidence[cid] = dict(path=path, sha256=source['sha256'])
            name = item['prediction_path']
            score_path = safe_path(root, name)
            require(score_path.is_file() and score_path.stat().st_nlink == 1 and score_path.stat().st_size <= 64 * 1024**2,
                    'Missing/oversized/hardlinked Category scores')
            raw = score_path.read_bytes()
            require(sha(raw) == item['prediction_sha256'], 'Historical Category score fingerprint mismatch')
            documents[cid] = category_mix_read_scores(raw, truth, native)
            pins[name] = sha(raw)
            descriptors[cid] = dict(run=item['run'], manifest_sha256=item['manifest_sha256'],
                prediction_path=name, prediction_sha256=sha(raw), candidate_fingerprint=item['candidate']['fingerprint'],
                ancestry=ancestry, class_order=documents[cid]['class_order'], raw_semantics_counts=documents[cid]['raw_semantics_counts'])
            print('R7_CATEGORY_MIX_INPUT_VERIFIED', cid, 'NO_FIT', flush=True)
        result, scores, predicted = category_mix_evaluate(truth, native, documents)
        for cid, item in history.items():
            expected, actual = item['candidate']['metrics'], result['pooled'][cid]['metrics']
            require(actual['n'] == expected['n'] and actual['confusion_matrix'] == expected['confusion_matrix']
                    and same_audit_values(actual['macro'], expected['macro']), 'Historical Category pooled metric replay mismatch')
            folds = item['fold_metrics']
            require(len(folds) == 3 and {v['fold'] for v in folds} == {0, 1, 2}, 'Historical Category evaluation folds missing')
            for value in folds:
                selected = [i for i in truth if truth[i] in CATEGORY and native[i] == value['fold']]
                replay = full_category_diagnostics([truth[i] for i in selected], [documents[cid]['predicted'][i] for i in selected])
                require(replay['confusion_matrix'] == value['confusion_matrix'] and same_audit_values(replay['macro'], value['macro']),
                        'Historical Category fold metric replay mismatch')
        output = io.StringIO(newline='')
        writer = csv.writer(output, lineterminator='\n')
        writer.writerow(['id', 'native_fold', 'native_truth', 'category_evaluated', 'baseline', 'mixed', 'score_semantics',
                         *('score_' + c for c in CATEGORY)])
        for i in truth:
            writer.writerow([i, native[i], truth[i], int(truth[i] in CATEGORY), documents['R6-A02']['predicted'][i],
                             predicted[i], recipe['score_semantics'], *scores[i]])
        prediction_path = (folder.parent / 'category-mix-predictions.csv').relative_to(root).as_posix()
        prediction_raw = output.getvalue().encode('utf-8')
        write_new(safe_path(root, prediction_path), prediction_raw)
        pins[prediction_path] = sha(prediction_raw)
        for name, entry in snapshots.items():
            read(root, name, entry['sha256'])
        report = dict(stage='9.7.R7.2.C03', status='fixed_score_mix_completed_no_policy_change',
            policy=research_stage_policy('category-mix'), acceptance_targets=TARGETS,
            recipe=recipe, parent=parent, historical_inputs=descriptors, source_snapshots=snapshots,
            historical_source_snapshots=evidence, inputs_sha256=dict(pins),
            prediction_output=dict(path=prediction_path, sha256=sha(prediction_raw), local_only=True, rows=len(rows)),
            result=result, rows=len(rows), category_rows=sum(v in CATEGORY for v in truth.values()), frozen_groups=len(groups),
            original_labels_groups_folds_unchanged=True, historical_source_code_executed=False,
            original_train_read=True, saved_prediction_artifacts_read=True, model_or_embedding_bytes_read=False,
            new_model_inference=False, threshold_search=False, statistical_estimators_fitted=0,
            allocated_fits=0, training_ready=False, novelty_scope='fixed recipe claim and pinned historical registry; no exhaustive equivalence proof',
            independent_acceptance=False, urgency_training_authorized=False, nested_authorized=False)
        summary = write_stage(root, execution, 'category-mix', report, pins)
        summary.update(category_macro_F1=result['pooled']['R7-C03-EQUAL-MIX3']['metrics']['macro'],
            anchor_macro_F1=result['pooled']['R6-A02']['metrics']['macro'],
            category_minimum_observed=result['category_minimum_observed'], gate=result['gate'],
            rare_classes=[v for v in result['pooled']['R7-C03-EQUAL-MIX3']['metrics']['per_class'] if v['label'] in ('1', '3', '12')],
            folds=[dict(fold=v['fold'], anchor_macro=v['baseline']['macro'], mixed_macro=v['mixed']['macro'], paired=v['paired'])
                   for v in result['folds']],
            loss=result['pooled']['R7-C03-EQUAL-MIX3']['loss'],
            supports_next_budget_review=result['supports_next_budget_review'],
            urgency_training_authorized=False, nested_authorized=False)
        return summary
    except BaseException as exc:
        durable_record(folder.parent / 'category-mix-failure.json', dict(identity, error=str(exc),
            policy=research_stage_policy('category-mix'), preserve_claim=True, automatic_retry=False))
        raise


def verify_category_mix(root, execution):
    manifest, report = verify_stage(root, execution, 'category-mix')
    require(report['recipe'] == category_mix_recipe() and report['inputs_sha256'] == manifest['input_sha256']
            and report['allocated_fits'] == report['statistical_estimators_fitted'] == 0
            and all(report[n] is False for n in ('training_ready', 'model_or_embedding_bytes_read', 'new_model_inference',
                'historical_source_code_executed', 'threshold_search', 'independent_acceptance', 'urgency_training_authorized', 'nested_authorized')),
            'Category mix recipe, budget or authorization drift')
    config, _ = configuration(root)
    parent, expected = category_mix_parent(root)
    require(report['parent'] == parent, 'Category mix parent linkage drift')
    expected.update({CONFIG: CONFIG_SHA, **FROZEN})
    folder, _ = stage_paths(root, execution, 'category-mix')
    attempt = folder.parent / 'category-mix-attempt.json'
    raw = read(root, CATEGORY_MIX_CLAIM)
    claim = decode(raw)
    require(claim['execution'] == execution and claim['recipe_sha256'] == sha(encode(report['recipe'])), 'Category mix claim mismatch')
    expected[CATEGORY_MIX_CLAIM] = sha(raw)
    attempt_raw = read(attempt.parent, attempt.name)
    require(decode(attempt_raw) == dict(claim, claim_sha256=sha(raw), policy=research_stage_policy('category-mix')),
            'Category mix attempt/claim mismatch')
    expected[attempt.relative_to(root).as_posix()] = sha(attempt_raw)
    history, historical_pins = category_mix_history(root, config)
    expected.update(historical_pins)
    require(set(report['historical_inputs']) == set(report['historical_source_snapshots']) == set(CATEGORY_MIX_IDS)
            and set(report['source_snapshots']) == set(MEASUREMENT_SOURCES), 'Category mix source closure mismatch')
    for cid, item in history.items():
        descriptor = report['historical_inputs'][cid]
        ancestry = category_mix_provenance(item['metadata'], cid)
        recorded = descriptor['ancestry']
        source = report['historical_source_snapshots'][cid]
        require(descriptor['run'] == item['run'] and descriptor['manifest_sha256'] == item['manifest_sha256']
                and descriptor['prediction_path'] == item['prediction_path']
                and descriptor['prediction_sha256'] == item['prediction_sha256']
                and descriptor['candidate_fingerprint'] == item['candidate']['fingerprint']
                and all(recorded[k] == value for k, value in ancestry.items())
                and source['sha256'] == ancestry['source']['sha256']
                and source['path'] == 'artifacts/praktikum09/source-snapshots/' + source['sha256'] + '/' + ancestry['source']['name']
                and len(descriptor['class_order']) == 10 and set(descriptor['class_order']) == set(CATEGORY)
                and sum(descriptor['raw_semantics_counts'].values()) == report['rows'],
                'Category mix historical score pin/ancestry drift')
        expected[item['prediction_path']] = item['prediction_sha256']
    for name, entry in report['source_snapshots'].items():
        require(entry['path'] == 'artifacts/praktikum09/source-snapshots/' + entry['sha256'] + '/' + name,
                'Category mix implementation source allowlist mismatch')
    for entry in [*report['source_snapshots'].values(), *report['historical_source_snapshots'].values()]:
        require(entry['path'].startswith('artifacts/praktikum09/source-snapshots/' + entry['sha256'] + '/'),
                'Category mix snapshot path/pin mismatch')
        read(root, entry['path'], entry['sha256'])
        expected[entry['path']] = entry['sha256']
    output = report['prediction_output']
    require(output['path'] == (folder.parent / 'category-mix-predictions.csv').relative_to(root).as_posix()
            and output['local_only'] is True and output['rows'] == report['rows'], 'Category mix private output linkage mismatch')
    require(urgency_file_hash(safe_path(root, output['path']), maximum=64 * 1024**2) == output['sha256'],
            'Category mix private output bytes changed')
    expected[output['path']] = output['sha256']
    require(expected == manifest['input_sha256'], 'Category mix verification input allowlist mismatch')
    result = report['result']
    require(report['rows'] == config['frozen_train_rows'] and report['frozen_groups'] == config['frozen_groups']
            and report['category_rows'] + result['unsupported_category']['rows'] == report['rows']
            and sum(result['unsupported_category']['counts'].values()) == result['unsupported_category']['rows'],
            'Category mix complete/eligible/unsupported coverage mismatch')
    require(same_audit_values(category_mix_gate(result['folds']), result['gate'])
            and result['category_minimum_observed'] == (result['pooled']['R7-C03-EQUAL-MIX3']['metrics']['macro'] >= TARGETS['category_macro'])
            and result['supports_next_budget_review'] == (result['category_minimum_observed'] and result['gate']['passes_proposed_screening_gate'])
            and result['independent_acceptance'] is result['urgency_training_authorized'] is result['nested_authorized'] is False,
            'Category mix gate/minimum/permission drift')
    for cid in (*CATEGORY_MIX_IDS, 'R7-C03-EQUAL-MIX3'):
        metric = result['pooled'][cid]['metrics']
        require(metric['n'] == report['category_rows'] and same_audit_values(category_mix_metrics(metric['confusion_matrix']), metric),
                'Category mix metric/matrix mismatch')
        if cid in history:
            require(metric['confusion_matrix'] == history[cid]['candidate']['metrics']['confusion_matrix']
                    and same_audit_values(metric['macro'], history[cid]['candidate']['metrics']['macro']),
                    'Category mix historical pooled metrics changed')
    for key, cid in (('baseline', 'R6-A02'), ('mixed', 'R7-C03-EQUAL-MIX3')):
        matrices = [v[key]['confusion_matrix'] for v in result['folds']]
        for fold in result['folds']:
            require(same_audit_values(category_mix_metrics(fold[key]['confusion_matrix']), fold[key]), 'Category mix fold matrix drift')
        total = [[sum(matrix[i][j] for matrix in matrices) for j in range(10)] for i in range(10)]
        require(total == result['pooled'][cid]['metrics']['confusion_matrix'], 'Category mix pooled/fold scope mismatch')
    return dict(execution=execution, status=report['status'], policy=research_stage_policy('category-mix'),
        manifest_sha256=sha(read(folder, 'manifest.json')), new_fits_this_invocation=0,
        category_macro_F1=result['pooled']['R7-C03-EQUAL-MIX3']['metrics']['macro'],
        supports_next_budget_review=result['supports_next_budget_review'], urgency_training_authorized=False, nested_authorized=False,
        verification_scope='sealed_aggregates_sources_metadata_and_private_output_hash_no_original_train_or_historical_score_replay')


CATEGORY_CONTEXT_PARENT = 'endava-r7-category-mix-v1'
CATEGORY_CONTEXT_PARENT_SHA = '47e0c8ec108594720c596b9fb4c93a5b1262d88d6b7a41b011f51f04cec4361f'


def category_context_recipe():
    return dict(version='r7-u02-category-context/1.0.0', candidate='R7-U02-PREDICTED-CATEGORY',
        crossfit=dict(version='r7-category-context-cf/1.0.0', seed=9074, parts=3,
            ranking='SHA256 encode([version, seed, outer_fold, frozen_group]), lexical group tie-break',
            assignment='sorted group rank modulo3, before Category eligibility; no resampling or seed search'),
        sparse=dict(vectorizer='CountVectorizer', ngram_range=[1, 2], min_df=2, max_features=60000,
            token_pattern=r'(?u)\b\w\w+\b', binary=False, analyzer='word', lowercase=True,
            strip_accents=None, stop_words=None, vocabulary=None, normalization='row L2',
            fields=['subject', 'text'], input='combine_text/N00; each upstream fits its own vocabulary'),
        semantic=dict(cache='S02-J02', dimensions=768, multiplier=1., new_encoder_forwards=0,
                      signed_values_allowed=True, supervised_cache_reuse=False),
        category_classifier=dict(C=3., solver='lbfgs', max_iter=500, tol=.0001, fit_intercept=True,
            class_weight=None, random_state=42, warm_start=False, l1_ratio=0.),
        category_weights='a02_weight_map from own fit labels only; W03 exponent0.75, rare1/3 factors4, mean1',
        urgency_classifier=dict(urgency_measurement_recipe()['classifier']['parameters']),
        context=dict(classes=list(CATEGORY), row_normalization='L2', multiplier=.25,
            scaler_fits=0, probability_semantics='uncalibrated upstream probabilities',
            old_blocks_rescaled=False, global_renormalization=False, true_Category_input=False),
        control='reuse verified own-inner R7-U00-CONTROL model and CSR matrices; no refit',
        proposed_budget=dict(classifier_fits=15, feature_fits=12, encoder_fits=0, calibration_fits=0,
                             encoder_forwards=0, nested_inner_fits=0),
        E2E=dict(metrics=None, Type_gate_fits_included=False, separate_proposed_classifier_fits=3,
                 separate_proposed_feature_fits=3),
        threshold_search=False, acceptance_targets=dict(TARGETS),
        allocated_fits=0, automatic_retry=False, historical_OOF_as_context_allowed=False)


def category_context_block(scores, classes):
    probabilities = probability_rows(scores, classes, CATEGORY)
    result = []
    for row in probabilities:
        norm = math.sqrt(math.fsum(v * v for v in row))
        require(norm > 0, 'Zero Category probability norm')
        result.append([v / norm * .25 for v in row])
    return result


def category_context_category_scope(rows, folds, training, evaluation, outer_fold):
    require(training and evaluation and len(set(training)) == len(training) and len(set(evaluation)) == len(evaluation)
            and not set(training) & set(evaluation), 'Category context train/evaluation membership overlap')
    fit_groups = {folds[i]['group'] for i in training}
    eval_groups = {folds[i]['group'] for i in evaluation}
    require(not fit_groups & eval_groups and all(int(folds[i]['fold']) != outer_fold for i in (*training, *evaluation)),
            'Category context group/outer-fold leakage')
    support = Counter(rows[i]['category'] for i in training)
    missing = sorted(set(CATEGORY) - set(support))
    require(not missing and set(support) == set(CATEGORY),
            f'Category context missing training classes {missing}; stop without resampling')
    labels = [rows[i]['category'] for i in training]
    return dict(training=dict(rows=len(training), groups=len(fit_groups), support=dict(support),
        groups_by_class={c: len({folds[i]['group'] for i in training if rows[i]['category'] == c}) for c in CATEGORY},
        ordered_ids_sha256=ids_sha([rows[i]['id'] for i in training]),
        membership_sha256=sha(encode([[rows[i]['id'], folds[i]['fold'], folds[i]['group'], rows[i]['category']] for i in training]))),
        evaluation=dict(rows=len(evaluation), groups=len(eval_groups),
            ordered_ids_sha256=ids_sha([rows[i]['id'] for i in evaluation]),
            category_eligible_rows=sum(rows[i]['category'] in CATEGORY for i in evaluation),
            Oracle_rows=sum(rows[i]['ticket_type'] == '0' for i in evaluation)),
        sample_weights=a02_weight_map(labels), group_overlap=0, outer_rows_in_scopes=0)


def category_context_scopes(rows, folds):
    validate_rows(rows, folds)
    recipe = category_context_recipe()['crossfit']
    summaries, private = [], []
    for outer in range(3):
        oracle_train, oracle_inner = urgency_partition_indices(rows, folds, outer)
        def old_rank(group):
            return sha(encode([URGENCY_SPLIT_RULE['version'], URGENCY_SPLIT_RULE['seed'], outer, group])), group
        boundary = max(old_rank(folds[i]['group']) for i in oracle_inner)
        eligible = [i for i in range(len(rows)) if int(folds[i]['fold']) != outer]
        all_train = [i for i in eligible if old_rank(folds[i]['group']) > boundary]
        all_inner = [i for i in eligible if old_rank(folds[i]['group']) <= boundary]
        require([i for i in all_train if rows[i]['ticket_type'] == '0'] == oracle_train
                and [i for i in all_inner if rows[i]['ticket_type'] == '0'] == oracle_inner,
                'Category context changed the historical Oracle partition')
        def all_summary(indices):
            support = Counter(rows[i]['ticket_type'] for i in indices)
            require(set(support) == {'0', '1'}, 'Category context all-type scope missing a ticket type')
            return dict(rows=len(indices), groups=len({folds[i]['group'] for i in indices}), type_support=dict(support),
                ordered_ids_sha256=ids_sha([rows[i]['id'] for i in indices]),
                membership_sha256=sha(encode([[rows[i]['id'], folds[i]['fold'], folds[i]['group'],
                    rows[i]['ticket_type'], rows[i]['urgency']] for i in indices])))
        full = dict(outer_fold=outer, training=all_summary(all_train), inner=all_summary(all_inner),
            Oracle_membership_matches_readiness=True, group_overlap=0, outer_rows_in_scopes=0,
            rule='extend the fixed Oracle hash-rank boundary to every outer-train group; no label-based reassignment',
            existing_type_predictions_reused=False, E2E_metrics_measured=False)
        train_groups = {folds[i]['group'] for i in all_train}
        require(not train_groups & {folds[i]['group'] for i in all_inner}, 'Category context all-type group leakage')
        def rank(group):
            return sha(encode([recipe['version'], recipe['seed'], outer, group])), group
        assignment = {group: j % 3 for j, group in enumerate(sorted(train_groups, key=rank))}
        parts, local = [], []
        for part in range(3):
            training = [i for i in all_train if assignment[folds[i]['group']] != part and rows[i]['category'] in CATEGORY]
            evaluation = [i for i in all_train if assignment[folds[i]['group']] == part]
            scope = category_context_category_scope(rows, folds, training, evaluation, outer)
            parts.append(dict(part=part, **scope))
            local.append(dict(training=training, evaluation=evaluation))
        covered = [i for item in local for i in item['evaluation']]
        require(len(set(covered)) == len(covered) == len(all_train) and set(covered) == set(all_train),
                'Category cross-fitting must predict every own training row exactly once')
        full_train = [i for i in all_train if rows[i]['category'] in CATEGORY]
        full_scope = category_context_category_scope(rows, folds, full_train, all_inner, outer)
        oracle = dict(training=urgency_scope_summary(rows, folds, oracle_train),
                      inner=urgency_scope_summary(rows, folds, oracle_inner))
        summaries.append(dict(outer_fold=outer, all_type_scope=full, oracle=oracle,
            assignment_sha256=sha(encode([[g, assignment[g]] for g in sorted(assignment)])),
            crossfit_parts=parts, full_category=full_scope,
            train_probability_rows=len(oracle_train), inner_probability_rows=len(oracle_inner),
            training_rows_predicted_exactly_once=True, real_Category_used_as_feature=False))
        private.append(dict(all_training=all_train, all_inner=all_inner, oracle_training=oracle_train,
                            oracle_inner=oracle_inner, crossfit=local, full_category_training=full_train))
    return summaries, private


def category_context_units(scopes):
    require(len(scopes) == 3 and [v['outer_fold'] for v in scopes] == [0, 1, 2], 'Three ordered context folds required')
    units = []
    recipe_pin = sha(encode(category_context_recipe()))
    for scope in scopes:
        fold = scope['outer_fold']
        for role, part in [*(('CF' + str(v['part']), v) for v in scope['crossfit_parts']), ('FULL', scope['full_category'])]:
            for kind in ('feature', 'classifier'):
                units.append(dict(id=f'U2-f{fold}-{role}-{kind}', fold=fold, kind=kind, task='Category',
                    role=role, fit_ids_sha256=part['training']['ordered_ids_sha256'],
                    evaluation_ids_sha256=part['evaluation']['ordered_ids_sha256'],
                    fit_rows=part['training']['rows'], target_support=part['training']['support'],
                    recipe_sha256=recipe_pin, feature_fit_unit=f'U2-f{fold}-{role}-feature'))
        units.append(dict(id=f'U2-f{fold}-URGENCY-classifier', fold=fold, kind='classifier', task='Urgency',
            role='URGENCY', fit_ids_sha256=scope['oracle']['training']['ordered_ids_sha256'],
            evaluation_ids_sha256=scope['oracle']['inner']['ordered_ids_sha256'],
            fit_rows=scope['oracle']['training']['rows'], target_support=scope['oracle']['training']['support'],
            recipe_sha256=recipe_pin, new_feature_fit=False, historical_control_refit=False))
    require(len(units) == len({v['id'] for v in units}) == 27
            and Counter(v['kind'] for v in units) == {'feature': 12, 'classifier': 15}, 'Context unit budget mismatch')
    return units


def category_context_history(root):
    pins = {CONFIG: CONFIG_SHA}
    configuration(root)
    def sealed(execution, stage, expected):
        folder, _ = stage_paths(root, execution, stage)
        path = (folder / 'manifest.json').relative_to(root).as_posix()
        raw = read(root, path, expected)
        pins[path] = sha(raw)
        manifest = decode(raw)
        name = (folder / 'report.json').relative_to(root).as_posix()
        raw = read(root, name, manifest['files']['report.json'])
        pins[name] = sha(raw)
        return decode(raw)
    previous = sealed(CATEGORY_CONTEXT_PARENT, 'category-mix', CATEGORY_CONTEXT_PARENT_SHA)
    require(previous['policy'] == research_stage_policy('category-context')
            and previous['result']['supports_next_budget_review'] is False,
            'Context research must preserve the completed failed C03 result')
    readiness = sealed(URGENCY_READY_PARENT, 'urgency-readiness', URGENCY_READY_SHA)
    package = sealed(URGENCY_MEASURE_PARENT, 'urgency-measurement', URGENCY_MEASURE_SHA)
    require(readiness['scope_plan']['rule'] == dict(URGENCY_SPLIT_RULE)
            and package['recipe'] == urgency_measurement_recipe()
            and package['jobs'] == urgency_measurement_jobs(readiness), 'Historical context control recipe/scope drift')
    prefix = 'runs/' + URGENCY_REVIEW_RUN + '/'
    raw = read(root, prefix + 'manifest.json', URGENCY_REVIEW_RUN_SHA)
    pins[prefix + 'manifest.json'] = sha(raw)
    manifest = decode(raw)
    raw = read(root, prefix + 'report.json', manifest['files']['report.json'])
    pins[prefix + 'report.json'] = sha(raw)
    old = decode(raw)
    require(old['accounting']['completed_fits'] == 402 and old['accounting']['new_completed_classifier_fits'] == 6
            and old['accounting']['new_completed_feature_fits'] == 3 and old['accounting']['unresolved_attempts'] == 0,
            'Historical Urgency fit accounting drift')
    def metadata(name):
        raw = read(root, prefix + name, manifest['files'][name])
        pins[prefix + name] = sha(raw)
        return decode(raw)
    controls = []
    for fold in range(3):
        feature_name = f'jobs/U-f{fold}-FEATURE/scratch/result.json'
        model_prefix = f'jobs/U-f{fold}-R7-U00-CONTROL/scratch/'
        feature, model = metadata(feature_name), metadata(model_prefix + 'result.json')
        require(feature['unit'] == dict(id=f'U-f{fold}-FEATURE', kind='feature', outer_fold=fold)
                and model['unit']['classifier_job'] == next(v for v in package['jobs'] if v['id'] == f'U-f{fold}-R7-U00-CONTROL')
                and feature['status'] == model['status'] == 'completed' and not feature['warnings'] and not model['warnings'],
                'Historical context control feature/model linkage mismatch')
        binaries = {prefix + f'jobs/U-f{fold}-FEATURE/scratch/{role}-control.npz':
            manifest['files'][f'jobs/U-f{fold}-FEATURE/scratch/{role}-control.npz'] for role in ('training', 'inner')}
        binaries[prefix + model_prefix + 'model.joblib'] = manifest['files'][model_prefix + 'model.joblib']
        require(binaries[prefix + model_prefix + 'model.joblib'] == model['model_sha256'], 'Historical context control model pin mismatch')
        for role in ('training', 'inner'):
            name = prefix + f'jobs/U-f{fold}-FEATURE/scratch/{role}-control.npz'
            require(binaries[name] == feature['artifacts'][role + '-control.npz'], 'Historical context control matrix pin mismatch')
        controls.append(dict(fold=fold, feature=feature, model=model, scores_path=prefix + model_prefix + 'scores.json',
            scores_sha256=manifest['files'][model_prefix + 'scores.json'], binaries=binaries))
    return previous, readiness, package, controls, pins


def category_context_prepare(root, execution):
    require(identifier(execution).startswith('endava-r7-category-context-'), 'Fresh Category context ID required')
    folder, receipt = stage_paths(root, execution, 'category-context')
    attempt = folder.parent / 'category-context-attempt.json'
    require(not folder.exists() and not receipt.exists() and not attempt.exists(), 'Context ID exists; no overwrite or retry')
    identity = dict(execution=execution, recipe_sha256=sha(encode(category_context_recipe())),
                    policy=research_stage_policy('category-context'), timestamp=stamp(), automatic_retry=False)
    attempt_sha = durable_record(attempt, identity)
    try:
        previous, readiness, package, controls, pins = category_context_history(root)
        rows, folds, frozen = frozen_rows(root)
        pins.update(frozen)
        summaries, private = category_context_scopes(rows, folds)
        require([v['all_type_scope'] for v in summaries] == package['all_type_scopes'], 'Context all-type scopes differ from the historical plan')
        for summary, local, old in zip(summaries, private, controls, strict=True):
            fold = summary['outer_fold']
            old_oracle = readiness['scope_plan']['folds'][fold]
            require(all(summary['oracle'][role] == old_oracle[role] for role in ('training', 'inner')),
                    'Context Oracle scope differs from historical control')
            scores = decode(read(root, old['scores_path'], old['scores_sha256']))
            pins[old['scores_path']] = old['scores_sha256']
            for role, key in (('training', 'oracle_training'), ('inner', 'oracle_inner')):
                indices = local[key]
                values = scores[role]
                require(values['classes'] == list(URGENCY_LABELS)
                        and values['ids'] == [rows[i]['id'] for i in indices]
                        and values['truth'] == [rows[i]['urgency'] for i in indices]
                        and values['native_folds'] == [folds[i]['fold'] for i in indices]
                        and old['feature']['matrices'][role]['ordered_ids_sha256'] == ids_sha(values['ids'])
                        and len(probability_rows(values['scores'], values['classes'], list(URGENCY_LABELS))) == len(indices),
                        'Historical context control scores/matrix membership mismatch')
            for name, pin in old['binaries'].items():
                require(urgency_file_hash(safe_path(root, name)) == pin, 'Historical context control binary fingerprint mismatch')
                pins[name] = pin
            print('R7_CATEGORY_CONTEXT_FOLD', fold, 'CATEGORY_TRAIN_SUPPORT_OK', 'CF_PARTS', 3, 'NO_FIT', flush=True)
        cache = urgency_cache_check(root, package, rows)
        pins.update({cache['array_path']: cache['array_sha256'], cache['ids_path']: cache['ids_sha256']})
        pins[attempt.relative_to(root).as_posix()] = attempt_sha
        snapshots = {}
        for name in URGENCY_EXECUTION_SOURCES:
            path, pin = snapshot_source(root, name)
            snapshots[name] = dict(path=path, sha256=pin)
            pins[path] = pin
        units = category_context_units(summaries)
        report = dict(stage='9.7.R7.3.U02.PREP', status='crossfit_scopes_and_control_inputs_prepared_not_authorized',
            policy=research_stage_policy('category-context'), acceptance_targets=TARGETS,
            recipe=category_context_recipe(), parent=CATEGORY_CONTEXT_PARENT, parent_manifest_sha256=CATEGORY_CONTEXT_PARENT_SHA,
            previous_C03_gate_rewritten=False, new_user_requested_research_continuation=True,
            C03_does_not_automatically_authorize_U02=True, scopes=summaries, units=units, cache_check=cache,
            controls=[dict(fold=v['fold'], binaries=v['binaries'], score_path=v['scores_path'], score_sha256=v['scores_sha256'],
                matrices=v['feature']['matrices'], model_sha256=v['model']['model_sha256']) for v in controls],
            source_snapshots=snapshots, inputs_sha256=dict(pins), train_data_read=True, saved_control_scores_read=True,
            binary_bytes_hashed=True, model_objects_loaded=0, numeric_matrix_or_embedding_values_revalidated=False,
            fresh_control_prediction_parity_verified=False, full_historical_fit_equivalence_reconciled=False,
            allocated_fits=0, training_ready=False, training_runner_implemented=False,
            proposed_classifier_fits=15, proposed_feature_fits=12, proposed_nested_inner_fits=0,
            new_fit_permissions_created=False, true_Category_or_Type_runtime_features=False,
            global_historical_OOF_as_upstream_features=False, inner_E2E_ready=False,
            raw_IDs_or_text_exported=False, runtime_platform=feature_environment(root),
            pending=['Monitored worker, durable operation ledger, full control restoration/parity and synthetic execution contracts.',
                'Separate exact15 classifier +12 feature grant; reserved nested24 remains separate.',
                'Own-inner E2E Type gates and outer/nested/freeze/validation remain separately closed.'])
        result = write_stage(root, execution, 'category-context', report, pins)
        result.update(proposed_classifier_fits=15, proposed_feature_fits=12, allocated_fits=0,
                      training_ready=False, inner_E2E_ready=False, training_runner_implemented=False)
        return result
    except BaseException as exc:
        durable_record(folder.parent / 'category-context-failure.json', dict(identity, error=str(exc),
            preserve_attempt=True, automatic_retry=False))
        raise


def verify_category_context(root, execution):
    manifest, report = verify_stage(root, execution, 'category-context')
    require(report['recipe'] == category_context_recipe() and report['inputs_sha256'] == manifest['input_sha256']
            and report['units'] == category_context_units(report['scopes'])
            and report['parent'] == CATEGORY_CONTEXT_PARENT and report['parent_manifest_sha256'] == CATEGORY_CONTEXT_PARENT_SHA
            and report['proposed_classifier_fits'] == 15 and report['proposed_feature_fits'] == 12
            and report['proposed_nested_inner_fits'] == report['allocated_fits'] == report['model_objects_loaded'] == 0
            and all(report[k] is False for k in ('training_ready', 'training_runner_implemented', 'new_fit_permissions_created',
                'fresh_control_prediction_parity_verified', 'numeric_matrix_or_embedding_values_revalidated',
                'full_historical_fit_equivalence_reconciled',
                'true_Category_or_Type_runtime_features', 'global_historical_OOF_as_upstream_features', 'inner_E2E_ready',
                'previous_C03_gate_rewritten')), 'Context preparation cannot claim training readiness, inference or new permission')
    _, readiness, package, controls, expected = category_context_history(root)
    require([v['all_type_scope'] for v in report['scopes']] == package['all_type_scopes'], 'Context historical all-type scope drift')
    expected.update(FROZEN)
    for scope, old in zip(report['scopes'], controls, strict=True):
        fold = scope['outer_fold']
        require(all(scope['oracle'][role] == readiness['scope_plan']['folds'][fold][role] for role in ('training', 'inner'))
                and scope['training_rows_predicted_exactly_once'] is True
                and scope['real_Category_used_as_feature'] is False
                and len(scope['crossfit_parts']) == 3 and {v['part'] for v in scope['crossfit_parts']} == {0, 1, 2},
                'Context Oracle/CF scope metadata mismatch')
        for part in [*scope['crossfit_parts'], scope['full_category']]:
            require(part['group_overlap'] == part['outer_rows_in_scopes'] == 0
                    and set(part['training']['support']) == set(CATEGORY)
                    and all(type(v) is int and v > 0 for v in part['training']['support'].values())
                    and sum(part['training']['support'].values()) == part['training']['rows']
                    and same_audit_values(part['sample_weights'], a02_weight_map([c for c in CATEGORY
                        for _ in range(part['training']['support'][c])])), 'Context class support/weights/leakage drift')
        require(sum(v['evaluation']['rows'] for v in scope['crossfit_parts']) == scope['all_type_scope']['training']['rows']
                and sum(v['evaluation']['Oracle_rows'] for v in scope['crossfit_parts']) == scope['oracle']['training']['rows']
                and all(v['training']['rows'] + v['evaluation']['category_eligible_rows'] == scope['full_category']['training']['rows']
                        for v in scope['crossfit_parts']), 'Context cross-fit coverage drift')
        expected[old['scores_path']] = old['scores_sha256']
        expected.update(old['binaries'])
    require(report['controls'] == [dict(fold=v['fold'], binaries=v['binaries'], score_path=v['scores_path'],
        score_sha256=v['scores_sha256'], matrices=v['feature']['matrices'], model_sha256=v['model']['model_sha256']) for v in controls],
        'Context historical control references changed')
    cache = report['cache_check']
    require(cache['shape'] == [readiness['scope_plan']['frozen_rows'], 768] and cache['dtype'] == 'float32'
            and cache['bytes_verified'] is cache['row_order_matches_frozen_train'] is True
            and cache['numeric_values_revalidated'] is False
            and cache['model_objects_loaded'] == cache['encoder_forwards'] == 0, 'Context cache verification scope drift')
    for name, pin in ((cache['array_path'], cache['array_sha256']), (cache['ids_path'], cache['ids_sha256'])):
        require(name in (URGENCY_CACHE_RUN + '/S02-J02.npy', URGENCY_CACHE_RUN + '/ids.json')
                and pin == package['evidence']['S02']['cache_array_sha256' if name.endswith('.npy') else 'cache_ids_sha256'],
                'Context frozen cache pin drift')
        expected[name] = pin
    folder, _ = stage_paths(root, execution, 'category-context')
    attempt = folder.parent / 'category-context-attempt.json'
    raw = read(attempt.parent, attempt.name)
    value = decode(raw)
    require(value['execution'] == execution and value['recipe_sha256'] == sha(encode(report['recipe']))
            and value['policy'] == research_stage_policy('category-context'), 'Context attempt/source contract drift')
    expected[attempt.relative_to(root).as_posix()] = sha(raw)
    require(set(report['source_snapshots']) == set(URGENCY_EXECUTION_SOURCES), 'Context source closure mismatch')
    for name, item in report['source_snapshots'].items():
        require(item['path'] == 'artifacts/praktikum09/source-snapshots/' + item['sha256'] + '/' + name, 'Context source snapshot pin mismatch')
        read(root, item['path'], item['sha256'])
        expected[item['path']] = item['sha256']
    require(expected == manifest['input_sha256'], 'Context verification input allowlist mismatch')
    return dict(execution=execution, status=report['status'], policy=research_stage_policy('category-context'),
        proposed_classifier_fits=15, proposed_feature_fits=12, allocated_fits=0, training_ready=False,
        training_runner_implemented=False, original_train_reads_this_invocation=0,
        model_objects_loaded_this_invocation=0, live_binary_cache_or_score_files_rechecked=False,
        verification_scope='sealed_scope_plan_sources_and_historical_metadata_only_no_original_train_cache_models_or_scores')


U02_PARENT = 'endava-r7-category-context-v1'
U02_PARENT_SHA = '20e1fcdb35fa03c0ebe7ae0716f7dd4b3786159b254c4d700ca552557b24fab1'
U02_CONFIRMATION = 'TRAIN_CATEGORY_CONTEXT_15_CLASSIFIER_12_FEATURE_FITS_ONLY'


def u02_execution_recipe():
    return dict(version='r7-u02-execution/1.0.0', scientific_recipe=category_context_recipe(),
        operations_per_process=1, workers=27, backend='job', timeout_seconds_per_operation=180.,
        rss_limit=2 * 1024**3, threads=1, starting_completed_fits=405,
        classifier_fits=15, feature_fits=12, nested_inner_fits=0, unused_nested_inner_fits=24,
        control_probe_processes=3, classifier_objects_loaded_during_preflight=3,
        classifier_objects_loaded_during_run=18, feature_objects_loaded_during_run=12,
        resource_scope='actual worker/process tree; historical F0 enforcement remains unverified',
        serialization_scope='new pre-save probes and fresh reloads only; no retroactive historical pre-save claim',
        automatic_retry=False, calibration_fits=0, encoder_forwards=0,
        validation_read=False, final_test_read=False, inner_E2E_ready=False)


def u02_parent(root):
    verify_category_context(root, U02_PARENT)
    folder, _ = stage_paths(root, U02_PARENT, 'category-context')
    manifest, report = verify_stage(root, U02_PARENT, 'category-context')
    require(sha(read(folder, 'manifest.json')) == U02_PARENT_SHA, 'U02 prepared parent fingerprint mismatch')
    return report, manifest


def u02_preserved_definitions(raw):
    exceptions = {'stage_paths', 'research_stage_policy', 'verify_stage', 'add_cli', 'dispatch'}
    return {node.name: sha(ast.dump(node, include_attributes=False).encode())
            for node in ast.parse(raw.decode('utf-8-sig')).body
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name not in exceptions}


def u02_source_contract(root, prepared, sources):
    require(set(sources) == set(URGENCY_EXECUTION_SOURCES), 'U02 source closure mismatch')
    old = prepared['source_snapshots']['src/recovery_research.py']
    previous = u02_preserved_definitions(read(root, old['path'], old['sha256']))
    current = sources['src/recovery_research.py']
    actual = u02_preserved_definitions(read(root, current['path'], current['sha256']))
    require(all(actual.get(name) == pin for name, pin in previous.items()), 'U02 changed a sealed historical definition')
    for name in ('src/process_monitor.py', 'src/artifact_bundle.py', 'scripts/project.py', 'src/__init__.py', 'src/text.py'):
        require(sources[name]['sha256'] == prepared['source_snapshots'][name]['sha256'], 'U02 protected runtime source drift')
    return previous


def u02_binary(root, name, pin):
    path = safe_path(root, name)
    require(path.is_file() and path.stat().st_nlink == 1 and path.stat().st_size <= 512 * 1024**2,
            'U02 binary outside size/link contract')
    with path.open('rb') as stream:
        raw = stream.read(512 * 1024**2 + 1)
    require(len(raw) <= 512 * 1024**2 and sha(raw) == pin, 'U02 binary fingerprint mismatch before loading')
    return raw


def u02_score_document(document, rows, folds, indices, task):
    labels = CATEGORY if task == 'Category' else list(URGENCY_LABELS)
    key = 'category' if task == 'Category' else 'urgency'
    require(document['ids'] == [rows[i]['id'] for i in indices]
            and document['truth'] == [rows[i][key] for i in indices]
            and document['native_folds'] == [folds[i]['fold'] for i in indices], 'U02 score membership/order mismatch')
    scores = probability_rows(document['scores'], document['classes'], labels)
    require(len(scores) == len(indices), 'U02 score row count mismatch')
    return scores


def u02_join_crossfit(rows, folds, local, documents):
    require(len(documents) == 3, 'U02 requires exactly three CF documents')
    by_id = {}
    for part, document in zip(local['crossfit'], documents, strict=True):
        require(document['fit_ids_sha256'] == ids_sha([rows[i]['id'] for i in part['training']]),
                'U02 crossfit training ancestry mismatch')
        scores = u02_score_document(document['evaluation'], rows, folds, part['evaluation'], 'Category')
        for i, score in zip(part['evaluation'], scores, strict=True):
            require(rows[i]['id'] not in by_id, 'U02 duplicate CF prediction')
            by_id[rows[i]['id']] = score
    require(set(by_id) == {rows[i]['id'] for i in local['all_training']}, 'U02 incomplete CF coverage')
    return [by_id[rows[i]['id']] for i in local['oracle_training']]


def u02_fusion(control, probabilities):
    import numpy as np
    from scipy.sparse import csr_matrix, hstack
    require(control.shape[0] == len(probabilities) and 768 < control.shape[1] <= 60768,
            'U02 control matrix dimensions changed')
    prefix = csr_feature_fingerprint(control)
    block = np.asarray(category_context_block(probabilities, CATEGORY), dtype=np.float64)
    fused = hstack((control, csr_matrix(block)), format='csr', dtype=np.float64)
    require(fused.shape == (control.shape[0], control.shape[1] + 10)
            and csr_feature_fingerprint(fused[:, :control.shape[1]]) == prefix,
            'U02 fusion modified the historical control block')
    return fused


def u02_diagnostics(truth, scores, support, key, role):
    # Reuse the sealed numeric kernel, then identify this new task explicitly.
    value = urgency_score_diagnostics(truth, scores, support, task_id=URGENCY_CANDIDATES[0],
                                      comparison_key=key, split_scope=role)
    value['loss']['task_id'] = category_context_recipe()['candidate']
    return value


def u02_screening(folds):
    require(len(folds) == 3 and [v['fold'] for v in folds] == [0, 1, 2], 'U02 ordered matched folds required')
    adapted = {}
    for value in folds:
        for alias, metrics in zip(URGENCY_CANDIDATES, (value['control']['inner_metrics'], value['inner_metrics']), strict=True):
            adapted[f'U-f{value["fold"]}-{alias}'] = dict(payload=dict(inner_metrics=metrics))
    result = urgency_research_screening(adapted)
    result.update(candidate=category_context_recipe()['candidate'], historical_context_candidate_reused=False,
        acceptance_targets=dict(TARGETS), E2E_metrics=None, independent_acceptance=False)
    return result


def u02_unit_path(root, run, unit):
    require(re.fullmatch(r'p097r7u02-[A-Za-z0-9-]{1,60}', run) is not None, 'Fresh U02 run ID required')
    require(re.fullmatch(r'U2-f[012]-(?:CF[012]|FULL)-(?:feature|classifier)|U2-f[012]-URGENCY-classifier', unit) is not None,
            'U02 operation ID outside allowlist')
    return safe_path(root, 'runs/' + run + '/jobs/' + unit)


def u02_accounting(root, run, units):
    require(len(units) == 27 and Counter(v['kind'] for v in units) == {'feature': 12, 'classifier': 15},
            'U02 ledger requires the exact27 planned operations')
    records = []
    for unit in units:
        base = u02_unit_path(root, run, unit['id']) / 'scratch'
        started, returned = [(base / name).exists() for name in ('operation-started.json', 'operation-returned.json')]
        require(not returned or started, 'U02 returned operation without a start receipt')
        for name, present in (('operation-started.json', started), ('operation-returned.json', returned)):
            if present:
                value = decode(read(base, name))
                require(value['identity']['run'] == run and value['identity']['unit'] == unit['id']
                        and value['kind'] == unit['kind'], 'U02 operation receipt identity mismatch')
                if name == 'operation-returned.json':
                    require(value['status'] == 'fit_returned' and value['completed_operation_units'] == 1,
                            'U02 invalid fit-return receipt')
        records.append(dict(unit=unit['id'], kind=unit['kind'], started=started, returned=returned,
                            unresolved=started and not returned))
    classifiers = sum(v['returned'] for v in records if v['kind'] == 'classifier')
    features = sum(v['returned'] for v in records if v['kind'] == 'feature')
    return dict(starting_completed_fits=405, new_completed_classifier_fits=classifiers, completed_fits=405 + classifiers,
        new_completed_feature_fits=features, fit_attempts_started=sum(v['started'] for v in records),
        unresolved_attempts=sum(v['unresolved'] for v in records), units=records,
        unused_nested_inner_fits=24, automatic_retry=False, claim_may_be_deleted=False)


def u02_monitor_evidence(monitor, operation):
    value = dict(monitor)
    generic = value.pop('real_training_executed', None)
    value.update(generic_monitor_default_training_field=generic,
        real_training_executed=(None if operation['unresolved'] else operation['returned'])
            if operation['kind'] == 'classifier' else False,
        feature_fit_executed=(None if operation['unresolved'] else operation['returned'])
            if operation['kind'] == 'feature' else False,
        completed_operation_confirmed=operation['returned'], unresolved_work_possible=operation['unresolved'],
        historical_F0_enforcement_verified=False)
    return value


def u02_launch(root, request_path, request_sha, recipe):
    import sys
    import uuid
    from src.artifact_bundle import child_environment
    from src.process_monitor import run_worker
    temporary = request_path.parent / 'temp'
    temporary.mkdir()
    env = child_environment(temporary)
    env.update(NUMEXPR_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
    token = uuid.uuid4().hex
    code = ('import sys;sys.path.insert(0,sys.argv[1]);'
            'from src.recovery_research import u02_worker;u02_worker(*sys.argv[2:])')
    return run_worker([sys.executable, '-B', '-I', '-c', code, str(root), request_path.relative_to(root).as_posix(),
        request_sha, token], cwd=temporary, env=env, token=token, backend=recipe['backend'],
        timeout=recipe['timeout_seconds_per_operation'], rss_limit=recipe['rss_limit'])


def u02_runtime_prepare(root, execution, parent):
    require(parent == U02_PARENT and identifier(execution).startswith('endava-r7-category-context-runtime-'),
            'U02 runtime parent/ID mismatch')
    prepared, _ = u02_parent(root)
    folder, _ = stage_paths(root, execution, 'category-context-runtime')
    attempt_path = folder.parent / 'category-context-runtime-attempt.json'
    claim = stage_paths(root, parent, 'category-context')[0].parent / 'u02-control-probe-claim.json'
    require(not folder.exists() and not attempt_path.exists() and not claim.exists(), 'U02 probe already claimed; no automatic retry')
    environment = feature_environment(root)
    sources = {}
    for name in URGENCY_EXECUTION_SOURCES:
        path, pin = snapshot_source(root, name)
        sources[name] = dict(path=path, sha256=pin)
    kernels = u02_source_contract(root, prepared, sources)
    attempt_sha = durable_record(attempt_path, dict(execution=execution, parent=parent, parent_manifest_sha256=U02_PARENT_SHA,
        recipe=u02_execution_recipe(), source_snapshots=sources, environment=environment, timestamp=stamp()))
    durable_record(claim, dict(execution=execution, attempt_sha256=attempt_sha, automatic_retry=False, timestamp=stamp()))
    pins = {CONFIG: CONFIG_SHA, attempt_path.relative_to(root).as_posix(): attempt_sha}
    pins.update({v['path']: v['sha256'] for v in sources.values()})
    parent_folder, _ = stage_paths(root, parent, 'category-context')
    pins[(parent_folder / 'manifest.json').relative_to(root).as_posix()] = U02_PARENT_SHA
    probes = []
    try:
        for fold in range(3):
            probe = folder.parent / 'control-probes' / ('f' + str(fold))
            request = dict(mode='u02-control-probe', runtime=execution, root=str(root), fold=fold,
                           attempt_sha256=attempt_sha, source_sha256={n: v['sha256'] for n, v in sources.items()})
            request_sha = durable_record(probe / 'request.json', request)
            result = u02_launch(root, probe / 'request.json', request_sha, u02_execution_recipe())
            payload = result['payload']
            require(payload['fold'] == fold and payload['fresh_control_prediction_parity'] is True
                    and payload['model_sha256'] == prepared['controls'][fold]['model_sha256']
                    and payload['matrix_fingerprints'] == {role: prepared['controls'][fold]['matrices'][role]['control_sha256']
                                                           for role in ('training', 'inner')}
                    and payload['training_metrics']['n'] == prepared['scopes'][fold]['oracle']['training']['rows']
                    and payload['inner_metrics']['n'] == prepared['scopes'][fold]['oracle']['inner']['rows']
                    and payload['model_objects_loaded'] == 1 and payload['new_fits'] == payload['blocked_fit_attempts'] == 0
                    and result['monitor']['cleanup_verified_for_observed_processes'] is True,
                    'U02 zero-fit control probe failed')
            result['monitor'].update(real_training_executed=False, historical_F0_enforcement_verified=False)
            durable_record(probe / 'worker-result.json', result)
            for name in ('request.json', 'worker-result.json', 'scratch/result.json'):
                path = probe / name
                pins[path.relative_to(root).as_posix()] = urgency_file_hash(path)
            probes.append(payload)
            print('R7_U02_CONTROL_RELOAD_PARITY', fold, 'OK_NO_FIT', flush=True)
        report = dict(stage='9.7.R7.3.U02.RUNTIME', status='control_reload_verified_runtime_not_authorized',
            policy=research_stage_policy('category-context-runtime'), acceptance_targets=TARGETS,
            execution=execution, parent=parent, parent_manifest_sha256=U02_PARENT_SHA,
            recipe=u02_execution_recipe(), units=prepared['units'], source_snapshots=sources,
            preserved_definition_sha256=kernels, environment=environment, control_probes=probes,
            input_sha256=dict(pins), model_objects_loaded=3, fresh_control_prediction_parity_verified=True,
            full_historical_fit_equivalence_reconciled=False, training_runner_implemented=True,
            allocated_fits=0, training_ready=False, inner_E2E_ready=False,
            new_fit_permissions_created=False, new_training_resource_feasibility_verified=False,
            proposed_classifier_fits=15, proposed_feature_fits=12, proposed_nested_inner_fits=0)
        result = write_stage(root, execution, 'category-context-runtime', report, pins)
        result.update(training_runner_implemented=True, training_ready=False, allocated_fits=0,
                      proposed_classifier_fits=15, proposed_feature_fits=12)
        return result
    except BaseException as exc:
        from src.process_monitor import MonitorError
        durable_record(folder.parent / 'category-context-runtime-failure.json', dict(error=str(exc),
            monitor=exc.report if isinstance(exc, MonitorError) else None,
            completed_control_probes=len(probes), new_fits=0, preserve_claim=True, automatic_retry=False))
        raise


def u02_runtime_verify(root, execution):
    prepared, _ = u02_parent(root)
    manifest, report = verify_stage(root, execution, 'category-context-runtime')
    require(report['execution'] == execution and report['parent'] == U02_PARENT
            and report['parent_manifest_sha256'] == U02_PARENT_SHA and report['recipe'] == u02_execution_recipe()
            and report['units'] == prepared['units'] and report['input_sha256'] == manifest['input_sha256']
            and report['allocated_fits'] == 0 and report['training_ready'] is report['inner_E2E_ready'] is False
            and report['training_runner_implemented'] is report['fresh_control_prediction_parity_verified'] is True
            and report['model_objects_loaded'] == 3 and report['new_fit_permissions_created'] is False
            and report['full_historical_fit_equivalence_reconciled'] is report['new_training_resource_feasibility_verified'] is False
            and report['proposed_classifier_fits'] == 15 and report['proposed_feature_fits'] == 12
            and report['proposed_nested_inner_fits'] == 0,
            'U02 runtime policy/recipe drift')
    require(report['preserved_definition_sha256'] == u02_source_contract(root, prepared, report['source_snapshots']),
            'U02 historical source seal mismatch')
    folder, _ = stage_paths(root, execution, 'category-context-runtime')
    expected = {CONFIG: CONFIG_SHA}
    parent_folder, _ = stage_paths(root, U02_PARENT, 'category-context')
    expected[(parent_folder / 'manifest.json').relative_to(root).as_posix()] = U02_PARENT_SHA
    for name, item in report['source_snapshots'].items():
        require(item['path'] == 'artifacts/praktikum09/source-snapshots/' + item['sha256'] + '/' + name,
                'U02 runtime source snapshot path mismatch')
        read(root, item['path'], item['sha256'])
        expected[item['path']] = item['sha256']
    attempt = folder.parent / 'category-context-runtime-attempt.json'
    raw = read(attempt.parent, attempt.name)
    value = decode(raw)
    require(value['execution'] == execution and value['source_snapshots'] == report['source_snapshots']
            and value['recipe'] == report['recipe'] and value['environment'] == report['environment'], 'U02 attempt/source mismatch')
    expected[attempt.relative_to(root).as_posix()] = sha(raw)
    require(len(report['control_probes']) == 3, 'U02 three control probes required')
    for fold, payload in enumerate(report['control_probes']):
        probe = folder.parent / 'control-probes' / ('f' + str(fold))
        for name in ('request.json', 'worker-result.json', 'scratch/result.json'):
            path = probe / name
            relative = path.relative_to(root).as_posix()
            expected[relative] = manifest['input_sha256'][relative]
            read(root, relative, expected[relative])
        result = decode(read(probe, 'worker-result.json'))
        require(payload == result['payload'] == decode(read(probe, 'scratch/result.json'))
                and payload['fold'] == fold and payload['fresh_control_prediction_parity'] is True
                and payload['model_sha256'] == prepared['controls'][fold]['model_sha256']
                and payload['matrix_fingerprints'] == {role: prepared['controls'][fold]['matrices'][role]['control_sha256']
                                                       for role in ('training', 'inner')}
                and payload['model_objects_loaded'] == 1 and payload['new_fits'] == payload['blocked_fit_attempts'] == 0
                and result['monitor']['cleanup_verified_for_observed_processes'] is True,
                'U02 sealed control parity/monitor evidence mismatch')
    require(expected == manifest['input_sha256'], 'U02 runtime verification input allowlist mismatch')
    return report, prepared


def u02_grant_contract(grant, runtime, run, runtime_sha):
    require(grant == dict(format='r7-u02-grant/1.0.0', confirmation=U02_CONFIRMATION,
        runtime=runtime['execution'], run=run, runtime_manifest_sha256=runtime_sha,
        prepared_manifest_sha256=U02_PARENT_SHA, execution_recipe=runtime['recipe'],
        source_sha256={n: v['sha256'] for n, v in runtime['source_snapshots'].items()},
        units=runtime['units'], acceptance_targets=TARGETS, budget=dict(classifier_fits=15, feature_fits=12,
        encoder_fits=0, calibration_fits=0, nested_inner_fits=0, encoder_forwards=0),
        starting_completed_fits=405, unused_nested_inner_fits=24,
        validation_read=False, final_test_read=False, formal_freeze_authorized=False,
        deployment_authorized=False, Type_gate_fits_authorized=False, outer_refits_authorized=False,
        automatic_retry=False), 'U02 exact grant, sources, targets or budget mismatch')


def u02_claim_path(root):
    return stage_paths(root, U02_PARENT, 'category-context')[0].parent / 'u02-training-claim.json'


def u02_authorize(root, runtime_id, run, confirmation):
    require(confirmation == U02_CONFIRMATION, 'U02 exact15 classifier +12 feature confirmation required')
    u02_unit_path(root, run, 'U2-f0-CF0-feature')
    runtime, _ = u02_runtime_verify(root, runtime_id)
    require(not u02_claim_path(root).exists() and not safe_path(root, 'runs/' + run).exists(), 'U02 already claimed; no retry')
    folder, _ = stage_paths(root, runtime_id, 'category-context-runtime')
    grant = dict(format='r7-u02-grant/1.0.0', confirmation=confirmation, runtime=runtime_id, run=run,
        runtime_manifest_sha256=sha(read(folder, 'manifest.json')), prepared_manifest_sha256=U02_PARENT_SHA,
        execution_recipe=runtime['recipe'], source_sha256={n: v['sha256'] for n, v in runtime['source_snapshots'].items()},
        units=runtime['units'], acceptance_targets=TARGETS, budget=dict(classifier_fits=15, feature_fits=12,
        encoder_fits=0, calibration_fits=0, nested_inner_fits=0, encoder_forwards=0),
        starting_completed_fits=405, unused_nested_inner_fits=24, validation_read=False, final_test_read=False,
        formal_freeze_authorized=False, deployment_authorized=False, Type_gate_fits_authorized=False,
        outer_refits_authorized=False, automatic_retry=False)
    u02_grant_contract(grant, runtime, run, grant['runtime_manifest_sha256'])
    # One shared grant for this prepared scope, independent of runtime/run names.
    path = u02_claim_path(root).with_name('u02-authorization.json')
    grant_sha = durable_record(path, grant)
    return dict(runtime=runtime_id, run=run, authorization_sha256=grant_sha,
                classifier_fit_budget=15, feature_fit_budget=12, new_fits=0)


def u02_authority(root, runtime_id, run, authorization_sha):
    require(isinstance(authorization_sha, str) and re.fullmatch('[0-9a-f]{64}', authorization_sha) is not None,
            'U02 missing authorization SHA; no original inputs or models may be read')
    u02_unit_path(root, run, 'U2-f0-CF0-feature')
    runtime, prepared = u02_runtime_verify(root, runtime_id)
    folder, _ = stage_paths(root, runtime_id, 'category-context-runtime')
    path = u02_claim_path(root).with_name('u02-authorization.json')
    grant = decode(read(path.parent, path.name, authorization_sha))
    u02_grant_contract(grant, runtime, run, sha(read(folder, 'manifest.json')))
    require(feature_environment(root) == runtime['environment'], 'U02 execution environment changed')
    for name, item in runtime['source_snapshots'].items():
        read(root, name, item['sha256'])
    return runtime, prepared, grant


def u02_write_blob(path, raw):
    import os
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return sha(raw)


def u02_load_control(root, prepared, fold, rows, folds, local):
    bound = prepared['controls'][fold]
    raw = {name: u02_binary(root, name, pin) for name, pin in bound['binaries'].items()}
    score = decode(read(root, bound['score_path'], bound['score_sha256']))
    model_path = next(name for name in raw if name.endswith('/model.joblib'))
    result_path = model_path.rsplit('/', 1)[0] + '/result.json'
    metadata = decode(read(root, result_path, prepared['inputs_sha256'][result_path]))
    require(metadata['model_sha256'] == bound['model_sha256'] and metadata['status'] == 'completed'
            and not metadata['warnings'], 'U02 historical control metadata mismatch')
    for role, key in (('training', 'oracle_training'), ('inner', 'oracle_inner')):
        u02_score_document(score[role], rows, folds, local[key], 'Urgency')
    return dict(bound=bound, raw=raw, scores=score, metadata=metadata, model_path=model_path)


def u02_restore_control(value, rows, local, np, joblib, load_npz, classifier):
    from src.artifact_bundle import verified_deserialize
    bound, raw = value['bound'], value['raw']
    model = verified_deserialize(raw[value['model_path']], bound['model_sha256'], joblib.load)
    require(type(model) is classifier and model.classes_.tolist() == list(URGENCY_LABELS)
            and all(model.get_params()[name] == expected for name, expected in category_context_recipe()['urgency_classifier'].items()),
            'U02 loaded control class/order/parameter drift')
    matrices, diagnostics = {}, {}
    expected = value['metadata']
    support = dict(Counter(rows[i]['urgency'] for i in local['oracle_training']))
    for role, key in (('training', 'oracle_training'), ('inner', 'oracle_inner')):
        name = value['model_path'].split('/jobs/')[0] + f'/jobs/U-f{bound["fold"]}-FEATURE/scratch/{role}-control.npz'
        matrix = load_npz(io.BytesIO(raw[name]))
        descriptor = bound['matrices'][role]
        require(matrix.shape == (len(local[key]), descriptor['columns']) and np.isfinite(matrix.data).all()
                and csr_feature_fingerprint(matrix) == descriptor['control_sha256'], 'U02 restored control CSR parity failed')
        scores = model.predict_proba(matrix).tolist()
        require(same_audit_values(scores, value['scores'][role]['scores']), 'U02 fresh control score parity failed')
        diagnostics[role] = urgency_score_diagnostics([rows[i]['urgency'] for i in local[key]], scores, support,
            task_id=URGENCY_CANDIDATES[0], comparison_key=expected['losses'][role]['comparison_key'], split_scope=role)
        require(same_audit_values(diagnostics[role]['metrics'], expected[role + '_metrics'])
                and same_audit_values(diagnostics[role]['loss'], expected['losses'][role]),
                'U02 fresh control metric/loss parity failed')
        matrices[role] = matrix
    summary = dict(fold=bound['fold'], model_sha256=bound['model_sha256'], fresh_control_prediction_parity=True,
        training_metrics=diagnostics['training']['metrics'], inner_metrics=diagnostics['inner']['metrics'],
        losses=task_loss_gap(diagnostics['training']['loss'], diagnostics['inner']['loss']),
        matrix_fingerprints={k: csr_feature_fingerprint(v) for k, v in matrices.items()},
        model_objects_loaded=1, new_fits=0, historical_pre_save_parity_claimed=False,
        full_historical_fit_equivalence_reconciled=False)
    return summary, matrices


def u02_dependency(root, run, unit, expected_unit, runtime, grant_sha, result_sha):
    base = u02_unit_path(root, run, unit)
    result = decode(read(base, 'worker-result.json', result_sha))
    payload = result['payload']
    returned = decode(read(base / 'scratch', 'operation-returned.json'))
    require(payload['unit'] == expected_unit and payload['status'] == 'completed'
            and payload['identity']['run'] == run and payload['identity']['runtime'] == runtime
            and payload['identity']['authorization_sha256'] == grant_sha
            and payload['blocked_fit_attempts'] == 0 and not payload['warnings']
            and returned['identity'] == payload['identity'] and returned['kind'] == expected_unit['kind']
            and returned['completed_operation_units'] == 1 and returned['status'] == 'fit_returned'
            and result['monitor']['cleanup_verified_for_observed_processes'] is True,
            'U02 dependency is not a completed approved operation')
    return base / 'scratch', payload


def u02_worker_context(root, request, request_path):
    require(request['root'] == str(root) and type(request['fold']) is int and request['fold'] in range(3),
            'U02 worker root/fold mismatch')
    mode = request['mode']
    if mode == 'u02-control-probe':
        prepared, _ = u02_parent(root)
        folder, _ = stage_paths(root, request['runtime'], 'category-context-runtime')
        expected_path = folder.parent / 'control-probes' / ('f' + str(request['fold'])) / 'request.json'
        attempt = decode(read(folder.parent, 'category-context-runtime-attempt.json', request['attempt_sha256']))
        claim_path = stage_paths(root, U02_PARENT, 'category-context')[0].parent / 'u02-control-probe-claim.json'
        claim = decode(read(claim_path.parent, claim_path.name))
        require(request_path == expected_path and claim['execution'] == request['runtime']
                and claim['attempt_sha256'] == request['attempt_sha256']
                and attempt['parent'] == U02_PARENT and attempt['parent_manifest_sha256'] == U02_PARENT_SHA
                and attempt['recipe'] == u02_execution_recipe()
                and request['source_sha256'] == {n: v['sha256'] for n, v in attempt['source_snapshots'].items()}
                and feature_environment(root) == attempt['environment'], 'U02 probe request/attempt/source mismatch')
        for name, pin in request['source_sha256'].items(): read(root, name, pin)
        return prepared, None, None
    require(mode == 'u02-fit', 'U02 worker mode outside allowlist')
    runtime, prepared, _ = u02_authority(root, request['runtime'], request['run'], request['authorization_sha256'])
    unit = next((v for v in runtime['units'] if v['id'] == request['unit']['id']), None)
    require(unit == request['unit'] and unit is not None and unit['fold'] == request['fold']
            and request_path == u02_unit_path(root, request['run'], unit['id']) / 'request.json',
            'U02 unplanned worker operation')
    claim = decode(read(u02_claim_path(root).parent, u02_claim_path(root).name))
    started = decode(read(root, 'runs/' + request['run'] + '/run-started.json'))
    ticket = decode(read(request_path.parent, 'ticket.json'))
    require(claim['run'] == request['run'] and claim['runtime'] == request['runtime']
            and claim['authorization_sha256'] == request['authorization_sha256'] and claim['units'] == runtime['units']
            and started['claim_sha256'] == sha(encode(claim)) and ticket['request_sha256'] == sha(encode(request))
            and ticket['unit'] == unit and ticket['authorization_sha256'] == request['authorization_sha256'],
            'U02 missing or inconsistent claim/ticket')
    return prepared, runtime, unit


def u02_category_diagnostics(rows, indices, scores, weights, key, role, task):
    eligible = [j for j, i in enumerate(indices) if rows[i]['category'] in CATEGORY]
    require(eligible, 'U02 Category diagnostic has no eligible native labels')
    truth = [rows[indices[j]]['category'] for j in eligible]
    probabilities = [scores[j] for j in eligible]
    predicted = [CATEGORY[max(range(10), key=row.__getitem__)] for row in probabilities]
    loss = cross_entropy_diagnostics(truth, probabilities, CATEGORY, [weights[c] for c in truth],
                                    task_id='A02', comparison_key=key, split_scope=role)
    loss['task_id'] = task
    return dict(metrics=full_category_diagnostics(truth, predicted), loss=loss,
                unsupported_rows_retained=len(indices) - len(eligible))


def u02_save_classifier(model, matrix, scratch, binary, record, joblib):
    from src.artifact_bundle import verified_deserialize
    probe = matrix[:min(8, matrix.shape[0])]
    before = dict(classes=model.classes_.tolist(), scores=model.predict_proba(probe).tolist())
    record('pre-save-probe.json', before)
    buffer = io.BytesIO()
    joblib.dump(model, buffer, compress=3)
    raw = buffer.getvalue()
    pin = binary('model.joblib', raw)
    restored = verified_deserialize(raw, pin, joblib.load)
    after = dict(classes=restored.classes_.tolist(), scores=restored.predict_proba(probe).tolist())
    require(same_audit_values(before, after), 'U02 fresh save/load prediction parity failed')
    record('serialization.json', dict(model_sha256=pin, pre_save_prediction_sha256=sha(encode(before)),
        after_load_prediction_sha256=sha(encode(after)), fresh_save_load_parity=True,
        historical_pre_save_evidence_created=False, new_fits=0, probability_tolerance=1e-12))
    return pin


def u02_worker(request_name, request_sha, token):
    import os
    import sys
    from src.process_monitor import handshake
    from src.artifact_bundle import inference_guard, verified_deserialize
    handshake(token)
    root = Path(__file__).resolve().parents[1]
    require(re.fullmatch(r'artifacts/praktikum09/endava-r7/endava-r7-category-context-runtime-[A-Za-z0-9-]+/control-probes/f[012]/request.json|'
                        r'runs/p097r7u02-[A-Za-z0-9-]{1,60}/jobs/U2-f[012]-(?:(?:CF[012]|FULL)-(?:feature|classifier)|URGENCY-classifier)/request.json',
                        request_name) is not None, 'U02 request path outside allowlist')
    request_path = safe_path(root, request_name)
    request = decode(read(root, request_name, request_sha))
    prepared, runtime, unit = u02_worker_context(root, request, request_path)
    rows, folds, _ = frozen_rows(root)
    scopes, private = category_context_scopes(rows, folds)
    require(scopes == prepared['scopes'], 'U02 live train membership differs from sealed scopes')
    fold, local = request['fold'], private[request['fold']]
    scratch = request_path.parent / 'scratch'
    require(not scratch.exists(), 'U02 operation scratch exists; no retry/resume')
    scratch.mkdir()
    mode = request['mode']
    control = u02_load_control(root, prepared, fold, rows, folds, local) if mode == 'u02-control-probe' or unit['task'] == 'Urgency' else None
    dependency, matrices_raw, score_documents = None, {}, []
    cache_path = None
    training, evaluation = local['oracle_training'], local['oracle_inner']
    if unit is not None and unit['task'] == 'Category':
        part = local['crossfit'][int(unit['role'][-1])] if unit['role'].startswith('CF') else dict(
            training=local['full_category_training'], evaluation=local['all_inner'])
        training, evaluation = part['training'], part['evaluation']
        require(ids_sha([rows[i]['id'] for i in training]) == unit['fit_ids_sha256']
                and ids_sha([rows[i]['id'] for i in evaluation]) == unit['evaluation_ids_sha256']
                and dict(Counter(rows[i]['category'] for i in training)) == unit['target_support'], 'U02 Category unit membership drift')
        if unit['kind'] == 'feature':
            cache = prepared['cache_check']
            cache_path = safe_path(root, cache['array_path'])
            require(urgency_file_hash(cache_path, maximum=512 * 1024**2) == cache['array_sha256'], 'U02 frozen embedding bytes drift')
            ids = decode(read(root, cache['ids_path'], cache['ids_sha256']))
            require(ids == [v['id'] for v in rows], 'U02 frozen embedding IDs drift')
        else:
            expected = next(v for v in runtime['units'] if v['id'] == unit['feature_fit_unit'])
            dep_path, dependency = u02_dependency(root, request['run'], expected['id'], expected,
                                                request['runtime'], request['authorization_sha256'], request['dependencies'][expected['id']])
            for role in ('training', 'evaluation'):
                name = role + '.npz'
                matrices_raw[role] = u02_binary(root, (dep_path / name).relative_to(root).as_posix(), dependency['artifacts'][name])
    elif unit is not None:
        require(unit['fit_ids_sha256'] == ids_sha([rows[i]['id'] for i in training])
                and unit['evaluation_ids_sha256'] == ids_sha([rows[i]['id'] for i in evaluation]), 'U02 Urgency scope drift')
        for role in ('CF0', 'CF1', 'CF2', 'FULL'):
            expected = next(v for v in runtime['units'] if v['id'] == f'U2-f{fold}-{role}-classifier')
            dep_path, payload = u02_dependency(root, request['run'], expected['id'], expected,
                                               request['runtime'], request['authorization_sha256'], request['dependencies'][expected['id']])
            document = decode(read(dep_path, 'scores.json', payload['artifacts']['scores.json']))
            require(document['fit_ids_sha256'] == expected['fit_ids_sha256'], 'U02 upstream probability ancestry changed')
            score_documents.append(document)
    from src.text import combine_text
    exact = [root / name for name in URGENCY_EXECUTION_SOURCES]
    if cache_path is not None: exact.append(cache_path)
    os.environ.update(MPLBACKEND='Agg', MPLCONFIGDIR=str(scratch / 'mpl'))
    inference_guard([Path(sys.prefix), Path(sys.base_prefix), scratch], exact, scratch)
    import numpy as np
    import joblib
    from scipy.sparse import csr_matrix, hstack, load_npz, save_npz
    from sklearn.base import BaseEstimator
    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import LabelEncoder, normalize
    from threadpoolctl import threadpool_limits
    originals, counter = urgency_fit_guard(BaseEstimator, LabelEncoder, CountVectorizer, LogisticRegression)
    if mode == 'u02-control-probe': disable_feature_fits([LabelEncoder], counter)
    artifacts = {}
    def binary(name, raw):
        require('/' not in name and '\\' not in name, 'U02 output member outside scratch')
        pin = u02_write_blob(scratch / name, raw)
        artifacts[name] = pin
        return pin
    def record(name, value):
        return binary(name, encode(value))
    with threadpool_limits(limits=1):
        baseline, controls = u02_restore_control(control, rows, local, np, joblib, load_npz, LogisticRegression) if control else (None, None)
        if mode == 'u02-control-probe':
            baseline.update(blocked_fit_attempts=counter['fit_attempts'], validation_read=False, final_test_read=False)
            require(counter['fit_attempts'] == 0, 'U02 zero-fit probe attempted fitting')
            durable_record(scratch / 'result.json', baseline)
            print(json.dumps(dict(kind='result', token=token, payload=baseline), allow_nan=False), flush=True)
            return
        identity = dict(run=request['run'], unit=unit['id'], runtime=request['runtime'], request_sha256=request_sha,
                        authorization_sha256=request['authorization_sha256'])
        payload = dict(identity=identity, unit=unit, status='completed', fold=fold, warnings=[],
            classifier_objects_loaded=0, feature_objects_loaded=0, validation_read=False, final_test_read=False,
            inner_E2E_metrics=None, encoder_forwards=0)
        if unit['kind'] == 'feature':
            spec = category_context_recipe()['sparse']
            vectorizer = CountVectorizer(ngram_range=tuple(spec['ngram_range']), min_df=spec['min_df'], max_features=spec['max_features'],
                binary=False, analyzer='word', lowercase=True, token_pattern=spec['token_pattern'], strip_accents=None, stop_words=None)
            text = [combine_text(rows[i]['subject'], rows[i]['text']) for i in training]
            counts, returned = urgency_operation(lambda: originals['feature'](vectorizer, text), record, identity, 'feature')
            buffer = io.BytesIO()
            joblib.dump(vectorizer, buffer, compress=3)
            raw = buffer.getvalue()
            pin = binary('vectorizer.joblib', raw)
            before = csr_feature_fingerprint(vectorizer.transform(text[:8]).astype(np.float64))
            restored = verified_deserialize(raw, pin, joblib.load)
            after = csr_feature_fingerprint(restored.transform(text[:8]).astype(np.float64))
            require(before == after, 'U02 fresh vectorizer reload parity failed')
            record('serialization.json', dict(vectorizer_sha256=pin, fresh_transform_parity=True,
                                             before_sha256=before, after_sha256=after, new_fits=0))
            require(not returned['warnings'], 'U02 feature returned with warnings; preserved, no retry')
            embeddings = np.load(cache_path, mmap_mode='r', allow_pickle=False)
            require(embeddings.shape == (len(rows), 768) and embeddings.dtype == np.float32, 'U02 frozen embedding layout drift')
            metadata = {}
            for role, indices in (('training', training), ('evaluation', evaluation)):
                lexical = counts if role == 'training' else vectorizer.transform([combine_text(rows[i]['subject'], rows[i]['text']) for i in indices])
                lexical = normalize(lexical.astype(np.float64), norm='l2', copy=False)
                dense = np.asarray(embeddings[indices])
                norms = np.linalg.norm(dense, axis=1)
                require(np.isfinite(dense).all() and np.all((norms == 0) | np.isclose(norms, 1, atol=2e-5))
                        and np.isfinite(lexical.data).all() and (lexical.data >= 0).all() and 0 < lexical.shape[1] <= 60000,
                        'U02 lexical/semantic numeric contract')
                matrix = hstack((lexical, csr_matrix(dense)), format='csr', dtype=np.float64)
                buffer = io.BytesIO()
                save_npz(buffer, matrix)
                binary(role + '.npz', buffer.getvalue())
                metadata[role] = dict(shape=list(matrix.shape), ordered_ids_sha256=ids_sha([rows[i]['id'] for i in indices]),
                                      csr_sha256=csr_feature_fingerprint(matrix))
            payload.update(matrices=metadata, feature_objects_loaded=1, warnings=returned['warnings'])
        else:
            if unit['task'] == 'Category':
                matrices = {role: load_npz(io.BytesIO(raw)) for role, raw in matrices_raw.items()}
                for role, indices in (('training', training), ('evaluation', evaluation)):
                    matrix = matrices[role]
                    expected = dependency['matrices'][role]
                    require(list(matrix.shape) == expected['shape'] and matrix.shape[0] == len(indices)
                            and 768 < matrix.shape[1] <= 60768 and np.isfinite(matrix.data).all()
                            and csr_feature_fingerprint(matrix) == expected['csr_sha256']
                            and expected['ordered_ids_sha256'] == ids_sha([rows[i]['id'] for i in indices]), 'U02 upstream CSR binding mismatch')
                weights = a02_weight_map([rows[i]['category'] for i in training])
                parameters = category_context_recipe()['category_classifier']
                target, labels = 'category', CATEGORY
            else:
                cf_scores = u02_join_crossfit(rows, folds, local, score_documents[:3])
                full = score_documents[3]
                full_scores = u02_score_document(full['evaluation'], rows, folds, local['all_inner'], 'Category')
                require(full['fit_ids_sha256'] == ids_sha([rows[i]['id'] for i in local['full_category_training']]),
                        'U02 full upstream training membership mismatch')
                lookup = {rows[i]['id']: value for i, value in zip(local['all_inner'], full_scores, strict=True)}
                inner_scores = [lookup[rows[i]['id']] for i in evaluation]
                matrices = dict(training=u02_fusion(controls['training'], cf_scores),
                                evaluation=u02_fusion(controls['inner'], inner_scores))
                weights = urgency_training_weights(unit['target_support'])
                parameters = category_context_recipe()['urgency_classifier']
                target, labels = 'urgency', list(URGENCY_LABELS)
                payload.update(control=baseline, classifier_objects_loaded=1)
            truth = [rows[i][target] for i in training]
            model = LogisticRegression(**parameters)
            _, returned = urgency_operation(lambda: originals['classifier'](model, matrices['training'], truth,
                sample_weight=np.asarray([weights[v] for v in truth], dtype=np.float64)), record, identity, 'classifier')
            require(set(model.classes_.tolist()) == set(labels) and len(model.classes_) == len(labels)
                    and (target == 'category' or model.classes_.tolist() == labels), 'U02 fitted model native class ordering drift')
            pin = u02_save_classifier(model, matrices['training'], scratch, binary, record, joblib)
            payload['classifier_objects_loaded'] += 1
            require(not returned['warnings'], 'U02 classifier returned with warnings; model and receipt preserved, no retry')
            diagnostics, saved = {}, {}
            key = sha(encode(dict(unit=unit, weights=weights)))
            for role, indices in (('training', training), ('inner', evaluation)):
                scores = probability_rows(model.predict_proba(matrices['training' if role == 'training' else 'evaluation']).tolist(),
                                           model.classes_.tolist(), labels)
                diagnostics[role] = u02_category_diagnostics(rows, indices, scores, weights, key, role, unit['id']) if target == 'category' else \
                    u02_diagnostics([rows[i]['urgency'] for i in indices], scores, unit['target_support'], key, role)
                saved['training' if role == 'training' else 'evaluation'] = dict(ids=[rows[i]['id'] for i in indices],
                    truth=[rows[i][target] for i in indices], scores=scores, classes=labels, native_folds=[folds[i]['fold'] for i in indices])
            record('scores.json', dict(fit_ids_sha256=unit['fit_ids_sha256'], scope='own train/group-disjoint evaluation; no acceptance', **saved))
            payload.update(training_metrics=diagnostics['training']['metrics'], inner_metrics=diagnostics['inner']['metrics'],
                losses=task_loss_gap(diagnostics['training']['loss'], diagnostics['inner']['loss']),
                n_iter=model.n_iter_.tolist(), model_sha256=pin, warnings=returned['warnings'])
            record('diagnostics.json', dict(training=diagnostics['training'], inner=diagnostics['inner'], losses=payload['losses']))
        require(counter['fit_attempts'] == 0, 'U02 unexpected fit attempted; preserve receipts')
        payload.update(blocked_fit_attempts=counter['fit_attempts'], artifacts=artifacts)
        durable_record(scratch / 'result.json', payload)
        print(json.dumps(dict(kind='result', token=token, payload=payload), allow_nan=False), flush=True)


def u02_run(root, runtime_id, run, authorization_sha):
    from src.process_monitor import MonitorError
    runtime, prepared, grant = u02_authority(root, runtime_id, run, authorization_sha)
    base = safe_path(root, 'runs/' + run)
    require(not base.exists() and not u02_claim_path(root).exists(), 'U02 already claimed; no retry/resume')
    claim_sha = durable_record(u02_claim_path(root), dict(run=run, runtime=runtime_id, authorization_sha256=authorization_sha,
        units=runtime['units'], timestamp=stamp(), automatic_retry=False))
    base.mkdir(parents=True)
    runtime_folder, _ = stage_paths(root, runtime_id, 'category-context-runtime')
    runtime_sha = sha(read(runtime_folder, 'manifest.json'))
    durable_record(base / 'run-started.json', dict(run=run, runtime=runtime_id, claim_sha256=claim_sha,
        authorization_sha256=authorization_sha, runtime_manifest_sha256=runtime_sha,
        prepared_manifest_sha256=U02_PARENT_SHA, starting_completed_fits=405, timestamp=stamp()))
    completed, dependencies, names = [], {}, ['run-started.json', 'report.json']
    current, last_monitor = None, None
    try:
        for number, unit in enumerate(runtime['units'], 1):
            current = unit
            job = u02_unit_path(root, run, unit['id'])
            needed = [] if unit['kind'] == 'feature' else [unit['feature_fit_unit']] if unit['task'] == 'Category' else [
                f'U2-f{unit["fold"]}-{role}-classifier' for role in ('CF0', 'CF1', 'CF2', 'FULL')]
            request = dict(mode='u02-fit', root=str(root), runtime=runtime_id, run=run, unit=unit, fold=unit['fold'],
                authorization_sha256=authorization_sha, dependencies={name: dependencies[name] for name in needed})
            request_sha = durable_record(job / 'request.json', request)
            durable_record(job / 'ticket.json', dict(unit=unit, request_sha256=request_sha, authorization_sha256=authorization_sha))
            print('R7_U02_OPERATION', number, '/27', unit['kind'], unit['id'], flush=True)
            result = u02_launch(root, job / 'request.json', request_sha, runtime['recipe'])
            ledger = u02_accounting(root, run, runtime['units'])
            operation = next(v for v in ledger['units'] if v['unit'] == unit['id'])
            result['monitor'] = u02_monitor_evidence(result['monitor'], operation)
            last_monitor = result['monitor']
            result_sha = durable_record(job / 'worker-result.json', result)
            durable_record(base / ('ledger-after-' + unit['id'] + '.json'), ledger)
            payload = result['payload']
            require(operation['returned'] and not operation['unresolved'] and payload['unit'] == unit
                    and payload['identity'] == dict(run=run, unit=unit['id'], runtime=runtime_id,
                        request_sha256=request_sha, authorization_sha256=authorization_sha)
                    and payload['status'] == 'completed' and not payload['warnings'] and payload['blocked_fit_attempts'] == 0
                    and result['monitor']['cleanup_verified_for_observed_processes'] is True,
                    'U02 returned operation preserved; worker/monitor review required, no retry')
            require(payload['classifier_objects_loaded'] == (0 if unit['kind'] == 'feature' else 2 if unit['task'] == 'Urgency' else 1)
                    and payload['feature_objects_loaded'] == int(unit['kind'] == 'feature'), 'U02 deserialization accounting mismatch')
            u02_payload_contract(payload, unit, prepared)
            allowed = u02_artifact_names(unit)
            require(set(payload['artifacts']) == allowed, 'U02 operation artifact allowlist mismatch')
            for name, pin in payload['artifacts'].items():
                require(urgency_file_hash(job / 'scratch' / name, maximum=512 * 1024**2) == pin, 'U02 operation output hash mismatch')
            dependencies[unit['id']] = result_sha
            completed.append(payload)
            prefix = 'jobs/' + unit['id'] + '/'
            names.extend(prefix + n for n in ('request.json', 'ticket.json', 'worker-result.json', 'scratch/result.json'))
            names.extend(prefix + 'scratch/' + n for n in sorted(allowed))
            names.append('ledger-after-' + unit['id'] + '.json')
            if unit['kind'] == 'classifier':
                losses = payload['losses']
                print('R7_U02_CLASSIFIER_COMPLETE', unit['id'], 'train_macro', payload['training_metrics']['macro'],
                    'inner_macro', payload['inner_metrics']['macro'],
                    'train_CE', losses['training']['natural_CE_without_L2'], 'inner_CE', losses['inner']['natural_CE_without_L2'],
                    'gap', losses['natural_CE_gap'], 'train_weighted_CE', losses['training']['weighted_CE_without_L2'],
                    'inner_weighted_CE', losses['inner']['weighted_CE_without_L2'], 'weighted_gap', losses['weighted_CE_gap'],
                    'n_iter', payload['n_iter'], flush=True)
        ledger = u02_accounting(root, run, runtime['units'])
        require(ledger['new_completed_classifier_fits'] == 15 and ledger['new_completed_feature_fits'] == 12
                and ledger['unresolved_attempts'] == 0, 'U02 exact completed budget required')
        urgency = [v for v in completed if v['unit']['task'] == 'Urgency']
        screening = u02_screening(urgency)
        policy = dict(URGENCY_REVIEW_POLICY, completed_fits=420, new_fits=15, new_feature_fits=12,
                      model_objects_loaded=18, research_fit_budget_authorized=True)
        report = dict(format='r7-u02-run/1.0.0', stage='9.7.R7.3.U02', status='completed_oracle_inner_research_not_acceptance',
            run=run, runtime=runtime_id, authorization_sha256=authorization_sha, runtime_manifest_sha256=runtime_sha,
            prepared_manifest_sha256=U02_PARENT_SHA, policy=policy, acceptance_targets=TARGETS,
            accounting=ledger, operations=completed, urgency=urgency, screening=screening,
            classifier_objects_loaded=18, feature_objects_loaded=12, new_fitted_classifier_objects=15,
            independent_acceptance=False, inner_E2E_metrics=None, pooled_independent_OOF_allowed=False,
            train_inner_cuts_overlap=True, historical_F0_resource_enforcement_verified=False,
            Phase_B_authorized=False, validation_read=False, final_test_read=False)
        durable_record(base / 'report.json', report)
        files = {name: urgency_file_hash(safe_path(base, name), maximum=512 * 1024**2) for name in names}
        manifest_sha = durable_record(base / 'manifest.json', dict(format=report['format'], run=run, runtime=runtime_id,
            authorization_sha256=authorization_sha, runtime_manifest_sha256=runtime_sha,
            prepared_manifest_sha256=U02_PARENT_SHA, files=files))
        durable_record(runtime_folder.parent / 'u02-run-receipt.json', dict(run=run, runtime=runtime_id,
            authorization_sha256=authorization_sha, manifest_sha256=manifest_sha))
        return dict(run=run, manifest_sha256=manifest_sha, accounting=ledger, screening=screening,
                    validation_read=False, final_test_read=False, inner_E2E_metrics=None)
    except BaseException as exc:
        try:
            ledger = u02_accounting(root, run, runtime['units'])
        except Exception as ledger_error:
            ledger = dict(completed_fits=None, requires_receipt_reconciliation=True, error=str(ledger_error))
        if isinstance(exc, MonitorError) and current is not None:
            operation = next((v for v in ledger.get('units', []) if v['unit'] == current['id']),
                             dict(kind=current['kind'], returned=False, unresolved=True))
            last_monitor = u02_monitor_evidence(exc.report, operation)
        durable_record(base / 'failure.json', dict(error=str(exc), accounting=ledger, monitor=last_monitor,
            preserve_claim=True, automatic_retry=False, timestamp=stamp()))
        raise


def u02_artifact_names(unit):
    common = {'operation-started.json', 'operation-returned.json', 'serialization.json'}
    return common | ({'vectorizer.joblib', 'training.npz', 'evaluation.npz'} if unit['kind'] == 'feature' else
                     {'model.joblib', 'pre-save-probe.json', 'scores.json', 'diagnostics.json'})


def u02_payload_contract(payload, unit, prepared):
    scope = prepared['scopes'][unit['fold']]
    category = unit['task'] == 'Category'
    bound = (next(v for v in scope['crossfit_parts'] if 'CF' + str(v['part']) == unit['role'])
             if unit['role'].startswith('CF') else scope['full_category']) if category else scope['oracle']
    require(payload['unit'] == unit and payload['fold'] == unit['fold'] and payload['status'] == 'completed'
            and payload['encoder_forwards'] == payload['blocked_fit_attempts'] == 0 and not payload['warnings']
            and payload['classifier_objects_loaded'] == (0 if unit['kind'] == 'feature' else 1 if category else 2)
            and payload['feature_objects_loaded'] == int(unit['kind'] == 'feature')
            and payload['validation_read'] is payload['final_test_read'] is False
            and payload['inner_E2E_metrics'] is None, 'U02 operation scope/permission mismatch')
    if unit['kind'] == 'feature':
        for role, part in (('training', bound['training']), ('evaluation', bound['evaluation'])):
            item = payload['matrices'][role]
            require(item['shape'][0] == part['rows'] and 768 < item['shape'][1] <= 60768
                    and item['ordered_ids_sha256'] == part['ordered_ids_sha256'], 'U02 feature output population mismatch')
        require(payload['matrices']['training']['shape'][1] == payload['matrices']['evaluation']['shape'][1],
                'U02 training/evaluation vocabulary width mismatch')
    else:
        count = bound['evaluation']['category_eligible_rows'] if category else bound['inner']['rows']
        losses = payload['losses']
        require(payload['training_metrics']['n'] == unit['fit_rows'] and payload['inner_metrics']['n'] == count
                and payload['training_metrics']['labels'] == payload['inner_metrics']['labels'] == (CATEGORY if category else list(URGENCY_LABELS))
                and {v['label']: v['support'] for v in payload['training_metrics']['per_class']} == unit['target_support']
                and losses['training']['rows'] == unit['fit_rows'] and losses['inner']['rows'] == count
                and losses['training']['task_id'] == (unit['id'] if category else category_context_recipe()['candidate'])
                and same_audit_values(losses, task_loss_gap(losses['training'], losses['inner']))
                and payload['n_iter'] and all(type(v) is int and 0 < v <= 500 for v in payload['n_iter']),
                'U02 classifier diagnostic population/task mismatch')
        if not category:
            require(payload['control']['fresh_control_prediction_parity'] is True
                    and payload['control']['model_sha256'] == prepared['controls'][unit['fold']]['model_sha256']
                    and payload['control']['inner_metrics']['n'] == count, 'U02 matched control restoration missing')


def u02_run_verify(root, runtime_id, run):
    runtime, prepared = u02_runtime_verify(root, runtime_id)
    folder, _ = stage_paths(root, runtime_id, 'category-context-runtime')
    receipt = decode(read(folder.parent, 'u02-run-receipt.json'))
    require(receipt['run'] == run and receipt['runtime'] == runtime_id, 'U02 run receipt mismatch')
    base = safe_path(root, 'runs/' + run)
    manifest = decode(read(base, 'manifest.json', receipt['manifest_sha256']))
    runtime_sha = sha(read(folder, 'manifest.json'))
    grant_path = u02_claim_path(root).with_name('u02-authorization.json')
    grant = decode(read(grant_path.parent, grant_path.name, receipt['authorization_sha256']))
    u02_grant_contract(grant, runtime, run, runtime_sha)
    require(manifest['run'] == run and manifest['runtime'] == runtime_id and manifest['runtime_manifest_sha256'] == runtime_sha
            and manifest['authorization_sha256'] == receipt['authorization_sha256']
            and manifest['prepared_manifest_sha256'] == U02_PARENT_SHA, 'U02 run ancestry drift')
    expected = {'run-started.json', 'report.json'}
    for unit in runtime['units']:
        prefix = 'jobs/' + unit['id'] + '/'
        expected.update(prefix + name for name in ('request.json', 'ticket.json', 'worker-result.json', 'scratch/result.json'))
        expected.update(prefix + 'scratch/' + name for name in u02_artifact_names(unit))
        expected.add('ledger-after-' + unit['id'] + '.json')
    require(set(manifest['files']) == expected, 'U02 run artifact allowlist drift')
    for name, pin in manifest['files'].items():
        require(urgency_file_hash(safe_path(base, name), maximum=512 * 1024**2) == pin, 'U02 sealed output fingerprint mismatch')
    started = decode(read(base, 'run-started.json'))
    claim = decode(read(u02_claim_path(root).parent, u02_claim_path(root).name, started['claim_sha256']))
    require(claim['run'] == started['run'] == run and claim['runtime'] == started['runtime'] == runtime_id
            and claim['authorization_sha256'] == started['authorization_sha256'] == receipt['authorization_sha256']
            and claim['units'] == runtime['units'] and started['runtime_manifest_sha256'] == runtime_sha,
            'U02 claim/start linkage drift')
    report = decode(read(base, 'report.json'))
    ledger = u02_accounting(root, run, runtime['units'])
    require(report['accounting'] == ledger and ledger['completed_fits'] == 420
            and ledger['new_completed_classifier_fits'] == 15 and ledger['new_completed_feature_fits'] == 12
            and ledger['unresolved_attempts'] == 0 and report['acceptance_targets'] == TARGETS
            and report['policy'] == dict(URGENCY_REVIEW_POLICY, completed_fits=420, new_fits=15, new_feature_fits=12,
                                        model_objects_loaded=18, research_fit_budget_authorized=True), 'U02 final ledger/policy mismatch')
    operations = []
    for unit in runtime['units']:
        job = u02_unit_path(root, run, unit['id'])
        result = decode(read(job, 'worker-result.json'))
        payload = result['payload']
        request = decode(read(job, 'request.json'))
        require(payload == decode(read(job / 'scratch', 'result.json')) and payload['unit'] == unit
                and payload['identity']['request_sha256'] == sha(encode(request))
                and payload['identity']['authorization_sha256'] == receipt['authorization_sha256']
                and set(payload['artifacts']) == u02_artifact_names(unit)
                and payload['blocked_fit_attempts'] == 0 and not payload['warnings']
                and result['monitor']['cleanup_verified_for_observed_processes'] is True,
                'U02 sealed operation identity/evidence mismatch')
        for name, pin in payload['artifacts'].items():
            require(manifest['files']['jobs/' + unit['id'] + '/scratch/' + name] == pin, 'U02 operation artifact linkage mismatch')
        u02_payload_contract(payload, unit, prepared)
        serialization = decode(read(job / 'scratch', 'serialization.json'))
        if unit['kind'] == 'feature':
            require(serialization['fresh_transform_parity'] is True and serialization['new_fits'] == 0
                    and serialization['vectorizer_sha256'] == payload['artifacts']['vectorizer.joblib']
                    and serialization['before_sha256'] == serialization['after_sha256'], 'U02 vectorizer serialization evidence missing')
        else:
            before = read(job / 'scratch', 'pre-save-probe.json')
            require(serialization['fresh_save_load_parity'] is True and serialization['new_fits'] == 0
                    and serialization['historical_pre_save_evidence_created'] is False
                    and serialization['model_sha256'] == payload['model_sha256'] == payload['artifacts']['model.joblib']
                    and serialization['pre_save_prediction_sha256'] == sha(before), 'U02 model serialization evidence missing')
        operations.append(payload)
    urgency = [v for v in operations if v['unit']['task'] == 'Urgency']
    require(report['operations'] == operations and report['urgency'] == urgency and report['screening'] == u02_screening(urgency)
            and report['inner_E2E_metrics'] is None and report['independent_acceptance'] is report['Phase_B_authorized'] is False
            and report['validation_read'] is report['final_test_read'] is False,
            'U02 screening/acceptance scope drift')
    return dict(run=run, manifest_sha256=receipt['manifest_sha256'], completed_fits=420, new_fits_this_invocation=0,
        unused_nested_inner_fits=24, model_objects_loaded_this_invocation=0, original_train_reads_this_invocation=0,
        verification_scope='sealed_output_bytes_sources_and_metadata_no_original_data_models_or_prediction_replay',
        validation_read=False, final_test_read=False)


U02_REVIEW_RUN = 'p097r7u02-20261129-context-v1'
U02_REVIEW_RUN_SHA = '24ef1209be8b7ae17af4771384e030d3d25439c6f7f989123426db99059fe4b5'
U02_REVIEW_RUNTIME = 'endava-r7-category-context-runtime-v1'
U02_REVIEW_RUNTIME_SHA = 'd3cf40dd45d633d6c1501e51a0473f91ae26a0ca9d08584d4906ff29f4c3a9b6'


def u02_review_parent(root):
    runtime, prepared = u02_runtime_verify(root, U02_REVIEW_RUNTIME)
    folder, _ = stage_paths(root, U02_REVIEW_RUNTIME, 'category-context-runtime')
    pins = {CONFIG: CONFIG_SHA}
    def pinned(path, expected):
        name = path.relative_to(root).as_posix()
        raw = read(root, name, expected)
        pins[name] = sha(raw)
        return decode(raw)
    pinned(folder / 'manifest.json', U02_REVIEW_RUNTIME_SHA)
    receipt = pinned(folder.parent / 'u02-run-receipt.json', None)
    require(receipt['run'] == U02_REVIEW_RUN and receipt['runtime'] == U02_REVIEW_RUNTIME
            and receipt['manifest_sha256'] == U02_REVIEW_RUN_SHA, 'U02 review parent receipt drift')
    base = safe_path(root, 'runs/' + U02_REVIEW_RUN)
    manifest = pinned(base / 'manifest.json', U02_REVIEW_RUN_SHA)
    report = pinned(base / 'report.json', manifest['files']['report.json'])
    expected_policy = dict(URGENCY_REVIEW_POLICY, completed_fits=420, new_fits=15, new_feature_fits=12,
                           model_objects_loaded=18, research_fit_budget_authorized=True)
    ledger = report['accounting']
    require(report['run'] == manifest['run'] == U02_REVIEW_RUN and report['runtime'] == manifest['runtime'] == U02_REVIEW_RUNTIME
            and report['runtime_manifest_sha256'] == manifest['runtime_manifest_sha256'] == U02_REVIEW_RUNTIME_SHA
            and report['authorization_sha256'] == manifest['authorization_sha256'] == receipt['authorization_sha256']
            and report['prepared_manifest_sha256'] == manifest['prepared_manifest_sha256'] == U02_PARENT_SHA
            and report['acceptance_targets'] == TARGETS and report['policy'] == expected_policy
            and ledger['completed_fits'] == 420 and ledger['new_completed_classifier_fits'] == 15
            and ledger['new_completed_feature_fits'] == 12 and ledger['fit_attempts_started'] == 27
            and ledger['unresolved_attempts'] == 0 and ledger['unused_nested_inner_fits'] == 24
            and len(report['operations']) == 27 and [v['unit'] for v in report['operations']] == runtime['units']
            and report['screening'] == u02_screening(report['urgency'])
            and report['Phase_B_authorized'] is report['independent_acceptance'] is False
            and report['inner_E2E_metrics'] is None and report['validation_read'] is report['final_test_read'] is False,
            'U02 review parent budget, scope or screening drift')
    return runtime, prepared, manifest, report, pins


def u02_review_document(value, expected_ids_sha, labels, *, native_categories=False):
    keys = ('ids', 'truth', 'scores', 'native_folds')
    require(value['ids'] and len(value['ids']) == len(set(value['ids']))
            and all(len(value[k]) == len(value['ids']) for k in keys)
            and ids_sha(value['ids']) == expected_ids_sha and set(value['native_folds']) <= {'0', '1', '2'},
            'U02 review score identity/order mismatch')
    require(all(isinstance(v, str) and v for v in value['truth'])
            and (set(value['truth']) <= set(CATEGORY) | {'0', '2', '10'} if native_categories else
                 set(value['truth']) == set(URGENCY_LABELS)), 'U02 review native label drift')
    return probability_rows(value['scores'], value['classes'], labels)


def u02_review_pair(control, challenger, upstream, *, expected_training_ids_sha, expected_inner_ids_sha, expected):
    require(challenger['fit_ids_sha256'] == expected_training_ids_sha, 'U02 review Urgency fit ancestry mismatch')
    diagnostics, pair = {}, {}
    for role, new_role, population in (('training', 'training', expected_training_ids_sha), ('inner', 'evaluation', expected_inner_ids_sha)):
        a, b = control[role], challenger[new_role]
        old_scores = u02_review_document(a, population, list(URGENCY_LABELS))
        new_scores = u02_review_document(b, population, list(URGENCY_LABELS))
        require(all(a[k] == b[k] for k in ('ids', 'truth', 'native_folds')), 'U02 review control/challenger rows differ')
        support = dict(Counter(control['training']['truth']))
        measured = {}
        for key, scores, source in (('control', old_scores, expected['control']), ('challenger', new_scores, expected)):
            item = urgency_score_diagnostics(a['truth'], scores, support, task_id=URGENCY_CANDIDATES[0],
                comparison_key=source['losses'][role]['comparison_key'], split_scope=role)
            item['loss']['task_id'] = source['losses'][role]['task_id']
            require(same_audit_values(item['metrics'], source[role + '_metrics'])
                    and same_audit_values(item['loss'], source['losses'][role]), 'U02 review saved score metric/loss mismatch')
            measured[key] = item
        diagnostics[role] = measured
        pair[role] = dict(ids=a['ids'], truth=a['truth'], native_folds=a['native_folds'],
            old=[URGENCY_LABELS[max(range(3), key=v.__getitem__)] for v in old_scores],
            new=[URGENCY_LABELS[max(range(3), key=v.__getitem__)] for v in new_scores])
    training, inner = pair['training'], pair['inner']
    require(set(training['ids']).isdisjoint(inner['ids']), 'U02 review training/inner row overlap')
    require(set(upstream) == set(inner['ids']), 'U02 review Category query coverage mismatch')
    cells = defaultdict(lambda: dict(rows=0, changed=0, rescued=0, harmed=0, new_U0_FP=0, removed_U0_FP=0,
                                    rescued_U0=0, lost_U0=0))
    totals = dict(cells['total'])
    for identity, truth, old, new, native_fold in zip(inner['ids'], inner['truth'], inner['old'], inner['new'], inner['native_folds'], strict=True):
        context = upstream[identity]
        require(context['native_fold'] == native_fold, 'U02 review upstream native fold mismatch')
        native = context['truth']
        alignment = ('unsupported_native_Category' if native not in CATEGORY else
                     'native_Category_match' if native == context['predicted'] else 'native_Category_mismatch')
        row = dict(rows=1, changed=int(old != new), rescued=int(old != truth and new == truth),
            harmed=int(old == truth and new != truth), new_U0_FP=int(truth != '0' and old != '0' and new == '0'),
            removed_U0_FP=int(truth != '0' and old == '0' and new != '0'),
            rescued_U0=int(truth == '0' and old != '0' and new == '0'), lost_U0=int(truth == '0' and old == '0' and new != '0'))
        for key in ('total', 'native_Category=' + native, 'predicted_Category=' + context['predicted'], alignment):
            for name, value in row.items(): cells[key][name] += value
    totals.update(cells.pop('total'))
    require(totals['rescued_U0'] - totals['lost_U0'] == expected['inner_metrics']['per_class'][0]['tp'] - expected['control']['inner_metrics']['per_class'][0]['tp']
            and totals['new_U0_FP'] - totals['removed_U0_FP'] == expected['inner_metrics']['per_class'][0]['fp'] - expected['control']['inner_metrics']['per_class'][0]['fp'],
            'U02 review U0 transition reconciliation failed')
    return dict(training=diagnostics['training'], inner=diagnostics['inner'], changes=totals,
        strata=dict(sorted(cells.items())), descriptive_strata_only=True, causal_attribution_claimed=False), inner['ids']


def u02_review_upstream(document, expected_training_ids_sha, expected_evaluation_ids_sha):
    require(document['fit_ids_sha256'] == expected_training_ids_sha, 'U02 review upstream fit ancestry mismatch')
    u02_review_document(document['training'], expected_training_ids_sha, CATEGORY, native_categories=True)
    scores = u02_review_document(document['evaluation'], expected_evaluation_ids_sha, CATEGORY, native_categories=True)
    require(set(document['training']['ids']).isdisjoint(document['evaluation']['ids']), 'U02 review upstream train/query overlap')
    return {identity: dict(truth=truth, predicted=CATEGORY[max(range(10), key=prob.__getitem__)], native_fold=native_fold)
            for identity, truth, prob, native_fold in zip(document['evaluation']['ids'], document['evaluation']['truth'],
                scores, document['evaluation']['native_folds'], strict=True)}


def u02_score_review(root, execution):
    require(identifier(execution).startswith('endava-r7-u02-review-'), 'Fresh U02 review ID required')
    runtime, prepared, manifest, parent, pins = u02_review_parent(root)
    folder, receipt = stage_paths(root, execution, 'category-context-review')
    attempt = folder.parent / 'u02-review-attempt.json'
    require(not folder.exists() and not receipt.exists() and not attempt.exists(), 'U02 review exists; no overwrite/retry')
    attempt_sha = durable_record(attempt, dict(execution=execution, run_manifest_sha256=U02_REVIEW_RUN_SHA,
        policy=research_stage_policy('category-context-review'), timestamp=stamp(), automatic_retry=False))
    pins[attempt.relative_to(root).as_posix()] = attempt_sha
    base = safe_path(root, 'runs/' + U02_REVIEW_RUN)
    def saved(name):
        pin = manifest['files'][name]
        relative = (base / name).relative_to(root).as_posix()
        raw = read(root, relative, pin)
        pins[relative] = pin
        return decode(raw)
    try:
        folds, seen, resources = [], Counter(), []
        for fold, expected in enumerate(parent['urgency']):
            require(expected['fold'] == fold, 'U02 review ordered matched folds required')
            old = prepared['controls'][fold]
            control = decode(read(root, old['score_path'], old['score_sha256']))
            pins[old['score_path']] = old['score_sha256']
            upstream, crossfit = {}, {}
            for role in ('CF0', 'CF1', 'CF2', 'FULL'):
                unit = next(v for v in runtime['units'] if v['id'] == f'U2-f{fold}-{role}-classifier')
                document = saved('jobs/' + unit['id'] + '/scratch/scores.json')
                part = u02_review_upstream(document, unit['fit_ids_sha256'], unit['evaluation_ids_sha256'])
                require(all(v['native_fold'] != str(fold) for v in part.values()), 'U02 review upstream outer query leakage')
                if role == 'FULL':
                    upstream = part
                else:
                    require(set(crossfit).isdisjoint(part), 'U02 review duplicate CF query predictions')
                    crossfit.update(part)
            challenger = saved(f'jobs/U2-f{fold}-URGENCY-classifier/scratch/scores.json')
            require(len(crossfit) == prepared['scopes'][fold]['all_type_scope']['training']['rows']
                    and set(challenger['training']['ids']) <= set(crossfit), 'U02 review incomplete CF training context')
            query_ids = challenger['evaluation']['ids']
            require(set(query_ids) <= set(upstream), 'U02 review missing full upstream query predictions')
            selected = {identity: upstream[identity] for identity in query_ids}
            pair, identities = u02_review_pair(control, challenger, selected,
                expected_training_ids_sha=expected['unit']['fit_ids_sha256'],
                expected_inner_ids_sha=expected['unit']['evaluation_ids_sha256'], expected=expected)
            seen.update(identities)
            folds.append(dict(fold=fold, **pair))
            print('R7_U02_SAVED_SCORE_REVIEW', fold, 'changed', pair['changes']['changed'], 'NO_FIT', flush=True)
        for unit, operation in zip(runtime['units'], parent['operations'], strict=True):
            worker = saved('jobs/' + unit['id'] + '/worker-result.json')
            require(worker['payload'] == operation and not operation['warnings'] and operation['blocked_fit_attempts'] == 0
                    and worker['monitor']['cleanup_verified_for_observed_processes'] is True, 'U02 review worker/monitor metadata drift')
            resources.append(dict(unit=unit['id'], kind=unit['kind'],
                elapsed_seconds=worker['monitor']['elapsed_seconds'],
                sampled_tree_peak_rss_bytes=worker['monitor']['sampled_tree_peak_rss_bytes'],
                worker_peak_rss_bytes=worker['monitor']['worker_peak_rss_bytes'],
                cleanup_verified=True))
        sources = {}
        for name in MEASUREMENT_SOURCES:
            path, pin = snapshot_source(root, name)
            sources[name] = dict(path=path, sha256=pin)
            pins[path] = pin
        means = {metric: {key: statistics.mean(f['inner'][key]['metrics'][metric] for f in folds)
                          for key in ('control', 'challenger')} for metric in ('macro', 'oracle_U0_AP')}
        changes = {key: sum(f['changes'][key] for f in folds) for key in folds[0]['changes']}
        report = dict(stage='9.7.R7.3.U02.REVIEW', status='matched_saved_score_review_completed_no_policy_change',
            policy=research_stage_policy('category-context-review'), acceptance_targets=TARGETS,
            run=U02_REVIEW_RUN, run_manifest_sha256=U02_REVIEW_RUN_SHA,
            runtime=U02_REVIEW_RUNTIME, runtime_manifest_sha256=U02_REVIEW_RUNTIME_SHA,
            folds=folds, means=means, fold_occurrence_changes=changes,
            unique_inner_Oracle_rows=len(seen), inner_fold_occurrences=sum(seen.values()),
            overlapping_inner_rows=sum(v > 1 for v in seen.values()), pooled_independent_OOF_allowed=False,
            screening=parent['screening'], screening_gate_changed=False, automatic_promotion=False,
            inner_E2E_metrics=None, threshold_search=False, prediction_rules_changed=False,
            resources=resources, historical_F0_resource_enforcement_verified=False,
            source_snapshots=sources, input_sha256=dict(pins), score_documents_read=18,
            model_or_embedding_bytes_read=False, original_train_read=False, raw_IDs_or_text_exported=False,
            original_group_isolation_replayed=False,
            group_isolation_basis='sealed preparation/runtime/run evidence; original group CSV not reread',
            native_Category_business_semantics_verified=False, human_label_verification_performed=False,
            training_curves_available=False, overfit_absence_proven=False,
            remaining_approved_classifier_fits=0, remaining_approved_feature_fits=0,
            nested_verification='not_run', nested_candidate_finalized=False)
        result = write_stage(root, execution, 'category-context-review', report, pins)
        result.update(means=means, fold_occurrence_changes=changes, remaining_approved_classifier_fits=0,
                      remaining_approved_feature_fits=0, model_or_embedding_bytes_read=False)
        return result
    except BaseException as exc:
        durable_record(folder.parent / 'u02-review-failure.json', dict(error=str(exc), preserve_attempt=True,
            new_fits=0, automatic_retry=False, timestamp=stamp()))
        raise


def u02_score_review_verify(root, execution):
    runtime, prepared, run_manifest, parent, expected = u02_review_parent(root)
    manifest, report = verify_stage(root, execution, 'category-context-review')
    require(report['run'] == U02_REVIEW_RUN and report['run_manifest_sha256'] == U02_REVIEW_RUN_SHA
            and report['runtime'] == U02_REVIEW_RUNTIME and report['runtime_manifest_sha256'] == U02_REVIEW_RUNTIME_SHA
            and report['screening'] == parent['screening'] and report['input_sha256'] == manifest['input_sha256']
            and report['remaining_approved_classifier_fits'] == report['remaining_approved_feature_fits'] == 0
            and report['score_documents_read'] == 18 and report['inner_E2E_metrics'] is None
            and report['nested_verification'] == 'not_run'
            and all(report[k] is False for k in ('screening_gate_changed', 'automatic_promotion', 'threshold_search',
                'prediction_rules_changed', 'model_or_embedding_bytes_read', 'original_train_read', 'raw_IDs_or_text_exported',
                'original_group_isolation_replayed',
                'pooled_independent_OOF_allowed', 'native_Category_business_semantics_verified', 'human_label_verification_performed',
                'training_curves_available', 'overfit_absence_proven', 'nested_candidate_finalized', 'historical_F0_resource_enforcement_verified')),
            'U02 review policy, screening or provenance changed')
    base = safe_path(root, 'runs/' + U02_REVIEW_RUN)
    for unit in runtime['units']:
        names = ['jobs/' + unit['id'] + '/worker-result.json']
        if unit['kind'] == 'classifier': names.append('jobs/' + unit['id'] + '/scratch/scores.json')
        for name in names: expected[(base / name).relative_to(root).as_posix()] = run_manifest['files'][name]
    for item in prepared['controls']: expected[item['score_path']] = item['score_sha256']
    folder, _ = stage_paths(root, execution, 'category-context-review')
    attempt = folder.parent / 'u02-review-attempt.json'
    raw = read(attempt.parent, attempt.name)
    value = decode(raw)
    require(value['execution'] == execution and value['run_manifest_sha256'] == U02_REVIEW_RUN_SHA
            and value['policy'] == research_stage_policy('category-context-review'), 'U02 review attempt linkage changed')
    expected[attempt.relative_to(root).as_posix()] = sha(raw)
    require(set(report['source_snapshots']) == set(MEASUREMENT_SOURCES), 'U02 review source closure mismatch')
    for name, item in report['source_snapshots'].items():
        require(item['path'] == 'artifacts/praktikum09/source-snapshots/' + item['sha256'] + '/' + name,
                'U02 review snapshot path mismatch')
        read(root, item['path'], item['sha256'])
        expected[item['path']] = item['sha256']
    require(expected == manifest['input_sha256'] and len(report['folds']) == 3
            and [v['fold'] for v in report['folds']] == [0, 1, 2] and len(report['resources']) == 27,
            'U02 review input allowlist/population mismatch')
    for item, reference in zip(report['folds'], parent['urgency'], strict=True):
        for role in ('training', 'inner'):
            for key, old in (('control', reference['control']), ('challenger', reference)):
                require(same_audit_values(item[role][key]['metrics'], old[role + '_metrics'])
                        and same_audit_values(item[role][key]['loss'], old['losses'][role]), 'U02 review diagnostic seal mismatch')
        require(item['descriptive_strata_only'] is True and item['causal_attribution_claimed'] is False,
                'U02 review strata are descriptive only')
    for metric in ('macro', 'oracle_U0_AP'):
        require(report['means'][metric] == {key: statistics.mean(f['inner'][key]['metrics'][metric] for f in report['folds'])
                                           for key in ('control', 'challenger')}, 'U02 review mean reconciliation failed')
    require(report['fold_occurrence_changes'] == {key: sum(f['changes'][key] for f in report['folds'])
            for key in report['folds'][0]['changes']}
            and report['inner_fold_occurrences'] == sum(v['inner']['challenger']['metrics']['n'] for v in report['folds'])
            and 0 < report['unique_inner_Oracle_rows'] <= report['inner_fold_occurrences']
            and 0 <= report['overlapping_inner_rows'] <= report['unique_inner_Oracle_rows']
            and report['inner_fold_occurrences'] - report['unique_inner_Oracle_rows'] >= report['overlapping_inner_rows'],
            'U02 review occurrence accounting drift')
    return dict(execution=execution, status=report['status'], policy=research_stage_policy('category-context-review'),
        remaining_approved_classifier_fits=0, remaining_approved_feature_fits=0,
        model_objects_loaded_this_invocation=0, original_train_reads_this_invocation=0,
        verification_scope='sealed_review_parent_metadata_and_sources_no_score_model_cache_or_original_train_replay')


FINAL_RECONCILIATION = 'artifacts/praktikum09/endava-r7/endava-r7-evidence-v1/reconciliation'
FINAL_RECONCILIATION_SHA = '92bdc81b5fd31791c19fc4a064865953c5d4c670dc4e1c5fe0a84026fa5eb13b'
FINAL_CONFIRMATION = 'RUN_LAST_ENDAVA_CYCLE_MAX_12_CLASSIFIER_24_FEATURE_FITS'
FINAL_TASKS = ('Category', 'Type', 'Urgency')
FINAL_RUNTIME_SOURCES = ('src/__init__.py', 'src/text.py', 'src/artifact_bundle.py', 'src/recovery_research.py')


def final_cycle_recipe():
    return dict(version='endava-last-fixed-cycle/1.0.0', candidate='R7-FINAL-CHI2-HGB',
        tasks=list(FINAL_TASKS), feature=dict(vectorizer='CountVectorizer', binary=True, ngram_range=[1, 2],
            min_df=2, max_features=60000, token_pattern=r'(?u)\b\w\w+\b', lowercase=True,
            selector='SelectKBest/chi2', k=1024, k_if_fewer_features='min(1024, vocabulary size)',
            own_task_training_only=True, fields=['subject', 'text'], input='combine_text/N00',
            selector_sample_weights=False, embedding_cache_used=False),
        classifier=dict(loss='log_loss', learning_rate=.05, max_iter=128, max_leaf_nodes=7, max_depth=3,
            min_samples_leaf=5, l2_regularization=5., max_features=1., max_bins=2, categorical_features=None,
            early_stopping=False, validation_fraction=None, warm_start=False, random_state=42, class_weight=None),
        weights='Category: own a02_weight_map; Type/Urgency: own inverse-frequency^0.75, mean1; no resampling',
        scope='three original frozen outer folds; fixed recipe, no hyperparameter/threshold/checkpoint search',
        selection='minimum sum of squared positive relative shortfalls over five unchanged targets; then max shortfall, E2E FP, fewer new heads, stable ID',
        selection_is_business_cost_model=False, nested_verification='not_run', nested_reserve_consumed=0,
        nested_reason='no new inner hyperparameter selection; adaptive historical comparison is explicitly not independent acceptance',
        curve_scope='post-fit staged inference CE; fixed128 stages, no outer-driven checkpoint selection',
        budget=dict(classifier_fits_max=12, feature_fits_max=24, outer_classifier_fits=9,
            conditional_full_train_classifier_fits_max=3, nested_inner_fits=0, calibration_fits=0, encoder_forwards=0),
        full_train_condition='only selected new heads; historical heads remain evidence references, never silently refitted',
        stop='one fixed method; close research after comparison even when targets remain unmet; no next experiment',
        timeout_seconds_per_head=600., rss_limit=2 * 1024**3, threads=1, backend='job',
        formal_freeze_authorized=False, validation_read=False, final_test_read=False, deployment_authorized=False)


def final_distance(vector):
    require(set(vector) == set(TARGETS) and all(type(v) in (float, int) and math.isfinite(v) and 0 <= v <= 1
                                             for v in vector.values()), 'Complete finite five-target vector required')
    deficits = {key: max(0., 1 - vector[key] / target) for key, target in TARGETS.items()}
    return dict(normalized_squared_shortfall=math.fsum(v * v for v in deficits.values()),
                worst_relative_shortfall=max(deficits.values()), deficits=deficits,
                observed_targets_pass=all(vector[k] >= target for k, target in TARGETS.items()))


def final_profile_order(profile):
    score = final_distance(profile['metrics'])
    return (score['normalized_squared_shortfall'], score['worst_relative_shortfall'],
            profile['e2e_U0']['fp'], len(profile['new_heads']), profile['id'])


def final_historical_profiles(candidates):
    comparable, excluded = [], []
    for value in candidates:
        if value.get('scope') != 'outer_adaptive_train_OOF':
            excluded.append(dict(id=value['id'], reason='not comparable outer OOF; inner screening is not pooled outer evidence'))
            continue
        require(value.get('status') is not None, 'Historical outer OOF candidate missing lifecycle status: ' + value['id'])
        if value['status'] not in ('completed', 'recorded') or value.get('macro') is None:
            excluded.append(dict(id=value['id'], reason='no completed or recorded aggregate metric evidence'))
            continue
        require(type(value['macro']) in (int, float) and math.isfinite(value['macro']) and 0 <= value['macro'] <= 1,
                'Historical outer macro is invalid')
        comparable.append(value)
    def reference(value):
        return dict(id=value['id'], source=value.get('source'), canonical_aggregate_sha256=sha(encode(value)),
                    reported_lifecycle=value['status'],
                    fingerprint_scope='aggregate metadata, not model bytes or raw row IDs', model_artifact_sha256=None)
    def best(task):
        rows = [v for v in comparable if v['task'] == task]
        require(rows, 'Missing completed historical task reference')
        return min(rows, key=lambda v: (-v['macro'], v['id']))
    category, gate = best('EC'), best('ET')
    category_aggregate = category['metrics'].get('oracle', category['metrics'])
    gate_aggregate = gate['metrics'].get('oracle', gate['metrics'])
    require(category_aggregate['n'] == 33986 and gate_aggregate['n'] == 33995, 'Historical reference population drift')
    profiles = []
    for value in comparable:
        if value['task'] != 'EU': continue
        oracle = value['metrics'].get('oracle', value['metrics'])
        outcome = value.get('fixed_gate_outcome')
        if value.get('fixed_gate_id') != gate['id'] or not outcome:
            excluded.append(dict(id=value['id'], reason='no complete same-gate E2E metadata; not ranked as a joint profile'))
            continue
        u0 = next(v for v in oracle['per_class'] if v['label'] in ('0', 'U0'))
        e2e = next(v for v in outcome['per_class'] if v['label'] in ('0', 'U0'))
        require(oracle['n'] == 9713 and outcome['n'] == 33995 and u0['support'] == e2e['support'] == 1171,
                'Historical Oracle/E2E support drift')
        vector = dict(category_macro=category['macro'], type_macro=gate['macro'], urgency_macro=value['macro'],
                      oracle_u0_recall=u0['recall'], e2e_u0_recall=e2e['recall'])
        e2e = dict(e2e, tn=33995 - e2e['tp'] - e2e['fp'] - e2e['fn'],
                   false_positive_rate=e2e['fp'] / (33995 - e2e['support']))
        profiles.append(dict(id='HIST-' + value['id'], heads=dict(Category=category['id'], Type=gate['id'], Urgency=value['id']),
            metrics=vector, distance=final_distance(vector), e2e_U0=e2e, oracle_U0=u0,
            oracle_U0_AP=value['metrics'].get('oracle_ap'), new_heads=[],
            historical_references=dict(Category=reference(category), Type=reference(gate), Urgency=reference(value)),
            evidence_scope='historical adaptive OOF metadata composite; not a new row-level replay or independent acceptance'))
    require(profiles, 'No complete historical same-gate five-target profile')
    return dict(category_reference=category['id'], type_reference=gate['id'],
                profiles=sorted(profiles, key=final_profile_order), excluded_incomplete=excluded,
                source_rows=len(candidates), comparable_outer_rows=len(comparable),
                original_status_fields_preserved=True)


def final_population(rows, folds, task, training_fold=None, *, full=False):
    require(task in FINAL_TASKS and (full or training_fold in range(3)), 'Final task/fold contract')
    population = list(range(len(rows))) if full else [i for i in range(len(rows)) if int(folds[i]['fold']) != training_fold]
    eligible = lambda i: rows[i]['category'] in CATEGORY if task == 'Category' else rows[i]['ticket_type'] == '0' if task == 'Urgency' else True
    training = [i for i in population if eligible(i)]
    query = [] if full else [i for i in range(len(rows)) if int(folds[i]['fold']) == training_fold]
    key = dict(Category='category', Type='ticket_type', Urgency='urgency')[task]
    labels = CATEGORY if task == 'Category' else list(URGENCY_LABELS) if task == 'Urgency' else ['0', '1']
    support = dict(Counter(rows[i][key] for i in training))
    require(set(support) == set(labels) and all(v > 0 for v in support.values())
            and {folds[i]['group'] for i in training}.isdisjoint(folds[i]['group'] for i in query),
            'Final training class missing or frozen group leakage; no resampling')
    if task == 'Category':
        weights = a02_weight_map([rows[i][key] for i in training])
    else:
        n = sum(support.values())
        raw = {c: (n / (len(support) * count)) ** .75 for c, count in support.items()}
        scale = sum(raw[c] * count for c, count in support.items()) / n
        weights = {c: value / scale for c, value in raw.items()}
    return training, query, dict(task=task, fold=None if full else training_fold, full_train=full,
        training_rows=len(training), query_rows=len(query), target_support=support, labels=labels,
        training_ids_sha256=ids_sha([rows[i]['id'] for i in training]), query_ids_sha256=ids_sha([rows[i]['id'] for i in query]),
        training_membership_sha256=sha(encode([[rows[i]['id'], folds[i]['fold'], folds[i]['group'], rows[i][key]] for i in training])),
        training_group_count=len({folds[i]['group'] for i in training}), group_overlap=0, weights=weights)


def final_head_units(scopes):
    require(len(scopes) == 12 and [(s['fold'], s['task'], s['full_train']) for s in scopes] ==
            [(f, task, False) for f in range(3) for task in FINAL_TASKS] + [(None, task, True) for task in FINAL_TASKS],
            'Nine ordered outer and three conditional full scopes required')
    return [dict(id=('FINAL-' if s['full_train'] else 'F' + str(s['fold']) + '-') + s['task'], scope=s,
                 conditional=s['full_train']) for s in scopes]


def final_input(records):
    from src.text import combine_text
    require(isinstance(records, list) and records and all(isinstance(r, dict) and set(r) == {'subject', 'text'}
            and all(isinstance(r[k], str) for k in ('subject', 'text')) for r in records),
            'Final pipeline accepts subject/text strings only; native targets are not inputs')
    return [combine_text(r['subject'], r['text']) for r in records]


class FinalTextPipeline:
    """Полная text-only pipeline; fit API отсутствует."""
    def __init__(self, vectorizer, selector, classifier):
        self.vectorizer, self.selector, self.classifier = vectorizer, selector, classifier

    @property
    def classes_(self):
        return self.classifier.classes_

    def transform(self, records):
        return self.selector.transform(self.vectorizer.transform(final_input(records))).toarray()

    def predict_proba(self, records):
        return self.classifier.predict_proba(self.transform(records))

    def predict(self, records):
        return self.classifier.predict(self.transform(records))


def final_probe_records():
    return [dict(subject='Network unavailable', text='Cannot connect to the office network.'),
            dict(subject='Запрос доступа', text='Прошу предоставить доступ к рабочему приложению.'),
            dict(subject='', text='The application reports an error when opening a document.')]


def final_generic_metrics(truth, predicted, labels):
    require(truth and len(truth) == len(predicted) and set(truth) <= set(labels) and set(predicted) <= set(labels),
            'Final metric target alignment')
    cm = [[0] * len(labels) for _ in labels]
    for a, b in zip(truth, predicted, strict=True): cm[labels.index(a)][labels.index(b)] += 1
    per = []
    for j, label in enumerate(labels):
        tp = cm[j][j]; fn = sum(cm[j]) - tp; fp = sum(row[j] for row in cm) - tp; tn = len(truth) - tp - fn - fp
        per.append(dict(label=label, support=tp + fn, tp=tp, fn=fn, fp=fp, tn=tn,
            precision=tp / (tp + fp) if tp + fp else 0., recall=tp / (tp + fn) if tp + fn else 0.,
            f1=2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0., false_positive_rate=fp / (fp + tn) if fp + tn else 0.))
    return dict(n=len(truth), labels=list(labels), confusion_matrix=cm, per_class=per,
        macro=statistics.mean(v['f1'] for v in per), weighted=sum(v['f1'] * v['support'] for v in per) / len(truth),
        accuracy=sum(a == b for a, b in zip(truth, predicted, strict=True)) / len(truth))


def final_joint_metrics(documents, rows, folds):
    require(set(documents) == set(FINAL_TASKS), 'Final three-head OOF documents required')
    measured, lookup = {}, {}
    for task in FINAL_TASKS:
        document = documents[task]
        require(document['ids'] == [r['id'] for r in rows] and document['native_folds'] == [f['fold'] for f in folds]
                and len(document['predicted']) == len(rows), 'Final full frozen OOF ordering drift')
        labels = CATEGORY if task == 'Category' else ['0', '1'] if task == 'Type' else list(URGENCY_LABELS)
        probability_rows(document['scores'], document['classes'], labels)
        require(len(document['scores']) == len(rows)
                and document['predicted'] == [document['classes'][max(range(len(document['classes'])), key=p.__getitem__)]
                                              for p in document['scores']], 'Final native score/prediction alignment drift')
        indices = [i for i in range(len(rows)) if rows[i]['category'] in CATEGORY] if task == 'Category' else \
                  [i for i in range(len(rows)) if rows[i]['ticket_type'] == '0'] if task == 'Urgency' else list(range(len(rows)))
        key = dict(Category='category', Type='ticket_type', Urgency='urgency')[task]
        measured[task] = final_generic_metrics([rows[i][key] for i in indices], [document['predicted'][i] for i in indices], labels)
        lookup[task] = document['predicted']
    truth = [r['urgency'] for r in rows]
    routed = [lookup['Urgency'][i] if lookup['Type'][i] == '0' else '3' for i in range(len(rows))]
    e2e = final_generic_metrics(truth, routed, ['0', '1', '2', '3'])
    u0 = measured['Urgency']['per_class'][0]
    oracle = [i for i in range(len(rows)) if rows[i]['ticket_type'] == '0']
    p0 = probability_rows(documents['Urgency']['scores'], documents['Urgency']['classes'], list(URGENCY_LABELS))
    vector = dict(category_macro=measured['Category']['macro'], type_macro=measured['Type']['macro'],
        urgency_macro=measured['Urgency']['macro'], oracle_u0_recall=u0['recall'], e2e_u0_recall=e2e['per_class'][0]['recall'])
    return dict(metrics=vector, distance=final_distance(vector), heads=measured, E2E=e2e,
        oracle_U0_AP=average_precision_grouped([rows[i]['urgency'] == '0' for i in oracle], [p0[i][0] for i in oracle]),
        e2e_U0=e2e['per_class'][0], scope='adaptive frozen-train three-fold OOF; not independent final acceptance')


def final_candidate_profiles(history, joint):
    profiles = list(history['profiles'])
    base_category = profiles[0]['metrics']['category_macro']
    for source in history['profiles']:
        if joint['metrics']['category_macro'] > base_category:
            p = dict(source, id='NEW-CATEGORY+' + source['id'], heads=dict(source['heads'], Category='R7-FINAL-CHI2-HGB'),
                     metrics=dict(source['metrics'], category_macro=joint['metrics']['category_macro']), new_heads=['Category'])
            p['historical_references'] = {k: v for k, v in source.get('historical_references', {}).items() if k != 'Category'}
            p['distance'] = final_distance(p['metrics']); profiles.append(p)
    for use_new_category in (False, True):
        p = dict(id='NEW-TYPE-URGENCY' + ('+CATEGORY' if use_new_category else ''),
            heads=dict(Category='R7-FINAL-CHI2-HGB' if use_new_category else history['category_reference'],
                       Type='R7-FINAL-CHI2-HGB', Urgency='R7-FINAL-CHI2-HGB'),
            metrics=dict(joint['metrics'], category_macro=joint['metrics']['category_macro'] if use_new_category else base_category),
            e2e_U0=joint['e2e_U0'], new_heads=['Category', 'Type', 'Urgency'] if use_new_category else ['Type', 'Urgency'],
            historical_references={} if use_new_category else {k: v for k, v in history['profiles'][0].get('historical_references', {}).items() if k == 'Category'},
            evidence_scope='new adaptive OOF; historical Category component is an independent-head metric reference')
        p['distance'] = final_distance(p['metrics']); profiles.append(p)
    return sorted(profiles, key=final_profile_order)


def final_cycle_paths(root, execution):
    require(re.fullmatch(r'p097final-[A-Za-z0-9-]{1,60}', execution) is not None, 'Fresh final-cycle run ID required')
    return safe_path(root, 'runs/' + execution)


def final_cycle_shared(root, name):
    require(name in ('authorization.json', 'claim.json'), 'Final shared member outside allowlist')
    return safe_path(root, 'artifacts/praktikum09/endava-r7/final-cycle-' + name)


def final_cycle_prepare(root, execution, *, repair=False):
    require(identifier(execution).startswith('endava-r7-final-cycle-'), 'Final-cycle preparation ID required')
    folder, receipt = stage_paths(root, execution, 'final-cycle')
    attempt = folder.parent / 'final-cycle-attempt.json'
    failure = folder.parent / 'final-cycle-failure.json'
    require(not folder.exists() and not receipt.exists() and not final_cycle_shared(root, 'claim.json').exists()
            and not final_cycle_shared(root, 'authorization.json').exists(), 'Final cycle exists/claimed/authorized; no retry')
    pins = {CONFIG: CONFIG_SHA}
    recovery = None
    if repair:
        require(attempt.exists() and failure.exists(), 'Final repair requires the preserved failed zero-fit attempt')
        attempt_raw, failure_raw = read(attempt.parent, attempt.name), read(failure.parent, failure.name)
        previous, failed = decode(attempt_raw), decode(failure_raw)
        require(previous['execution'] == execution and previous['recipe'] == final_cycle_recipe()
                and previous['starting_completed_fits'] == 420 and previous['automatic_retry'] is False
                and failed['error'] == "'status'" and failed['preserve_attempt'] is True
                and failed['automatic_retry'] is False, 'Repair is restricted to the known status-schema failure with unchanged recipe')
        _, completed_review = stage_paths(root, 'endava-r7-u02-review-v1', 'category-context-review')
        review_raw = read(completed_review.parent, completed_review.name)
        review_value = decode(review_raw)
        require(review_value['policy'] == research_stage_policy('category-context-review'), 'Repair requires the completed zero-fit U02 review')
        started = folder.parent / 'final-cycle-repair-started.json'
        require(not started.exists(), 'Final repair already attempted; inspect recovery failure before proceeding')
        links = {'attempt': dict(path=attempt.relative_to(root).as_posix(), sha256=sha(attempt_raw)),
                 'failure': dict(path=failure.relative_to(root).as_posix(), sha256=sha(failure_raw)),
                 'completed_review_receipt': dict(path=completed_review.relative_to(root).as_posix(), sha256=sha(review_raw))}
        started_sha = durable_record(started, dict(execution=execution, evidence=links,
            recipe_sha256=sha(encode(final_cycle_recipe())), current_source_sha256=sha(read(root, 'src/recovery_research.py')),
            reason='status-schema correction; continue unfinished preparation and reuse completed U02 review',
            new_fits=0, manual_zero_fit_recovery=True, automatic_retry=False, timestamp=stamp()))
        recovery = dict(links, repair_started=dict(path=started.relative_to(root).as_posix(), sha256=started_sha))
        pins.update({v['path']: v['sha256'] for v in recovery.values()})
    else:
        require(not attempt.exists() and not failure.exists(), 'Final preparation exists; no overwrite/retry; inspect failure')
        pins[attempt.relative_to(root).as_posix()] = durable_record(attempt, dict(execution=execution, recipe=final_cycle_recipe(),
            starting_completed_fits=420, automatic_retry=False, timestamp=stamp()))
    try:
        review_id = 'endava-r7-u02-review-v1'
        review_folder, review_receipt = stage_paths(root, review_id, 'category-context-review')
        if not review_receipt.exists():
            require(not repair, 'Completed U02 review missing; repair must not repeat it')
            u02_score_review(root, review_id)
        u02_score_review_verify(root, review_id)
        review_raw = read(review_folder, 'manifest.json')
        pins[(review_folder / 'manifest.json').relative_to(root).as_posix()] = sha(review_raw)
        recon_raw = read(root, FINAL_RECONCILIATION + '/manifest.json', FINAL_RECONCILIATION_SHA)
        recon_manifest = decode(recon_raw)
        recon = decode(read(root, FINAL_RECONCILIATION + '/report.json', recon_manifest['files']['report.json']))
        pins[FINAL_RECONCILIATION + '/manifest.json'] = sha(recon_raw)
        pins[FINAL_RECONCILIATION + '/report.json'] = recon_manifest['files']['report.json']
        history = final_historical_profiles(recon['candidates'])
        configuration_data, _ = configuration(root)
        old_source = next(v for v in configuration_data['sources'] if v['run'] == CATEGORY_MIX_RUNS['R6-A02'])
        old_manifest_name = old_source['run'] + '/manifest.json'
        old_manifest = decode(read(root, old_manifest_name, old_source['manifest_sha256']))
        old_meta_name = old_source['run'] + '/metadata.json'
        old_meta = decode(read(root, old_meta_name, old_manifest['files']['metadata.json']))
        require(old_meta['train_sha256'] == FROZEN[TRAIN] and old_meta['fold_sha256'] == FROZEN[FOLDS],
                'Historical closest-reference frozen train/fold fingerprint mismatch')
        pins[old_manifest_name] = old_source['manifest_sha256']
        pins[old_meta_name] = old_manifest['files']['metadata.json']
        require(not any('HistGradientBoosting' in json.dumps(v.get('spec')) for v in recon['candidates']),
                'Historical fixed tree recipe may already exist; stop novelty review')
        rows, folds, frozen = frozen_rows(root)
        pins.update(frozen)
        scopes = [final_population(rows, folds, task, fold)[2] for fold in range(3) for task in FINAL_TASKS]
        scopes.extend(final_population(rows, folds, task, full=True)[2] for task in FINAL_TASKS)
        sources = {}
        for name in URGENCY_EXECUTION_SOURCES:
            path, pin = snapshot_source(root, name); sources[name] = dict(path=path, sha256=pin); pins[path] = pin
        report = dict(stage='9.7.R7.FINAL.PREP', status='last_fixed_method_prepared_not_authorized',
            execution=execution, policy=research_stage_policy('final-cycle'), acceptance_targets=TARGETS,
            recipe=final_cycle_recipe(), scopes=scopes, units=final_head_units(scopes), history=history,
            U02_review=review_id, environment=feature_environment(root), source_snapshots=sources,
            input_sha256=dict(pins), allocated_fits=0, training_ready=False, preparation_repair=recovery,
            next_research_cycle_authorized=False, historical_row_level_replay_performed=False,
            historical_joint_comparison_scope='sealed same-gate metrics; exact new pipeline is not independently accepted')
        result = write_stage(root, execution, 'final-cycle', report, pins)
        result.update(closest_historical_reference=history['profiles'][0], classifier_fits_max=12, feature_fits_max=24,
                      nested_inner_fits=0, unused_nested_inner_fits=24, training_ready=False, allocated_fits=0,
                      research_closes_after_this_cycle=True, preparation_repaired=repair, completed_U02_review_reused=True)
        return result
    except BaseException as exc:
        failure_name = 'final-cycle-repair-failure.json' if repair else 'final-cycle-failure.json'
        durable_record(folder.parent / failure_name, dict(error=str(exc), preserve_attempt=True, automatic_retry=False))
        raise


def final_cycle_prepared(root, execution):
    manifest, report = verify_stage(root, execution, 'final-cycle')
    require(report['execution'] == execution and report['recipe'] == final_cycle_recipe()
            and report['units'] == final_head_units(report['scopes']) and report['input_sha256'] == manifest['input_sha256']
            and report['allocated_fits'] == 0 and report['training_ready'] is report['next_research_cycle_authorized'] is False,
            'Final-cycle prepared recipe/policy changed')
    require(set(report['source_snapshots']) == set(URGENCY_EXECUTION_SOURCES), 'Final source closure mismatch')
    for name, item in report['source_snapshots'].items():
        require(item['path'] == 'artifacts/praktikum09/source-snapshots/' + item['sha256'] + '/' + name,
                'Final source snapshot path drift')
        read(root, item['path'], item['sha256'])
    recovery = report.get('preparation_repair')
    if recovery is not None:
        require(set(recovery) == {'attempt', 'failure', 'completed_review_receipt', 'repair_started'}, 'Final recovery evidence closure mismatch')
        folder, _ = stage_paths(root, execution, 'final-cycle')
        _, review_receipt = stage_paths(root, 'endava-r7-u02-review-v1', 'category-context-review')
        paths = dict(attempt=folder.parent / 'final-cycle-attempt.json', failure=folder.parent / 'final-cycle-failure.json',
                     completed_review_receipt=review_receipt, repair_started=folder.parent / 'final-cycle-repair-started.json')
        records = {}
        for name, item in recovery.items():
            require(item['path'] == paths[name].relative_to(root).as_posix()
                    and manifest['input_sha256'][item['path']] == item['sha256'], 'Final recovery evidence pin/path mismatch')
            records[name] = decode(read(root, item['path'], item['sha256']))
        fixed = records['repair_started']
        require(records['attempt']['execution'] == execution and records['attempt']['recipe'] == report['recipe']
                and records['attempt']['starting_completed_fits'] == 420 and records['failure']['error'] == "'status'"
                and fixed['execution'] == execution and fixed['new_fits'] == 0 and fixed['manual_zero_fit_recovery'] is True
                and fixed['evidence'] == {k: v for k, v in recovery.items() if k != 'repair_started'}
                and fixed['recipe_sha256'] == sha(encode(report['recipe']))
                and fixed['current_source_sha256'] == report['source_snapshots']['src/recovery_research.py']['sha256'],
                'Final recovery changed scientific recipe, source or failed evidence')
    require(report['history']['profiles'] == sorted(report['history']['profiles'], key=final_profile_order), 'Final historical order drift')
    return report


def final_cycle_authorize(root, parent, run, confirmation):
    require(confirmation == FINAL_CONFIRMATION, 'Exact last-cycle maximum12 classifier/24 feature confirmation required')
    final_cycle_paths(root, run)
    report = final_cycle_prepared(root, parent)
    require(not final_cycle_shared(root, 'claim.json').exists() and not final_cycle_paths(root, run).exists(), 'Final cycle already claimed')
    require(not (Path.home() / 'Downloads' / ('Endava_Final_Research_' + run + '.zip')).exists(),
            'Final archive filename already exists; stop before training')
    folder, _ = stage_paths(root, parent, 'final-cycle')
    grant = dict(version='endava-last-cycle-grant/1.0.0', confirmation=confirmation, parent=parent, run=run,
        preparation_sha256=sha(read(folder, 'manifest.json')), recipe=report['recipe'], units=report['units'],
        acceptance_targets=TARGETS, starting_completed_fits=420, nested_inner_fits=0, unused_nested_inner_fits=24,
        source_sha256={n: v['sha256'] for n, v in report['source_snapshots'].items()},
        validation_read=False, final_test_read=False, formal_freeze_authorized=False, deployment_authorized=False)
    return dict(run=run, authorization_sha256=durable_record(final_cycle_shared(root, 'authorization.json'), grant),
                classifier_fits_max=12, feature_fits_max=24, nested_inner_fits=0, new_fits=0)


def final_cycle_authority(root, parent, run, grant_sha, *, live=True):
    require(isinstance(grant_sha, str) and re.fullmatch('[0-9a-f]{64}', grant_sha) is not None,
            'Final-cycle authorization SHA required before any original input access')
    final_cycle_paths(root, run)
    report = final_cycle_prepared(root, parent)
    path = final_cycle_shared(root, 'authorization.json')
    grant = decode(read(path.parent, path.name, grant_sha))
    folder, _ = stage_paths(root, parent, 'final-cycle')
    require(grant == dict(version='endava-last-cycle-grant/1.0.0', confirmation=FINAL_CONFIRMATION, parent=parent, run=run,
        preparation_sha256=sha(read(folder, 'manifest.json')), recipe=report['recipe'], units=report['units'],
        acceptance_targets=TARGETS, starting_completed_fits=420, nested_inner_fits=0, unused_nested_inner_fits=24,
        source_sha256={n: v['sha256'] for n, v in report['source_snapshots'].items()}, validation_read=False,
        final_test_read=False, formal_freeze_authorized=False, deployment_authorized=False), 'Final-cycle exact grant mismatch')
    if live:
        require(feature_environment(root) == report['environment'], 'Final-cycle environment changed')
        for name, item in report['source_snapshots'].items(): read(root, name, item['sha256'])
    return report, grant


def final_ledger(root, run, units):
    base = final_cycle_paths(root, run)
    operations = []
    for unit in units:
        for phase in ('count', 'select', 'classifier'):
            scratch = base / 'jobs' / unit['id'] / 'scratch'
            names = [phase + '-operation-' + suffix + '.json' for suffix in ('started', 'returned')]
            started, returned = [(scratch / name).exists() for name in names]
            require(not returned or started, 'Final returned operation without start')
            for name, exists in zip(names, (started, returned), strict=True):
                if not exists: continue
                value = decode(read(scratch, name))
                require(value['identity']['run'] == run and value['identity']['unit'] == unit['id']
                        and value['identity']['phase'] == phase
                        and value['kind'] == ('classifier' if phase == 'classifier' else 'feature'), 'Final ledger identity drift')
                if name == names[1]: require(value['status'] == 'fit_returned' and value['completed_operation_units'] == 1,
                                           'Final return receipt invalid')
            operations.append(dict(unit=unit['id'], phase=phase, started=started, returned=returned,
                                   unresolved=started and not returned))
    classifiers = sum(v['returned'] for v in operations if v['phase'] == 'classifier')
    features = sum(v['returned'] for v in operations if v['phase'] != 'classifier')
    require(classifiers <= 12 and features <= 24, 'Final budget exceeded')
    return dict(starting_completed_fits=420, completed_fits=420 + classifiers, new_completed_classifier_fits=classifiers,
        new_completed_feature_fits=features, unresolved_attempts=sum(v['unresolved'] for v in operations),
        operations=operations, unused_nested_inner_fits=24, automatic_retry=False, claim_may_be_deleted=False)


def final_loss(truth, probabilities, classes, weights):
    probabilities = probability_rows(probabilities, classes, classes)
    require(truth and len(truth) == len(probabilities) and set(truth) <= set(classes)
            and set(weights) == set(classes) and all(type(v) in (int, float) and math.isfinite(v) and v > 0 for v in weights.values()),
            'Final CE alignment/weights')
    losses = [-math.log(max(row[classes.index(label)], 1e-15)) for label, row in zip(truth, probabilities, strict=True)]
    total = sum(weights[label] for label in truth)
    return dict(rows=len(truth), natural_CE_without_L2=math.fsum(losses) / len(truth),
        weighted_CE_without_L2=math.fsum(weights[label] * loss for label, loss in zip(truth, losses, strict=True)) / total,
        weights_derived_from_query_labels=False, L2_included=False)


def final_fit_guard(base, vectorizer, selector, classifier, label_encoder, bin_mapper, label_binarizer):
    originals = dict(count=vectorizer.fit_transform, select=selector.fit, classifier=classifier.fit)
    classes, pending = {base}, [base]
    while pending:
        for cls in pending.pop().__subclasses__():
            if cls not in classes: classes.add(cls); pending.append(cls)
    counter = dict(fit_attempts=0)
    disable_feature_fits(classes - {label_encoder, bin_mapper, label_binarizer}, counter)
    return originals, counter


def final_worker_authority(root, request, path):
    prepared, grant = final_cycle_authority(root, request['parent'], request['run'], request['authorization_sha256'])
    unit = next((v for v in prepared['units'] if v['id'] == request['unit']['id']), None)
    require(unit == request['unit'] and unit is not None and request['root'] == str(root)
            and request['mode'] in ('final-head', 'final-reload'), 'Final unplanned worker')
    base = final_cycle_paths(root, request['run'])
    expected = base / ('reload/' if request['mode'] == 'final-reload' else 'jobs/') / unit['id'] / 'request.json'
    ticket = decode(read(path.parent, 'ticket.json'))
    claim_path = final_cycle_shared(root, 'claim.json')
    claim_raw = read(claim_path.parent, claim_path.name)
    claim = decode(claim_raw)
    started = decode(read(base, 'run-started.json'))
    require(path == expected and ticket['request_sha256'] == sha(encode(request))
            and claim['run'] == request['run'] and claim['parent'] == request['parent']
            and claim['authorization_sha256'] == request['authorization_sha256']
            and started['claim_sha256'] == sha(claim_raw), 'Final claim/ticket mismatch')
    if unit['conditional']:
        decision = decode(read(base, 'decision.json', request['decision_sha256']))
        require(unit['scope']['task'] in decision['selected']['new_heads'], 'Final full-train head not selected')
    return prepared, unit


def final_worker(request_name, request_sha, token):
    import os
    import sys
    from src.process_monitor import handshake
    from src.artifact_bundle import inference_guard, verified_deserialize
    handshake(token)
    root = Path(__file__).resolve().parents[1]
    require(re.fullmatch(r'runs/p097final-[A-Za-z0-9-]{1,60}/(?:jobs|reload)/(?:F[012]|FINAL)-(?:Category|Type|Urgency)/request.json',
                         request_name) is not None, 'Final request path outside allowlist')
    path = safe_path(root, request_name)
    request = decode(read(root, request_name, request_sha))
    prepared, unit = final_worker_authority(root, request, path)
    scratch = path.parent / 'scratch'
    require(not scratch.exists(), 'Final worker scratch exists; no retry')
    scratch.mkdir()
    mode = request['mode']
    pipeline_raw, original_probe, model_pin = None, None, None
    if mode == 'final-reload':
        job = final_cycle_paths(root, request['run']) / 'jobs' / unit['id']
        previous = decode(read(job, 'worker-result.json', request['worker_result_sha256']))['payload']
        require(previous['unit'] == unit and previous['identity']['authorization_sha256'] == request['authorization_sha256'],
                'Final independent reload source mismatch')
        model_pin = previous['artifacts']['pipeline.joblib']
        pipeline_raw = u02_binary(root, (job / 'scratch/pipeline.joblib').relative_to(root).as_posix(), model_pin)
        original_probe = decode(read(job / 'scratch', 'pre-save-probe.json', previous['artifacts']['pre-save-probe.json']))
    else:
        rows, folds, _ = frozen_rows(root)
        training, query, actual = final_population(rows, folds, unit['scope']['task'], unit['scope']['fold'], full=unit['conditional'])
        require(actual == unit['scope'], 'Final worker own-training scope changed')
        train_records = [{k: rows[i][k] for k in ('subject', 'text')} for i in training]
        query_records = [{k: rows[i][k] for k in ('subject', 'text')} for i in query]
    # Загрузить trusted local text module до filesystem guard, включая возможный pyc.
    from src.text import combine_text
    inference_guard([Path(sys.prefix), Path(sys.base_prefix), scratch], [root / name for name in URGENCY_EXECUTION_SOURCES], scratch)
    import numpy as np
    import joblib
    from sklearn.base import BaseEstimator
    from sklearn.feature_extraction.text import CountVectorizer
    from sklearn.feature_selection import SelectKBest, chi2
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.ensemble._hist_gradient_boosting.binning import _BinMapper
    from sklearn.preprocessing import LabelEncoder, LabelBinarizer
    from threadpoolctl import threadpool_limits
    originals, counter = final_fit_guard(BaseEstimator, CountVectorizer, SelectKBest, HistGradientBoostingClassifier, LabelEncoder, _BinMapper, LabelBinarizer)
    if mode == 'final-reload': disable_feature_fits([LabelEncoder, _BinMapper, LabelBinarizer], counter)
    artifacts = {}
    def blob(name, raw):
        artifacts[name] = u02_write_blob(scratch / name, raw)
        return artifacts[name]
    def record(name, value): return blob(name, encode(value))
    def dump(name, value):
        stream = io.BytesIO(); joblib.dump(value, stream, compress=3)
        return blob(name, stream.getvalue()), stream.getvalue()
    def snapshot(model):
        return dict(classes=model.classes_.tolist(), predicted=model.predict(final_probe_records()).tolist(),
                    scores=model.predict_proba(final_probe_records()).tolist())
    with threadpool_limits(limits=1):
        if mode == 'final-reload':
            model = verified_deserialize(pipeline_raw, model_pin, joblib.load)
            require(type(model) is FinalTextPipeline and same_audit_values(snapshot(model), original_probe),
                    'Final independent process save/load parity failed')
            batch = snapshot(model)
            single = [model.predict_proba([record]).tolist()[0] for record in final_probe_records()]
            reverse = model.predict_proba(list(reversed(final_probe_records()))).tolist()[::-1]
            require(same_audit_values(single, batch['scores']) and same_audit_values(reverse, batch['scores'])
                    and same_audit_values(snapshot(model), batch), 'Final batch/order/deterministic inference parity failed')
            corrupt_loader_calls = []
            try:
                verified_deserialize(pipeline_raw + b'corruption', model_pin, lambda _: corrupt_loader_calls.append(True))
            except ValueError:
                require(not corrupt_loader_calls, 'Corrupt artifact reached a loader')
            else:
                raise ValueError('Final corrupt artifact was not rejected')
            payload = dict(unit=unit, status='independent_reload_passed', pipeline_sha256=model_pin,
                new_fits=0, classifier_objects_loaded=1, feature_objects_loaded=2,
                blocked_fit_attempts=counter['fit_attempts'], offline_loading=True, validation_read=False, final_test_read=False)
            payload['controls'] = dict(batch_single_parity=True, input_order_invariance=True, deterministic_inference=True,
                independent_process_loading=True, artifact_corruption_rejected_before_loader=True,
                synthetic_inputs_without_ground_truth=True, accuracy_claimed=False)
            require(counter['fit_attempts'] == 0, 'Fit attempted during independent reload')
        else:
            scope, recipe = unit['scope'], prepared['recipe']
            task = scope['task']; target = dict(Category='category', Type='ticket_type', Urgency='urgency')[task]
            truth = [rows[i][target] for i in training]
            vectorizer = CountVectorizer(binary=True, ngram_range=(1, 2), min_df=2, max_features=60000,
                                         token_pattern=recipe['feature']['token_pattern'], lowercase=True)
            identity = dict(run=request['run'], unit=unit['id'], parent=request['parent'], request_sha256=request_sha,
                            authorization_sha256=request['authorization_sha256'])
            warnings_seen = []
            def operation(phase, callback):
                value, receipt = urgency_operation(callback, lambda name, value: record(phase + '-' + name, value),
                    dict(identity, phase=phase), 'classifier' if phase == 'classifier' else 'feature')
                warnings_seen.extend(receipt['warnings'])
                return value
            counts = operation('count', lambda: originals['count'](vectorizer, final_input(train_records)))
            dump('vectorizer.joblib', vectorizer)
            require(not warnings_seen and counts.shape[1] > 0 and np.isfinite(counts.data).all()
                    and (counts.data == 1).all(), 'Final binary CountVectorizer contract/warning')
            selector = SelectKBest(chi2, k=min(1024, counts.shape[1]))
            operation('select', lambda: originals['select'](selector, counts, truth))
            dump('selector.joblib', selector)
            require(not warnings_seen, 'Final selector returned with warnings; preserved')
            x = selector.transform(counts).toarray().astype(np.float64)
            query_x = selector.transform(vectorizer.transform(final_input(query_records))).toarray().astype(np.float64) if query else None
            model = HistGradientBoostingClassifier(**recipe['classifier'])
            weights = np.asarray([scope['weights'][v] for v in truth], dtype=np.float64)
            operation('classifier', lambda: originals['classifier'](model, x, truth, sample_weight=weights))
            pipeline = FinalTextPipeline(vectorizer, selector, model)
            before = snapshot(pipeline)
            record('pre-save-probe.json', before)
            pin, raw = dump('pipeline.joblib', pipeline)
            restored = verified_deserialize(raw, pin, joblib.load)
            require(same_audit_values(snapshot(restored), before), 'Final same-process fresh save/load parity failed')
            record('serialization.json', dict(pipeline_sha256=pin, fresh_save_load_parity=True,
                historical_pre_save_evidence_created=False, pre_save_probe_sha256=sha(encode(before)), new_fits=0))
            require(not warnings_seen and model.n_iter_ == 128 and not model.do_early_stopping_, 'Final HGB warning/iteration/early stopping drift')
            classes = model.classes_.tolist()
            require(set(classes) == set(scope['labels']), 'Final native classifier classes drift')
            train_scores = model.predict_proba(x).tolist()
            train_predictions = model.predict(x).tolist()
            train_loss = final_loss(truth, train_scores, classes, scope['weights'])
            train_metrics = final_generic_metrics(truth, train_predictions, scope['labels'])
            query_document, query_metrics, query_loss = None, None, None
            eligible = []
            if query:
                query_scores = model.predict_proba(query_x).tolist()
                query_predictions = model.predict(query_x).tolist()
                query_document = dict(ids=[rows[i]['id'] for i in query], native_folds=[folds[i]['fold'] for i in query],
                    scores=query_scores, predicted=query_predictions, classes=classes)
                eligible = [j for j, i in enumerate(query) if rows[i][target] in scope['labels']]
                query_truth = [rows[query[j]][target] for j in eligible]
                query_metrics = final_generic_metrics(query_truth, [query_predictions[j] for j in eligible], scope['labels'])
                query_loss = final_loss(query_truth, [query_scores[j] for j in eligible], classes, scope['weights'])
            curves = []
            query_stages = iter(model.staged_predict_proba(query_x[eligible])) if eligible else None
            for stage, train_stage in enumerate(model.staged_predict_proba(x), 1):
                query_stage = next(query_stages) if query_stages is not None else None
                if stage != 1 and stage % 16: continue
                curves.append(dict(stage=stage, training=final_loss(truth, train_stage.tolist(), classes, scope['weights']),
                    outer=None if query_stage is None else final_loss(query_truth, query_stage.tolist(), classes, scope['weights'])))
            record('learning-curves.json', dict(scope=recipe['curve_scope'], curves=curves, checkpoint_selection_performed=False,
                epoch_optimizer_loss_claimed=False, validation_read=False, final_test_read=False))
            record('scores.json', dict(query=query_document, training_ids_sha256=scope['training_ids_sha256']))
            payload = dict(unit=unit, identity=identity, status='completed', warnings=warnings_seen,
                training_metrics=train_metrics, outer_metrics=query_metrics, training_loss=train_loss, outer_loss=query_loss,
                natural_CE_gap=None if query_loss is None else query_loss['natural_CE_without_L2'] - train_loss['natural_CE_without_L2'],
                weighted_CE_gap=None if query_loss is None else query_loss['weighted_CE_without_L2'] - train_loss['weighted_CE_without_L2'],
                n_iter=128, features=int(x.shape[1]), pipeline_sha256=pin, native_classes=classes,
                classifier_objects_loaded=1, feature_objects_loaded=2, training_curves_scope=recipe['curve_scope'],
                internal_fit_scope='LabelBinarizer belongs to chi2; LabelEncoder and histogram binning belong to HGB; no extra candidate fits',
                blocked_fit_attempts=counter['fit_attempts'], artifacts=artifacts, overfit_absence_proven=False,
                validation_read=False, final_test_read=False)
            require(counter['fit_attempts'] == 0, 'Unexpected fit during final head operation')
        durable_record(scratch / 'result.json', payload)
        print(json.dumps(dict(kind='result', token=token, payload=payload), allow_nan=False), flush=True)


def final_launch(root, path, request_sha):
    import sys
    import uuid
    from src.artifact_bundle import child_environment
    from src.process_monitor import run_worker
    temp = path.parent / 'temp'; temp.mkdir()
    token = uuid.uuid4().hex
    env = child_environment(temp); env.update(NUMEXPR_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
    code = ('import sys;sys.path.insert(0,sys.argv[1]);from src.recovery_research import final_worker;final_worker(*sys.argv[2:])')
    spec = final_cycle_recipe()
    return run_worker([sys.executable, '-B', '-I', '-c', code, str(root), path.relative_to(root).as_posix(), request_sha, token],
        cwd=temp, env=env, token=token, backend='job', timeout=spec['timeout_seconds_per_head'], rss_limit=spec['rss_limit'])


def final_monitor(monitor, ledger, unit):
    records = [v for v in ledger['operations'] if v['unit'] == unit['id']]
    classifier = next(v for v in records if v['phase'] == 'classifier')
    result = dict(monitor)
    result['generic_monitor_default_training_field'] = result.pop('real_training_executed', None)
    result.update(real_training_executed=None if classifier['unresolved'] else classifier['returned'],
        feature_fits_returned=sum(v['returned'] for v in records if v['phase'] != 'classifier'),
        unresolved_work_possible=any(v['unresolved'] for v in records), historical_F0_enforcement_verified=False)
    return result


def final_collect_oof(root, run, results, rows, folds):
    documents = {}
    base = final_cycle_paths(root, run)
    for task in FINAL_TASKS:
        merged, classes = {}, None
        for payload in results:
            unit = payload['unit']
            if unit['scope']['task'] != task or unit['conditional']: continue
            name = 'jobs/' + unit['id'] + '/scratch/scores.json'
            value = decode(read(base, name, payload['artifacts']['scores.json']))
            require(value['training_ids_sha256'] == unit['scope']['training_ids_sha256'], 'Final OOF training ancestry drift')
            doc = value['query']
            require(doc is not None and ids_sha(doc['ids']) == unit['scope']['query_ids_sha256']
                    and len(doc['ids']) == len(set(doc['ids'])) == len(doc['scores']) == len(doc['predicted']) == len(doc['native_folds'])
                    and all(f == str(unit['scope']['fold']) for f in doc['native_folds']), 'Final OOF query fold/identity drift')
            classes = doc['classes'] if classes is None else classes
            require(classes == doc['classes'], 'Final OOF class ordering changed between folds')
            for i, native, predicted, score in zip(doc['ids'], doc['native_folds'], doc['predicted'], doc['scores'], strict=True):
                require(i not in merged, 'Final OOF duplicate query ID')
                merged[i] = dict(native=native, predicted=predicted, score=score)
        require(set(merged) == {r['id'] for r in rows}, 'Final OOF incomplete frozen row coverage')
        documents[task] = dict(ids=[r['id'] for r in rows], native_folds=[merged[r['id']]['native'] for r in rows],
            predicted=[merged[r['id']]['predicted'] for r in rows], scores=[merged[r['id']]['score'] for r in rows], classes=classes)
    return final_joint_metrics(documents, rows, folds)


def final_html_report(report):
    from html import escape
    selected = report['decision']['selected']
    rows = []
    for profile in report['decision']['profiles']:
        cells = [escape(profile['id']), *(f'{profile["metrics"][k]:.6f}' for k in TARGETS),
                 f'{profile["distance"]["normalized_squared_shortfall"]:.6f}']
        rows.append('<tr>' + ''.join('<td>' + c + '</td>' for c in cells) + '</tr>')
    title = 'Последний цикл Endava: исследование завершено'
    outcome = ('Цели наблюдаются на adaptive train OOF; независимая приёмка ещё не выполнена.'
               if selected['distance']['observed_targets_pass'] else 'Минимальные цели не достигнуты. Сохранён ближайший измеренный профиль.')
    body = ('<!doctype html><html lang="ru"><meta charset="utf-8"><title>' + title + '</title>'
        '<style>body{font:16px system-ui;max-width:1200px;margin:32px auto;padding:0 20px;line-height:1.5}'
        'table{border-collapse:collapse;width:100%;font-size:14px}th,td{border:1px solid #ccd;padding:8px;text-align:left}'
        'th{background:#eef}code{overflow-wrap:anywhere}</style><h1>' + title + '</h1><p>' + outcome + '</p><p>Выбран: <code>'
        + escape(selected['id']) + '</code>. Учитываются все пять прежних целей, равные веса нормализованных дефицитов;'
        ' это не денежная модель FN/FP.</p><table><thead><tr><th>Профиль</th><th>Category Macro</th><th>Type Macro</th>'
        '<th>Urgency Macro</th><th>Oracle U0 recall</th><th>E2E U0 recall</th><th>Сумма квадратов дефицитов</th></tr></thead><tbody>'
        + ''.join(rows) + '</tbody></table><p>Цели: Macro 0.72; Oracle/E2E U0 recall 0.80. '
        'При одинаковом дефиците учитываются худший дефицит, E2E FP, меньше новых heads и стабильный ID.</p><p>Completed fits: '
        + str(report['accounting']['completed_fits']) + '; новых classifier fits: '
        + str(report['accounting']['new_completed_classifier_fits']) + '; feature fits: '
        + str(report['accounting']['new_completed_feature_fits']) + '.</p><p>Nested: not_run, резерв24 сохранён. '
        'Гиперпараметры, пороги и checkpoint не подбирались. Исторические outer folds ранее использовались адаптивно; '
        'это не untouched test. Validation/final закрыты; Endava и dual-profile acceptance_not_met.</p>'
        '<p>Исторические выбранные heads представлены ссылками на evidence, без нового полного обучения. '
        'Новые выбранные heads сохранены как text-only pipelines с reload parity. Полный serving bundle и deployment '
        'не подтверждены. Synthetic reload checks не являются accuracy evidence.</p></html>')
    return body.encode('utf-8')


def final_archive(root, run, prepared, report, manifest_sha, results, reloads):
    import zipfile
    base = final_cycle_paths(root, run)
    payloads = {}
    def add(name, raw):
        require(name not in payloads and not name.startswith('/') and '..' not in Path(name).parts, 'Final archive member drift')
        payloads[name] = raw
    add('results.json', encode(dict(run=run, run_manifest_sha256=manifest_sha, selection=report['decision'],
        accounting=report['accounting'], policy=report['policy'], new_joint_metrics=report['new_joint_metrics'],
        resources=report['resources'],
        research_closed=True, acceptance_targets=TARGETS, validation_read=False, final_test_read=False,
        independent_acceptance=False, nested_verification='not_run', raw_row_predictions_included=False)))
    add('historical-references.json', encode(prepared['history']))
    add('evidence-chain.json', encode(dict(preparation_sha256=report['preparation_sha256'], run_manifest_sha256=manifest_sha,
        historical_reconciliation_sha256=FINAL_RECONCILIATION_SHA, completed_U02_run_sha256=U02_REVIEW_RUN_SHA,
        frozen_inputs_sha256=FROZEN, runtime_sources_sha256={name: prepared['source_snapshots'][name]['sha256'] for name in FINAL_RUNTIME_SOURCES},
        historical_model_bytes_not_reconstructed=True, archived_sources_are_not_new_inference_evidence=True)))
    add('report.html', final_html_report(report))
    add('recipe.json', encode(prepared['recipe']))
    add('dependencies.json', encode({k: prepared['environment'][k] for k in ('runtime', 'packages')}))
    models = {}
    for payload in results:
        unit = payload['unit']
        if not unit['conditional']: continue
        task = unit['scope']['task']
        reload = next(v['payload'] for v in reloads if v['payload']['unit']['id'] == unit['id'])
        require(reload['status'] == 'independent_reload_passed' and reload['pipeline_sha256'] == payload['pipeline_sha256'],
                'Final package requires independent reload parity')
        relative = 'jobs/' + unit['id'] + '/scratch/'
        raw = u02_binary(root, (base / relative / 'pipeline.joblib').relative_to(root).as_posix(), payload['pipeline_sha256'])
        add('models/' + task + '.joblib', raw)
        models[task] = dict(sha256=payload['pipeline_sha256'], native_classes=payload['native_classes'],
            canonical_classes=unit['scope']['labels'], trained_rows=unit['scope']['training_rows'],
            input_fields=['subject', 'text'], score_type='uncalibrated_probability', independent_reload_parity=True,
            bundled_model_byte_identity=True, independent_reload_runtime='sealed checkout sources',
            extracted_bundle_runtime_import_tested=False)
        add('evidence/' + task + '-serialization.json', read(base, relative + 'serialization.json', payload['artifacts']['serialization.json']))
        add('evidence/' + task + '-staged-training-loss.json', read(base, relative + 'learning-curves.json', payload['artifacts']['learning-curves.json']))
    for name in FINAL_RUNTIME_SOURCES:
        entry = prepared['source_snapshots'][name]
        add('runtime/' + name, read(root, entry['path'], entry['sha256']))
    add('metadata.json', encode(dict(format='endava-final-research/1.0.0', lifecycle='research_closed_not_formal_freeze',
        supported_runtime=prepared['environment']['runtime'], runtime_source_allowlist=list(FINAL_RUNTIME_SOURCES),
        input_contract=dict(type='list of records', required=['subject', 'text'], additional_fields=False),
        models=models, selected_historical_heads={k: v for k, v in report['decision']['selected']['heads'].items() if k not in models},
        historical_heads_are_evidence_references_only=True, complete_serving_bundle=False, deployable=False,
        formal_freeze_authorized=False, validation_authorized=False, final_test_authorized=False,
        load_policy='verify trusted archive/model/source SHA before joblib; offline pinned runtime required')))
    add('manifest.json', encode(dict(format='endava-final-research/1.0.0', files={n: sha(v) for n, v in payloads.items()},
                                    run_manifest_sha256=manifest_sha)))
    output = Path.home() / 'Downloads' / ('Endava_Final_Research_' + run + '.zip')
    require(not output.exists(), 'Final archive already exists; no overwrite')
    with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, raw in sorted(payloads.items()): archive.writestr('Endava_Final_Research/' + name, raw)
    return dict(path=str(output), sha256=urgency_file_hash(output, maximum=512 * 1024**2), files=len(payloads),
                lifecycle='research_closed_not_accepted_delivery_or_deployment')


def final_cycle_run(root, parent, run, grant_sha):
    from src.process_monitor import MonitorError
    prepared, grant = final_cycle_authority(root, parent, run, grant_sha)
    base = final_cycle_paths(root, run)
    claim = final_cycle_shared(root, 'claim.json')
    require(not claim.exists() and not base.exists(), 'Last cycle already claimed; no rerun or additional cycle')
    claim_sha = durable_record(claim, dict(run=run, parent=parent, authorization_sha256=grant_sha,
        recipe_sha256=sha(encode(prepared['recipe'])), timestamp=stamp(), automatic_retry=False))
    base.mkdir(parents=True)
    durable_record(base / 'run-started.json', dict(run=run, parent=parent, claim_sha256=claim_sha,
        authorization_sha256=grant_sha, preparation_sha256=grant['preparation_sha256'], timestamp=stamp()))
    results, reloads, resources, current, last_monitor = [], [], [], None, None
    def execute(unit, mode='final-head', decision_sha=None):
        nonlocal current, last_monitor
        current = unit
        job = base / ('reload' if mode == 'final-reload' else 'jobs') / unit['id']
        request = dict(mode=mode, root=str(root), parent=parent, run=run, authorization_sha256=grant_sha,
                       unit=unit, decision_sha256=decision_sha)
        if mode == 'final-reload': request['worker_result_sha256'] = urgency_file_hash(base / 'jobs' / unit['id'] / 'worker-result.json')
        request_sha = durable_record(job / 'request.json', request)
        durable_record(job / 'ticket.json', dict(request_sha256=request_sha))
        print('ENDAVA_FINAL_OPERATION', unit['id'], mode, flush=True)
        result = final_launch(root, job / 'request.json', request_sha)
        ledger = final_ledger(root, run, prepared['units'])
        result['monitor'] = final_monitor(result['monitor'], ledger, unit) if mode == 'final-head' else dict(
            result['monitor'], real_training_executed=False, historical_F0_enforcement_verified=False)
        last_monitor = result['monitor']
        durable_record(job / 'worker-result.json', result)
        require(result['monitor']['cleanup_verified_for_observed_processes'] is True
                and result['payload']['unit'] == unit and result['payload']['blocked_fit_attempts'] == 0,
                'Final worker/monitor mismatch; preserve claim')
        resources.append(dict(unit=unit['id'], mode=mode, cleanup_verified=True,
            elapsed_seconds=result['monitor']['elapsed_seconds'], worker_peak_rss_bytes=result['monitor']['worker_peak_rss_bytes'],
            sampled_tree_peak_rss_bytes=result['monitor']['sampled_tree_peak_rss_bytes'],
            historical_F0_enforcement_verified=False, sampled_RSS_is_not_unique_physical_memory=True))
        if mode == 'final-reload':
            require(result['payload']['status'] == 'independent_reload_passed' and result['payload']['new_fits'] == 0,
                    'Final independent reload failed')
            reloads.append(result)
        else:
            payload = result['payload']
            require(payload['status'] == 'completed' and not payload['warnings'] and payload['n_iter'] == 128
                    and payload['identity'] == dict(run=run, unit=unit['id'], parent=parent, request_sha256=request_sha,
                                                   authorization_sha256=grant_sha), 'Final returned classifier requires review')
            require(set(payload['artifacts']) == final_worker_artifacts()
                    and payload['training_metrics']['n'] == unit['scope']['training_rows']
                    and payload['training_loss']['rows'] == unit['scope']['training_rows']
                    and set(payload['native_classes']) == set(unit['scope']['labels'])
                    and payload['pipeline_sha256'] == payload['artifacts']['pipeline.joblib'], 'Final head artifact/population drift')
            for phase in ('count', 'select', 'classifier'):
                require(next(v for v in ledger['operations'] if v['unit'] == unit['id'] and v['phase'] == phase)['returned'],
                        'Final durable operation receipt missing')
            durable_record(base / ('ledger-after-' + unit['id'] + '.json'), ledger)
            results.append(payload)
            print('ENDAVA_FINAL_HEAD_COMPLETE', unit['id'], 'train_macro', payload['training_metrics']['macro'],
                'outer_macro', None if payload['outer_metrics'] is None else payload['outer_metrics']['macro'],
                'train_CE', payload['training_loss']['natural_CE_without_L2'],
                'outer_CE', None if payload['outer_loss'] is None else payload['outer_loss']['natural_CE_without_L2'],
                'gap', payload['natural_CE_gap'], 'train_weighted_CE', payload['training_loss']['weighted_CE_without_L2'],
                'outer_weighted_CE', None if payload['outer_loss'] is None else payload['outer_loss']['weighted_CE_without_L2'],
                'weighted_gap', payload['weighted_CE_gap'], flush=True)
    try:
        rows, folds, _ = frozen_rows(root)
        for unit in prepared['units']:
            if not unit['conditional']: execute(unit)
        joint = final_collect_oof(root, run, results, rows, folds)
        profiles = final_candidate_profiles(prepared['history'], joint)
        decision = dict(selected=profiles[0], profiles=profiles, primary_rule=prepared['recipe']['selection'],
            old_screening_gates_changed=False, research_closes_after_this_cycle=True,
            next_research_cycle_authorized=False, independent_acceptance=False,
            historical_heads_are_references_not_new_full_train_artifacts=True)
        decision_sha = durable_record(base / 'decision.json', decision)
        for unit in prepared['units']:
            if unit['conditional'] and unit['scope']['task'] in decision['selected']['new_heads']:
                execute(unit, decision_sha=decision_sha)
                execute(unit, 'final-reload', decision_sha)
        ledger = final_ledger(root, run, prepared['units'])
        completed = 9 + len(decision['selected']['new_heads'])
        require(ledger['new_completed_classifier_fits'] == completed
                and ledger['new_completed_feature_fits'] == completed * 2 and ledger['unresolved_attempts'] == 0,
                'Final conditional operation budget reconciliation failed')
        report = dict(format='endava-last-cycle-run/1.0.0', stage='9.7.R7.FINAL',
            status='research_closed_targets_observed_verification_pending' if profiles[0]['distance']['observed_targets_pass'] else 'research_closed_targets_not_met',
            run=run, parent=parent, authorization_sha256=grant_sha, preparation_sha256=grant['preparation_sha256'],
            policy=dict(URGENCY_REVIEW_POLICY, completed_fits=ledger['completed_fits'], new_fits=completed,
                new_feature_fits=completed * 2, model_objects_loaded=9 + 2 * len(reloads), research_fit_budget_authorized=True),
            acceptance_targets=TARGETS, accounting=ledger, decision=decision, new_joint_metrics=joint,
            operations=results, independent_reloads=[v['payload'] for v in reloads], resources=resources,
            remaining_approved_classifier_fits=0, remaining_approved_feature_fits=0,
            unused_conditional_fit_budget_expired=12 - completed, next_research_cycle_authorized=False,
            formal_freeze_authorized=False, validation_read=False, final_test_read=False, deployable=False,
            nested_verification='not_run', nested_reserve_consumed=0,
            historical_outer_data_previously_used_adaptively=True, independent_acceptance=False,
            synthetic_reload_is_not_accuracy_evidence=True, historical_F0_resource_enforcement_verified=False)
        durable_record(base / 'report.json', report)
        names = ['run-started.json', 'decision.json', 'report.json']
        for payload in results:
            unit = payload['unit']; prefix = 'jobs/' + unit['id'] + '/'
            names.extend(prefix + name for name in ('request.json', 'ticket.json', 'worker-result.json', 'scratch/result.json'))
            names.extend(prefix + 'scratch/' + name for name in payload['artifacts'])
            names.append('ledger-after-' + unit['id'] + '.json')
        for item in reloads:
            prefix = 'reload/' + item['payload']['unit']['id'] + '/'
            names.extend(prefix + name for name in ('request.json', 'ticket.json', 'worker-result.json', 'scratch/result.json'))
        files = {name: urgency_file_hash(safe_path(base, name), maximum=512 * 1024**2) for name in names}
        manifest_sha = durable_record(base / 'manifest.json', dict(format=report['format'], run=run, parent=parent,
            authorization_sha256=grant_sha, preparation_sha256=grant['preparation_sha256'], files=files))
        archive = final_archive(root, run, prepared, report, manifest_sha, results, reloads)
        folder, _ = stage_paths(root, parent, 'final-cycle')
        durable_record(folder.parent / 'final-cycle-run-receipt.json', dict(run=run, parent=parent,
            manifest_sha256=manifest_sha, authorization_sha256=grant_sha, archive=archive))
        return dict(run=run, status=report['status'], manifest_sha256=manifest_sha, accounting=ledger,
            selected=decision['selected'], archive=archive, next_research_cycle_authorized=False,
            nested_verification='not_run', validation_read=False, final_test_read=False)
    except BaseException as exc:
        try: ledger = final_ledger(root, run, prepared['units'])
        except Exception as inner: ledger = dict(completed_fits=None, requires_receipt_reconciliation=True, error=str(inner))
        if isinstance(exc, MonitorError):
            last_monitor = final_monitor(exc.report, ledger, current) if 'operations' in ledger and current else exc.report
        durable_record(base / 'failure.json', dict(error=str(exc), accounting=ledger, monitor=last_monitor,
            preserve_claim=True, automatic_retry=False, timestamp=stamp()))
        raise


def final_cycle_verify(root, parent, run):
    folder, _ = stage_paths(root, parent, 'final-cycle')
    receipt = decode(read(folder.parent, 'final-cycle-run-receipt.json'))
    require(receipt['run'] == run and receipt['parent'] == parent, 'Final receipt identity drift')
    prepared, grant = final_cycle_authority(root, parent, run, receipt['authorization_sha256'], live=False)
    base = final_cycle_paths(root, run)
    manifest = decode(read(base, 'manifest.json', receipt['manifest_sha256']))
    require(manifest['run'] == run and manifest['parent'] == parent and manifest['preparation_sha256'] == grant['preparation_sha256']
            and manifest['authorization_sha256'] == receipt['authorization_sha256'], 'Final manifest ancestry drift')
    report = decode(read(base, 'report.json', manifest['files']['report.json']))
    decision = decode(read(base, 'decision.json', manifest['files']['decision.json']))
    expected_heads = decision['selected']['new_heads']
    units = [u for u in prepared['units'] if not u['conditional'] or u['scope']['task'] in expected_heads]
    names = {'run-started.json', 'decision.json', 'report.json'}
    for unit in units:
        prefix = 'jobs/' + unit['id'] + '/'
        names.update(prefix + name for name in ('request.json', 'ticket.json', 'worker-result.json', 'scratch/result.json'))
        names.add('ledger-after-' + unit['id'] + '.json')
        names.update(prefix + 'scratch/' + name for name in final_worker_artifacts())
        if unit['conditional']:
            names.update('reload/' + unit['id'] + '/' + name for name in ('request.json', 'ticket.json', 'worker-result.json', 'scratch/result.json'))
    require(set(manifest['files']) == names, 'Final output allowlist drift')
    for name, pin in manifest['files'].items():
        require(urgency_file_hash(safe_path(base, name), maximum=512 * 1024**2) == pin, 'Final output fingerprint mismatch')
    started = decode(read(base, 'run-started.json'))
    path = final_cycle_shared(root, 'claim.json')
    claim = decode(read(path.parent, path.name, started['claim_sha256']))
    ledger = final_ledger(root, run, prepared['units'])
    require(claim['run'] == run and claim['parent'] == parent and claim['authorization_sha256'] == receipt['authorization_sha256']
            and report['accounting'] == ledger and ledger['new_completed_classifier_fits'] == len(units)
            and ledger['new_completed_feature_fits'] == 2 * len(units) and ledger['unresolved_attempts'] == 0
            and report['decision'] == decision and report['acceptance_targets'] == TARGETS
            and decision['profiles'] == final_candidate_profiles(prepared['history'], report['new_joint_metrics'])
            and decision['selected'] == decision['profiles'][0] and report['nested_verification'] == 'not_run'
            and report['nested_reserve_consumed'] == 0 and report['remaining_approved_classifier_fits'] == report['remaining_approved_feature_fits'] == 0
            and all(report[k] is False for k in ('validation_read', 'final_test_read', 'deployable', 'formal_freeze_authorized',
                                               'next_research_cycle_authorized', 'independent_acceptance')),
            'Final closure policy, selection or accounting drift')
    expected_policy = dict(URGENCY_REVIEW_POLICY, completed_fits=420 + len(units), new_fits=len(units), new_feature_fits=2 * len(units),
                          model_objects_loaded=9 + 2 * len(expected_heads), research_fit_budget_authorized=True)
    require(report['policy'] == expected_policy, 'Final policy counters changed')
    archive = receipt['archive']
    expected_archive = Path.home() / 'Downloads' / ('Endava_Final_Research_' + run + '.zip')
    require(archive['path'] == str(expected_archive) and urgency_file_hash(expected_archive, maximum=512 * 1024**2) == archive['sha256'],
            'Final archive fingerprint mismatch')
    return dict(run=run, status=report['status'], manifest_sha256=receipt['manifest_sha256'], completed_fits=ledger['completed_fits'],
        new_fits_this_invocation=0, model_objects_loaded_this_invocation=0, unused_nested_inner_fits=24,
        nested_verification='not_run', archive=archive,
        verification_scope='sealed_outputs_model_bytes_and_archive_hashes_no_deserialization_original_train_or_inference',
        validation_read=False, final_test_read=False)


def final_worker_artifacts():
    return {phase + '-operation-' + suffix + '.json' for phase in ('count', 'select', 'classifier') for suffix in ('started', 'returned')} | \
        {'vectorizer.joblib', 'selector.joblib', 'pipeline.joblib', 'pre-save-probe.json', 'serialization.json', 'learning-curves.json', 'scores.json'}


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
                                           'submission-validate', 'submission-validate-verify',
                                           'retrieval-prepare', 'retrieval-verify', 'retrieval-inputs', 'retrieval-inputs-verify',
                                           'retrieval-runtime-preflight', 'retrieval-runtime-verify',
                                           'retrieval-authorize', 'retrieval-run', 'retrieval-run-verify',
                                           'category-mix', 'category-mix-verify',
                                           'category-context-prepare', 'category-context-verify',
                                           'category-context-runtime-preflight', 'category-context-runtime-verify',
                                           'category-context-authorize', 'category-context-run', 'category-context-run-verify',
                                           'category-context-review', 'category-context-review-verify',
                                           'final-cycle-prepare', 'final-cycle-repair', 'final-cycle-authorize', 'final-cycle-run', 'final-cycle-verify'))
    parser.add_argument('--id', default='endava-r7-evidence-v1')
    parser.add_argument('--parent', default='endava-r7-evidence-v1')
    parser.add_argument('--authorization-sha', default=None)
    parser.add_argument('--confirmation', default=None)


def dispatch(args, root):
    if args.action == 'final-cycle-prepare':
        result = final_cycle_prepare(root, args.id)
        marker = 'ENDAVA_FINAL_CYCLE_PREPARED_NO_FIT'
    elif args.action == 'final-cycle-repair':
        result = final_cycle_prepare(root, args.id, repair=True)
        marker = 'ENDAVA_FINAL_CYCLE_REPAIRED_NO_FIT'
    elif args.action == 'final-cycle-authorize':
        result = final_cycle_authorize(root, args.parent, args.id, args.confirmation)
        marker = 'ENDAVA_FINAL_CYCLE_AUTHORIZATION_WRITTEN_NO_FIT'
    elif args.action == 'final-cycle-run':
        result = final_cycle_run(root, args.parent, args.id, args.authorization_sha)
        marker = 'ENDAVA_FINAL_CYCLE_CLOSED_TRAIN_ONLY'
    elif args.action == 'final-cycle-verify':
        result = final_cycle_verify(root, args.parent, args.id)
        marker = 'ENDAVA_FINAL_CYCLE_VERIFY_OK_NO_FIT'
    elif args.action == 'category-context-review':
        result = u02_score_review(root, args.id)
        marker = 'R7_U02_SAVED_SCORE_REVIEW_OK_NO_FIT'
    elif args.action == 'category-context-review-verify':
        result = u02_score_review_verify(root, args.id)
        marker = 'R7_U02_SAVED_SCORE_REVIEW_VERIFY_OK_NO_FIT'
    elif args.action == 'category-context-runtime-preflight':
        result = u02_runtime_prepare(root, args.id, args.parent)
        marker = 'R7_U02_RUNTIME_PREFLIGHT_OK_NO_FIT'
    elif args.action == 'category-context-runtime-verify':
        report, _ = u02_runtime_verify(root, args.id)
        result = dict(execution=args.id, status=report['status'], policy=report['policy'],
            training_runner_implemented=True, training_ready=False, allocated_fits=0,
            verification_scope='sealed_probe_outputs_sources_and_parent_metadata_no_live_model_or_train_replay')
        marker = 'R7_U02_RUNTIME_VERIFY_OK_NO_FIT'
    elif args.action == 'category-context-authorize':
        result = u02_authorize(root, args.parent, args.id, args.confirmation)
        marker = 'R7_U02_AUTHORIZATION_WRITTEN_NO_FIT'
    elif args.action == 'category-context-run':
        result = u02_run(root, args.parent, args.id, args.authorization_sha)
        marker = 'R7_U02_COMPLETE_ORACLE_INNER_TRAIN_ONLY'
    elif args.action == 'category-context-run-verify':
        result = u02_run_verify(root, args.parent, args.id)
        marker = 'R7_U02_RUN_VERIFY_OK_NO_FIT'
    elif args.action == 'category-context-prepare':
        result = category_context_prepare(root, args.id)
        marker = 'R7_CATEGORY_CONTEXT_PREPARED_NO_FIT'
    elif args.action == 'category-context-verify':
        result = verify_category_context(root, args.id)
        marker = 'R7_CATEGORY_CONTEXT_VERIFY_OK_NO_FIT'
    elif args.action == 'category-mix':
        result = category_mix_run(root, args.id)
        marker = 'R7_CATEGORY_FIXED_MIX_COMPLETE_NO_FIT'
    elif args.action == 'category-mix-verify':
        result = verify_category_mix(root, args.id)
        marker = 'R7_CATEGORY_FIXED_MIX_VERIFY_OK_NO_FIT'
    elif args.action == 'retrieval-runtime-preflight':
        result = retrieval_runtime_prepare(root, args.id, args.parent)
        marker = 'R7_RETRIEVAL_RUNTIME_PREFLIGHT_OK_NO_FIT'
    elif args.action == 'retrieval-runtime-verify':
        report, _ = verify_retrieval_runtime(root, args.id)
        result = dict(execution=args.id, status=report['status'], allocated_fits=0, training_ready=False,
            policy=URGENCY_REVIEW_POLICY, verification_scope='sealed_runtime_sources_and_inputs_metadata_no_original_data_or_models')
        marker = 'R7_RETRIEVAL_RUNTIME_VERIFY_OK_NO_FIT'
    elif args.action == 'retrieval-authorize':
        result = retrieval_authorize(root, args.parent, args.id, args.confirmation)
        marker = 'R7_RETRIEVAL_AUTHORIZATION_WRITTEN_NO_FIT'
    elif args.action == 'retrieval-run':
        result = retrieval_run(root, args.parent, args.id, args.authorization_sha)
        marker = 'R7_RETRIEVAL_COMPLETE_INNER_TRAIN_ONLY'
    elif args.action == 'retrieval-run-verify':
        result = verify_retrieval_run(root, args.parent, args.id)
        marker = 'R7_RETRIEVAL_RUN_VERIFY_OK_NO_FIT'
    elif args.action == 'retrieval-inputs':
        result = retrieval_inputs_prepare(root, args.id, args.parent)
        marker = 'R7_RETRIEVAL_INPUTS_OK_NO_FIT'
    elif args.action == 'retrieval-inputs-verify':
        result = verify_retrieval_inputs(root, args.id)
        marker = 'R7_RETRIEVAL_INPUTS_VERIFY_OK_NO_FIT'
    elif args.action == 'retrieval-prepare':
        result = retrieval_prepare(root, args.id)
        marker = 'R7_RETRIEVAL_CORE_PREPARED_NO_FIT'
    elif args.action == 'retrieval-verify':
        result = verify_retrieval_core(root, args.id)
        marker = 'R7_RETRIEVAL_CORE_VERIFY_OK_NO_FIT'
    elif args.action == 'submission-validate':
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
