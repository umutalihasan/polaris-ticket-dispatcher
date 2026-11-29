"""Synthetic contracts: ни historical runs, ни настоящих train/model inputs."""
import copy
import csv
import io
import math
from pathlib import Path
import tempfile
import struct
import unittest
import warnings
from unittest.mock import patch

from src import recovery_research as r


def fixture():
    rows, folds = [], []
    for i, (category, urgency) in enumerate([('1', '0'), ('3', '1'), ('12', '2')]):
        rows.append(dict(zip(r.HEADERS, [str(i), 'Subject', 'Body', '0', category,
                                       'sub1', 'sub2', 'service', urgency, '0'], strict=True)))
        folds.append(dict(id=str(i), fold=str(i), group='group-' + str(i)))
    return rows, folds


def historical_fixture():
    registry = [dict(id=task + '-' + str(i), spec=dict(task=task), status='completed',
                     metrics=dict(macro=.6), selection_representative=i != 0)
                for task, count in [('EC', 32), ('ET', 13), ('EU', 33), ('PD', 13), ('PP', 13)]
                for i in range(count)]
    budgets = dict(asymmetric=18, encoder=12, hybrid=6, hierarchy=6, balanced=6,
                   C01=3, C02=6, C03=3, D01=6)
    sources = {}
    for key, count in budgets.items():
        report = dict(new_completed_fits=count)
        docs = {'report.json': report}
        if key in ('asymmetric', 'encoder', 'hybrid'):
            n = dict(asymmetric=6, encoder=4, hybrid=2)[key]
            report['conditional'] = []
            for i in range(n):
                task = 'EC' if i < n // 2 else 'EU'
                cid = key + '-' + str(i)
                row = dict(id=cid, spec=dict(task=task), metrics=dict(macro=.6))
                if key != 'asymmetric':
                    row['task'] = task
                docs['candidates/' + cid + '/candidate.json'] = row
                if task == 'EU':
                    report['conditional'].append(dict(chain='ET-F03-W04-R00-M01-N00+' + cid,
                                                       outcome=dict(labels=['U0', 'N/A'], macro=.7)))
        elif key in ('hierarchy', 'balanced'):
            report['candidates'] = {key + '-' + str(i): dict(metrics=dict(macro=.6)) for i in range(2)}
        elif key == 'C01':
            report.update(candidate='C01-fixture', metrics=dict(macro=.6), folds=[])
        else:
            names = {'C02': ['MLP_inner', 'LR_inner'], 'C03': ['C03_inner'],
                     'D01': ['direct_inner', 'hybrid_inner']}[key]
            report['folds'] = [dict(fold=i, **{n: dict(metrics=dict(macro=.5 + i * .01)) for n in names})
                               for i in range(3)]
        sources[key] = dict(descriptor=dict(id=key, kind='post_r5', run='runs/fixture-' + key,
                                            new_completed_fits=count), documents=docs)
    return dict(config=dict(registry=dict(path='fixture-registry.json'), standalone_metadata=[],
        ledger=dict(post_r5_endava_fits=66, r5_cv_fits=312, r5_benchmark_fits=7, polaris_F0_fits=2)),
        registry=registry, sources=sources)


class ReconciliationTests(unittest.TestCase):
    def test_all_historical_schemas_and_shared_fit_accounting(self):
        result = r.reconcile(historical_fixture())
        self.assertEqual(len(result['candidates']), 100)
        self.assertEqual(result['completed_fit_accounting']['project'], 387)
        self.assertEqual(result['completed_fit_accounting']['endava'], 307)
        self.assertFalse(result['completed_fit_accounting']['full_fit_receipt_reconciliation_complete'])
        inner = [v for v in result['candidates'] if v['scope'] == 'overlapping_inner_holdout_screening']
        self.assertEqual(len(inner), 5)
        self.assertTrue(all(v['independent_acceptance'] is False for v in inner))
        self.assertTrue(any(v['selection_representative'] is False for v in result['candidates']
                            if 'selection_representative' in v))

    def test_missing_historical_candidate_is_rejected(self):
        context = historical_fixture()
        del context['sources']['asymmetric']['documents']['candidates/asymmetric-0/candidate.json']
        with self.assertRaisesRegex(ValueError, 'candidate coverage'):
            r.reconcile(context)

    def test_epoch_updates_cannot_replace_completed_fit_accounting(self):
        context = historical_fixture()
        context['sources']['C02']['documents']['report.json']['new_completed_fits'] = 33
        with self.assertRaisesRegex(ValueError, 'fit accounting'):
            r.reconcile(context)

    def test_missing_inner_fold_is_rejected(self):
        context = historical_fixture()
        context['sources']['C03']['documents']['report.json']['folds'].pop()
        with self.assertRaisesRegex(ValueError, 'inner screening folds'):
            r.reconcile(context)


class FrozenScopeTests(unittest.TestCase):
    def test_matching_frozen_rows_and_groups(self):
        rows, folds = fixture()
        self.assertEqual(len(r.validate_rows(rows, folds)), 3)

    def test_group_leakage_is_rejected(self):
        rows, folds = fixture()
        folds[1]['group'] = folds[0]['group']
        with self.assertRaisesRegex(ValueError, 'crosses folds'):
            r.validate_rows(rows, folds)

    def test_ID_reordering_is_rejected(self):
        rows, folds = fixture()
        with self.assertRaisesRegex(ValueError, 'ID order'):
            r.validate_rows(rows, list(reversed(folds)))

    def test_duplicate_native_IDs_are_rejected(self):
        rows, folds = fixture()
        rows[1]['id'] = rows[0]['id']
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            r.validate_rows(rows, folds)

    def test_type1_urgency3_is_preserved_and_not_fourth_oracle_class(self):
        rows, folds = fixture()
        rows[2].update(ticket_type='1', urgency='3')
        r.validate_rows(rows, folds)
        self.assertEqual(r.native_context(rows)['n'], 2)
        self.assertEqual(rows[2]['urgency'], '3')

    def test_type1_cannot_be_silently_mapped_to_U0(self):
        rows, folds = fixture()
        rows[2]['ticket_type'] = '1'
        with self.assertRaisesRegex(ValueError, 'urgency/type'):
            r.validate_rows(rows, folds)

    def test_unsupported_category_remains_in_urgency_context(self):
        rows, folds = fixture()
        rows[0]['category'] = '10'
        report = r.native_context(rows)
        self.assertEqual(report['n'], 3)
        self.assertTrue(any(v['category'] == '10' for v in report['contingency']))

    def test_CSV_duplicate_header_or_extra_column_is_rejected(self):
        for raw in (b'id,id\n1,2\n', b'id,fold,group\n1,0,g,extra\n'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                r.read_csv_bytes(raw, ['id', 'fold', 'group'])

    def test_CSV_parser_handles_BOM_and_quoted_newlines(self):
        stream = io.StringIO(newline='')
        writer = csv.writer(stream)
        writer.writerow(['id', 'subject'])
        writer.writerow(['1', 'a\nb'])
        parsed = r.read_csv_bytes(b'\xef\xbb\xbf' + stream.getvalue().encode(), ['id', 'subject'])
        self.assertEqual(parsed[0]['subject'], 'a\nb')


class EvidenceTests(unittest.TestCase):
    def test_metadata_allowlist_rejects_models_predictions_and_private_text(self):
        for name in ('fold0/model.joblib', 'predictions.csv', 'review/cases.jsonl',
                     'private-exact-conflicts.json', '../report.json', 'data/validation.json'):
            with self.subTest(name=name):
                self.assertFalse(r.metadata_member(name))
        self.assertTrue(r.metadata_member('fold0/report.json'))

    def test_numeric_metrics_keep_label_order_but_remove_raw_strings(self):
        source = dict(labels=['1', '3'], macro=.5, raw_text='private fixture',
                      per_class=[dict(label='1', f1=.2)], row_id='private-id')
        result = r.numeric_metrics(source)
        self.assertEqual(result['labels'], ['1', '3'])
        self.assertNotIn('raw_text', result)
        self.assertNotIn('row_id', result)

    def test_nonfinite_metrics_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Nonfinite'):
            r.numeric_metrics(dict(macro=float('nan')))

    def test_candidate_fingerprints_are_not_raw_IDs_or_row_level_verification(self):
        result = r.fold_fingerprints([dict(fold=0, train_ids='a' * 64, eval_ids=['row-1'])])[0]
        self.assertEqual(result['recorded_fingerprints'], {'train_ids': 'a' * 64})
        self.assertFalse(result['scope_verified_from_rows'])

    def test_native_context_entropy_is_not_runtime_or_accuracy_evidence(self):
        rows, _ = fixture()
        report = r.native_context(rows)
        self.assertAlmostEqual(report['plugin_mutual_information_bits'], r.entropy([1, 1, 1]))
        self.assertFalse(report['runtime_true_category_allowed'])
        self.assertFalse(report['predicted_category_gain_estimated'])
        self.assertFalse(report['generalization_evidence'])

    def test_conflicting_normalized_text_does_not_relabel(self):
        rows, _ = fixture()
        before = copy.deepcopy(rows)
        report = r.text_diagnostics(rows)
        self.assertEqual(report['exact_normalized_views']['body']['category_conflict_buckets'], 1)
        self.assertEqual(rows, before)
        self.assertFalse(report['temporal_availability_verified'])

    def test_empty_subject_does_not_count_as_redundancy(self):
        rows, _ = fixture()
        for row in rows:
            row['subject'] = ''
        report = r.text_diagnostics(rows)
        self.assertEqual(report['flags']['empty_subject'], 3)
        self.assertEqual(report['flags']['subject_contained_in_body_nonempty'], 0)

    def test_decision_matrix_is_a_proposal_and_consumes_no_budget(self):
        matrix = r.decision_matrix()
        self.assertAlmostEqual(sum(matrix['weights']), 1)
        self.assertFalse(matrix['performance_forecast'])
        self.assertEqual(matrix['nested_reserve_used'], 0)
        self.assertEqual(matrix['fit_budget_allocated'], 0)


class ImmutableOutputTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='polaris-r7-unit-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.report = dict(stage='9.7.R7.0', status='evidence_prepared_with_gaps',
                           policy=r.POLICY, acceptance_targets=r.TARGETS)

    def test_roundtrip_verification_does_not_read_dataset_or_load_model(self):
        r.write_stage(self.root, 'fixture', 'reconciliation', self.report, {r.CONFIG: r.CONFIG_SHA})
        original = Path.read_bytes
        def guarded(path):
            if path.suffix != '.json':
                raise AssertionError('Unexpected non-JSON read')
            return original(path)
        with patch.object(Path, 'read_bytes', guarded):
            manifest, report = r.verify_stage(self.root, 'fixture', 'reconciliation')
        self.assertEqual(report['policy']['completed_fits'], 387)
        self.assertEqual(manifest['policy']['unused_nested_inner_fits'], 24)

    def test_existing_stage_is_not_overwritten(self):
        r.write_stage(self.root, 'fixture', 'reconciliation', self.report, {r.CONFIG: r.CONFIG_SHA})
        with self.assertRaisesRegex(ValueError, 'no overwrite'):
            r.write_stage(self.root, 'fixture', 'reconciliation', self.report, {})

    def test_report_corruption_is_rejected(self):
        r.write_stage(self.root, 'fixture', 'reconciliation', self.report, {r.CONFIG: r.CONFIG_SHA})
        folder, _ = r.stage_paths(self.root, 'fixture', 'reconciliation')
        (folder / 'report.json').write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError, 'Fingerprint'):
            r.verify_stage(self.root, 'fixture', 'reconciliation')

    def test_manifest_corruption_is_rejected_by_external_receipt(self):
        r.write_stage(self.root, 'fixture', 'reconciliation', self.report, {r.CONFIG: r.CONFIG_SHA})
        folder, _ = r.stage_paths(self.root, 'fixture', 'reconciliation')
        (folder / 'manifest.json').write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError, 'Fingerprint'):
            r.verify_stage(self.root, 'fixture', 'reconciliation')

    def test_traversal_ID_is_rejected(self):
        with self.assertRaises(ValueError):
            r.stage_paths(self.root, '../outside', 'reconciliation')

    def test_wrong_policy_cannot_be_accepted(self):
        changed = dict(self.report, policy=dict(r.POLICY, completed_fits=388))
        with self.assertRaisesRegex(ValueError, 'policy mismatch'):
            r.write_stage(self.root, 'fixture', 'reconciliation', changed, {r.CONFIG: r.CONFIG_SHA})
        self.assertFalse(r.stage_paths(self.root, 'fixture', 'reconciliation')[0].exists())

    def lineage_fixture(self):
        parent, child = 'parent', 'child'
        r.write_stage(self.root, parent, 'reconciliation', self.report, {r.CONFIG: r.CONFIG_SHA})
        investigation = dict(self.report, stage='9.7.R7.1', status='diagnostics_prepared_with_open_questions')
        r.write_stage(self.root, parent, 'investigation', investigation, {r.CONFIG: r.CONFIG_SHA})
        folder, _ = r.stage_paths(self.root, child, 'lineage')
        attempt = folder.parent / 'lineage-attempt.json'
        r.write_new(attempt, r.encode(dict(parent=parent, execution=child, policy=r.POLICY)))
        paths = [attempt]
        for stage in ('reconciliation', 'investigation'):
            p, receipt = r.stage_paths(self.root, parent, stage)
            paths.extend([p / 'report.json', p / 'manifest.json', receipt])
        pins = {r.CONFIG: r.CONFIG_SHA, **{p.relative_to(self.root).as_posix(): r.sha(p.read_bytes()) for p in paths}}
        report = dict(self.report, stage='9.7.R7.1.E1', status='lineage_reviewed_with_limitations',
                      parent_linkage=dict(parent=parent))
        r.write_stage(self.root, child, 'lineage', report, pins)
        return parent, child

    def test_lineage_verification_reads_seals_without_dataset_or_ML_imports(self):
        parent, child = self.lineage_fixture()
        original = Path.read_bytes
        def guarded(path):
            if path.suffix != '.json':
                raise AssertionError('Non-JSON access during sealed verification')
            return original(path)
        with patch.object(Path, 'read_bytes', guarded), \
                patch.dict('sys.modules', {'joblib': None, 'numpy': None, 'torch': None}):
            report = r.verify_lineage(self.root, child)
        self.assertEqual(report['status'], 'lineage_reviewed_with_limitations')

    def test_lineage_rejects_parent_corruption(self):
        parent, child = self.lineage_fixture()
        folder, _ = r.stage_paths(self.root, parent, 'investigation')
        (folder / 'report.json').write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError, 'Fingerprint'):
            r.verify_lineage(self.root, child)


def prediction_fixture(ids, native, *, inner=False, classes=None, scope_fold=0):
    classes = classes or list(r.CATEGORY)
    header = ['id', 'outer_fold', 'native_fold', 'scope'] if inner else ['id', 'fold']
    header += ['predicted', 'confidence', 'score_semantics'] + ['score_' + label for label in classes]
    stream = io.StringIO(newline='')
    writer = csv.writer(stream)
    writer.writerow(header)
    for i in ids:
        prefix = [i, scope_fold, native[i], 'inner_holdout'] if inner else [i, native[i]]
        writer.writerow(prefix + [classes[0], 1., 'raw_probability'] + [1.] + [0.] * 9)
    return stream.getvalue().encode()


class LineageContracts(unittest.TestCase):
    def setUp(self):
        self.truth = {'a': '1', 'b': '3', 'c': '12'}
        self.native = {'a': 0, 'b': 1, 'c': 2}
        self.groups = {'a': 'ga', 'b': 'gb', 'c': 'gc'}

    def test_inner_partition_matches_outer_training_only(self):
        tr, iv = r.scope_check(dict(train_ids=['b'], inner_ids=['c']), 0,
                              self.truth, self.native, self.groups)
        self.assertEqual((tr, iv), (['b'], ['c']))

    def test_outer_evaluation_in_inner_scope_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'outer evaluation'):
            r.scope_check(dict(train_ids=['a', 'b'], inner_ids=['c']), 0,
                          self.truth, self.native, self.groups)

    def test_inner_group_overlap_is_rejected(self):
        groups = dict(self.groups, c='gb')
        with self.assertRaisesRegex(ValueError, 'group leakage'):
            r.scope_check(dict(train_ids=['b'], inner_ids=['c']), 0, self.truth, self.native, groups)

    def test_prediction_columns_keep_recorded_class_order(self):
        classes = list(reversed(r.CATEGORY))
        raw = prediction_fixture(['a', 'b', 'c'], self.native, classes=classes)
        predictions = r.saved_predictions(raw, self.truth, self.native, scope='outer')
        self.assertEqual(predictions['a']['predicted'], classes[0])
        self.assertEqual(list(predictions['a']['scores']), classes)

    def test_inner_predictions_keep_both_fold_identities_and_ID_order(self):
        raw = prediction_fixture(['b', 'c'], self.native, inner=True)
        predictions = r.saved_predictions(raw, self.truth, self.native,
                                          scope='inner_holdout', fold=0, expected=['b', 'c'])
        self.assertEqual(list(predictions), ['b', 'c'])
        with self.assertRaisesRegex(ValueError, 'ID order'):
            r.saved_predictions(raw, self.truth, self.native,
                                scope='inner_holdout', fold=0, expected=['c', 'b'])

    def test_global_OOF_predictions_cannot_masquerade_as_inner(self):
        raw = prediction_fixture(['a'], self.native, inner=True)
        with self.assertRaisesRegex(ValueError, 'fold/scope'):
            r.saved_predictions(raw, self.truth, self.native, scope='inner_holdout', fold=0)

    def test_native_fold_mismatch_is_rejected(self):
        raw = prediction_fixture(['a'], dict(self.native, a=1))
        with self.assertRaisesRegex(ValueError, 'fold mismatch'):
            r.saved_predictions(raw, self.truth, self.native, scope='outer')

    def test_margin_is_not_probability(self):
        raw = prediction_fixture(['a'], self.native).replace(b'raw_probability', b'raw_margin')
        with self.assertRaisesRegex(ValueError, 'Margin/logit'):
            r.saved_predictions(raw, self.truth, self.native, scope='outer')

    def test_duplicate_prediction_ID_is_rejected(self):
        raw = prediction_fixture(['a', 'a'], self.native)
        with self.assertRaisesRegex(ValueError, 'duplicate prediction'):
            r.saved_predictions(raw, self.truth, self.native, scope='outer')

    def test_missing_class_score_is_rejected(self):
        raw = prediction_fixture(['a'], self.native).replace(b'score_12', b'unknown_column')
        with self.assertRaisesRegex(ValueError, 'class ordering/coverage'):
            r.saved_predictions(raw, self.truth, self.native, scope='outer')

    def test_complementarity_is_not_an_executable_oracle_fusion(self):
        left = {'a': dict(predicted='1'), 'b': dict(predicted='4'), 'c': dict(predicted='4')}
        right = {'a': dict(predicted='4'), 'b': dict(predicted='3'), 'c': dict(predicted='12')}
        report = r.paired_confusers(left, right, self.truth, self.groups, list(self.truth))
        class1 = next(v for v in report['cohorts'] if v['label'] == '1')
        self.assertEqual(class1['left_only_correct'], 1)
        self.assertEqual(class1['right_only_correct'], 0)
        self.assertTrue(report['oracle_correctness_is_not_serving_fusion'])
        self.assertFalse(report['fusion_rule_fitted'])

    def test_control_class_kept_in_metric_denominator(self):
        predictions = {'a': dict(predicted='1'), 'b': dict(predicted='3'), 'c': dict(predicted='12')}
        report = r.category_metrics(predictions, self.truth, list(self.truth))
        self.assertAlmostEqual(report['macro'], .3)
        self.assertEqual(len(report['per_class']), 10)

    def test_NPY_header_is_read_without_numpy_or_pickle(self):
        header = repr(dict(descr='<f4', fortran_order=False, shape=(3, 768))).encode() + b'\n'
        raw = b'\x93NUMPY\x01\x00' + struct.pack('<H', len(header)) + header
        with patch.dict('sys.modules', {'numpy': None, 'joblib': None, 'torch': None}):
            shape, offset = r.npy_shape(io.BytesIO(raw))
        self.assertEqual(shape, (3, 768))
        self.assertEqual(offset, len(raw))

    def test_object_NPY_header_is_rejected(self):
        header = repr(dict(descr='|O', fortran_order=False, shape=(3, 768))).encode()
        raw = b'\x93NUMPY\x01\x00' + struct.pack('<H', len(header)) + header
        with self.assertRaisesRegex(ValueError, 'Object/non-FP32'):
            r.npy_shape(io.BytesIO(raw))

    def test_truncated_NPY_header_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Truncated'):
            r.npy_shape(io.BytesIO(b'\x93NUMPY\x01\x00\xff'))

    def test_parent_accepts_module_revision_but_not_CLI_or_input_drift(self):
        with tempfile.TemporaryDirectory(prefix='polaris-lineage-parent-') as temporary:
            root = Path(temporary).resolve()
            original = {r.CONFIG: r.CONFIG_SHA, 'src/recovery_research.py': 'a' * 64,
                        'scripts/project.py': 'b' * 64}
            def parents(base, name, stage):
                pins = original if stage == 'reconciliation' else dict(original, **r.FROZEN)
                return dict(input_sha256=pins), dict(stage=stage)
            current = dict(original, **{'src/recovery_research.py': 'c' * 64})
            with patch.object(r, 'load_context', return_value=dict(input_sha256=dict(current))), \
                    patch.object(r, 'verify_stage', side_effect=parents), patch.object(r, 'read', return_value=b'{}'):
                context, report, linkage = r.lineage_context(root, 'parent')
                self.assertTrue(linkage['CLI_source_unchanged'])
            current['scripts/project.py'] = 'd' * 64
            with patch.object(r, 'load_context', return_value=dict(input_sha256=current)), \
                    patch.object(r, 'verify_stage', side_effect=parents), self.assertRaisesRegex(ValueError, 'CLI changed'):
                r.lineage_context(root, 'parent')


class PinnedMemberTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='polaris-lineage-member-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.source = dict(descriptor=dict(run='runs/synthetic'), manifest=dict(files={}))
        self.files = r.EvidenceFiles(self.root, dict(input_sha256={}, sources={'fixture': self.source}))

    def put(self, name, raw):
        path = self.root / 'runs/synthetic' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        self.source['manifest']['files'][name] = r.sha(raw)
        return path

    def test_unlisted_and_closed_members_are_rejected_before_IO(self):
        with self.assertRaisesRegex(ValueError, 'absent'):
            self.files.raw('fixture', 'predictions.csv')
        with self.assertRaisesRegex(ValueError, 'Closed split'):
            self.files.raw('fixture', 'validation.csv')

    def test_binary_hash_does_not_deserialize(self):
        self.put('model.joblib', b'synthetic bytes, deliberately not a pickle')
        with patch.dict('sys.modules', {'joblib': None, 'numpy': None, 'torch': None}):
            self.files.binary('fixture', 'model.joblib')
        self.assertEqual(self.files.binary_hashes, 1)

    def test_corrupted_binary_is_rejected(self):
        path = self.put('model.joblib', b'original synthetic')
        path.write_bytes(b'corrupted')
        with self.assertRaisesRegex(ValueError, 'fingerprint mismatch'):
            self.files.binary('fixture', 'model.joblib')

    def test_epoch_receipts_do_not_count_as_new_fits_or_resume(self):
        model = b'synthetic model'
        state = r.encode(dict(epoch=1))
        self.put('fold0/epoch01/model.joblib', model)
        self.put('fold0/epoch01/state.json', state)
        self.put('fold0/epoch01/receipt.json', r.encode(dict(epoch=1, status='committed',
            files={'model.joblib': r.sha(model), 'state.json': r.sha(state)})))
        self.files.context['sources']['C02'] = self.source
        result = r.verify_epoch_receipts(self.files, 'C02', 0,
                                        dict(completed_epochs=1, selected_epoch=1, selected_model_sha256=r.sha(model)))
        self.assertEqual(result['counted_as_fits'], 1)
        self.assertFalse(result['runtime_resume_performed'])

    def test_receipt_manifest_disagreement_is_rejected(self):
        self.put('fold0/epoch01/model.joblib', b'model')
        self.put('fold0/epoch01/state.json', b'{}')
        self.put('fold0/epoch01/receipt.json', r.encode(dict(epoch=1, status='committed',
            files={'model.joblib': 'f' * 64, 'state.json': r.sha(b'{}')})))
        self.files.context['sources']['C02'] = self.source
        with self.assertRaisesRegex(ValueError, 'Receipt/manifest'):
            r.verify_epoch_receipts(self.files, 'C02', 0,
                                   dict(completed_epochs=1, selected_epoch=1, selected_model_sha256='f' * 64))


def specialist_plan_fixture():
    cm = [[0] * 10 for _ in r.CATEGORY]
    def put(truth, predicted, n):
        cm[r.CATEGORY.index(truth)][r.CATEGORY.index(predicted)] = n
    put('1', '1', 1); put('1', '4', 2); put('1', '6', 1)
    put('3', '3', 2); put('3', '4', 3); put('3', '5', 4); put('3', '6', 1)
    report = dict(confuser_review=dict(outer_models=[dict(id='R6-A02', metrics=dict(macro=.2, confusion_matrix=cm))]))
    spec = dict(anchor='R4-EC04', factors={'1': 4., '3': 4.})
    params = dict(C=3., class_weight=None, max_iter=500, random_state=42, solver='lbfgs')
    plan = dict(folds=[dict(fold=i, LR_params=params) for i in range(3)])
    return report, spec, plan


class SpecialistDesignTests(unittest.TestCase):
    def test_two_firing_experts_preserve_base_without_comparing_scores(self):
        decision = r.specialist_route('4', {'S1_14': .99, 'S3_345': .51})
        self.assertEqual(decision['label'], '4')
        self.assertEqual(decision['reason'], 'expert_conflict_base_preserved')
        self.assertIsNone(decision['fused_confidence'])

    def test_only_one_firing_expert_can_rescue_rare_class(self):
        self.assertEqual(r.specialist_route('4', {'S1_14': .8, 'S3_345': .2})['label'], '1')
        self.assertEqual(r.specialist_route('4', {'S1_14': .2, 'S3_345': .8})['label'], '3')

    def test_half_probability_and_no_fire_keep_base(self):
        self.assertEqual(r.specialist_route('4', {'S1_14': .5, 'S3_345': .5})['label'], '4')

    def test_original_rare_and_control_predictions_are_preserved(self):
        for label in ('1', '3', '12', '6'):
            with self.subTest(label=label):
                self.assertEqual(r.specialist_route(label, {})['label'], label)

    def test_class5_routes_only_class3_expert(self):
        result = r.specialist_route('5', {'S3_345': .8})
        self.assertEqual(result['label'], '3')
        self.assertEqual(result['routed_experts'], ['S3_345'])

    def test_missing_extra_or_nonfinite_scores_are_rejected(self):
        for scores in ({'S1_14': .8}, {'S1_14': .8, 'S3_345': float('nan')},
                       {'S1_14': True, 'S3_345': .2}, {'S1_14': 1.1, 'S3_345': .2}):
            with self.subTest(scores=scores), self.assertRaises(ValueError):
                r.specialist_route('4', scores)

    def test_true_category_cannot_be_passed_to_runtime_router(self):
        with self.assertRaises(TypeError):
            r.specialist_route('4', {'S1_14': .8, 'S3_345': .2}, true_category='1')

    def test_ablation_uses_same_heads_without_new_fit(self):
        result = r.specialist_route('4', {'S1_14': .8}, enabled=('S1_14',))
        self.assertEqual(result['label'], '1')
        self.assertFalse(result['threshold_selection_performed'])

    def test_local_binary_targets_keep_native_labels_and_absolute_weights(self):
        labels = ['1', '3', '4', '5', '12']
        weights = [8., 6., .2, .3, 1.]
        original = copy.deepcopy((labels, weights))
        first = r.specialist_cohort(labels, weights, 'S1_14')
        third = r.specialist_cohort(labels, weights, 'S3_345')
        self.assertEqual(first['indices'], [0, 2])
        self.assertEqual(first['binary_targets'], [1, 0])
        self.assertEqual(first['sample_weights'], [8., .2])
        self.assertEqual(third['indices'], [1, 2, 3])
        self.assertEqual(third['sample_weights'], [6., .2, .3])
        self.assertEqual((labels, weights), original)

    def test_missing_binary_class_stops_instead_of_relabelling(self):
        with self.assertRaisesRegex(ValueError, 'both binary classes'):
            r.specialist_cohort(['4', '5'], [.2, .3], 'S1_14')

    def test_proposed_fit_cost_is_separate_from_zero_allocated_budget(self):
        report = r.specialist_proposal(*specialist_plan_fixture())
        cost = report['proposed_cost']
        self.assertEqual(cost['phase_A']['classifier_fits'], 9)
        self.assertEqual(cost['phase_B']['specialist_outer_fits'], 6)
        self.assertEqual(cost['A_plus_B_classifier_fits_if_separately_approved'], 15)
        self.assertEqual(cost['allocated_fits'], 0)
        self.assertEqual(cost['approved_fits'], 0)
        self.assertEqual(cost['nested_inner_reserve_consumed'], 0)
        self.assertFalse(report['training_ready'])

    def test_gate_reachability_is_an_optimistic_bound_not_measured_gain(self):
        report = r.specialist_proposal(*specialist_plan_fixture())
        first, third = report['optimistic_gate_reachability']
        self.assertEqual(first['optimistic_TP'], 3)
        self.assertEqual(third['optimistic_TP'], 9)
        self.assertFalse(first['measured_expert_performance'])
        self.assertEqual(report['expected_metric_gain'], 'unknown_not_measured')

    def test_incomplete_inner_plan_is_rejected(self):
        report, spec, plan = specialist_plan_fixture()
        plan['folds'].pop()
        with self.assertRaisesRegex(ValueError, 'parameter/fold drift'):
            r.specialist_proposal(report, spec, plan)

    def test_proposal_cannot_grant_training_permission(self):
        with tempfile.TemporaryDirectory(prefix='polaris-specialist-proposal-') as temporary:
            root = Path(temporary).resolve()
            report = r.specialist_proposal(*specialist_plan_fixture())
            report['proposed_cost']['approved_fits'] = 9
            r.write_stage(root, 'draft', 'specialists-design', report, {r.CONFIG: r.CONFIG_SHA})
            with self.assertRaisesRegex(ValueError, 'grant training permission'):
                r.verify_specialist_design(root, 'draft')

    def test_source_snapshot_preserves_earlier_bytes_after_source_revision(self):
        with tempfile.TemporaryDirectory(prefix='polaris-source-snapshot-') as temporary:
            root = Path(temporary).resolve()
            source = root / 'src/recovery_research.py'
            source.parent.mkdir()
            source.write_bytes(b'# synthetic revision one\n')
            first, first_sha = r.snapshot_source(root, 'src/recovery_research.py')
            source.write_bytes(b'# synthetic revision two\n')
            second, second_sha = r.snapshot_source(root, 'src/recovery_research.py')
            self.assertNotEqual(first_sha, second_sha)
            self.assertEqual((root / first).read_bytes(), b'# synthetic revision one\n')
            self.assertEqual((root / second).read_bytes(), b'# synthetic revision two\n')

    def test_source_snapshot_cannot_read_datasets_or_secrets(self):
        with tempfile.TemporaryDirectory(prefix='polaris-source-allowlist-') as temporary:
            for name in (r.TRAIN, '.env', 'data/validation.csv'):
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'Unlisted'):
                    r.snapshot_source(Path(temporary), name)


def feature_descriptor_fixture():
    return dict(kind='FeatureUnion', n_jobs=1, transformer_weights={'branch0': .5, 'branch1': 1.},
        branches=[dict(name='branch' + str(i), steps=['textinput', 'tfidfvectorizer'],
            field=field, policy='N00', analyzer='word', ngram_range=[1, 2], min_df=2, max_features=cap)
            for i, (field, cap) in enumerate((('subject', 30000), ('body', 60000)))])


def feature_probe_fixture(fold=0):
    return dict(fold=fold, feature_objects_loaded=1, classifier_objects_loaded=0, fit_attempts=0,
        feature_transform_calls=2, offline_loading=True, input_fields=['subject', 'text'],
        feature_descriptor=feature_descriptor_fixture(), train_data_read=True,
        outer_evaluation_excluded=True, new_fits=0, new_feature_fits=0, encoder_forwards=0,
        validation_read=False, final_test_read=False,
        training=dict(rows=10, columns=1000, dtype='float64', nnz=20,
                      sha256='a' * 64, historical_byte_parity=True),
        inner=dict(rows=4, columns=1000, dtype='float64', nnz=8,
                   sha256='b' * 64, historical_byte_parity=True))


def compatibility_fixture(root, *, change=None):
    parent = 'synthetic-design'
    execution = 'synthetic-compatibility'
    environment = dict(synthetic=True)
    r.write_stage(root, parent, 'specialists-design', dict(stage='9.7.R7.2.DESIGN',
        status='proposal_prepared_not_authorized', policy=r.POLICY, acceptance_targets=r.TARGETS),
        {r.CONFIG: r.CONFIG_SHA})
    parent_folder, parent_receipt = r.stage_paths(root, parent, 'specialists-design')
    pins = {r.CONFIG: r.CONFIG_SHA}
    for path in (parent_folder / 'manifest.json', parent_folder / 'report.json', parent_receipt):
        pins[path.relative_to(root).as_posix()] = r.sha(path.read_bytes())
    snapshots = {}
    for name in {*r.FEATURE_RUNTIME, *r.IMPLEMENTATION, 'src/artifact_bundle.py', 'src/process_monitor.py'}:
        raw = ('# synthetic ' + name).encode()
        pin = r.sha(raw)
        relative = 'artifacts/praktikum09/source-snapshots/' + pin + '/' + name
        r.write_new(root / relative, raw)
        snapshots[name] = dict(path=relative, sha256=pin)
        pins[relative] = pin
    runtime_sources = {n: snapshots[n]['sha256'] for n in r.FEATURE_RUNTIME}
    folder, _ = r.stage_paths(root, execution, 'feature-compatibility')
    evidence = {}
    folds = [dict(payload=feature_probe_fixture(f), monitor=dict(status='passed', backend='job',
        cleanup_verified_for_observed_processes=True)) for f in range(3)]
    documents = {'compatibility-attempt.json': dict(stage='9.7.R7.2.COMPAT', parent=parent,
        execution=execution, policy=r.POLICY, environment=environment)}
    for f in range(3):
        documents[f'request-fold{f}.json'] = dict(root=str(root), parent=parent, fold=f,
            policy=r.POLICY, runtime_sources=runtime_sources,
            execution_sources={n: snapshots[n]['sha256']
                               for n in (*r.IMPLEMENTATION, 'src/artifact_bundle.py', 'src/process_monitor.py')})
        documents[f'probe-fold{f}.json'] = copy.deepcopy(folds[f])
    report = dict(stage='9.7.R7.2.COMPAT', status='features_compatible_training_not_authorized',
        policy=r.POLICY, acceptance_targets=r.TARGETS, parent=parent, training_ready=False, allocated_fits=0,
        parent_manifest_sha256=r.sha((parent_folder / 'manifest.json').read_bytes()), environment=environment,
        feature_objects_loaded=3, classifier_objects_loaded=0, feature_transform_calls=6,
        classifier_inference_calls=0, optimizer_steps=0, train_data_read=True, folds=folds,
        source_snapshots=snapshots, execution_evidence=evidence)
    if change:
        change(report, documents)
    for name, value in documents.items():
        path = folder.parent / name
        raw = r.encode(value)
        r.write_new(path, raw)
        relative = path.relative_to(root).as_posix()
        evidence[relative] = pins[relative] = r.sha(raw)
    r.write_stage(root, execution, 'feature-compatibility', report, pins)
    return execution


class FeatureCompatibilityTests(unittest.TestCase):
    def test_original_CPU_environment_is_required(self):
        actual = dict(executable='recorded-python', packages=dict(r.FEATURE_PACKAGES),
            runtime=dict(os='Windows', machine='AMD64', implementation='CPython', python='3.15.2', bits=64))
        self.assertEqual(r.feature_environment_contract(actual, 'recorded-python'), actual)
        for field, value in (('os', 'Linux'), ('python', '3.13.5'), ('bits', 32)):
            wrong = copy.deepcopy(actual)
            wrong['runtime'][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'runtime/dependency drift'):
                r.feature_environment_contract(wrong, 'recorded-python')

    def test_dependency_or_interpreter_drift_cannot_trigger_upgrade(self):
        actual = dict(executable='other-python', packages=dict(r.FEATURE_PACKAGES),
            runtime=dict(os='Windows', machine='AMD64', implementation='CPython', python='3.15.2', bits=64))
        with self.assertRaisesRegex(ValueError, 'no upgrade'):
            r.feature_environment_contract(actual, 'recorded-python')
        actual['executable'] = 'recorded-python'
        actual['packages']['joblib'] = 'different'
        with self.assertRaisesRegex(ValueError, 'no upgrade'):
            r.feature_environment_contract(actual, 'recorded-python')

    def test_feature_layout_rejects_workflow_fields_or_changed_weights(self):
        descriptor = feature_descriptor_fixture()
        self.assertEqual(r.feature_descriptor_check(descriptor), descriptor)
        for field, value in (('field', 'category'), ('policy', 'N01'), ('max_features', 2000)):
            changed = copy.deepcopy(descriptor)
            changed['branches'][0][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'feature object differs'):
                r.feature_descriptor_check(changed)
        descriptor['transformer_weights']['branch0'] = 1.
        with self.assertRaisesRegex(ValueError, 'feature object differs'):
            r.feature_descriptor_check(descriptor)

    def test_fit_fit_transform_and_partial_fit_are_blocked_before_workload(self):
        class SyntheticEstimator:
            def fit(self):
                raise AssertionError('Original fit reached')
            fit_transform = fit
            partial_fit = fit
        counter = dict(fit_attempts=0)
        r.disable_feature_fits([SyntheticEstimator], counter)
        for method in ('fit', 'fit_transform', 'partial_fit'):
            with self.subTest(method=method), self.assertRaisesRegex(PermissionError, 'disabled'):
                getattr(SyntheticEstimator(), method)()
        self.assertEqual(counter['fit_attempts'], 3)

    def test_corrupt_feature_bytes_are_rejected_before_joblib_loader(self):
        from src.artifact_bundle import verified_deserialize
        loaded = []
        with self.assertRaisesRegex(ValueError, 'before deserialization'):
            verified_deserialize(b'changed feature bytes', r.sha(b'original bytes'), lambda s: loaded.append(s))
        self.assertEqual(loaded, [])

    def test_classifier_loading_or_new_fit_cannot_pass_feature_probe(self):
        for field in ('classifier_objects_loaded', 'fit_attempts', 'new_fits', 'new_feature_fits', 'encoder_forwards'):
            payload = feature_probe_fixture()
            payload[field] = 1
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'scope/counters'):
                r.feature_probe_contract(payload, 0)

    def test_closed_data_or_true_category_input_is_rejected(self):
        for field in ('validation_read', 'final_test_read'):
            payload = feature_probe_fixture()
            payload[field] = True
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'Closed data'):
                r.feature_probe_contract(payload, 0)
        payload = feature_probe_fixture()
        payload['input_fields'].append('category')
        with self.assertRaisesRegex(ValueError, 'scope/counters'):
            r.feature_probe_contract(payload, 0)

    def test_feature_parity_requires_both_complete_scopes(self):
        payload = feature_probe_fixture()
        r.feature_probe_contract(payload, 0)
        payload['inner']['historical_byte_parity'] = False
        with self.assertRaisesRegex(ValueError, 'matrix parity'):
            r.feature_probe_contract(payload, 0)
        payload = feature_probe_fixture()
        payload['inner']['columns'] += 1
        with self.assertRaisesRegex(ValueError, 'column layout'):
            r.feature_probe_contract(payload, 0)

    def test_matrix_parity_rejects_row_shape_and_content_drift(self):
        class Array:
            def __init__(self, dtype, raw):
                self.dtype, self.raw = dtype, raw
            def tobytes(self):
                return self.raw
        class Matrix:
            format, dtype, shape, nnz = 'csr', 'float64', (2, 1000), 2
            data = Array('float64', struct.pack('<2d', .25, .75))
            indices = Array('int32', struct.pack('<2i', 1, 2))
            indptr = Array('int32', struct.pack('<3i', 0, 1, 2))
            def sort_indices(self):
                pass
        matrix = Matrix()
        expected = r.csr_feature_fingerprint(matrix)
        self.assertTrue(r.check_feature_matrix(matrix, 2, 1000, expected)['historical_byte_parity'])
        with self.assertRaisesRegex(ValueError, 'dimensions/row order'):
            r.check_feature_matrix(matrix, 1, 1000, expected)
        matrix.data = Array('float64', struct.pack('<2d', .75, .25))
        with self.assertRaisesRegex(ValueError, 'no automatic refit'):
            r.check_feature_matrix(matrix, 2, 1000, expected)

    def test_expert_cohort_audit_preserves_labels_and_absolute_A02_weights(self):
        tr = ['tr' + c for c in r.CATEGORY]
        iv = ['iv' + c for c in r.CATEGORY]
        truth = {prefix + c: c for prefix in ('tr', 'iv') for c in r.CATEGORY}
        groups = {i: 'g-' + i for i in tr + iv}
        before = copy.deepcopy((truth, groups))
        result = r.feature_cohort_audit(tr, iv, truth, groups, dict.fromkeys(r.CATEGORY, 1.))
        self.assertEqual((truth, groups), before)
        self.assertEqual(result['S1_14']['train_rows'], 2)
        self.assertEqual(result['S3_345']['train_rows'], 3)
        self.assertAlmostEqual(result['S1_14']['local_weight_sum'], 5 / 1.6)
        self.assertFalse(result['S1_14']['local_weight_renormalization'])
        self.assertFalse(result['S3_345']['oversampling'])

    def test_missing_inner_expert_class_is_rejected(self):
        tr = ['tr' + c for c in r.CATEGORY]
        iv = ['iv4', 'iv5']
        truth = {i: i[2:] for i in tr + iv}
        with self.assertRaisesRegex(ValueError, 'Missing expert inner'):
            r.feature_cohort_audit(tr, iv, truth, {i: i for i in truth}, dict.fromkeys(r.CATEGORY, 1.))

    def test_W03_weight_drift_is_rejected_before_new_weighting(self):
        ids = ['tr' + c for c in r.CATEGORY]
        wrong = dict.fromkeys(r.CATEGORY, 1.)
        wrong['1'] = 4.
        with self.assertRaisesRegex(ValueError, 'W03 weight definition drift'):
            r.feature_cohort_audit(ids, [], {i: i[2:] for i in ids}, {}, wrong)

    def test_compatibility_verify_does_not_load_features_or_read_train(self):
        with tempfile.TemporaryDirectory(prefix='polaris-feature-verify-') as temporary:
            root = Path(temporary).resolve()
            execution = compatibility_fixture(root)
            with patch.object(r, 'verify_specialist_design', return_value={}), \
                    patch.object(r, 'frozen_rows', side_effect=AssertionError('train read')), \
                    patch.dict('sys.modules', {'joblib': None, 'numpy': None, 'sklearn': None}):
                report = r.verify_feature_compatibility(root, execution)
            self.assertFalse(report['training_ready'])
            self.assertEqual(report['policy']['completed_fits'], 387)

    def test_successful_compatibility_cannot_grant_training_permission(self):
        with tempfile.TemporaryDirectory(prefix='polaris-feature-budget-') as temporary:
            root = Path(temporary).resolve()
            execution = compatibility_fixture(root, change=lambda report, docs: report.update(allocated_fits=9))
            with self.assertRaisesRegex(ValueError, 'cannot grant training'):
                r.verify_feature_compatibility(root, execution)

    def test_missing_fold_cannot_be_reported_as_complete(self):
        with tempfile.TemporaryDirectory(prefix='polaris-feature-folds-') as temporary:
            root = Path(temporary).resolve()
            execution = compatibility_fixture(root, change=lambda report, docs: report['folds'].pop())
            with patch.object(r, 'verify_specialist_design', return_value={}), \
                    self.assertRaisesRegex(ValueError, 'Incomplete compatibility folds'):
                r.verify_feature_compatibility(root, execution)

    def test_changed_request_fold_identity_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix='polaris-feature-request-') as temporary:
            root = Path(temporary).resolve()
            execution = compatibility_fixture(root, change=lambda report, docs: docs['request-fold0.json'].update(fold=1))
            with patch.object(r, 'verify_specialist_design', return_value={}), \
                    self.assertRaisesRegex(ValueError, 'worker request identity'):
                r.verify_feature_compatibility(root, execution)

    def test_failed_cleanup_cannot_pass_sealed_probe_verification(self):
        def change(report, docs):
            for item in (report['folds'][0], docs['probe-fold0.json']):
                item['monitor']['cleanup_verified_for_observed_processes'] = False
        with tempfile.TemporaryDirectory(prefix='polaris-feature-cleanup-') as temporary:
            root = Path(temporary).resolve()
            execution = compatibility_fixture(root, change=change)
            with patch.object(r, 'verify_specialist_design', return_value={}), \
                    self.assertRaisesRegex(ValueError, 'monitor/probe linkage'):
                r.verify_feature_compatibility(root, execution)

    def test_missing_runtime_snapshot_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix='polaris-feature-sources-') as temporary:
            root = Path(temporary).resolve()
            execution = compatibility_fixture(root, change=lambda report, docs: report['source_snapshots'].pop('src/text.py'))
            with patch.object(r, 'verify_specialist_design', return_value={}), \
                    self.assertRaisesRegex(ValueError, 'Incomplete compatibility source snapshots'):
                r.verify_feature_compatibility(root, execution)


def phase_a_compatibility_fixture():
    folds = []
    for f in range(3):
        probe = feature_probe_fixture(f)
        probe.update(features_sha256='c' * 64, expert_cohorts={
            name: dict(train_rows=6, inner_rows=2) for name in r.EXPERTS})
        folds.append(dict(payload=probe))
    return dict(parent='synthetic-design', training_ready=False, allocated_fits=0, folds=folds)


def urgency_design_fixture():
    def candidate(name, macro, recall):
        return dict(id=name, task='EU', macro=macro,
            metrics=dict(n=9713, per_class=[dict(label='0', support=1171, recall=recall,
                                                precision=.4, tp=600, fp=900, fn=571)]))
    return dict(candidates=[candidate('macro-reference', .56, .56), candidate('recall-reference', .51, .8)]), dict(
        native_context=dict(plugin_mutual_information_bits=.0557, urgency_entropy_bits=1.4,
            contingency=[dict(category='1', urgency='1', rows=5), dict(category='4', urgency='0', rows=10)]))


def measurement_fixture(root, change=None):
    parent = compatibility_fixture(root)
    compatibility = phase_a_compatibility_fixture()
    design = r.specialist_proposal(*specialist_plan_fixture())
    historical_parent = 'synthetic-history'
    historical = dict(zip(('reconciliation', 'investigation'), urgency_design_fixture(), strict=True))
    for stage, identity, status in (('reconciliation', '9.7.R7.0', 'evidence_prepared_with_gaps'),
                                    ('investigation', '9.7.R7.1', 'diagnostics_prepared_with_open_questions')):
        historical[stage].update(stage=identity, status=status, policy=r.POLICY, acceptance_targets=r.TARGETS)
        r.write_stage(root, historical_parent, stage, historical[stage], {r.CONFIG: r.CONFIG_SHA})
    pins = {r.CONFIG: r.CONFIG_SHA}
    for stage, execution in (('feature-compatibility', parent), ('specialists-design', 'synthetic-design'),
                              ('reconciliation', historical_parent), ('investigation', historical_parent)):
        folder, receipt = r.stage_paths(root, execution, stage)
        for path in (folder / 'manifest.json', folder / 'report.json', receipt):
            pins[path.relative_to(root).as_posix()] = r.sha(path.read_bytes())
    snapshots = {}
    for name in r.MEASUREMENT_SOURCES:
        raw = ('# synthetic measurement source ' + name).encode()
        if name == 'src/recovery_research.py':
            raw = '\n'.join(f'def {n}():\n    return None\n' for n in r.MEASUREMENT_KERNEL_NAMES).encode()
            r.write_new(root / name, raw)
        pin = r.sha(raw)
        path = 'artifacts/praktikum09/source-snapshots/' + pin + '/' + name
        r.write_new(root / path, raw)
        pins[path] = pin
        snapshots[name] = dict(path=path, sha256=pin)
    folder, _ = r.stage_paths(root, parent, 'feature-compatibility')
    report = dict(stage='9.7.R7.2.A.PREP', status='measurement_package_prepared_not_authorized',
        policy=r.POLICY, acceptance_targets=r.TARGETS, parent=parent,
        parent_manifest_sha256=r.sha((folder / 'manifest.json').read_bytes()),
        historical_evidence_parent=historical_parent, source_snapshots=snapshots,
        measurement_kernel_sha256=r.measurement_kernel_fingerprints(
            (root / snapshots['src/recovery_research.py']['path']).read_bytes()),
        category_phase_A=r.phase_a_measurement_plan(design, compatibility),
        urgency_design=r.urgency_research_design(historical['reconciliation'], historical['investigation']),
        training_ready=False, allocated_fits=0, train_data_read=False, model_or_cache_bytes_read=False,
        new_predictions_generated=False, classifier_objects_created=0, optimizer_steps=0,
        overall_acceptance='acceptance_not_met')
    if change:
        change(report)
    execution = 'synthetic-measurement'
    r.write_stage(root, execution, 'phase-a-package', report, pins)
    return execution, compatibility, design


def fusion_fixture(truth, base, first=None, third=None):
    general = [[float(c == label) for c in r.CATEGORY] for label in base]
    return r.evaluate_specialist_fusion(truth, general, r.CATEGORY,
        {'S1_14': first if first is not None else [.1] * len(base),
         'S3_345': third if third is not None else [.1] * len(base)})


def gate_fixture():
    result = []
    for f in range(3):
        before = dict(n=100, labels=list(r.CATEGORY), macro=.5,
                      per_class=[dict(label=c, tp=1, f1=.5) for c in r.CATEGORY])
        after = copy.deepcopy(before)
        after['macro'] = .51
        for row in after['per_class']:
            if row['label'] in ('1', '3'):
                row.update(tp=2, f1=.55)
        result.append(dict(fold=f, primary_policy='P3_both', automatically_choose_best_ablation=False,
            policies={'P0_A02': dict(metrics=before), 'P3_both': dict(metrics=after)}))
    return result


class PhaseAMeasurementTests(unittest.TestCase):
    def loss(self, targets, scores, weights, *, task='S1_14', scope='training', key='f' * 64):
        return r.cross_entropy_diagnostics(targets, scores, ['0', '1'], weights,
                                          task_id=task, comparison_key=key, split_scope=scope)

    def test_weighted_and_natural_CE_use_distinct_denominators_without_L2(self):
        loss = self.loss(['0', '1'], [[.8, .2], [.6, .4]], [1., 3.])
        self.assertAlmostEqual(loss['natural_CE_without_L2'], -(math.log(.8) + math.log(.4)) / 2)
        self.assertAlmostEqual(loss['weighted_CE_without_L2'], -(math.log(.8) + 3 * math.log(.4)) / 4)
        self.assertEqual(loss['weighted_denominator'], 4.)
        self.assertFalse(loss['L2_included'])

    def test_CE_weight_scaling_is_metric_only_not_classifier_weight_renormalization(self):
        first = self.loss(['0', '1'], [[.8, .2], [.6, .4]], [1., 3.])
        scaled = self.loss(['0', '1'], [[.8, .2], [.6, .4]], [100., 300.])
        self.assertAlmostEqual(first['weighted_CE_without_L2'], scaled['weighted_CE_without_L2'])
        self.assertEqual(scaled['weighted_denominator'], 400.)

    def test_zero_true_probability_is_floored_and_reported(self):
        loss = self.loss(['1'], [[1., 0.]], [1.])
        self.assertEqual(loss['true_probabilities_below_floor'], 1)
        self.assertAlmostEqual(loss['natural_CE_without_L2'], -math.log(1e-15))

    def test_invalid_probability_class_order_or_nonfinite_values_stop(self):
        with self.assertRaisesRegex(ValueError, 'class ordering'):
            r.probability_rows([[.5, .5]], ['0', '0'], ['0', '1'])
        for row in ([float('nan'), 0.], [.5, .4], [1.1, -.1]):
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, 'Invalid probability'):
                self.loss(['1'], [row], [1.])

    def test_losses_cannot_compare_different_experts_or_training_scopes(self):
        train = self.loss(['1'], [[.2, .8]], [2.])
        for changed in (self.loss(['1'], [[.5, .5]], [2.], task='S3_345', scope='inner'),
                        self.loss(['1'], [[.5, .5]], [2.], key='a' * 64, scope='inner')):
            with self.assertRaisesRegex(ValueError, 'same task'):
                r.task_loss_gap(train, changed)

    def test_final_gap_is_visible_without_an_overfit_absence_claim(self):
        result = r.task_loss_gap(self.loss(['1'], [[.1, .9]], [2.]),
                                self.loss(['1'], [[.5, .5]], [2.], scope='inner'))
        self.assertGreater(result['natural_CE_gap'], 0)
        self.assertFalse(result['overfit_absence_proven'])
        self.assertFalse(result['per_epoch_curves_available'])

    def test_evaluation_derived_weights_cannot_be_used_in_loss_comparison(self):
        train = self.loss(['1'], [[.2, .8]], [2.])
        inner = self.loss(['1'], [[.5, .5]], [2.], scope='inner')
        inner['weights_derived_from_evaluation_labels'] = True
        with self.assertRaisesRegex(ValueError, 'training-derived'):
            r.task_loss_gap(train, inner)

    def test_A02_weights_are_global_then_subset_for_local_binary_training(self):
        labels = list(r.CATEGORY)
        before = labels[:]
        weights = r.a02_weight_map(labels)
        self.assertAlmostEqual(sum(weights[c] for c in labels) / len(labels), 1.)
        self.assertEqual(weights['1'] / weights['4'], 4.)
        local = r.specialist_cohort(labels, [weights[c] for c in labels], 'S1_14')
        self.assertAlmostEqual(sum(local['sample_weights']), 5 / 1.6)
        self.assertEqual(labels, before)

    def test_all_ten_labels_remain_in_Macro_denominator(self):
        metrics = r.full_category_diagnostics(['1', '3'], ['1', '3'])
        self.assertAlmostEqual(metrics['macro'], .2)
        self.assertEqual(metrics['weighted'], 1.)
        self.assertEqual(len(metrics['per_class']), 10)

    def test_full_inner_evaluation_exposes_FP_outside_expert_native_cohort(self):
        result = fusion_fixture(['6', '1', '3', '4', '12'], ['4', '4', '5', '4', '12'],
                                [.9] * 5, [.1, .1, .9, .9, .9])
        primary = result['policies']['P3_both']
        self.assertEqual(primary['new_FP_origins']['1'], {'6': 1})
        self.assertEqual(primary['expert_conflicts'], 1)
        self.assertEqual(primary['corrected_errors'], 2)
        self.assertIsNone(primary['fused_CE'])
        self.assertIsNone(primary['fused_confidence'])

    def test_scoring_only_true_expert_labels_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'full inner scope'):
            r.evaluate_specialist_fusion(['1', '6'], [[1.] + [0.] * 9] * 2, r.CATEGORY,
                                         {'S1_14': [.9], 'S3_345': [.1]})

    def test_existing_rare_false_positives_are_not_silently_removed(self):
        result = fusion_fixture(['4'], ['1'], [.0], [.0])
        rare = next(v for v in result['policies']['P3_both']['metrics']['per_class'] if v['label'] == '1')
        self.assertEqual(rare['fp'], 1)

    def test_original_classifier_class_order_resolves_argmax_ties(self):
        classes = sorted(r.CATEGORY)
        scores = [[.5 if c in ('3', '11') else 0. for c in classes]]
        result = r.evaluate_specialist_fusion(['11'], scores, classes, {'S1_14': [.9], 'S3_345': [.9]})
        row = next(v for v in result['policies']['P3_both']['metrics']['per_class'] if v['label'] == '11')
        self.assertEqual(row['tp'], 1)

    def test_gate_needs_rare_TP_improvement_and_protects_each_control_fold(self):
        folds = gate_fixture()
        self.assertTrue(r.specialist_screening_gate(folds)['passes_proposed_screening_gate'])
        target = next(v for v in folds[0]['policies']['P3_both']['metrics']['per_class'] if v['label'] == '12')
        target['f1'] -= .01
        gate = r.specialist_screening_gate(folds)
        self.assertFalse(gate['passes_proposed_screening_gate'])
        self.assertFalse(gate['checks']['controls_4_5_12_never_lower'])
        self.assertFalse(gate['phase_B_authorized'])

    def test_high_mean_macro_cannot_hide_missing_rare_TP_gain(self):
        folds = gate_fixture()
        for fold in folds:
            next(v for v in fold['policies']['P3_both']['metrics']['per_class'] if v['label'] == '1')['tp'] = 1
        gate = r.specialist_screening_gate(folds)
        self.assertTrue(gate['checks']['mean_macro_positive'])
        self.assertFalse(gate['passes_proposed_screening_gate'])

    def test_missing_fold_or_adaptive_primary_policy_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'three distinct'):
            r.specialist_screening_gate(gate_fixture()[:2])
        folds = gate_fixture()
        folds[0]['primary_policy'] = 'P1_S1_only'
        with self.assertRaisesRegex(ValueError, 'Primary fusion policy'):
            r.specialist_screening_gate(folds)

    def test_nine_jobs_reuse_features_and_do_not_allocate_budget(self):
        design = r.specialist_proposal(*specialist_plan_fixture())
        before = copy.deepcopy(design)
        plan = r.phase_a_measurement_plan(design, phase_a_compatibility_fixture())
        self.assertEqual(len(plan['jobs']), 9)
        self.assertEqual(len({v['id'] for v in plan['jobs']}), 9)
        self.assertEqual(plan['allocated_fits'], 0)
        self.assertEqual(plan['feature_fits'], 0)
        self.assertEqual(plan['nested_inner_reserve_consumed'], 0)
        self.assertFalse(plan['training_ready'])
        plan['jobs'][0]['parameters']['C'] = 99.
        self.assertEqual(design, before)

    def test_empty_subject_does_not_create_a_redundancy_feature(self):
        features = r.urgency_context_features('  ', 'Some body')
        self.assertEqual(len(features), 6)
        self.assertEqual(features[2:4], [1., 0.])

    def test_text_context_uses_only_input_text_and_keeps_thread_flag_heuristic(self):
        body = 'От: sender\n> quoted\n> quoted too\nreply'
        values = r.urgency_context_features('REPLY', body)
        self.assertEqual(values[3], 1.)
        self.assertEqual(values[4], 1.)
        self.assertEqual(values[5], .5)
        self.assertTrue(all(math.isfinite(v) for v in values))
        self.assertEqual(values, r.urgency_context_features('REPLY', body))

    def test_Urgency_reference_tradeoff_is_not_a_new_experiment_or_Category_gain(self):
        report = r.urgency_research_design(*urgency_design_fixture())
        self.assertEqual(report['best_macro_reference']['id'], 'macro-reference')
        self.assertEqual(report['highest_recall_reference']['id'], 'recall-reference')
        self.assertEqual(report['proposed_inner_cost']['classifier_fits'], 6)
        self.assertEqual(report['proposed_inner_cost']['allocated_fits'], 0)
        self.assertFalse(report['category_feature_objects_reusable'])
        self.assertFalse(report['descriptive_native_context']['predicted_category_gain_estimated'])
        self.assertFalse(report['cross_fitting']['global_historical_OOF_direct_reuse_allowed'])
        self.assertTrue(report['Category_excluded_rows_retained_in_Urgency'])

    def test_measurement_verify_uses_only_sealed_metadata_and_source_snapshots(self):
        with tempfile.TemporaryDirectory(prefix='polaris-measurement-') as temporary:
            root = Path(temporary).resolve()
            execution, compatibility, design = measurement_fixture(root)
            with patch.object(r, 'verify_feature_compatibility', return_value=compatibility), \
                    patch.object(r, 'verify_specialist_design', return_value=design), \
                    patch.object(r, 'frozen_rows', side_effect=AssertionError('train read')), \
                    patch.dict('sys.modules', {'numpy': None, 'joblib': None, 'sklearn': None}):
                report = r.verify_phase_a_package(root, execution)
            self.assertEqual(report['policy']['completed_fits'], 387)
            self.assertFalse(report['train_data_read'])

    def test_measurement_package_cannot_grant_budget(self):
        with tempfile.TemporaryDirectory(prefix='polaris-measurement-budget-') as temporary:
            root = Path(temporary).resolve()
            execution, _, _ = measurement_fixture(root, lambda report: report.update(allocated_fits=9))
            with self.assertRaisesRegex(ValueError, 'cannot authorize training'):
                r.verify_phase_a_package(root, execution)

    def test_changed_phase_A_configuration_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix='polaris-measurement-drift-') as temporary:
            root = Path(temporary).resolve()
            def change(report):
                report['category_phase_A']['jobs'][0]['parameters']['C'] = 99.
            execution, compatibility, design = measurement_fixture(root, change)
            with patch.object(r, 'verify_feature_compatibility', return_value=compatibility), \
                    patch.object(r, 'verify_specialist_design', return_value=design), \
                    self.assertRaisesRegex(ValueError, 'job/metric contract changed'):
                r.verify_phase_a_package(root, execution)

    def test_new_worker_code_cannot_silently_change_sealed_metric_kernels(self):
        raw = '\n'.join(f'def {n}():\n    return None\n' for n in r.MEASUREMENT_KERNEL_NAMES).encode()
        original = r.measurement_kernel_fingerprints(raw)
        extended = raw + b'\ndef new_worker():\n    return None\n'
        self.assertEqual(original, r.measurement_kernel_fingerprints(extended))
        changed = extended.replace(b'def task_loss_gap():\n    return None', b'def task_loss_gap():\n    return 1')
        self.assertNotEqual(original, r.measurement_kernel_fingerprints(changed))


def phase_a_grant_fixture():
    jobs = [dict(id=f'A-f{fold}-{role}') for fold in range(3) for role in ('A02', 'S1_14', 'S3_345')]
    grant = dict(format='endava-r7-phase-a-authorization/1.0.0', approved=True, actor='user_console',
        assistant_execution_authorized=False, runtime='synthetic-runtime', run='p097r7a-synthetic',
        runtime_manifest_sha256='a' * 64,
        budget=dict(classifier_fits=9, feature_fits=0, calibration_fits=0, encoder_fits=0, nested_inner_fits=0),
        job_ids=[j['id'] for j in jobs], starting_completed_fits=387, unused_nested_inner_fits=24,
        acceptance_targets=copy.deepcopy(r.TARGETS), user_approval_reference='synthetic user decision for unit test only',
        closed_actions=['Urgency_training', 'phase_B', 'nested_verification', 'formal_freeze', 'validation', 'final_test', 'deployment'])
    return grant, jobs


def runtime_fixture(root, change=None):
    parent, compatibility, design = measurement_fixture(root)
    package_folder, _ = r.stage_paths(root, parent, 'phase-a-package')
    package = r.decode((package_folder / 'report.json').read_bytes())
    pins = {r.CONFIG: r.CONFIG_SHA}
    previous, receipt = r.stage_paths(root, parent, 'phase-a-package')
    for path in (previous / 'manifest.json', previous / 'report.json', receipt):
        pins[path.relative_to(root).as_posix()] = r.sha(path.read_bytes())
    snapshots = {}
    for name in r.MEASUREMENT_SOURCES:
        path = root / name
        if not path.exists():
            r.write_new(path, (root / package['source_snapshots'][name]['path']).read_bytes())
        relative, pin = r.snapshot_source(root, name)
        snapshots[name] = dict(path=relative, sha256=pin)
        pins[relative] = pin
    report = dict(stage='9.7.R7.2.A.RUNTIME', status='runtime_prepared_not_authorized', policy=r.POLICY,
        acceptance_targets=r.TARGETS, parent=parent, parent_manifest_sha256=r.sha((previous / 'manifest.json').read_bytes()),
        source_snapshots=snapshots, environment=dict(synthetic=True), measurement_kernel_sha256=package['measurement_kernel_sha256'],
        training_ready=False, allocated_fits=0, execution_adapter_implemented=True, real_data_training_executed=False,
        authorization_file_created=False, proposed_classifier_fits=9)
    if change:
        change(report)
    execution = 'synthetic-runtime'
    r.write_stage(root, execution, 'phase-a-runtime', report, pins)
    return execution, package


def fold_scores_fixture(root, *, changed_expert_ID=False):
    run = 'p097r7a-synthetic'
    results = {}
    for role in ('A02', 'S1_14', 'S3_345'):
        job_id = 'A-f0-' + role
        classes = list(r.CATEGORY) if role == 'A02' else ['0', '1']
        scores = [[.5 if c in ('3', '11') else 0. for c in classes]] if role == 'A02' else [[.1, .9]]
        value = dict(job=job_id, fold=0, ids=['synthetic-row'], native_folds=[1], native_truth=['11'],
            classes=classes, classifier_original_classes=sorted(r.CATEGORY) if role == 'A02' else classes,
            scores=scores, scope='overlapping_inner_holdout_not_independent_acceptance')
        if role == 'S1_14' and changed_expert_ID:
            value['ids'] = ['different-synthetic-row']
        raw = r.encode(value)
        r.write_new(root / ('runs/' + run + '/jobs/' + job_id + '/scratch/inner-scores.json'), raw)
        results[job_id] = dict(payload=dict(status='completed', inner_scores_sha256=r.sha(raw)))
    return run, results


class PhaseARuntimeTests(unittest.TestCase):
    def test_no_authorization_stops_before_any_workload_or_claim(self):
        with tempfile.TemporaryDirectory(prefix='polaris-no-authorization-') as temporary:
            root = Path(temporary).resolve()
            with patch.object(r, 'verify_phase_a_runtime', side_effect=AssertionError('runtime IO')), \
                    patch.object(r, 'frozen_rows', side_effect=AssertionError('train IO')), \
                    patch.dict('sys.modules', {'numpy': None, 'joblib': None, 'sklearn': None}), \
                    self.assertRaisesRegex(ValueError, 'No training authorization'):
                r.phase_a_run(root, 'synthetic-runtime', 'p097r7a-synthetic', None)
            self.assertEqual(list(root.iterdir()), [])

    def test_grant_is_bound_to_exact_runtime_run_and_nine_jobs(self):
        grant, jobs = phase_a_grant_fixture()
        r.phase_a_grant_contract(grant, 'synthetic-runtime', 'p097r7a-synthetic', 'a' * 64, jobs)
        for field, value in (('runtime', 'other'), ('run', 'p097r7a-other'), ('runtime_manifest_sha256', 'b' * 64)):
            changed = copy.deepcopy(grant)
            changed[field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'authorization is required'):
                r.phase_a_grant_contract(changed, 'synthetic-runtime', 'p097r7a-synthetic', 'a' * 64, jobs)

    def test_grant_cannot_add_feature_fits_or_use_nested_reserve(self):
        grant, jobs = phase_a_grant_fixture()
        for field in ('feature_fits', 'calibration_fits', 'encoder_fits', 'nested_inner_fits'):
            changed = copy.deepcopy(grant)
            changed['budget'][field] = 1
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'budget/job scope'):
                r.phase_a_grant_contract(changed, 'synthetic-runtime', 'p097r7a-synthetic', 'a' * 64, jobs)

    def test_grant_cannot_open_Urgency_or_validation_or_assistant_execution(self):
        grant, jobs = phase_a_grant_fixture()
        for action in ('Urgency_training', 'validation', 'final_test'):
            changed = copy.deepcopy(grant)
            changed['closed_actions'].remove(action)
            with self.subTest(action=action), self.assertRaisesRegex(ValueError, 'cannot open other'):
                r.phase_a_grant_contract(changed, 'synthetic-runtime', 'p097r7a-synthetic', 'a' * 64, jobs)
        grant['assistant_execution_authorized'] = True
        with self.assertRaisesRegex(ValueError, 'authorization is required'):
            r.phase_a_grant_contract(grant, 'synthetic-runtime', 'p097r7a-synthetic', 'a' * 64, jobs)

    def test_missing_user_reference_or_changed_job_order_is_rejected(self):
        grant, jobs = phase_a_grant_fixture()
        grant['user_approval_reference'] = ''
        with self.assertRaisesRegex(ValueError, 'cannot open other'):
            r.phase_a_grant_contract(grant, 'synthetic-runtime', 'p097r7a-synthetic', 'a' * 64, jobs)
        grant['user_approval_reference'] = 'synthetic decision'
        grant['job_ids'].reverse()
        with self.assertRaisesRegex(ValueError, 'budget/job scope'):
            r.phase_a_grant_contract(grant, 'synthetic-runtime', 'p097r7a-synthetic', 'a' * 64, jobs)

    def test_fit_return_receipt_precedes_all_diagnostics(self):
        events = []
        receipt = r.one_classifier_fit(lambda: events.append('synthetic-fit-return'),
            lambda name, value: events.append(name), dict(run='synthetic', job='fake-estimator'))
        self.assertEqual(events, ['fit-started.json', 'synthetic-fit-return', 'fit-returned.json'])
        self.assertEqual(receipt['completed_fits'], 1)

    def test_fit_exception_is_recorded_as_unresolved_without_retry(self):
        events, calls = [], []
        def fail():
            calls.append(1)
            raise RuntimeError('synthetic optimizer exception')
        with self.assertRaisesRegex(RuntimeError, 'synthetic optimizer'):
            r.one_classifier_fit(fail, lambda name, value: events.append((name, value)), {})
        self.assertEqual(len(calls), 1)
        self.assertEqual([n for n, _ in events], ['fit-started.json', 'fit-exception.json'])
        self.assertTrue(events[-1][1]['partial_optimizer_work_possible'])

    def test_existing_start_ticket_blocks_fit_before_callback(self):
        with tempfile.TemporaryDirectory(prefix='polaris-fit-once-') as temporary:
            root = Path(temporary).resolve()
            r.durable_record(root / 'fit-started.json', dict(synthetic=True))
            calls = []
            with self.assertRaises(FileExistsError):
                r.one_classifier_fit(lambda: calls.append(1), lambda n, v: r.durable_record(root / n, v), {})
            self.assertEqual(calls, [])

    def test_returned_fit_is_counted_even_when_later_diagnostics_fail(self):
        with tempfile.TemporaryDirectory(prefix='polaris-return-ledger-') as temporary:
            root = Path(temporary).resolve()
            run, job = 'p097r7a-synthetic', dict(id='A-f0-A02')
            scratch = root / ('runs/' + run + '/jobs/' + job['id'] + '/scratch')
            identity = dict(run=run, job=job['id'])
            r.one_classifier_fit(lambda: None, lambda n, v: r.durable_record(scratch / n, v), identity)
            with self.assertRaisesRegex(RuntimeError, 'synthetic diagnostic failure'):
                raise RuntimeError('synthetic diagnostic failure')
            ledger = r.phase_a_accounting(root, run, [job])
            self.assertEqual(ledger['completed_fits'], 388)
            self.assertEqual(ledger['new_completed_fits'], 1)
            self.assertFalse(ledger['claim_may_be_deleted'])

    def test_started_fit_without_return_receipt_remains_unresolved(self):
        with tempfile.TemporaryDirectory(prefix='polaris-unresolved-ledger-') as temporary:
            root = Path(temporary).resolve()
            run, job = 'p097r7a-synthetic', dict(id='A-f0-A02')
            path = root / ('runs/' + run + '/jobs/' + job['id'] + '/scratch/fit-started.json')
            r.durable_record(path, dict(identity=dict(run=run, job=job['id'])))
            ledger = r.phase_a_accounting(root, run, [job])
            self.assertEqual(ledger['completed_fits'], 387)
            self.assertEqual(ledger['unresolved_attempts'], 1)
            self.assertFalse(ledger['automatic_retry'])

    def test_return_without_start_receipt_is_not_accepted(self):
        with tempfile.TemporaryDirectory(prefix='polaris-invalid-return-') as temporary:
            root = Path(temporary).resolve()
            run, job = 'p097r7a-synthetic', dict(id='A-f0-A02')
            path = root / ('runs/' + run + '/jobs/' + job['id'] + '/scratch/fit-returned.json')
            r.durable_record(path, dict(identity=dict(run=run, job=job['id']), completed_fits=1, status='fit_returned'))
            with self.assertRaisesRegex(ValueError, 'Invalid completed fit receipt'):
                r.phase_a_accounting(root, run, [job])

    def test_convergence_like_warning_is_preserved_with_returned_fit(self):
        events = {}
        def warn():
            warnings.warn('synthetic convergence review warning', UserWarning)
        receipt = r.one_classifier_fit(warn, lambda n, v: events.update({n: v}), {})
        self.assertEqual(receipt['warnings'][0]['category'], 'UserWarning')
        self.assertEqual(events['fit-returned.json']['completed_fits'], 1)

    def test_training_monitor_does_not_reuse_zero_fit_default_or_repair_F0(self):
        original = dict(real_training_executed=False, historical_F0_enforcement_verified=False)
        observed = r.training_monitor_evidence(original, True)
        self.assertTrue(observed['real_training_executed'])
        self.assertFalse(observed['generic_monitor_default_training_field'])
        self.assertFalse(observed['historical_F0_enforcement_verified'])
        self.assertIsNone(r.training_monitor_evidence(original, False)['real_training_executed'])
        self.assertFalse(original['real_training_executed'])

    def test_runtime_verify_remains_metadata_only_and_does_not_create_authorization(self):
        with tempfile.TemporaryDirectory(prefix='polaris-runtime-seals-') as temporary:
            root = Path(temporary).resolve()
            execution, package = runtime_fixture(root)
            with patch.object(r, 'verify_phase_a_package', return_value=package), \
                    patch.object(r, 'frozen_rows', side_effect=AssertionError('dataset IO')), \
                    patch.dict('sys.modules', {'numpy': None, 'joblib': None, 'sklearn': None}):
                report, _ = r.verify_phase_a_runtime(root, execution)
            self.assertFalse(report['authorization_file_created'])
            self.assertFalse(report['training_ready'])

    def test_runtime_source_drift_requires_a_new_technical_preflight(self):
        with tempfile.TemporaryDirectory(prefix='polaris-runtime-source-') as temporary:
            root = Path(temporary).resolve()
            execution, package = runtime_fixture(root)
            (root / 'scripts/project.py').write_bytes(b'# changed synthetic CLI')
            with patch.object(r, 'verify_phase_a_package', return_value=package), \
                    self.assertRaisesRegex(ValueError, 'Fingerprint mismatch'):
                r.verify_phase_a_runtime(root, execution)

    def test_runtime_preparation_report_cannot_allocate_real_fits(self):
        with tempfile.TemporaryDirectory(prefix='polaris-runtime-budget-') as temporary:
            root = Path(temporary).resolve()
            execution, package = runtime_fixture(root, lambda report: report.update(allocated_fits=9))
            with patch.object(r, 'verify_phase_a_package', return_value=package), \
                    self.assertRaisesRegex(ValueError, 'cannot authorize training'):
                r.verify_phase_a_runtime(root, execution)

    def test_changed_worker_job_is_rejected_before_claim_or_dataset_IO(self):
        with tempfile.TemporaryDirectory(prefix='polaris-worker-job-') as temporary:
            root = Path(temporary).resolve()
            job = dict(id='A-f0-A02', fold=0, parameters=dict(C=3.))
            request = dict(runtime='synthetic-runtime', run='p097r7a-synthetic', authorization_sha256='a' * 64,
                           fold=0, job=dict(job, parameters=dict(C=99.)))
            with patch.object(r, 'phase_a_authority', return_value=({}, {'category_phase_A': {'jobs': [job]}}, {})), \
                    patch.object(r, 'read', side_effect=AssertionError('claim IO')), \
                    self.assertRaisesRegex(ValueError, 'Unplanned classifier job'):
                r.phase_a_worker_authority(root, request, root / 'request.json')

    def test_full_inner_score_aggregation_preserves_original_general_tie_order(self):
        with tempfile.TemporaryDirectory(prefix='polaris-fold-scores-') as temporary:
            root = Path(temporary).resolve()
            run, results = fold_scores_fixture(root)
            fold = r.phase_a_read_fold_scores(root, run, 0, results)
            row = next(v for v in fold['policies']['P3_both']['metrics']['per_class'] if v['label'] == '11')
            self.assertEqual(row['tp'], 1)
            self.assertEqual(fold['fold'], 0)

    def test_changed_expert_ID_order_cannot_be_fused_with_general_predictions(self):
        with tempfile.TemporaryDirectory(prefix='polaris-fold-ID-order-') as temporary:
            root = Path(temporary).resolve()
            run, results = fold_scores_fixture(root, changed_expert_ID=True)
            with self.assertRaisesRegex(ValueError, 'ID/truth order differs'):
                r.phase_a_read_fold_scores(root, run, 0, results)


def saved_score_audit_fixture(fold=0):
    truth = ['1', '1', '3', '3', '4', '5', '6', '12']
    base = ['4', '1', '5', '3', '4', '5', '4', '12']
    general = [[.8 if c == label else .2 / 9 for c in r.CATEGORY] for label in base]
    first = [.2, .9, .02, .02, .1, .1, .6, .01]
    third = [.01, .01, .4, .8, .2, .1, .6, .01]
    docs = {}
    for role in ('A02', *r.EXPERTS):
        classes = list(r.CATEGORY) if role == 'A02' else ['0', '1']
        scores = general if role == 'A02' else [[1 - p, p] for p in (first if role == 'S1_14' else third)]
        docs[role] = dict(job=f'A-f{fold}-{role}', fold=fold,
            ids=[f'private-fixture-row-{j}' for j in range(len(truth))], native_truth=truth[:],
            native_folds=[(fold + 1) % 3] * len(truth), classes=classes, classifier_original_classes=classes[:],
            scores=scores, scope='overlapping_inner_holdout_not_independent_acceptance')
    replay = r.evaluate_specialist_fusion(truth, general, r.CATEGORY, {'S1_14': first, 'S3_345': third})
    replay.update(fold=fold, ordered_inner_ids_sha256=r.ids_sha(docs['A02']['ids']))
    weights = r.a02_weight_map(r.CATEGORY)
    diagnostics = {f'A-f{fold}-A02': dict(training_metrics=dict(per_class=[dict(label=c, support=1) for c in r.CATEGORY]))}
    for role, definition in r.EXPERTS.items():
        eligible = {definition['positive'], *definition['negatives']}
        indices = [j for j, c in enumerate(truth) if c in eligible]
        targets = [str(int(truth[j] == definition['positive'])) for j in indices]
        scores = [docs[role]['scores'][j] for j in indices]
        loss = r.cross_entropy_diagnostics(targets, scores, ['0', '1'], [weights[truth[j]] for j in indices],
            task_id=role, comparison_key='a' * 64, split_scope='inner')
        diagnostics[f'A-f{fold}-{role}'] = dict(training_metrics=dict(recall=1.),
            inner_metrics=r.binary_diagnostics(targets, scores),
            losses=dict(inner=loss, training=dict(weighted_denominator=math.fsum(weights[c] for c in eligible))))
    return docs, dict(folds=[replay], job_diagnostics=diagnostics)


def completed_run_fixture(root):
    runtime_id, package = runtime_fixture(root)
    runtime_folder, _ = r.stage_paths(root, runtime_id, 'phase-a-runtime')
    runtime = r.decode((runtime_folder / 'report.json').read_bytes())
    runtime_sha = r.sha((runtime_folder / 'manifest.json').read_bytes())
    grant, _ = phase_a_grant_fixture()
    grant['runtime_manifest_sha256'] = runtime_sha
    grant_sha = r.sha(r.encode(grant))
    r.write_new(runtime_folder.parent / 'phase-a-authorization.json', r.encode(grant))
    run = grant['run']
    jobs = package['category_phase_A']['jobs']
    package_folder, _ = r.stage_paths(root, runtime['parent'], 'phase-a-package')
    claim = r.encode(dict(run=run, runtime=runtime_id, authorization_sha256=grant_sha, job_ids=[j['id'] for j in jobs]))
    r.write_new(package_folder.parent / 'phase-a-execution-claim.json', claim)
    base = root / 'runs' / run
    files = {}
    def put(name, raw):
        r.write_new(base / name, raw)
        files[name] = r.sha(raw)
    put('run-started.json', r.encode(dict(claim_sha256=r.sha(claim))))
    for job in jobs:
        prefix = 'jobs/' + job['id'] + '/'
        identity = dict(run=run, job=job['id'])
        model, scores = b'not a pickle; synthetic artifact', r.encode(dict(synthetic_scores=True))
        worker = dict(payload=dict(job=job, status='completed', model_sha256=r.sha(model), inner_scores_sha256=r.sha(scores)),
                      monitor=dict(real_training_executed=True, cleanup_verified_for_observed_processes=True))
        for name, value in [('ticket.json', {}), ('request.json', {}), ('worker-result.json', worker),
                            ('scratch/fit-started.json', dict(identity=identity)),
                            ('scratch/fit-returned.json', dict(identity=identity, status='fit_returned', completed_fits=1)),
                            ('scratch/result.json', {})]:
            put(prefix + name, r.encode(value))
        put(prefix + 'scratch/model.joblib', model)
        put(prefix + 'scratch/inner-scores.json', scores)
        put('ledger-after-' + job['id'] + '.json', r.encode(dict(synthetic=True)))
    report = dict(accounting=r.phase_a_accounting(root, run, jobs), Phase_B_authorized=False, Urgency_training_authorized=False,
        policy=dict(r.POLICY, new_fits=9, completed_fits=396, research_fit_budget_authorized=True), acceptance_targets=r.TARGETS)
    put('report.json', r.encode(report))
    manifest = r.encode(dict(format='endava-r7-phase-a-execution/1.0.0', run=run, runtime=runtime_id,
        runtime_manifest_sha256=runtime_sha, authorization_sha256=grant_sha, files=files))
    r.write_new(base / 'manifest.json', manifest)
    r.write_new(runtime_folder.parent / 'phase-a-run-receipt.json',
                r.encode(dict(run=run, manifest_sha256=r.sha(manifest), authorization_sha256=grant_sha)))
    return runtime_id, run, runtime, package


def score_audit_receipt_fixture(root, change=None):
    pins = {r.CONFIG: r.CONFIG_SHA}
    patch_values = {}
    for name, path in (('SCORE_AUDIT_RUN_SHA', 'runs/' + r.SCORE_AUDIT_RUN + '/manifest.json'),
                        ('SCORE_AUDIT_RUNTIME_SHA', 'artifacts/praktikum09/endava-r7/' + r.SCORE_AUDIT_RUNTIME + '/phase-a-runtime/manifest.json')):
        raw = r.encode(dict(synthetic_parent=name))
        r.write_new(root / path, raw)
        patch_values[name] = pins[path] = r.sha(raw)
    sources = {}
    for generation in ('source_snapshots', 'historical_run_sources'):
        sources[generation] = {}
        for name in r.MEASUREMENT_SOURCES:
            raw = ('# synthetic ' + generation + ' ' + name).encode()
            pin = r.sha(raw)
            path = 'artifacts/praktikum09/source-snapshots/' + pin + '/' + name
            r.write_new(root / path, raw)
            pins[path] = pin
            sources[generation][name] = dict(path=path, sha256=pin)
    reviews = []
    for f in range(3):
        documents, historical = saved_score_audit_fixture(f)
        reviews.append(r.saved_score_fold_audit(documents, f, historical))
    report = dict(stage='9.7.R7.2.A.AUDIT', status='saved_score_audit_completed_no_policy_change', policy=r.SCORE_AUDIT_POLICY,
        acceptance_targets=r.TARGETS, parent_run=r.SCORE_AUDIT_RUN, parent_manifest_sha256=patch_values['SCORE_AUDIT_RUN_SHA'],
        historical_runtime_manifest_sha256=patch_values['SCORE_AUDIT_RUNTIME_SHA'], **sources,
        threshold=.5, threshold_search=False, calibration_performed=False, primary_policy='P3_both',
        remaining_approved_classifier_fits=0, training_authorization_created=False, original_run_mutated=False,
        raw_IDs_exported=False, train_data_read=True, raw_training_CSV_read=False, saved_inner_scores_read=True,
        model_or_embedding_bytes_read=False, model_inference_calls=0,
        new_model_scores_generated=False, stored_policy_replay=True, saved_score_documents=9,
        historical_screening_gate=dict(passes_proposed_screening_gate=False), pooled_independent_metrics_allowed=False, folds=reviews)
    if change:
        change(report)
    r.write_stage(root, 'synthetic-score-audit', 'phase-a-score-audit', report, pins)
    return patch_values


class SavedScoreAuditTests(unittest.TestCase):
    def test_grouped_AP_known_ranking_and_perfect_ranking(self):
        self.assertAlmostEqual(r.average_precision_grouped([True, False, True], [.9, .8, .7]), 5 / 6)
        self.assertEqual(r.average_precision_grouped([True, True, False], [.9, .8, .1]), 1.)

    def test_tied_AP_equals_prevalence_and_is_permutation_invariant(self):
        self.assertAlmostEqual(r.average_precision_grouped([True, False, True], [.5, .5, .5]), 2 / 3)
        self.assertAlmostEqual(r.average_precision_grouped([False, True, True], [.5, .5, .5]), 2 / 3)

    def test_AP_without_positive_support_is_undefined_not_fake_zero(self):
        self.assertIsNone(r.average_precision_grouped([False, False], [.4, .3]))
        self.assertIsNone(r.average_precision_grouped([], []))

    def test_invalid_scores_and_nonbinary_ranking_targets_are_rejected(self):
        for scores in ([float('nan')], [-.1], [1.1]):
            with self.subTest(scores=scores), self.assertRaisesRegex(ValueError, 'Invalid ranking'):
                r.average_precision_grouped([True], scores)
        with self.assertRaisesRegex(ValueError, 'Invalid ranking'):
            r.average_precision_grouped([1], [.5])

    def test_high_ranking_AP_does_not_change_the_fixed_operating_threshold(self):
        weights = r.a02_weight_map(r.CATEGORY)
        scope = r.audit_scope(['1', '1', '4', '4'], [.4, .3, .2, .1], [.1, .2, .3, .4], '1', weights)
        self.assertEqual(scope['expert_AP'], 1.)
        self.assertEqual(scope['operating_point']['recall'], 0.)
        self.assertEqual(scope['operating_point']['threshold'], .5)
        self.assertTrue(scope['no_operating_threshold_selected'])

    def test_weighted_loss_contributions_expose_rare_errors(self):
        scope = r.audit_scope(['1', '4'], [.01, .01], [.1, .2], '1', r.a02_weight_map(r.CATEGORY))
        rows = {v['native_class']: v for v in scope['weighted_loss_by_native_class']}
        self.assertGreater(rows['1']['weighted_loss_share'], .99)
        self.assertAlmostEqual(sum(v['weighted_loss_share'] for v in rows.values()), 1.)
        self.assertGreater(scope['weighted_CE_without_L2'], scope['natural_CE_without_L2'])

    def test_score_quantiles_use_sorted_values_and_preserve_empty_support(self):
        values = r.score_quantiles([4., 1., 3., 2.])
        self.assertEqual(values, dict(min=1., q25=1.75, median=2.5, q75=3.25, max=4.))
        self.assertIsNone(r.score_quantiles([]))

    def test_fold_audit_reconstructs_local_CE_and_does_not_export_IDs(self):
        docs, historical = saved_score_audit_fixture()
        result = r.saved_score_fold_audit(docs, 0, historical)
        self.assertTrue(result['fixed_policy_replay_matches'])
        self.assertNotIn('private-fixture-row-', r.encode(result).decode())
        self.assertEqual(result['experts']['S1_14']['inner_train_positives'], 1)
        self.assertEqual(result['experts']['S1_14']['scopes']['local_native_cohort']['positives'], 2)

    def test_full_inner_and_routed_scopes_do_not_hide_outside_cohort_FP(self):
        docs, historical = saved_score_audit_fixture()
        result = r.saved_score_fold_audit(docs, 0, historical)
        scopes = result['experts']['S1_14']['scopes']
        self.assertEqual(scopes['outside_local_cohort']['operating_point']['fp'], 1)
        self.assertEqual(scopes['local_native_cohort']['operating_point']['fp'], 0)
        self.assertEqual(scopes['routed_by_general']['positives'], 1)
        self.assertIsNone(scopes['outside_local_cohort']['expert_AP'])

    def test_changed_P3_threshold_cannot_rewrite_the_completed_result(self):
        docs, historical = saved_score_audit_fixture()
        historical['folds'][0]['policies']['P3_both']['threshold'] = .3
        with self.assertRaisesRegex(ValueError, 'replay differs'):
            r.saved_score_fold_audit(docs, 0, historical)

    def test_ID_order_native_fold_and_binary_namespace_mismatches_stop(self):
        for mode in ('IDs', 'fold', 'namespace'):
            docs, _ = saved_score_audit_fixture()
            if mode == 'IDs':
                docs['S1_14']['ids'] = list(reversed(docs['S1_14']['ids']))
            elif mode == 'fold':
                for value in docs.values():
                    value['native_folds'][0] = 0
            else:
                docs['S1_14']['classifier_original_classes'] = ['1', '4']
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                r.validated_saved_score_fold(docs, 0)

    def test_replay_comparison_preserves_1e_minus12_tolerance_and_boolean_types(self):
        self.assertTrue(r.same_audit_values(dict(v=.2), dict(v=.2 + 1e-13)))
        self.assertFalse(r.same_audit_values(dict(v=.2), dict(v=.2001)))
        self.assertFalse(r.same_audit_values(False, 0))

    def test_historical_runtime_accepts_checkout_drift_but_live_training_does_not(self):
        with tempfile.TemporaryDirectory(prefix='polaris-historical-runtime-') as temporary:
            root = Path(temporary).resolve()
            execution, package = runtime_fixture(root)
            (root / 'scripts/project.py').write_bytes(b'# new synthetic auditor CLI')
            with patch.object(r, 'verify_phase_a_package', return_value=package):
                historical, _ = r.verify_phase_a_runtime(root, execution, current_sources=False)
                self.assertEqual(historical['allocated_fits'], 0)
                with self.assertRaisesRegex(ValueError, 'Fingerprint mismatch'):
                    r.verify_phase_a_runtime(root, execution, current_sources=True)

    def test_historical_runtime_still_rejects_corrupted_source_snapshot(self):
        with tempfile.TemporaryDirectory(prefix='polaris-historical-source-') as temporary:
            root = Path(temporary).resolve()
            execution, package = runtime_fixture(root)
            folder, _ = r.stage_paths(root, execution, 'phase-a-runtime')
            runtime = r.decode((folder / 'report.json').read_bytes())
            (root / runtime['source_snapshots']['src/recovery_research.py']['path']).write_bytes(b'# corrupt synthetic snapshot')
            with patch.object(r, 'verify_phase_a_package', return_value=package), \
                    self.assertRaisesRegex(ValueError, 'Fingerprint mismatch'):
                r.verify_phase_a_runtime(root, execution, current_sources=False)

    def test_JSON_only_completed_run_verification_does_not_open_models(self):
        with tempfile.TemporaryDirectory(prefix='polaris-JSON-history-') as temporary:
            root = Path(temporary).resolve()
            runtime_id, run, runtime, package = completed_run_fixture(root)
            original_open = Path.open
            def no_model(path, *args, **kwargs):
                if path.suffix == '.joblib':
                    raise AssertionError('Model byte IO')
                return original_open(path, *args, **kwargs)
            with patch.object(r, 'configuration'), patch.object(r, 'verify_phase_a_runtime', return_value=(runtime, package)) as parent, \
                    patch.object(Path, 'open', no_model), patch.dict('sys.modules', {'joblib': None, 'numpy': None, 'sklearn': None}):
                result = r.verify_phase_a_run(root, runtime_id, run, model_bytes=False)
            self.assertEqual(result['verified_files'], 74)
            self.assertEqual(result['model_byte_files_skipped'], 9)
            parent.assert_called_once_with(root, runtime_id, current_sources=False)

    def test_default_run_verification_keeps_all_83_artifact_hash_checks(self):
        with tempfile.TemporaryDirectory(prefix='polaris-full-history-') as temporary:
            root = Path(temporary).resolve()
            runtime_id, run, runtime, package = completed_run_fixture(root)
            with patch.object(r, 'configuration'), patch.object(r, 'verify_phase_a_runtime', return_value=(runtime, package)):
                result = r.verify_phase_a_run(root, runtime_id, run)
            self.assertEqual(result['verified_files'], 83)
            self.assertEqual(result['new_fits_this_invocation'], 0)

    def test_audit_reader_rejects_model_closed_and_unlisted_members_before_IO(self):
        inputs = r.PhaseAScoreInputs.__new__(r.PhaseAScoreInputs)
        inputs.manifest = dict(files={'model.joblib': 'a' * 64, 'final.json': 'b' * 64})
        with patch.object(r, 'read', side_effect=AssertionError('unexpected IO')):
            for name in ('model.joblib', 'final.json', '../data/train.csv', 'not-listed.json'):
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'Unlisted/non-JSON/closed'):
                    inputs.json(name)

    def test_new_audit_policy_reports396_without_rewriting_old387_policy(self):
        with tempfile.TemporaryDirectory(prefix='polaris-audit-counter-') as temporary:
            root = Path(temporary).resolve()
            report = dict(stage='9.7.R7.2.A.AUDIT', status='saved_score_audit_completed_no_policy_change',
                policy=r.SCORE_AUDIT_POLICY, acceptance_targets=r.TARGETS)
            r.write_stage(root, 'new-counter', 'phase-a-score-audit', report, {r.CONFIG: r.CONFIG_SHA})
            verified = r.verify_stage(root, 'new-counter', 'phase-a-score-audit')[1]
            self.assertEqual(verified['policy']['completed_fits'], 396)
            self.assertEqual(r.POLICY['completed_fits'], 387)
            self.assertEqual(verified['policy']['unused_nested_inner_fits'], 24)
            self.assertFalse(verified['policy']['research_fit_budget_authorized'])

    def test_sealed_audit_verify_does_not_read_scores_or_load_models(self):
        with tempfile.TemporaryDirectory(prefix='polaris-audit-seals-') as temporary:
            root = Path(temporary).resolve()
            values = score_audit_receipt_fixture(root)
            with patch.multiple(r, **values), patch.dict('sys.modules', {'numpy': None, 'joblib': None, 'sklearn': None}), \
                    patch.object(r.PhaseAScoreInputs, '__init__', side_effect=AssertionError('score reread')):
                report = r.verify_phase_a_score_audit(root, 'synthetic-score-audit')
            self.assertFalse(report['threshold_search'])
            self.assertEqual(report['remaining_approved_classifier_fits'], 0)

    def test_audit_cannot_allocate_a_new_budget_or_change_threshold(self):
        for field, value in (('remaining_approved_classifier_fits', 1), ('threshold', .3), ('calibration_performed', True)):
            with tempfile.TemporaryDirectory(prefix='polaris-audit-scope-') as temporary:
                root = Path(temporary).resolve()
                values = score_audit_receipt_fixture(root, lambda report: report.update({field: value}))
                with self.subTest(field=field), patch.multiple(r, **values), \
                        self.assertRaisesRegex(ValueError, 'cannot change predictions'):
                    r.verify_phase_a_score_audit(root, 'synthetic-score-audit')


def urgency_scope_fixture(full=False):
    rows, folds = [], []
    count = 33995 if full else 72
    for i in range(count):
        if full:
            group = i if i < 32443 else i - 32443
            fold = group % 3
            oracle = i < 9713
            urgency = ('0' if i < 1171 else '1' if i < 5915 else '2') if oracle else '3'
        else:
            group, urgency = i // 3, str(i % 3)
            fold, oracle = group // 8, True
        row = dict(zip(r.HEADERS, [f'private-urgency-row-{i}', '' if i % 7 == 0 else 'Subject',
            'From: synthetic\n> quoted\nbody' if i % 5 == 0 else 'Subject body', '0' if oracle else '1',
            '10' if i % 31 == 0 else '4', 'sub1', 'sub2', 'service', urgency, '0'], strict=True))
        rows.append(row)
        folds.append(dict(id=row['id'], fold=str(fold), group=f'private-urgency-group-{group}'))
    return rows, folds


class UrgencyReadinessTests(unittest.TestCase):
    def test_inner_groups_and_frozen_outer_fold_are_disjoint_and_complete(self):
        rows, folds = urgency_scope_fixture()
        original = copy.deepcopy((rows, folds))
        for fold in range(3):
            training, inner = r.urgency_partition_indices(rows, folds, fold)
            expected = {i for i, value in enumerate(folds) if value['fold'] != str(fold)}
            self.assertEqual(set(training) | set(inner), expected)
            self.assertFalse(set(training) & set(inner))
            self.assertFalse({folds[i]['group'] for i in training} & {folds[i]['group'] for i in inner})
            self.assertEqual(training, sorted(training))
            self.assertEqual(inner, sorted(inner))
        self.assertEqual((rows, folds), original)

    def test_split_membership_is_label_blind_not_selected_by_U0_support(self):
        rows, folds = urgency_scope_fixture()
        before = r.urgency_partition_indices(rows, folds, 0)
        for row in rows:
            row['urgency'] = str((int(row['urgency']) + 1) % 3)
            row['category'] = '12'
        self.assertEqual(before, r.urgency_partition_indices(rows, folds, 0))

    def test_source_reordering_keeps_group_assignment_and_new_source_order(self):
        rows, folds = urgency_scope_fixture()
        before = r.urgency_partition_indices(rows, folds, 0)
        train_ids = {rows[i]['id'] for i in before[0]}
        rows.reverse()
        folds.reverse()
        training, inner = r.urgency_partition_indices(rows, folds, 0)
        self.assertEqual({rows[i]['id'] for i in training}, train_ids)
        self.assertEqual(training, sorted(training))

    def test_missing_inner_class_stops_without_searching_another_seed(self):
        rows, folds = urgency_scope_fixture()
        _, inner = r.urgency_partition_indices(rows, folds, 0)
        for i in inner:
            rows[i]['urgency'] = '1'
        with self.assertRaisesRegex(ValueError, 'stop without resampling'):
            r.urgency_partition_indices(rows, folds, 0)

    def test_cross_outer_frozen_group_and_invalid_fold_are_rejected(self):
        rows, folds = urgency_scope_fixture()
        for fold in (True, -1, 3):
            with self.subTest(fold=fold), self.assertRaisesRegex(ValueError, 'outer fold'):
                r.urgency_partition_indices(rows, folds, fold)
        folds[30]['group'] = folds[0]['group']
        with self.assertRaisesRegex(ValueError, 'crosses folds'):
            r.urgency_partition_indices(rows, folds, 0)

    def test_type1_NA_is_excluded_but_unsupported_Category_is_retained(self):
        rows, folds = urgency_scope_fixture()
        for i in range(0, len(rows), 3):
            row = dict(rows[i], id='non-oracle-' + rows[i]['id'], ticket_type='1', urgency='3')
            rows.append(row)
            folds.append(dict(folds[i], id=row['id']))
        training, inner = r.urgency_partition_indices(rows, folds, 0)
        included = training + inner
        self.assertTrue(all(rows[i]['ticket_type'] == '0' for i in included))
        self.assertTrue(any(rows[i]['category'] == '10' for i in included))
        self.assertNotIn('3', r.urgency_scope_summary(rows, folds, included)['support'])

    def test_runtime_context_rejects_labels_workflow_and_wrong_string_types(self):
        payload = dict(subject='Subject', text='Body')
        self.assertEqual(len(r.urgency_runtime_context(payload)), 6)
        for field in r.urgency_availability_contract()['forbidden_runtime_fields']:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'subject/text only'):
                r.urgency_runtime_context(dict(payload, **{field: '0'}))
        with self.assertRaisesRegex(ValueError, 'strings'):
            r.urgency_runtime_context(dict(subject=None, text='Body'))

    def test_context_is_deterministic_with_forwarded_quotes_and_blank_subject(self):
        payload = dict(subject=' ', text='From: synthetic\n> quote\n\nbody')
        first = r.urgency_runtime_context(payload)
        self.assertEqual(first, r.urgency_runtime_context(payload))
        self.assertEqual(first[2:5], [1., 0., 1.])
        self.assertEqual(first[5], .25)

    def test_weight_normalization_and_inner_loss_keep_training_W03_map(self):
        support = {'0': 2, '1': 8, '2': 6}
        weights = r.urgency_training_weights(support)
        self.assertAlmostEqual(sum(weights[k] * support[k] for k in support) / 16, 1.)
        self.assertAlmostEqual(weights['0'] / weights['1'], 4 ** .75)
        self.assertGreater(weights['0'], weights['2'])
        for changed in ({'0': 0, '1': 8, '2': 6}, {'0': 2, '1': 8, '2': 6, '3': 1}):
            with self.assertRaises(ValueError):
                r.urgency_training_weights(changed)

    def test_outer_or_inner_text_changes_cannot_change_split_or_training_weights(self):
        rows, folds = urgency_scope_fixture()
        before = r.urgency_readiness_plan(rows, folds)
        _, inner = r.urgency_partition_indices(rows, folds, 0)
        for i in inner:
            rows[i]['text'] = 'changed future diagnostic text'
        after = r.urgency_readiness_plan(rows, folds)
        self.assertEqual(before['folds'][0]['W03_weights'], after['folds'][0]['W03_weights'])
        self.assertEqual(before['folds'][0]['training'], after['folds'][0]['training'])
        self.assertEqual(before['folds'][0]['inner'], after['folds'][0]['inner'])
        self.assertNotEqual(before['folds'][0]['field_diagnostics']['inner'], after['folds'][0]['field_diagnostics']['inner'])

    def test_diagnostics_do_not_export_private_IDs_groups_or_text(self):
        rows, folds = urgency_scope_fixture()
        raw = r.encode(r.urgency_readiness_plan(rows, folds)).decode()
        for private in ('private-urgency-row-', 'private-urgency-group-', 'From: synthetic', 'Subject body'):
            self.assertNotIn(private, raw)

    def test_two_row_quantiles_are_interpolated_and_finite(self):
        rows, _ = urgency_scope_fixture()
        result = r.urgency_field_audit(rows, list(range(6)))
        for cohort in result.values():
            for value in cohort['features'].values():
                self.assertEqual(value['n'], 2)
                self.assertLessEqual(value['p10'], value['median'])
                self.assertLessEqual(value['median'], value['p90'])

    def test_schema_computability_does_not_claim_chronology_or_accuracy(self):
        contract = r.urgency_availability_contract()
        self.assertTrue(contract['prediction_time_computability_from_payload'])
        self.assertFalse(contract['operational_availability_verified'])
        self.assertFalse(contract['accuracy_or_causal_gain_inferred'])
        self.assertEqual(contract['historical_creation_time_text_snapshot'], 'not_verified')
        self.assertFalse(contract['workflow_features_allowed'])
        self.assertEqual(r.research_stage_policy('urgency-readiness')['completed_fits'], 396)
        self.assertEqual(r.research_stage_policy('phase-a-package')['completed_fits'], 387)

    def test_parent_metadata_and_R4_reference_are_pinned_without_model_or_score_IO(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-parents-') as temporary:
            root = Path(temporary).resolve()
            spec = dict(encoder='S02', model='M00', multiplier=1., norm='N00', reg='R00',
                representation='J02', sparse_anchor='EU-F05-W03-R00-M00-N00', task='EU', weight='W03')
            candidate = r.encode(dict(id='R4-EU04', spec=spec))
            member = 'candidates/R4-EU04/candidate.json'
            run = 'runs/synthetic-r4'
            r.write_new(root / run / member, candidate)
            raw = r.encode(dict(files={member: r.sha(candidate)}))
            r.write_new(root / run / 'manifest.json', raw)
            configuration = dict(sources=[dict(id='history-3', run=run, manifest_sha256=r.sha(raw))])
            package = dict(stage='9.7.R7.2.A.PREP', status='measurement_package_prepared_not_authorized',
                policy=r.POLICY, acceptance_targets=r.TARGETS, urgency_design=dict(
                    proposed_inner_cost=dict(matched_controls=3, context_candidates=3, classifier_fits=6,
                        feature_fits=3, encoder_fits=0, allocated_fits=0, approved=False,
                        nested_reserve_consumed=0, outer_refits_not_in_six=True),
                    best_macro_reference=dict(id='R4-EU04', macro=.55)))
            result = r.write_stage(root, r.URGENCY_PACKAGE_PARENT, 'phase-a-package', package, {r.CONFIG: r.CONFIG_SHA})
            folder, receipt = r.stage_paths(root, r.URGENCY_AUDIT_PARENT, 'phase-a-score-audit')
            audit = dict(policy=r.SCORE_AUDIT_POLICY, remaining_approved_classifier_fits=0)
            audit_raw = r.encode(dict(synthetic_parent_manifest=True))
            r.write_new(folder / 'manifest.json', audit_raw)
            r.write_new(folder / 'report.json', r.encode(audit))
            r.write_new(receipt, r.encode(dict(synthetic_receipt=True)))
            values = dict(URGENCY_PACKAGE_SHA=result['manifest_sha256'], URGENCY_AUDIT_SHA=r.sha(audit_raw))
            with patch.multiple(r, **values), patch.object(r, 'configuration', return_value=(configuration, b'{}')), \
                    patch.object(r, 'verify_phase_a_score_audit', return_value=audit), \
                    patch.object(r, 'frozen_rows', side_effect=AssertionError('dataset IO')), \
                    patch.object(r, 'saved_score_fold_audit', side_effect=AssertionError('score IO')), \
                    patch.dict('sys.modules', {'sklearn': None, 'numpy': None, 'joblib': None}):
                reference, pins = r.urgency_readiness_parents(root, r.URGENCY_AUDIT_PARENT)
                self.assertEqual(reference['spec'], spec)
                self.assertEqual(pins[run + '/' + member], r.sha(candidate))
                (root / run / member).write_bytes(b'{"corrupt":true}')
                with self.assertRaisesRegex(ValueError, 'Fingerprint mismatch'):
                    r.urgency_readiness_parents(root, r.URGENCY_AUDIT_PARENT)

    def prepare_fixture(self, root):
        for name in (*r.MEASUREMENT_SOURCES, 'src/ml/optimization.py', 'src/ml/classifiers.py',
                     'src/ml/endava_data.py', 'src/text.py'):
            r.write_new(root / name, ('# synthetic source: ' + name).encode())
        reference = dict(id='R4-EU04', spec=dict(task='EU'), historical_metrics=dict(macro=.55))
        pins = {r.CONFIG: r.CONFIG_SHA}
        rows, folds = urgency_scope_fixture(full=True)
        with patch.object(r, 'urgency_readiness_parents', return_value=(reference, pins)), \
                patch.object(r, 'frozen_rows', return_value=(rows, folds, r.FROZEN)), \
                patch.dict('sys.modules', {'sklearn': None, 'numpy': None, 'joblib': None, 'torch': None}):
            result = r.urgency_readiness(root, 'synthetic-urgency-v1', r.URGENCY_AUDIT_PARENT)
        return reference, pins, result

    def test_preparation_and_sealed_verify_need_no_ML_or_dataset_replay(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-readiness-') as temporary:
            root = Path(temporary).resolve()
            reference, pins, result = self.prepare_fixture(root)
            with patch.object(r, 'urgency_readiness_parents', return_value=(reference, pins)), \
                    patch.object(r, 'frozen_rows', side_effect=AssertionError('dataset replay')), \
                    patch.object(r, 'urgency_readiness_plan', side_effect=AssertionError('split replay')), \
                    patch.dict('sys.modules', {'sklearn': None, 'numpy': None, 'joblib': None}):
                report = r.verify_urgency_readiness(root, 'synthetic-urgency-v1')
            self.assertEqual(result['policy']['completed_fits'], 396)
            self.assertEqual(report['proposed_cost']['feature_fits'], 3)
            self.assertEqual(report['allocated_fits'], 0)
            self.assertFalse(report['measurement_package_ready'])
            self.assertFalse(report['policy']['validation_read'])
            self.assertFalse(report['policy']['final_test_read'])
            self.assertEqual(report['policy']['unused_nested_inner_fits'], 24)
            with patch.object(r, 'urgency_readiness_parents', side_effect=AssertionError('parent IO')), \
                    self.assertRaisesRegex(ValueError, 'Fresh Urgency'):
                r.urgency_readiness(root, 'synthetic-urgency-v1', r.URGENCY_AUDIT_PARENT)

    def test_readiness_rejects_authorization_scope_and_weight_drift(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-contract-') as temporary:
            root = Path(temporary).resolve()
            self.prepare_fixture(root)
            folder, _ = r.stage_paths(root, 'synthetic-urgency-v1', 'urgency-readiness')
            original = r.decode((folder / 'report.json').read_bytes())
            for field, value in (('training_ready', True), ('allocated_fits', 6), ('model_or_embedding_bytes_read', True)):
                report = copy.deepcopy(original)
                report[field] = value
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'cannot authorize'):
                    r.urgency_readiness_contract(report)
            report = copy.deepcopy(original)
            report['scope_plan']['folds'][0]['W03_weights']['0'] += .1
            with self.assertRaisesRegex(ValueError, 'W03 weights changed'):
                r.urgency_readiness_contract(report)
            report = copy.deepcopy(original)
            report['field_availability']['operational_availability_verified'] = True
            with self.assertRaisesRegex(ValueError, 'availability drift'):
                r.urgency_readiness_contract(report)
            report = copy.deepcopy(original)
            report['feature_provenance']['Category_C02_objects_reusable'] = True
            with self.assertRaisesRegex(ValueError, 'feature provenance drift'):
                r.urgency_readiness_contract(report)

    def test_corrupted_source_snapshot_and_parent_link_are_rejected(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-seals-') as temporary:
            root = Path(temporary).resolve()
            reference, pins, _ = self.prepare_fixture(root)
            folder, _ = r.stage_paths(root, 'synthetic-urgency-v1', 'urgency-readiness')
            report = r.decode((folder / 'report.json').read_bytes())
            source = report['source_snapshots']['src/recovery_research.py']['path']
            (root / source).write_bytes(b'# corrupt synthetic source')
            with patch.object(r, 'urgency_readiness_parents', return_value=(reference, pins)), \
                    self.assertRaisesRegex(ValueError, 'Fingerprint mismatch'):
                r.verify_urgency_readiness(root, 'synthetic-urgency-v1')
            with patch.object(r, 'verify_phase_a_score_audit', side_effect=AssertionError('audit IO')), \
                    self.assertRaisesRegex(ValueError, 'completed saved-score audit'):
                r.urgency_readiness_parents(root, 'unreviewed-parent')


def urgency_mixed_scope_fixture():
    rows, folds = urgency_scope_fixture()
    for i in range(0, len(rows), 3):
        row = dict(rows[i], id='NA-' + rows[i]['id'], ticket_type='1', urgency='3')
        rows.append(row)
        folds.append(dict(folds[i], id=row['id']))
    return rows, folds


def urgency_recipe_metadata_fixture(root):
    for name in (*r.MEASUREMENT_SOURCES, 'src/ml/optimization.py', 'src/ml/classifiers.py', 'src/text.py',
                 *r.URGENCY_HISTORY_SOURCES):
        if not (root / name).exists():
            r.write_new(root / name, ('# synthetic code only: ' + name).encode())
    history = {name: r.sha((root / name).read_bytes()) for name in r.URGENCY_HISTORY_SOURCES}
    snapshot = r.encode(dict(model=dict(repo='BAAI/bge-small-en-v1.5', revision='5c38ec7c405ec4b44b94cc5a9bb96e735b38267a',
        limit=512, pooling='cls', layers=12), files={'model.safetensors': 'f' * 64}))
    r.write_new(root / 'runs/p097r3-models/S02/snapshot.json', snapshot)
    common = dict(train_sha256=r.FROZEN[r.TRAIN], fold_sha256=r.FROZEN[r.FOLDS], validation_read=False,
                  final_test_read=False, deployable=False)
    cache = dict(common, rows=33995, new_cv_fits=0,
        encoders={'S02': dict(snapshot_sha256=r.sha(snapshot))}, source_sha256=history)
    descriptors = []
    def put(tag, run, documents, extra=None):
        files = dict(extra or {})
        for name, value in documents.items():
            raw = r.encode(value)
            r.write_new(root / run / name, raw)
            files[name] = r.sha(raw)
        raw = r.encode(dict(files=files))
        r.write_new(root / run / 'manifest.json', raw)
        descriptor = dict(id=tag, run=run, manifest_sha256=r.sha(raw))
        descriptors.append(descriptor)
        return descriptor
    c = put('history-5', 'runs/p097r3cache-20261127T071944Z-680a154c', {'metadata.json': cache},
        {'S02-J02.npy': 'a' * 64, 'ids.json': 'b' * 64})
    r4 = dict(common, cache_run=c['run'], cache_manifest_sha256=c['manifest_sha256'],
              new_encoder_extractions=0, source_sha256=history)
    put('history-3', 'runs/p097r4-20261127T082851Z-71d5ebd9', {'metadata.json': r4})
    gate = dict(id='ET-F03-W04-R00-M01-N00', status='completed', fingerprint='c' * 64,
        spec=dict(feature='F03', model='M01', norm='N00', reg='R00', task='ET', weight='W04'))
    put('history-11', 'runs/p097-20261126T144610Z-5131930b', {'metadata.json': dict(stage='regularization_not_gate')})
    put('history-12', 'runs/p097-20261126T155058Z-5133410f',
        {'candidates/ET-F03-W04-R00-M01-N00/candidate.json': gate})
    return dict(sources=descriptors)


class UrgencyMeasurementTests(unittest.TestCase):
    def test_recipe_preserves_R4_control_and_separates_gate_cost(self):
        recipe = r.urgency_measurement_recipe()
        self.assertEqual(recipe['classifier']['parameters']['C'], 1.)
        self.assertFalse(recipe['classifier']['Category_A02_C3_or_rare_factors_inherited'])
        self.assertFalse(recipe['sparse']['Category_C02_reuse'])
        self.assertFalse(recipe['fusion']['global_renormalization'])
        self.assertEqual(recipe['proposed_cost']['classifier_fits'], 6)
        self.assertEqual(recipe['proposed_cost']['feature_fits'], 3)
        self.assertEqual(recipe['proposed_cost']['allocated_fits'], 0)
        self.assertEqual(recipe['inner_E2E']['upstream_proposal_only']['classifier_fits'], 3)
        self.assertEqual(recipe['inner_E2E']['upstream_proposal_only']['feature_fits'], 3)
        self.assertEqual(recipe['inner_E2E']['upstream_proposal_only']['allocated_fits'], 0)

    def test_context_scaling_is_fixed_deterministic_and_does_not_fit_a_scaler(self):
        payload = dict(subject='Subject', text='From: synthetic\n> quote\nbody')
        result = r.urgency_scaled_context(payload)
        self.assertEqual(result, r.urgency_scaled_context(payload))
        self.assertEqual(len(result), 6)
        self.assertAlmostEqual(math.sqrt(sum(v * v for v in result)), .25)
        self.assertTrue(all(math.isfinite(v) and v >= 0 for v in result))
        self.assertEqual(r.urgency_measurement_recipe()['context']['scaler_fits'], 0)

    def test_empty_subject_does_not_become_a_redundancy_or_true_label_feature(self):
        result = r.urgency_scaled_context(dict(subject='', text='Body'))
        self.assertGreater(result[2], 0)
        self.assertEqual(result[3], 0)
        with self.assertRaisesRegex(ValueError, 'subject/text only'):
            r.urgency_scaled_context(dict(subject='', text='Body', urgency='0'))

    def test_all_type_extension_keeps_exact_Oracle_membership_and_group_integrity(self):
        rows, folds = urgency_mixed_scope_fixture()
        readiness = dict(scope_plan=r.urgency_readiness_plan(rows, folds))
        original = copy.deepcopy((rows, folds))
        result = r.urgency_all_type_scopes(rows, folds, readiness)
        for full, oracle in zip(result, readiness['scope_plan']['folds'], strict=True):
            self.assertTrue(full['Oracle_membership_matches_readiness'])
            self.assertEqual(full['group_overlap'], 0)
            for role in ('training', 'inner'):
                self.assertEqual(full[role]['type_support']['0'], oracle[role]['rows'])
                self.assertGreater(full[role]['type_support']['1'], 0)
        self.assertEqual((rows, folds), original)

    def test_changed_Oracle_membership_stops_before_E2E_scope_extension(self):
        rows, folds = urgency_mixed_scope_fixture()
        readiness = dict(scope_plan=r.urgency_readiness_plan(rows, folds))
        readiness['scope_plan']['folds'][0]['inner']['membership_sha256'] = 'f' * 64
        with self.assertRaisesRegex(ValueError, 'Oracle membership replay mismatch'):
            r.urgency_all_type_scopes(rows, folds, readiness)

    def test_all_type_extension_exports_fingerprints_without_IDs_or_labels_as_inputs(self):
        rows, folds = urgency_mixed_scope_fixture()
        readiness = dict(scope_plan=r.urgency_readiness_plan(rows, folds))
        raw = r.encode(r.urgency_all_type_scopes(rows, folds, readiness)).decode()
        self.assertNotIn('private-urgency-row-', raw)
        self.assertNotIn('private-urgency-group-', raw)
        self.assertFalse(r.urgency_measurement_recipe()['inner_E2E']['true_type_as_runtime_gate_allowed'])

    def test_Oracle_metrics_AP_confusion_and_E2E_absence_are_distinct(self):
        result = r.urgency_score_diagnostics(['0', '1', '2'], [[.4, .3, .3], [.6, .2, .2], [0., .1, .9]],
            {'0': 1, '1': 1, '2': 1}, task_id='R7-U00-CONTROL', comparison_key='a' * 64, split_scope='inner')
        metrics = result['metrics']
        self.assertEqual(metrics['confusion_matrix'], [[1, 0, 0], [1, 0, 0], [0, 0, 1]])
        self.assertAlmostEqual(metrics['macro'], 5 / 9)
        self.assertAlmostEqual(metrics['oracle_U0_AP'], .5)
        self.assertEqual(metrics['per_class'][0]['recall'], 1.)
        self.assertEqual(metrics['per_class'][0]['precision'], .5)
        self.assertIsNone(metrics['E2E_metrics'])

    def test_weighted_CE_uses_training_support_and_final_gap_remains_visible(self):
        support = {'0': 2, '1': 1, '2': 1}
        labels = ['0', '0', '1', '2']
        correct = [[.8, .1, .1], [.8, .1, .1], [.1, .8, .1], [.1, .1, .8]]
        worse = [[.8, .1, .1], [.2, .4, .4], [.1, .8, .1], [.1, .1, .8]]
        kwargs = dict(task_id='R7-U01-CONTEXT', comparison_key='a' * 64)
        train = r.urgency_score_diagnostics(labels, correct, support, split_scope='training', **kwargs)
        inner = r.urgency_score_diagnostics(labels, worse, support, split_scope='inner', **kwargs)
        self.assertAlmostEqual(train['loss']['natural_CE_without_L2'], -math.log(.8))
        self.assertNotAlmostEqual(inner['loss']['natural_CE_without_L2'], inner['loss']['weighted_CE_without_L2'])
        gap = r.task_loss_gap(train['loss'], inner['loss'])
        self.assertGreater(gap['natural_CE_gap'], 0)
        self.assertFalse(gap['overfit_absence_proven'])
        self.assertFalse(gap['per_epoch_curves_available'])

    def test_invalid_Urgency_scores_namespace_or_training_support_are_rejected(self):
        kwargs = dict(task_id='R7-U00-CONTROL', comparison_key='a' * 64, split_scope='training')
        good = [[.8, .1, .1], [.1, .8, .1], [.1, .1, .8]]
        with self.assertRaisesRegex(ValueError, 'training support mismatch'):
            r.urgency_score_diagnostics(['0', '1', '2'], good, {'0': 2, '1': 1, '2': 1}, **kwargs)
        for scores in ([[.8, .1], [.1, .8], [.1, .1]], [[float('nan'), .1, .1], *good[1:]]):
            with self.assertRaisesRegex(ValueError, 'Invalid probability'):
                r.urgency_score_diagnostics(['0', '1', '2'], scores, {'0': 1, '1': 1, '2': 1}, **kwargs)
        with self.assertRaisesRegex(ValueError, 'all native classes'):
            r.urgency_score_diagnostics(['0', '1', '3'], good, {'0': 1, '1': 1, '2': 1}, **kwargs)

    def test_zero_probability_is_floored_without_fake_calibration(self):
        result = r.urgency_score_diagnostics(['0', '1', '2'], [[0., 1., 0.], [0., 1., 0.], [0., 0., 1.]],
            {'0': 1, '1': 1, '2': 1}, task_id='R7-U00-CONTROL', comparison_key='a' * 64, split_scope='inner')
        self.assertEqual(result['loss']['true_probabilities_below_floor'], 1)
        self.assertAlmostEqual(result['loss']['natural_CE_without_L2'], -math.log(1e-15) / 3)
        self.assertFalse(r.urgency_measurement_recipe()['screening']['threshold_search'])

    def test_historical_source_allowlist_and_drift_are_rejected_without_import(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-code-') as temporary:
            root = Path(temporary).resolve()
            name = r.URGENCY_HISTORY_SOURCES[0]
            raw = b'raise AssertionError("must not execute")\n'
            r.write_new(root / name, raw)
            self.assertEqual(r.urgency_historical_code(root, name, r.sha(raw)), raw)
            with self.assertRaisesRegex(ValueError, 'Fingerprint mismatch'):
                r.urgency_historical_code(root, name, 'f' * 64)
            with patch.object(r, 'read', side_effect=AssertionError('unexpected IO')), \
                    self.assertRaisesRegex(ValueError, 'Unlisted Urgency historical source'):
                r.urgency_historical_code(root, 'data/train.csv', 'f' * 64)

    def test_missing_historical_source_reads_pinned_git_blob_without_restoring_it(self):
        import types
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-git-') as temporary:
            root = Path(temporary).resolve()
            name, raw = r.URGENCY_HISTORY_SOURCES[0], b'# synthetic historical bytes\n'
            index = dict(schema='polaris-source-archive-v1', source_commit='a' * 40,
                         files=[dict(path=name, sha256=r.sha(raw), bytes=len(raw))])
            r.write_new(root / 'docs/archive-manifest.json', r.encode(index))
            with patch('subprocess.run', return_value=types.SimpleNamespace(returncode=0, stdout=raw)) as call:
                self.assertEqual(r.urgency_historical_code(root, name, r.sha(raw)), raw)
            self.assertEqual(call.call_args.args[0], ['git', '--no-replace-objects', 'show', 'a' * 40 + ':' + name])
            self.assertFalse((root / name).exists())

    def test_recipe_evidence_reads_only_metadata_not_model_arrays_or_OOF_scores(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-recipe-') as temporary:
            root = Path(temporary).resolve()
            config = urgency_recipe_metadata_fixture(root)
            with patch.object(r, 'configuration', return_value=(config, b'{}')), \
                    patch.dict('sys.modules', {'numpy': None, 'sklearn': None, 'joblib': None, 'torch': None}):
                evidence, pins = r.urgency_recipe_evidence(root)
            self.assertFalse(evidence['type_gate']['inner_reuse_allowed'])
            self.assertFalse(evidence['S02']['binary_integrity_rechecked'])
            self.assertFalse(evidence['S02']['pretraining_corpus_leakage_audited'])
            self.assertFalse(any(k.endswith(('.npy', '.joblib', '.safetensors', '.csv')) for k in pins))

    def test_gate_source_uses_pinned_run_not_numbered_history_alias(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-gate-source-') as temporary:
            root = Path(temporary).resolve()
            config = urgency_recipe_metadata_fixture(root)
            gate = next(v for v in config['sources'] if v['run'] == r.URGENCY_GATE_RUN)
            self.assertEqual(gate['id'], 'history-12')
            gate['id'] = 'renamed-gate-alias'
            decoy = next(v for v in config['sources'] if v['id'] == 'history-11')
            config['sources'].reverse()
            with patch.object(r, 'configuration', return_value=(config, b'{}')), \
                    patch.dict('sys.modules', {'numpy': None, 'sklearn': None, 'joblib': None}):
                evidence, pins = r.urgency_recipe_evidence(root)
            self.assertEqual(evidence['type_gate']['run'], r.URGENCY_GATE_RUN)
            self.assertNotIn(decoy['run'] + '/manifest.json', pins)
            self.assertIn(r.URGENCY_GATE_RUN + '/candidates/ET-F03-W04-R00-M01-N00/candidate.json', pins)

    def test_missing_or_duplicate_gate_run_stops_instead_of_using_another_alias(self):
        for mode in ('missing', 'duplicate'):
            with tempfile.TemporaryDirectory(prefix='polaris-urgency-gate-ambiguity-') as temporary:
                root = Path(temporary).resolve()
                config = urgency_recipe_metadata_fixture(root)
                gate = next(v for v in config['sources'] if v['run'] == r.URGENCY_GATE_RUN)
                if mode == 'missing':
                    config['sources'].remove(gate)
                else:
                    config['sources'].append(dict(gate, id='duplicate-alias'))
                with self.subTest(mode=mode), patch.object(r, 'configuration', return_value=(config, b'{}')), \
                        self.assertRaisesRegex(ValueError, 'Missing/ambiguous Urgency recipe source: ' + r.URGENCY_GATE_RUN):
                    r.urgency_recipe_evidence(root)

    def test_unlisted_gate_member_error_identifies_the_exact_metadata_path(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-gate-member-') as temporary:
            root = Path(temporary).resolve()
            config = urgency_recipe_metadata_fixture(root)
            gate = next(v for v in config['sources'] if v['run'] == r.URGENCY_GATE_RUN)
            manifest_path = root / r.URGENCY_GATE_RUN / 'manifest.json'
            manifest = r.decode(manifest_path.read_bytes())
            manifest['files'].pop('candidates/ET-F03-W04-R00-M01-N00/candidate.json')
            raw = r.encode(manifest)
            manifest_path.write_bytes(raw)
            gate['manifest_sha256'] = r.sha(raw)
            with patch.object(r, 'configuration', return_value=(config, b'{}')), \
                    self.assertRaisesRegex(ValueError, 'Unlisted Urgency recipe metadata: ' + r.URGENCY_GATE_RUN
                        + '/candidates/ET-F03-W04-R00-M01-N00/candidate.json'):
                r.urgency_recipe_evidence(root)

    def prepare_fixture(self, root):
        config = urgency_recipe_metadata_fixture(root)
        rows, folds = urgency_mixed_scope_fixture()
        readiness = dict(stage='9.7.R7.3.PREP', status='urgency_scopes_and_fields_prepared_with_gaps',
            policy=r.SCORE_AUDIT_POLICY, acceptance_targets=r.TARGETS, scope_plan=r.urgency_readiness_plan(rows, folds))
        parent = r.write_stage(root, r.URGENCY_READY_PARENT, 'urgency-readiness', readiness, {r.CONFIG: r.CONFIG_SHA})
        with patch.object(r, 'URGENCY_READY_SHA', parent['manifest_sha256']), \
                patch.object(r, 'verify_urgency_readiness', return_value=readiness), \
                patch.object(r, 'configuration', return_value=(config, b'{}')), \
                patch.object(r, 'frozen_rows', return_value=(rows, folds, r.FROZEN)), \
                patch.dict('sys.modules', {'numpy': None, 'sklearn': None, 'joblib': None}):
            result = r.urgency_measurement_prepare(root, 'synthetic-urgency-measurement', r.URGENCY_READY_PARENT)
        return parent['manifest_sha256'], readiness, result

    def test_package_and_verify_do_not_allocate_fits_or_replay_datasets(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-package-') as temporary:
            root = Path(temporary).resolve()
            parent_sha, readiness, result = self.prepare_fixture(root)
            with patch.object(r, 'URGENCY_READY_SHA', parent_sha), \
                    patch.object(r, 'verify_urgency_readiness', return_value=readiness), \
                    patch.object(r, 'frozen_rows', side_effect=AssertionError('dataset replay')), \
                    patch.object(r, 'urgency_recipe_evidence', side_effect=AssertionError('new source capture')):
                report = r.verify_urgency_measurement(root, 'synthetic-urgency-measurement')
            self.assertEqual(result['policy']['completed_fits'], 396)
            self.assertEqual(report['recipe']['proposed_cost']['allocated_fits'], 0)
            self.assertEqual(report['policy']['unused_nested_inner_fits'], 24)
            self.assertFalse(report['training_ready'])
            self.assertEqual(len(report['jobs']), 6)
            self.assertFalse(report['policy']['validation_read'])
            self.assertFalse(report['policy']['final_test_read'])
            with self.assertRaisesRegex(ValueError, 'Fresh Urgency measurement'):
                r.urgency_measurement_prepare(root, 'synthetic-urgency-measurement', r.URGENCY_READY_PARENT)

    def test_package_contract_rejects_new_budget_scale_and_gate_reuse(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-package-contract-') as temporary:
            root = Path(temporary).resolve()
            _, readiness, _ = self.prepare_fixture(root)
            folder, _ = r.stage_paths(root, 'synthetic-urgency-measurement', 'urgency-measurement')
            original = r.decode((folder / 'report.json').read_bytes())
            for field, value in (('allocated_fits', 6), ('training_ready', True), ('model_or_embedding_bytes_read', True)):
                report = copy.deepcopy(original)
                report[field] = value
                with self.assertRaisesRegex(ValueError, 'cannot authorize'):
                    r.urgency_measurement_contract(report, readiness)
            report = copy.deepcopy(original)
            report['recipe']['context']['multiplier'] = 1.
            with self.assertRaisesRegex(ValueError, 'cannot authorize'):
                r.urgency_measurement_contract(report, readiness)
            report = copy.deepcopy(original)
            report['evidence']['type_gate']['inner_reuse_allowed'] = True
            with self.assertRaisesRegex(ValueError, 'cannot claim'):
                r.urgency_measurement_contract(report, readiness)

    def test_corrupted_measurement_source_snapshot_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-measurement-source-') as temporary:
            root = Path(temporary).resolve()
            parent_sha, readiness, _ = self.prepare_fixture(root)
            folder, _ = r.stage_paths(root, 'synthetic-urgency-measurement', 'urgency-measurement')
            report = r.decode((folder / 'report.json').read_bytes())
            source = report['evidence']['historical_sources']['src/ml/research_r4.py']['path']
            (root / source).write_bytes(b'# corrupt synthetic code')
            with patch.object(r, 'URGENCY_READY_SHA', parent_sha), \
                    patch.object(r, 'verify_urgency_readiness', return_value=readiness), \
                    self.assertRaisesRegex(ValueError, 'Fingerprint mismatch'):
                r.verify_urgency_measurement(root, 'synthetic-urgency-measurement')


def urgency_grant_fixture(units, runtime='synthetic-urgency-runtime', runtime_sha='a' * 64, run='p097r7u-synthetic'):
    return dict(format='endava-r7-urgency-authorization/1.0.0', approved=True, actor='user_console',
        assistant_execution_authorized=False, runtime=runtime, runtime_manifest_sha256=runtime_sha, run=run,
        measurement_manifest_sha256=r.URGENCY_MEASURE_SHA,
        budget=dict(classifier_fits=6, feature_fits=3, calibration_fits=0, encoder_fits=0, encoder_forwards=0, nested_inner_fits=0),
        unit_ids=[u['id'] for u in units], starting_completed_fits=396, unused_nested_inner_fits=24,
        acceptance_targets=r.TARGETS, user_approval_reference='synthetic fixture only; no real authorization',
        closed_actions=['type_gate_fit', 'inner_E2E', 'outer_refit', 'calibration', 'nested_verification',
                        'formal_freeze', 'validation', 'final_test', 'deployment'])


def urgency_unit_fixture():
    return r.urgency_units(dict(jobs=[dict(id=f'U-f{fold}-{name}', outer_fold=fold, candidate=name)
                                    for fold in range(3) for name in r.URGENCY_CANDIDATES]))


def urgency_runtime_fixture(root):
    source = ('\n\n'.join('def ' + name + '():\n    return 0' for name in r.URGENCY_SEALED_KERNELS) + '\n').encode()
    for name in r.URGENCY_EXECUTION_SOURCES:
        r.write_new(root / name, source if name == 'src/recovery_research.py' else ('# synthetic ' + name).encode())
    relative, pin = r.snapshot_source(root, 'src/recovery_research.py')
    package = dict(stage='9.7.R7.3.MEASURE.PREP', status='urgency_measurement_specification_prepared_not_authorized',
        policy=r.SCORE_AUDIT_POLICY, acceptance_targets=r.TARGETS,
        jobs=[u['classifier_job'] for u in urgency_unit_fixture() if u['kind'] == 'classifier'],
        source_snapshots={'src/recovery_research.py': dict(path=relative, sha256=pin)},
        all_type_scopes=[dict(outer_fold=f, synthetic=True) for f in range(3)],
        evidence=dict(S02=dict(cache_array_sha256='a' * 64, cache_ids_sha256='b' * 64)))
    parent = r.write_stage(root, r.URGENCY_MEASURE_PARENT, 'urgency-measurement', package, {r.CONFIG: r.CONFIG_SHA})
    environment = dict(executable=str((root / '.venv/Scripts/python.exe').resolve()),
        runtime=dict(os='Windows', machine='AMD64', implementation='CPython', python='3.15.2', bits=64),
        packages=r.FEATURE_PACKAGES)
    rows, folds = urgency_scope_fixture(full=True)
    cache = dict(array_path=r.URGENCY_CACHE_RUN + '/S02-J02.npy', array_sha256='a' * 64,
        ids_path=r.URGENCY_CACHE_RUN + '/ids.json', ids_sha256='b' * 64, shape=[33995, 768], dtype='float32',
        bytes_verified=True, row_order_matches_frozen_train=True, numeric_values_revalidated=False,
        model_objects_loaded=0, encoder_forwards=0)
    with patch.object(r, 'URGENCY_MEASURE_SHA', parent['manifest_sha256']), \
            patch.object(r, 'verify_urgency_measurement', return_value=package), \
            patch.object(r, 'feature_environment', return_value=environment), \
            patch.object(r, 'frozen_rows', return_value=(rows, folds, r.FROZEN)), \
            patch.object(r, 'verify_urgency_readiness', return_value={}), \
            patch.object(r, 'urgency_all_type_scopes', return_value=package['all_type_scopes']), \
            patch.object(r, 'urgency_cache_check', return_value=cache):
        result = r.urgency_runtime_prepare(root, 'synthetic-urgency-runtime', r.URGENCY_MEASURE_PARENT)
    return parent['manifest_sha256'], package, result


class UrgencyRuntimeTests(unittest.TestCase):
    def test_nine_units_have_three_shared_feature_fits_and_six_classifiers(self):
        units = urgency_unit_fixture()
        self.assertEqual(len(units), 9)
        self.assertEqual([u['kind'] for u in units], ['feature', 'classifier', 'classifier'] * 3)
        self.assertEqual(len({u['id'] for u in units}), 9)

    def test_grant_is_bound_to_exact_runtime_jobs_targets_and_6_plus3_budget(self):
        units = urgency_unit_fixture()
        grant = urgency_grant_fixture(units)
        r.urgency_grant_contract(grant, grant['runtime'], grant['runtime_manifest_sha256'], grant['run'], units)
        for field, value in (('starting_completed_fits', 387), ('unused_nested_inner_fits', 23),
                             ('unit_ids', list(reversed(grant['unit_ids'])))):
            bad = copy.deepcopy(grant)
            bad[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                r.urgency_grant_contract(bad, grant['runtime'], grant['runtime_manifest_sha256'], grant['run'], units)

    def test_grant_cannot_open_gate_E2E_outer_or_assistant_execution(self):
        units = urgency_unit_fixture()
        original = urgency_grant_fixture(units)
        variants = [dict(original, assistant_execution_authorized=True), dict(original, approved=False),
                    dict(original, closed_actions=[v for v in original['closed_actions'] if v != 'inner_E2E'])]
        extra = copy.deepcopy(original)
        extra['budget']['classifier_fits'] = 9
        variants.append(extra)
        for grant in variants:
            with self.assertRaises(ValueError):
                r.urgency_grant_contract(grant, original['runtime'], original['runtime_manifest_sha256'], original['run'], units)

    def test_missing_authorization_denies_before_any_data_claim_or_worker(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-no-grant-') as temporary:
            root = Path(temporary).resolve()
            with patch.object(r, 'read', side_effect=AssertionError('unexpected metadata/data IO')), \
                    patch.object(r, 'frozen_rows', side_effect=AssertionError('unexpected dataset IO')), \
                    patch('src.process_monitor.run_worker', side_effect=AssertionError('worker launch')), \
                    self.assertRaisesRegex(ValueError, 'No Urgency authorization'):
                r.urgency_run(root, 'runtime-not-authorized', 'p097r7u-synthetic', None)
            self.assertFalse((root / 'runs').exists())

    def test_return_receipt_precedes_serialization_and_diagnostics(self):
        events = []
        def record(name, value):
            events.append((name, value))
        value, returned = r.urgency_operation(lambda: events.append(('callback', None)) or 7,
            record, dict(run='p097r7u-synthetic', unit='U-f0-FEATURE'), 'feature')
        record('serialization-failed-after-return', {})
        self.assertEqual(value, 7)
        self.assertEqual([v[0] for v in events], ['operation-started.json', 'callback',
            'operation-returned.json', 'serialization-failed-after-return'])
        self.assertEqual(returned['completed_operation_units'], 1)

    def test_failed_fit_records_possible_partial_work_without_retry(self):
        events, calls = {}, []
        def callback():
            calls.append(1)
            raise RuntimeError('synthetic callback failure')
        with self.assertRaisesRegex(RuntimeError, 'synthetic callback failure'):
            r.urgency_operation(callback, lambda name, value: events.update({name: value}),
                dict(run='p097r7u-synthetic', unit='U-f0-R7-U00-CONTROL'), 'classifier')
        self.assertEqual(len(calls), 1)
        self.assertTrue(events['operation-exception.json']['partial_work_possible'])
        self.assertNotIn('operation-returned.json', events)

    def test_existing_operation_start_blocks_a_second_callback(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-no-retry-') as temporary:
            base = Path(temporary)
            calls = []
            record = lambda name, value: r.durable_record(base / name, value)
            identity = dict(run='p097r7u-synthetic', unit='U-f0-FEATURE')
            r.urgency_operation(lambda: calls.append(1), record, identity, 'feature')
            with self.assertRaises(FileExistsError):
                r.urgency_operation(lambda: calls.append(2), record, identity, 'feature')
            self.assertEqual(calls, [1])

    def test_warnings_are_preserved_with_returned_operation(self):
        events = {}
        def callback():
            warnings.warn('synthetic iteration cap', RuntimeWarning)
        _, returned = r.urgency_operation(callback, lambda name, value: events.update({name: value}),
            dict(run='p097r7u-synthetic', unit='U-f0-R7-U00-CONTROL'), 'classifier')
        self.assertEqual(returned['warnings'][0]['category'], 'RuntimeWarning')
        self.assertIn('operation-returned.json', events)

    def test_classifier_and_feature_accounting_are_separate_and_unresolved_is_visible(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-accounting-') as temporary:
            root = Path(temporary).resolve()
            units = urgency_unit_fixture()
            for unit in (units[0], units[1], units[3]):
                base = root / 'runs/p097r7u-synthetic/jobs' / unit['id'] / 'scratch'
                identity = dict(run='p097r7u-synthetic', unit=unit['id'])
                r.urgency_operation(lambda: None, lambda name, value: r.durable_record(base / name, value), identity, unit['kind'])
            unit = units[2]
            base = root / 'runs/p097r7u-synthetic/jobs' / unit['id'] / 'scratch'
            r.durable_record(base / 'operation-started.json', dict(identity=dict(run='p097r7u-synthetic', unit=unit['id']), kind='classifier'))
            ledger = r.urgency_accounting(root, 'p097r7u-synthetic', units)
            self.assertEqual(ledger['new_completed_classifier_fits'], 1)
            self.assertEqual(ledger['new_completed_feature_fits'], 2)
            self.assertEqual(ledger['completed_fits'], 397)
            self.assertEqual(ledger['unresolved_attempts'], 1)
            self.assertFalse(ledger['claim_may_be_deleted'])

    def test_lost_return_receipt_remains_unresolved_after_callback_returned(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-lost-return-') as temporary:
            root = Path(temporary).resolve()
            units = urgency_unit_fixture()
            unit = units[1]
            base = root / 'runs/p097r7u-synthetic/jobs' / unit['id'] / 'scratch'
            calls = []
            def record(name, value):
                if name == 'operation-returned.json':
                    raise OSError('synthetic lost durable receipt')
                return r.durable_record(base / name, value)
            with self.assertRaisesRegex(OSError, 'lost durable receipt'):
                r.urgency_operation(lambda: calls.append(1), record,
                    dict(run='p097r7u-synthetic', unit=unit['id']), 'classifier')
            ledger = r.urgency_accounting(root, 'p097r7u-synthetic', units)
            self.assertEqual(calls, [1])
            self.assertEqual(ledger['unresolved_attempts'], 1)
            self.assertEqual(ledger['new_completed_classifier_fits'], 0)

    def test_fit_guard_allows_only_saved_unbound_methods_and_target_encoding(self):
        class Base: pass
        class Target(Base):
            def fit(self): return 'target'
        class Vectorizer(Base):
            def fit_transform(self): return 'feature'
        class Classifier(Base):
            def fit(self): return 'classifier'
        originals, counter = r.urgency_fit_guard(Base, Target, Vectorizer, Classifier)
        self.assertEqual(originals['feature'](Vectorizer()), 'feature')
        self.assertEqual(originals['classifier'](Classifier()), 'classifier')
        self.assertEqual(Target().fit(), 'target')
        with self.assertRaises(PermissionError): Vectorizer().fit_transform()
        with self.assertRaises(PermissionError): Classifier().fit()
        self.assertEqual(counter['fit_attempts'], 2)

    def test_context_matrix_must_preserve_all_control_columns(self):
        import numpy as np
        from scipy.sparse import csr_matrix, hstack
        control = csr_matrix((np.asarray([1., -.25]), ([0, 1], [0, 768])), shape=(2, 769))
        context = hstack((control, csr_matrix(np.ones((2, 6)) * .1)), format='csr')
        r.urgency_fusion_contract(control, context, 2)
        changed = context.copy()
        changed.data[0] *= .5
        with self.assertRaisesRegex(ValueError, 'existing control block'):
            r.urgency_fusion_contract(control, changed, 2)
        with self.assertRaisesRegex(ValueError, 'shape drift'):
            r.urgency_fusion_contract(control, context[:, :-1], 2)

    def test_worker_feature_to_classifier_roundtrip_uses_synthetic_callbacks_without_real_fits(self):
        import numpy as np
        from scipy.sparse import csr_matrix
        from sklearn.feature_extraction.text import CountVectorizer
        from sklearn.linear_model import LogisticRegression
        class SyntheticCache:
            shape = (33995, 768)
            dtype = np.float32
            def __getitem__(self, indices):
                result = np.zeros((len(indices), 768), dtype=np.float32)
                result[:, 0] = 1.
                return result
        rows, folds = urgency_mixed_scope_fixture()
        readiness = dict(scope_plan=r.urgency_readiness_plan(rows, folds))
        package = dict(recipe=r.urgency_measurement_recipe(), jobs=r.urgency_measurement_jobs(readiness))
        units = r.urgency_units(package)
        calls = []
        def feature_callback(vectorizer, texts):
            calls.append('feature')
            vectorizer.vocabulary_ = {'subject': 0, 'body': 1}
            vectorizer.fixed_vocabulary_ = True
            return csr_matrix(np.ones((len(texts), 2), dtype=np.float64))
        def classifier_callback(model, matrix, labels, sample_weight):
            calls.append('classifier')
            self.assertEqual(len(labels), matrix.shape[0])
            self.assertAlmostEqual(float(np.mean(sample_weight)), 1.)
            model.classes_ = np.asarray(r.URGENCY_LABELS)
            model.coef_ = np.zeros((3, matrix.shape[1]))
            model.intercept_ = np.zeros(3)
            model.n_features_in_ = matrix.shape[1]
            model.n_iter_ = np.asarray([0])
            return model
        originals = dict(feature=feature_callback, classifier=classifier_callback)
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-worker-synthetic-') as temporary:
            root = Path(temporary).resolve()
            def execute(unit, feature_pin=None):
                name = 'runs/p097r7u-synthetic/jobs/' + unit['id'] + '/request.json'
                request = dict(unit=unit, run='p097r7u-synthetic', runtime='synthetic-worker-runtime',
                    root=str(root), mode='urgency_fit', authorization_sha256='a' * 64)
                if feature_pin:
                    request['feature_result_sha256'] = feature_pin
                pin = r.durable_record(root / name, request)
                output = io.StringIO()
                with patch.dict('os.environ', {}, clear=False), \
                        patch.object(r, '__file__', str(root / 'src/recovery_research.py')), \
                        patch.object(r, 'urgency_worker_authority', return_value=({}, package, unit)), \
                        patch.object(r, 'frozen_rows', return_value=(rows, folds, r.FROZEN)), \
                        patch.object(r, 'verify_urgency_readiness', return_value=readiness), \
                        patch.object(r, 'urgency_cache_check', return_value=dict(array_path=r.URGENCY_CACHE_RUN + '/S02-J02.npy')), \
                        patch.object(r, 'urgency_fit_guard', return_value=(originals, dict(fit_attempts=0))), \
                        patch('src.process_monitor.handshake'), patch('src.artifact_bundle.inference_guard'), \
                        patch.object(CountVectorizer, 'fit', side_effect=AssertionError('real feature fit')), \
                        patch.object(CountVectorizer, 'fit_transform', side_effect=AssertionError('real feature fit_transform')), \
                        patch.object(LogisticRegression, 'fit', side_effect=AssertionError('real optimizer fit')), \
                        patch('sys.stdout', output):
                    if unit['kind'] == 'feature':
                        with patch.object(np, 'load', return_value=SyntheticCache()):
                            r.urgency_worker(name, pin, 'synthetic-token')
                    else:
                        r.urgency_worker(name, pin, 'synthetic-token')
                return r.decode(output.getvalue().encode())
            feature = execute(units[0])
            feature_pin = r.durable_record(root / 'runs/p097r7u-synthetic/jobs/U-f0-FEATURE/worker-result.json', feature)
            classifier = execute(units[1], feature_pin)
            self.assertEqual(calls, ['feature', 'classifier'])
            self.assertEqual(feature['payload']['feature_fits'], 1)
            self.assertEqual(classifier['payload']['classifier_fits'], 1)
            self.assertAlmostEqual(classifier['payload']['losses']['training']['natural_CE_without_L2'], math.log(3))
            self.assertIsNone(classifier['payload']['inner_E2E_metrics'])

    def test_cache_ordering_failure_stops_before_array_access(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-cache-order-') as temporary:
            root = Path(temporary).resolve()
            ids = r.encode(['second', 'first'])
            r.write_new(root / (r.URGENCY_CACHE_RUN + '/ids.json'), ids)
            package = dict(evidence=dict(S02=dict(cache_ids_sha256=r.sha(ids), cache_array_sha256='f' * 64)))
            with patch.object(r, 'urgency_file_hash', side_effect=AssertionError('array read')), \
                    self.assertRaisesRegex(ValueError, 'ID ordering mismatch'):
                r.urgency_cache_check(root, package, [dict(id='first'), dict(id='second')])

    def test_corrupt_cache_bytes_are_rejected_without_loading_numpy(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-cache-bytes-') as temporary:
            root = Path(temporary).resolve()
            ids = r.encode(['first', 'second'])
            r.write_new(root / (r.URGENCY_CACHE_RUN + '/ids.json'), ids)
            r.write_new(root / (r.URGENCY_CACHE_RUN + '/S02-J02.npy'), b'corrupt synthetic array')
            package = dict(evidence=dict(S02=dict(cache_ids_sha256=r.sha(ids), cache_array_sha256='f' * 64)))
            with patch.dict('sys.modules', {'numpy': None}), self.assertRaisesRegex(ValueError, 'byte fingerprint mismatch'):
                r.urgency_cache_check(root, package, [dict(id='first'), dict(id='second')])

    def test_runtime_prepare_verify_are_zero_fit_and_verify_does_not_replay_cache(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-runtime-') as temporary:
            root = Path(temporary).resolve()
            parent_sha, package, result = urgency_runtime_fixture(root)
            with patch.object(r, 'URGENCY_MEASURE_SHA', parent_sha), \
                    patch.object(r, 'verify_urgency_measurement', return_value=package), \
                    patch.object(r, 'frozen_rows', side_effect=AssertionError('dataset replay')), \
                    patch.object(r, 'urgency_cache_check', side_effect=AssertionError('cache replay')), \
                    patch.dict('sys.modules', {'numpy': None, 'sklearn': None, 'joblib': None}):
                runtime, _ = r.verify_urgency_runtime(root, 'synthetic-urgency-runtime')
            self.assertEqual(result['policy']['completed_fits'], 396)
            self.assertFalse(runtime['training_ready'])
            self.assertFalse(runtime['authorization_file_created'])
            self.assertEqual(runtime['proposed_classifier_fits'], 6)
            self.assertEqual(runtime['proposed_feature_fits'], 3)
            self.assertFalse((root / 'artifacts/praktikum09/endava-r7/synthetic-urgency-runtime/urgency-authorization.json').exists())

    def test_live_source_drift_blocks_execution_but_historical_runtime_remains_verifiable(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-source-drift-') as temporary:
            root = Path(temporary).resolve()
            parent_sha, package, _ = urgency_runtime_fixture(root)
            (root / 'src/text.py').write_bytes(b'# changed synthetic runtime')
            with patch.object(r, 'URGENCY_MEASURE_SHA', parent_sha), \
                    patch.object(r, 'verify_urgency_measurement', return_value=package):
                r.verify_urgency_runtime(root, 'synthetic-urgency-runtime', current_sources=False)
                with self.assertRaisesRegex(ValueError, 'Fingerprint mismatch'):
                    r.verify_urgency_runtime(root, 'synthetic-urgency-runtime', current_sources=True)

    def test_kernel_fingerprint_rejects_missing_kernel(self):
        with self.assertRaisesRegex(ValueError, 'kernel closure incomplete'):
            r.urgency_kernel_pins(b'def urgency_measurement_recipe():\n    return {}\n')

    def test_worker_unknown_unit_is_rejected_before_ticket_or_dataset_access(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-worker-unit-') as temporary:
            root = Path(temporary).resolve()
            request = dict(runtime='runtime', run='p097r7u-synthetic', authorization_sha256='a' * 64,
                           root=str(root), mode='urgency_fit', unit=dict(id='not-approved'))
            with patch.object(r, 'urgency_authority', return_value=(dict(units=urgency_unit_fixture()), {}, {})), \
                    patch.object(r, 'read', side_effect=AssertionError('ticket/data read')), \
                    self.assertRaisesRegex(ValueError, 'Unplanned Urgency worker'):
                r.urgency_worker_authority(root, request, root / 'runs/p097r7u-synthetic/jobs/not-approved/request.json')

    def test_monitor_uses_operation_receipts_and_preserves_F0_limitation(self):
        unit = urgency_unit_fixture()[1]
        ledger = dict(units=[dict(unit=unit['id'], started=True, returned=False, unresolved=True)])
        monitor = r.urgency_monitor_evidence(dict(real_training_executed=False), ledger, unit)
        self.assertIsNone(monitor['real_training_executed'])
        self.assertTrue(monitor['unresolved_work_possible'])
        self.assertFalse(monitor['historical_F0_enforcement_verified'])

    def test_screening_cannot_hide_extra_U0_false_negatives(self):
        results = {}
        for fold in range(3):
            for index, name in enumerate(r.URGENCY_CANDIDATES):
                metrics = dict(labels=list(r.URGENCY_LABELS), n=30, macro=.5 + .01 * index,
                    oracle_U0_AP=.4 + .01 * index,
                    per_class=[dict(label=c, support=10, fn=(2 + index if c == '0' else 0), fp=1) for c in r.URGENCY_LABELS])
                results[f'U-f{fold}-{name}'] = dict(payload=dict(inner_metrics=metrics))
        screening = r.urgency_research_screening(results)
        self.assertFalse(screening['passes_proposed_screening_gate'])
        self.assertTrue(screening['checks']['mean_macro_positive'])
        self.assertFalse(screening['checks']['no_extra_U0_FN'])
        self.assertFalse(screening['automatic_promotion'])


def urgency_completed_run_fixture(root):
    """92 synthetic artifacts, no estimators, arrays or real execution grant."""
    run, runtime_id = 'p097r7u-synthetic', 'synthetic-urgency-runtime'
    units = urgency_unit_fixture()
    runtime = dict(parent=r.URGENCY_MEASURE_PARENT, units=units)
    folder, _ = r.stage_paths(root, runtime_id, 'urgency-runtime')
    runtime_sha = r.durable_record(folder / 'manifest.json', dict(synthetic=True))
    grant_sha = r.durable_record(folder.parent / 'urgency-authorization.json',
        urgency_grant_fixture(units, runtime_id, runtime_sha, run))
    measurement, _ = r.stage_paths(root, r.URGENCY_MEASURE_PARENT, 'urgency-measurement')
    claim_sha = r.durable_record(measurement.parent / 'urgency-execution-claim.json',
        dict(run=run, runtime=runtime_id, authorization_sha256=grant_sha, unit_ids=[u['id'] for u in units]))
    base, files = root / 'runs' / run, {}
    def record(name, value):
        raw = value if isinstance(value, bytes) else r.encode(value)
        r.write_new(base / name, raw)
        files[name] = r.sha(raw)
        return files[name]
    record('run-started.json', dict(claim_sha256=claim_sha))
    for unit in units:
        prefix = 'jobs/' + unit['id'] + '/'
        ticket = dict(unit=unit, run=run, runtime=runtime_id, authorization_sha256=grant_sha)
        record(prefix + 'ticket.json', ticket)
        request_sha = record(prefix + 'request.json', ticket)
        identity = dict(run=run, unit=unit['id'], request_sha256=request_sha, authorization_sha256=grant_sha)
        record(prefix + 'scratch/operation-started.json', dict(identity=identity, kind=unit['kind']))
        record(prefix + 'scratch/operation-returned.json', dict(identity=identity, kind=unit['kind'],
            completed_operation_units=1, status='fit_returned'))
        record(prefix + 'worker-result.json', dict(payload=dict(unit=unit, identity=identity, blocked_fit_attempts=0)))
        record(prefix + 'scratch/result.json', dict(synthetic=True))
        binary = ('vectorizer.joblib', 'training-control.npz', 'training-context.npz', 'inner-control.npz', 'inner-context.npz') \
            if unit['kind'] == 'feature' else ('model.joblib',)
        for name in binary:
            record(prefix + 'scratch/' + name, b'not a model or array: synthetic bytes')
        if unit['kind'] == 'classifier':
            record(prefix + 'scratch/scores.json', dict(synthetic=True))
        record('ledger-after-' + unit['id'] + '.json', dict(synthetic=True))
    record('report.json', dict(accounting=r.urgency_accounting(root, run, units), inner_E2E_measured=False,
        independent_acceptance=False, acceptance_targets=r.TARGETS,
        policy=dict(r.SCORE_AUDIT_POLICY, new_fits=6, new_feature_fits=3, completed_fits=402,
                    research_fit_budget_authorized=True)))
    manifest_sha = r.durable_record(base / 'manifest.json', dict(format='endava-r7-urgency-execution/1.0.0',
        run=run, runtime=runtime_id, runtime_manifest_sha256=runtime_sha, authorization_sha256=grant_sha, files=files))
    r.durable_record(folder.parent / 'urgency-run-receipt.json',
        dict(run=run, manifest_sha256=manifest_sha, authorization_sha256=grant_sha))
    return runtime, runtime_id, run, files


def urgency_review_scores_fixture(fold=0):
    rows, folds = urgency_mixed_scope_fixture()
    jobs = r.urgency_measurement_jobs(dict(scope_plan=r.urgency_readiness_plan(rows, folds)))
    training, inner = r.urgency_partition_indices(rows, folds, fold)
    documents, original = {}, dict(diagnostics={})
    # Native labels of the first two complete groups are 0,1,2,0,1,2.
    predictions = ((1, 1, 0, 0, 1, 1), (0, 0, 1, 1, 2, 1))
    support = {label: sum(rows[i]['urgency'] == label for i in training) for label in r.URGENCY_LABELS}
    for candidate, edits in zip(r.URGENCY_CANDIDATES, predictions, strict=True):
        job = next(j for j in jobs if j['id'] == f'U-f{fold}-{candidate}')
        doc, diagnostics = dict(scope='Oracle overlapping inner research only'), {}
        for role, indices in (('training', training), ('inner', inner)):
            truth = [rows[i]['urgency'] for i in indices]
            predicted = [int(v) for v in truth]
            if role == 'inner':
                predicted[:6] = edits
            scores = [[.8 if c == p else .1 for c in range(3)] for p in predicted]
            doc[role] = dict(ids=[rows[i]['id'] for i in indices], truth=truth, scores=scores,
                native_folds=[folds[i]['fold'] for i in indices], classes=list(r.URGENCY_LABELS))
            diagnostics[role] = r.urgency_score_diagnostics(truth, scores, support,
                task_id=candidate, comparison_key=job['loss_comparison_key'], split_scope=role)
        documents[candidate] = doc
        original['diagnostics'][job['id']] = dict(training_metrics=diagnostics['training']['metrics'],
            inner_metrics=diagnostics['inner']['metrics'],
            losses=r.task_loss_gap(diagnostics['training']['loss'], diagnostics['inner']['loss']))
    return rows, folds, documents, jobs, original


def urgency_review_receipt_fixture(root, changes=None):
    reviews, replay, changed, inner_ids = [], {}, set(), set()
    for fold in range(3):
        rows, folds, documents, jobs, original = urgency_review_scores_fixture(fold)
        review, scores, altered, members = r.urgency_review_fold(rows, folds, fold, documents, jobs, original)
        reviews.append(review)
        replay.update(scores)
        changed.update(altered)
        inner_ids.update(members)
    old_gate = r.urgency_research_screening(replay)
    pins = dict(r.FROZEN, **{r.CONFIG: r.CONFIG_SHA})
    sources, historical = {}, {}
    for destination, names, prefix in ((sources, r.MEASUREMENT_SOURCES, 'current'),
                                        (historical, r.URGENCY_EXECUTION_SOURCES, 'historical')):
        for name in names:
            path = 'synthetic-sources/' + prefix + '/' + name
            pins[path] = r.durable_record(root / path, dict(source=name, version=prefix))
            destination[name] = dict(path=path, sha256=pins[path])
    run_prefix = 'runs/' + r.URGENCY_REVIEW_RUN + '/'
    pins[run_prefix + 'report.json'] = r.durable_record(root / (run_prefix + 'report.json'),
        dict(proposed_gate=old_gate, accounting=dict(completed_fits=402)))
    run_sha = r.durable_record(root / (run_prefix + 'manifest.json'),
        dict(files={'report.json': pins[run_prefix + 'report.json']}))
    pins[run_prefix + 'manifest.json'] = run_sha
    runtime_prefix = 'artifacts/praktikum09/endava-r7/' + r.URGENCY_REVIEW_RUNTIME + '/urgency-runtime/'
    pins[runtime_prefix + 'report.json'] = r.durable_record(root / (runtime_prefix + 'report.json'), dict(source_snapshots=historical))
    runtime_sha = r.durable_record(root / (runtime_prefix + 'manifest.json'),
        dict(files={'report.json': pins[runtime_prefix + 'report.json']}))
    pins[runtime_prefix + 'manifest.json'] = runtime_sha
    report = dict(stage='9.7.R7.3.REVIEW', status='urgency_matched_review_completed_no_policy_change',
        policy=r.URGENCY_REVIEW_POLICY, acceptance_targets=r.TARGETS, parent_run=r.URGENCY_REVIEW_RUN,
        parent_manifest_sha256=run_sha, historical_runtime=r.URGENCY_REVIEW_RUNTIME,
        historical_runtime_manifest_sha256=runtime_sha, historical_screening_gate=old_gate,
        source_snapshots=sources, historical_run_sources=historical, folds=reviews,
        historical_JSON_verification=dict(verified_files=71, skipped_binary_files=21), stored_policy_replay=True,
        model_or_embedding_bytes_read=False, model_inference_calls=0, encoder_forwards=0,
        new_model_scores_generated=False, threshold_search=False, raw_IDs_or_text_exported=False,
        historical_run_mutated=False, new_authorization_created=False, saved_score_documents_read=6,
        remaining_approved_classifier_fits=0, remaining_approved_feature_fits=0,
        pooled_independent_metrics_allowed=False, native_semantics_verified=False,
        creation_time_field_availability_verified=False, information_missing_or_irreducible_error_proven=False,
        inner_occurrences=sum(v['rows'] for v in reviews), distinct_inner_rows=len(inner_ids),
        changed_occurrences=sum(v['changed_occurrences'] for v in reviews), distinct_changed_rows=len(changed))
    report.update(changes or {})
    r.write_stage(root, 'synthetic-urgency-review', 'urgency-review', report, pins)
    return run_sha, runtime_sha, report


class UrgencyMatchedReviewTests(unittest.TestCase):
    def test_full_run_verification_still_checks_all_92_artifacts(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-sealed-') as temporary:
            root = Path(temporary).resolve()
            runtime, runtime_id, run, _ = urgency_completed_run_fixture(root)
            with patch.object(r, 'verify_urgency_runtime', return_value=(runtime, {})):
                result = r.verify_urgency_run(root, runtime_id, run)
            self.assertEqual((result['verified_files'], result['skipped_binary_files']), (92, 0))
            self.assertEqual(result['accounting']['completed_fits'], 402)
            self.assertEqual(result['accounting']['new_completed_feature_fits'], 3)

    def test_json_mode_never_stats_or_opens_the_21_binary_artifacts(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-json-') as temporary:
            root = Path(temporary).resolve()
            runtime, runtime_id, run, _ = urgency_completed_run_fixture(root)
            original_open, original_stat = Path.open, Path.stat
            def guarded_open(path, *args, **kwargs):
                if path.suffix in ('.joblib', '.npz'):
                    raise AssertionError('binary artifact opened')
                return original_open(path, *args, **kwargs)
            def guarded_stat(path, *args, **kwargs):
                if path.suffix in ('.joblib', '.npz'):
                    raise AssertionError('binary artifact stat')
                return original_stat(path, *args, **kwargs)
            with patch.object(r, 'verify_urgency_runtime', return_value=(runtime, {})), \
                    patch.object(Path, 'open', guarded_open), patch.object(Path, 'stat', guarded_stat), \
                    patch.dict('sys.modules', {'numpy': None, 'sklearn': None, 'joblib': None}):
                result = r.verify_urgency_run(root, runtime_id, run, artifact_bytes=False)
            self.assertEqual((result['verified_files'], result['skipped_binary_files']), (71, 21))

    def test_json_mode_still_rejects_corrupt_saved_score_bytes(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-json-corrupt-') as temporary:
            root = Path(temporary).resolve()
            runtime, runtime_id, run, files = urgency_completed_run_fixture(root)
            name = next(n for n in files if n.endswith('/scores.json'))
            (root / 'runs' / run / name).write_bytes(b'{}')
            with patch.object(r, 'verify_urgency_runtime', return_value=(runtime, {})), \
                    self.assertRaisesRegex(ValueError, 'fingerprint mismatch'):
                r.verify_urgency_run(root, runtime_id, run, artifact_bytes=False)

    def test_matched_cohorts_reconcile_rescues_harms_and_U0_alarm_changes(self):
        rows, folds, documents, jobs, original = urgency_review_scores_fixture()
        before = copy.deepcopy((rows, folds, documents, jobs, original))
        report, _, changed, inner = r.urgency_review_fold(rows, folds, 0, documents, jobs, original)
        counts = {name: v['rows'] for name, v in report['cohorts'].items()}
        self.assertEqual([counts[n] for n in ('context_rescue', 'context_harm', 'changed_both_wrong', 'unchanged_wrong')], [1, 3, 1, 1])
        self.assertEqual([counts[n] for n in ('rescued_U0', 'lost_U0', 'new_U0_false_alarm', 'removed_U0_false_alarm')], [1, 1, 1, 1])
        self.assertEqual(report['changed_occurrences'], 5)
        self.assertEqual(len(changed), 5)
        self.assertEqual(len(inner), report['rows'])
        self.assertEqual((rows, folds, documents, jobs, original), before)
        self.assertNotIn('private-urgency-', r.encode(report).decode())

    def test_saved_score_ID_truth_native_fold_and_class_alignment_are_mandatory(self):
        rows, folds, documents, jobs, original = urgency_review_scores_fixture()
        for field, value in (('ids', ['other']), ('truth', ['2']), ('native_folds', ['9']), ('classes', ['2', '1', '0'])):
            bad = copy.deepcopy(documents)
            bad[r.URGENCY_CANDIDATES[0]]['inner'][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'alignment mismatch'):
                r.urgency_review_fold(rows, folds, 0, bad, jobs, original)

    def test_stored_metric_or_loss_drift_cannot_be_hidden_by_a_review(self):
        rows, folds, documents, jobs, original = urgency_review_scores_fixture()
        key = 'U-f0-' + r.URGENCY_CANDIDATES[0]
        for field in ('inner_metrics', 'losses'):
            bad = copy.deepcopy(original)
            bad['diagnostics'][key][field] = dict(corrupt=True)
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'differs from sealed run'):
                r.urgency_review_fold(rows, folds, 0, documents, jobs, bad)

    def test_review_job_weights_must_come_from_own_inner_training(self):
        rows, folds, documents, jobs, original = urgency_review_scores_fixture()
        bad = copy.deepcopy(jobs)
        bad[0]['W03_weights']['0'] += .1
        with self.assertRaisesRegex(ValueError, 'membership/weight mismatch'):
            r.urgency_review_fold(rows, folds, 0, documents, bad, original)

    def test_exact_text_and_masked_templates_remain_distinct(self):
        a = r.urgency_text_keys(dict(subject='Ticket 123', text='Visit https://one.example/x 99'))
        b = r.urgency_text_keys(dict(subject=' ticket 456 ', text='Visit https://two.example/y 88'))
        self.assertNotEqual(a['exact_joined'], b['exact_joined'])
        self.assertEqual(a['masked_template_joined'], b['masked_template_joined'])
        self.assertEqual(a, r.urgency_text_keys(dict(subject='TICKET 123', text=' Visit  https://one.example/x  99 ')))

    def test_training_reference_index_never_includes_inner_or_outer_eval_rows(self):
        rows, folds, documents, jobs, original = urgency_review_scores_fixture()
        training, inner = r.urgency_partition_indices(rows, folds, 0)
        for i, row in enumerate(rows):
            row.update(subject='unique ' + chr(0xe000 + i), text='body ' + chr(0xe100 + i))
        query = inner[0]
        rows[training[0]].update(subject=rows[query]['subject'], text=rows[query]['text'])
        rows[inner[1]].update(subject=rows[query]['subject'], text=rows[query]['text'])
        outer = next(i for i, f in enumerate(folds) if f['fold'] == '0')
        rows[outer].update(subject=rows[query]['subject'], text=rows[query]['text'])
        report, *_ = r.urgency_review_fold(rows, folds, 0, documents, jobs, original)
        refs = report['cohorts']['context_rescue']['training_text_references']
        self.assertTrue(all(v['queries_with_training_reference'] == 1 and v['distinct_reference_groups'] == 1 for v in refs.values()))
        self.assertTrue(all(v['reference_scope'] == 'own inner train only' for v in refs.values()))

    def test_empty_cohort_keeps_null_quantiles_and_zero_support(self):
        rows, folds, *_ = urgency_review_scores_fixture()
        report = r.urgency_review_cohort(rows, folds, dict(exact_joined={}, masked_template_joined={}),
            dict(all_inner=[], cohort=[]), [], [])
        self.assertEqual(report['rows'], 0)
        self.assertEqual(report['native_support'], {})
        self.assertIsNone(report['U0_score']['control'])

    def test_mixed_template_references_are_observations_without_relabeling(self):
        rows = [dict(subject='Ticket 100', text='body', urgency='0'),
                dict(subject='Ticket 200', text='body', urgency='1'),
                dict(subject='Ticket 100', text='body', urgency='2')]
        folds = [dict(group='train-a'), dict(group='train-b'), dict(group='inner')]
        index = {view: {} for view in ('exact_joined', 'masked_template_joined')}
        for i in (0, 1):
            for view, key in r.urgency_text_keys(rows[i]).items():
                index[view].setdefault(key, []).append(i)
        before = copy.deepcopy(rows)
        scores = [[.1, .1, .8]]
        report = r.urgency_review_cohort(rows, folds, index, dict(all_inner=[2], cohort=[2]), scores, scores)
        exact, masked = (report['training_text_references'][view] for view in ('exact_joined', 'masked_template_joined'))
        self.assertEqual(exact['queries_with_mixed_training_labels'], 0)
        self.assertEqual(masked['queries_with_mixed_training_labels'], 1)
        self.assertEqual(masked['queries_without_same_native_label_reference'], 1)
        self.assertEqual(rows, before)

    def test_unlisted_parent_is_rejected_before_any_input_read(self):
        with patch.object(r, 'read', side_effect=AssertionError('input read')), self.assertRaisesRegex(ValueError, 'completed Oracle run'):
            r.UrgencyReviewInputs(Path('unused'), 'another-run')

    def test_current_402_policy_does_not_rewrite_387_or_396_receipts(self):
        self.assertEqual(r.research_stage_policy('urgency-review')['completed_fits'], 402)
        self.assertEqual(r.research_stage_policy('urgency-runtime')['completed_fits'], 396)
        self.assertEqual(r.research_stage_policy('phase-a-package')['completed_fits'], 387)
        self.assertEqual(r.URGENCY_REVIEW_POLICY['unused_nested_inner_fits'], 24)
        self.assertFalse(r.URGENCY_REVIEW_POLICY['research_fit_budget_authorized'])

    def test_review_verify_reads_seals_and_sources_without_score_or_dataset_replay(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-review-seal-') as temporary:
            root = Path(temporary).resolve()
            run_sha, runtime_sha, _ = urgency_review_receipt_fixture(root)
            with patch.object(r, 'URGENCY_REVIEW_RUN_SHA', run_sha), patch.object(r, 'URGENCY_REVIEW_RUNTIME_SHA', runtime_sha), \
                    patch.object(r, 'frozen_rows', side_effect=AssertionError('dataset replay')), \
                    patch.object(r.UrgencyReviewInputs, '__init__', side_effect=AssertionError('score replay')), \
                    patch.dict('sys.modules', {'numpy': None, 'sklearn': None, 'joblib': None}):
                report = r.verify_urgency_matched_review(root, 'synthetic-urgency-review')
            self.assertFalse(report['historical_screening_gate']['passes_proposed_screening_gate'])
            self.assertFalse(report['information_missing_or_irreducible_error_proven'])
            self.assertLessEqual(report['distinct_inner_rows'], report['inner_occurrences'])

    def test_even_resealed_review_cannot_open_budget_search_or_native_truth_claims(self):
        for field, value in (('remaining_approved_classifier_fits', 1), ('threshold_search', True),
                             ('native_semantics_verified', True), ('pooled_independent_metrics_allowed', True)):
            with self.subTest(field=field), tempfile.TemporaryDirectory(prefix='polaris-urgency-review-policy-') as temporary:
                root = Path(temporary).resolve()
                run_sha, runtime_sha, _ = urgency_review_receipt_fixture(root, {field: value})
                with patch.object(r, 'URGENCY_REVIEW_RUN_SHA', run_sha), patch.object(r, 'URGENCY_REVIEW_RUNTIME_SHA', runtime_sha), \
                        self.assertRaisesRegex(ValueError, 'cannot authorize training'):
                    r.verify_urgency_matched_review(root, 'synthetic-urgency-review')

    def test_review_source_corruption_is_rejected_without_dataset_access(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-review-source-') as temporary:
            root = Path(temporary).resolve()
            run_sha, runtime_sha, report = urgency_review_receipt_fixture(root)
            (root / report['historical_run_sources']['src/text.py']['path']).write_bytes(b'changed')
            with patch.object(r, 'URGENCY_REVIEW_RUN_SHA', run_sha), patch.object(r, 'URGENCY_REVIEW_RUNTIME_SHA', runtime_sha), \
                    patch.object(r, 'frozen_rows', side_effect=AssertionError('dataset replay')), \
                    self.assertRaisesRegex(ValueError, 'Fingerprint mismatch'):
                r.verify_urgency_matched_review(root, 'synthetic-urgency-review')

    def test_resealed_review_cannot_change_even_a_failed_historical_gate(self):
        with tempfile.TemporaryDirectory(prefix='polaris-urgency-review-decision-') as temporary:
            root = Path(temporary).resolve()
            run_sha, runtime_sha, _ = urgency_review_receipt_fixture(root,
                dict(historical_screening_gate=dict(passes_proposed_screening_gate=False)))
            with patch.object(r, 'URGENCY_REVIEW_RUN_SHA', run_sha), patch.object(r, 'URGENCY_REVIEW_RUNTIME_SHA', runtime_sha), \
                    self.assertRaisesRegex(ValueError, 'historical decision changed'):
                r.verify_urgency_matched_review(root, 'synthetic-urgency-review')


def p09_freeze_fixture(root):
    """Synthetic authorization and JSON only; never real models or a real grant."""
    from src.artifact_bundle import CLASSES, POLICY as artifact_policy
    for name in r.MEASUREMENT_SOURCES:
        r.write_new(root / name, ('# synthetic source ' + name + '\n').encode())
    bundle = root / 'artifacts/praktikum09/bundles' / r.P09_FREEZE_BUNDLE
    meta = dict(models={name: dict(model_sha256=pin, classes=CLASSES[name]) for name, pin in r.P09_FREEZE_MODELS.items()},
                policy=artifact_policy)
    meta_sha = r.durable_record(bundle / 'metadata.json', meta)
    manifest = dict(files={'metadata.json': dict(sha256=meta_sha)})
    manifest['files'].update({f'not-opened-{i}.joblib': dict(sha256='0' * 64) for i in range(35)})
    bundle_sha = r.durable_record(bundle / 'manifest.json', manifest)
    technical = root / r.P09_FREEZE_TECHNICAL
    files = {'result.json': r.durable_record(technical / 'result.json', dict(status='passed', manifest_sha256=bundle_sha))}
    for i in range(11):
        name = f'member-{i}.json'
        files[name] = r.durable_record(technical / name, dict(synthetic=True))
    f2_sha = r.durable_record(technical / 'execution-manifest.json',
        dict(stage='9.7.F2', status='completed', manifest_sha256=bundle_sha, files=files))
    f3_sha = r.durable_record(technical / 'review.json', dict(status='reviewed_with_limitations',
        manifest_sha256=bundle_sha, F2_execution_manifest_sha256=f2_sha,
        nested_defer_or_waiver_decision='pending', historical_resource_enforcement_verified=False))
    run = root / 'runs' / r.URGENCY_REVIEW_RUN
    report_sha = r.durable_record(run / 'report.json', dict(accounting=dict(completed_fits=402,
        unused_nested_inner_fits=24, unresolved_attempts=0)))
    current_sha = r.durable_record(run / 'manifest.json', dict(files={'report.json': report_sha}))
    pins = dict(P09_FREEZE_BUNDLE_SHA=bundle_sha, P09_FREEZE_F2_SHA=f2_sha,
                P09_FREEZE_F3_SHA=f3_sha, URGENCY_REVIEW_RUN_SHA=current_sha)
    grant = dict(format='polaris-freeze-authorization/1.0.0', approved=True, actor='user_console',
        assistant_execution_authorized=False, approval_phrase='FREEZE_POLARIS_ONLY',
        user_approval_reference='Synthetic fixture only; not a real console approval',
        execution='synthetic-p09-freeze', bundle_id=r.P09_FREEZE_BUNDLE, manifest_sha256=bundle_sha,
        F2_manifest_sha256=f2_sha, F3_review_sha256=f3_sha,
        budget=dict(classifier_fits=0, feature_fits=0, calibration_fits=0, nested_inner_fits=0),
        completed_fits=402, unused_nested_inner_fits=24, nested_decision='deferred_for_P09_closure_not_run',
        closed_actions=['new_fit', 'feature_fit', 'calibration', 'nested_verification',
                        'validation', 'final_test', 'model_inference', 'deployment'],
        endava_acceptance='acceptance_not_met', overall_dual_profile_acceptance='acceptance_not_met',
        execution_source_sha256={name: r.sha((root / name).read_bytes()) for name in r.MEASUREMENT_SOURCES})
    folder = r.p09_freeze_folder(root, grant['execution'])
    grant_sha = r.durable_record(folder / 'freeze-authorization.json', grant)
    return pins, ({}, bundle, manifest, meta, bundle_sha), grant, grant_sha


class PolarisFreezeTests(unittest.TestCase):
    def test_missing_authorization_stops_before_any_read_or_bundle_verification(self):
        with patch.object(r, 'read', side_effect=AssertionError('unexpected input read')), \
                patch('src.artifact_bundle.verify_bundle', side_effect=AssertionError('bundle read')), \
                self.assertRaisesRegex(ValueError, 'authorization SHA is required'):
            r.p09_freeze(Path('unused'), 'synthetic-p09-freeze', None)

    def test_grant_cannot_open_validation_training_or_change_nested_reserve(self):
        with tempfile.TemporaryDirectory(prefix='polaris-freeze-grant-') as temporary:
            pins, _, grant, _ = p09_freeze_fixture(Path(temporary).resolve())
            with patch.multiple(r, **pins):
                r.p09_freeze_grant_contract(grant, grant['execution'])
                for key, value in [('approved', False), ('assistant_execution_authorized', True),
                        ('closed_actions', [v for v in grant['closed_actions'] if v != 'validation']),
                        ('unused_nested_inner_fits', 23), ('nested_decision', 'completed'),
                        ('budget', dict(grant['budget'], classifier_fits=1)), ('overall_dual_profile_acceptance', 'accepted')]:
                    with self.subTest(field=key), self.assertRaises(ValueError):
                        r.p09_freeze_grant_contract(dict(grant, **{key: value}), grant['execution'])

    def test_freeze_is_external_keeps_historical_387_and_current_402_without_model_loading(self):
        with tempfile.TemporaryDirectory(prefix='polaris-freeze-output-') as temporary:
            root = Path(temporary).resolve()
            pins, verified, grant, grant_sha = p09_freeze_fixture(root)
            original = (verified[1] / 'manifest.json').read_bytes()
            with patch.multiple(r, **pins), patch('src.artifact_bundle.verify_bundle', return_value=verified), \
                    patch.dict('sys.modules', {'numpy': None, 'sklearn': None, 'joblib': None}):
                result = r.p09_freeze(root, grant['execution'], grant_sha)
                replay = r.p09_freeze_verify(root, grant['execution'])
            self.assertEqual(result['freeze_sha256'], replay['freeze_sha256'])
            self.assertEqual((verified[1] / 'manifest.json').read_bytes(), original)
            self.assertEqual(result['policy']['completed_fits'], 402)
            report = r.decode((r.p09_freeze_folder(root, grant['execution']) / 'freeze.json').read_bytes())
            self.assertEqual(report['historical_bundle_policy']['completed_fits'], 387)
            self.assertEqual(report['nested_verification'], 'not_run')
            self.assertFalse(result['validation_authorized'])
            self.assertFalse((verified[1] / 'freeze.json').exists())

    def test_second_freeze_cannot_overwrite_or_repeat_verification(self):
        with tempfile.TemporaryDirectory(prefix='polaris-freeze-once-') as temporary:
            root = Path(temporary).resolve()
            pins, verified, grant, grant_sha = p09_freeze_fixture(root)
            with patch.multiple(r, **pins), patch('src.artifact_bundle.verify_bundle', return_value=verified) as verify:
                r.p09_freeze(root, grant['execution'], grant_sha)
                with self.assertRaisesRegex(ValueError, 'already claimed'):
                    r.p09_freeze(root, grant['execution'], grant_sha)
                self.assertEqual(verify.call_count, 1)

    def test_failed_byte_verification_keeps_start_and_failure_without_retry(self):
        with tempfile.TemporaryDirectory(prefix='polaris-freeze-failed-') as temporary:
            root = Path(temporary).resolve()
            pins, _, grant, grant_sha = p09_freeze_fixture(root)
            with patch.multiple(r, **pins), patch('src.artifact_bundle.verify_bundle', side_effect=ValueError('synthetic corrupt bundle')) as verify:
                with self.assertRaisesRegex(ValueError, 'synthetic corrupt bundle'):
                    r.p09_freeze(root, grant['execution'], grant_sha)
                with self.assertRaisesRegex(ValueError, 'already claimed'):
                    r.p09_freeze(root, grant['execution'], grant_sha)
                self.assertEqual(verify.call_count, 1)
            folder = r.p09_freeze_folder(root, grant['execution'])
            self.assertTrue((folder / 'freeze-started.json').is_file())
            self.assertTrue((folder / 'failure.json').is_file())
            self.assertFalse((folder / 'freeze-receipt.json').exists())

    def test_source_drift_stops_before_claim_or_model_bytes(self):
        with tempfile.TemporaryDirectory(prefix='polaris-freeze-source-') as temporary:
            root = Path(temporary).resolve()
            pins, _, grant, grant_sha = p09_freeze_fixture(root)
            (root / 'src/recovery_research.py').write_bytes(b'# changed after approval')
            with patch.multiple(r, **pins), patch('src.artifact_bundle.verify_bundle', side_effect=AssertionError('model byte read')), \
                    self.assertRaisesRegex(ValueError, 'Fingerprint mismatch'):
                r.p09_freeze(root, grant['execution'], grant_sha)
            self.assertFalse((r.p09_freeze_folder(root, grant['execution']) / 'freeze-started.json').exists())

    def test_historical_verify_uses_source_snapshots_without_live_model_or_dataset_reads(self):
        with tempfile.TemporaryDirectory(prefix='polaris-freeze-historical-') as temporary:
            root = Path(temporary).resolve()
            pins, verified, grant, grant_sha = p09_freeze_fixture(root)
            with patch.multiple(r, **pins), patch('src.artifact_bundle.verify_bundle', return_value=verified):
                r.p09_freeze(root, grant['execution'], grant_sha)
            (root / 'src/recovery_research.py').write_bytes(b'# later source revision')
            with patch.multiple(r, **pins), patch('src.artifact_bundle.verify_bundle', side_effect=AssertionError('model reread')), \
                    patch.object(r, 'frozen_rows', side_effect=AssertionError('dataset read')):
                report = r.p09_freeze_verify(root, grant['execution'])
            self.assertEqual(report['model_objects_loaded'], 0)
            self.assertFalse(report['policy']['validation_authorized'])

    def test_corrupt_freeze_payload_is_rejected_before_model_or_dataset_access(self):
        with tempfile.TemporaryDirectory(prefix='polaris-freeze-corrupt-') as temporary:
            root = Path(temporary).resolve()
            pins, verified, grant, grant_sha = p09_freeze_fixture(root)
            with patch.multiple(r, **pins), patch('src.artifact_bundle.verify_bundle', return_value=verified):
                r.p09_freeze(root, grant['execution'], grant_sha)
            (r.p09_freeze_folder(root, grant['execution']) / 'freeze.json').write_bytes(b'{}')
            with patch.multiple(r, **pins), self.assertRaisesRegex(ValueError, 'Fingerprint mismatch'):
                r.p09_freeze_verify(root, grant['execution'])

    def test_report_cannot_claim_nested_completion_or_open_other_scopes(self):
        with tempfile.TemporaryDirectory(prefix='polaris-freeze-contract-') as temporary:
            root = Path(temporary).resolve()
            pins, verified, grant, grant_sha = p09_freeze_fixture(root)
            with patch.multiple(r, **pins), patch('src.artifact_bundle.verify_bundle', return_value=verified):
                r.p09_freeze(root, grant['execution'], grant_sha)
                report = r.decode((r.p09_freeze_folder(root, grant['execution']) / 'freeze.json').read_bytes())
                for key, value in [('nested_verification', 'completed'), ('original_bundle_mutated', True),
                        ('historical_resource_enforcement_verified', True),
                        ('policy', dict(report['policy'], validation_authorized=True)),
                        ('acceptance_targets', dict(report['acceptance_targets'], category_macro=.6))]:
                    with self.subTest(field=key), self.assertRaises(ValueError):
                        r.p09_freeze_report_contract(dict(report, **{key: value}))


def p09_validation_fixture(root):
    pins, verified, freeze_grant, freeze_grant_sha = p09_freeze_fixture(root)
    with patch.multiple(r, **pins), patch('src.artifact_bundle.verify_bundle', return_value=verified):
        frozen = r.p09_freeze(root, freeze_grant['execution'], freeze_grant_sha)
    pins.update(P09_FROZEN_EXECUTION=freeze_grant['execution'], P09_FROZEN_SHA=frozen['freeze_sha256'])
    execution = 'synthetic-p09-validation'
    grant = dict(format='polaris-validation-authorization/1.0.0', approved=True, actor='user_console',
        assistant_execution_authorized=False, approval_phrase='VALIDATE_FROZEN_POLARIS_ONLY',
        user_approval_reference='Synthetic fixture only, not real data authorization', execution=execution,
        bundle_id=r.P09_FREEZE_BUNDLE, manifest_sha256=pins['P09_FREEZE_BUNDLE_SHA'],
        freeze_execution=freeze_grant['execution'], freeze_sha256=frozen['freeze_sha256'],
        validation_input=dict(path=r.P09_VALIDATION_CSV, sha256=r.P09_VALIDATION_SHA, rows=4000),
        budget=dict(classifier_fits=0, feature_fits=0, calibration_fits=0, nested_inner_fits=0),
        completed_fits=402, unused_nested_inner_fits=24,
        permitted_actions=['G1_frozen_validation_once', 'G2_same_record_reload_and_error_analysis'],
        closed_actions=['train_data', 'endava_validation', 'final_test', 'new_fit', 'feature_fit',
                        'calibration', 'threshold_search', 'model_selection', 'nested_verification', 'deployment'],
        endava_acceptance='acceptance_not_met', overall_dual_profile_acceptance='acceptance_not_met',
        execution_source_sha256=freeze_grant['execution_source_sha256'])
    folder = r.p09_freeze_folder(root, execution)
    grant_sha = r.durable_record(folder / 'validation-authorization.json', grant)
    return pins, grant, grant_sha


def p09_synthetic_validation_worker(command, **options):
    """Writes synthetic outputs in a temp fixture; does not run inference or read a dataset."""
    from src.artifact_bundle import CLASSES, TARGETS as delivery_targets
    root = Path(command[-4])
    request_relative, request_sha = command[-3:-1]
    request = r.decode((root / request_relative).read_bytes())
    folder = (root / request_relative).parent
    grant = r.decode((folder / 'validation-authorization.json').read_bytes())
    scratch, files = folder / 'validation-worker', {}
    def record(name, value):
        files[name] = r.durable_record(scratch / name, value) if not isinstance(value, bytes) else r.sha(value)
        if isinstance(value, bytes): r.write_new(scratch / name, value)
    diagnostics = {}
    for task, classes in CLASSES.items():
        truth = [classes[i % len(classes)] for i in range(4000)]
        diagnostics[task] = dict(metrics=r.p09_validation_metrics(truth, truth, classes),
            losses=dict(weights_scope='frozen_full_train_metadata_not_validation_labels', L2_included=False),
            overfitting_absence_proven=False)
    g1 = dict(stage='9.7.G1', status='completed_frozen_development_validation', execution=request['execution'],
        freeze_sha256=r.P09_FROZEN_SHA, manifest_sha256=r.P09_FREEZE_BUNDLE_SHA, rows=4000,
        validation_input=grant['validation_input'], acceptance_targets=delivery_targets,
        model_fingerprints=r.P09_FREEZE_MODELS, models=diagnostics,
        native_score_types=dict(department='raw_probability_not_calibrated', priority='raw_margin_confidence_null'),
        passes_Polaris_development_targets=True, independent_final_acceptance=False,
        selection_or_threshold_tuning=False, policy=dict(r.P09_VALIDATION_POLICY, model_objects_loaded=2))
    record('inference-started.json', dict(synthetic=True))
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=['id', 'department_truth', 'priority_truth',
        'department_predicted', 'priority_predicted', 'department_probability', 'priority_confidence'], lineterminator='\n')
    writer.writeheader()
    ids = [f'synthetic-{i:04d}' for i in range(4000)]
    for i, identifier in enumerate(ids):
        department, priority = CLASSES['department'][i % 5], CLASSES['priority'][i % 4]
        writer.writerow(dict(id=identifier, department_truth=department, priority_truth=priority,
            department_predicted=department, priority_predicted=priority, department_probability=.8, priority_confidence=''))
    record('predictions.csv', stream.getvalue().encode())
    g1['ordered_IDs_sha256'] = r.ids_sha(ids)
    g1['private_predictions_sha256'] = files['predictions.csv']
    record('first-scores.json', dict(id_sha256=r.sha(ids[0].encode()), models={task: dict(classes=classes,
        labels=[classes[0]], scores=[[.8] + [.2 / (len(classes) - 1)] * (len(classes) - 1)],
        semantics=g1['native_score_types'][task]) for task, classes in CLASSES.items()}))
    record('g1.json', g1)
    record('error-case.json', dict(case_available=False, no_error_fabricated=True))
    parity = {task: dict(model_sha256=pin, original_artifact_reload_matches_saved_G1=True,
        score_atol=1e-12, score_rtol=0, fresh_save_load=dict(status='passed', formal_validation_check=True,
            historical_pre_save_evidence_created=False, original_artifact_mutated=False)) for task, pin in r.P09_FREEZE_MODELS.items()}
    record('g2.json', dict(stage='9.7.G2', status='completed', execution=request['execution'],
        freeze_sha256=r.P09_FROZEN_SHA, G1_report_sha256=files['g1.json'], G1_predictions_sha256=files['predictions.csv'],
        error_case_sha256=files['error-case.json'], original_artifact_reload_matches=2, fresh_save_load_matches=2,
        error_case_available=False, independent_peer_verification=False,
        historical_pre_save_validation_evidence_created=False, models=parity,
        first_validation_ID_sha256=r.sha(ids[0].encode()),
        policy=dict(r.P09_VALIDATION_POLICY, model_objects_loaded=4)))
    record('inference-completed.json', dict(synthetic=True))
    return dict(payload=dict(execution=request['execution'], request_sha256=request_sha,
        authorization_sha256=request['authorization_sha256'], files=files, rows=4000, model_objects_loaded=6,
        new_fits=0, new_feature_fits=0, calibration_fits=0, encoder_forwards=0, blocked_fit_attempts=0,
        G1_completed=True, G2_completed=True, validation_read=True, final_test_read=False,
        training_data_read=False, Endava_validation_read=False, bundled_source_imports=True, offline_loading=True,
        original_artifacts_mutated=False, error_case_available=False),
        monitor=dict(status='passed', cleanup_verified_for_observed_processes=True))


class PolarisValidationTests(unittest.TestCase):
    def test_missing_validation_authorization_stops_before_any_read(self):
        with patch.object(r, 'read', side_effect=AssertionError('input read')), \
                self.assertRaisesRegex(ValueError, 'authorization SHA required'):
            r.p09_validation_authority(Path('unused'), 'synthetic-p09-validation', None)

    def test_F4_phrase_cannot_authorize_G1_or_G2(self):
        with tempfile.TemporaryDirectory(prefix='polaris-validation-grant-') as temporary:
            pins, grant, _ = p09_validation_fixture(Path(temporary).resolve())
            with patch.multiple(r, **pins), self.assertRaisesRegex(ValueError, 'Separate console authorization'):
                r.p09_validation_grant_contract(dict(grant, approval_phrase='FREEZE_POLARIS_ONLY'), grant['execution'])

    def test_grant_cannot_open_training_final_Endava_or_model_selection(self):
        with tempfile.TemporaryDirectory(prefix='polaris-validation-scope-') as temporary:
            pins, grant, _ = p09_validation_fixture(Path(temporary).resolve())
            with patch.multiple(r, **pins):
                r.p09_validation_grant_contract(grant, grant['execution'])
                for key, value in [('budget', dict(grant['budget'], classifier_fits=1)),
                        ('unused_nested_inner_fits', 23), ('validation_input', dict(grant['validation_input'], path='other.csv')),
                        *[('closed_actions', [v for v in grant['closed_actions'] if v != name])
                          for name in ('train_data', 'endava_validation', 'final_test', 'model_selection')]]:
                    with self.subTest(field=key, value=value), self.assertRaises(ValueError):
                        r.p09_validation_grant_contract(dict(grant, **{key: value}), grant['execution'])

    def test_validation_parser_preserves_IDs_text_and_ignores_other_feature_columns(self):
        from src.artifact_bundle import CLASSES
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=['id', 'subject', 'text', 'department', 'priority', 'operator_decision'])
        writer.writeheader()
        for i in range(20):
            writer.writerow(dict(id=f'ID-{i:03d}', subject='  Subject ', text='Body\n line',
                department=CLASSES['department'][i % 5], priority=CLASSES['priority'][i % 4], operator_decision='ignored'))
        values = r.p09_validation_rows(stream.getvalue().encode(), expected_rows=20)
        self.assertEqual(values[0]['id'], 'ID-000')
        self.assertEqual(values[0]['subject'], '  Subject ')
        self.assertEqual(values[0]['text'], 'Body\n line')
        self.assertNotIn('operator_decision', values[0])

    def test_bad_validation_row_count_or_native_label_coverage_is_rejected(self):
        raw = b'id,subject,text,department,priority\na,subject,body,engineering,critical\n'
        with self.assertRaisesRegex(ValueError, 'row count'):
            r.p09_validation_rows(raw)
        with self.assertRaisesRegex(ValueError, 'native label coverage'):
            r.p09_validation_rows(raw, expected_rows=1)

    def test_critical_metrics_match_manual_TP_FN_FP_and_recall(self):
        report = r.p09_validation_metrics(['critical'] * 5 + ['low'] * 2,
            ['critical'] * 3 + ['low'] * 2 + ['critical'] * 2, ['critical', 'low'])
        self.assertEqual([report['critical'][k] for k in ('tp', 'fn', 'fp')], [3, 2, 2])
        self.assertAlmostEqual(report['critical']['recall'], .6)
        self.assertAlmostEqual(report['macro'], .3)

    def test_absent_critical_support_is_not_reported_as_perfect_recall(self):
        report = r.p09_validation_metrics(['low'], ['low'], ['critical', 'low'])
        self.assertIsNone(report['critical']['recall'])
        self.assertEqual(report['macro'], .5)

    def test_metrics_reject_unknown_or_misaligned_labels(self):
        for truth, predicted in [(['critical'], []), (['unknown'], ['low'])]:
            with self.assertRaises(ValueError): r.p09_validation_metrics(truth, predicted, ['critical', 'low'])

    def test_LR_losses_use_frozen_training_weights_without_L2(self):
        loss = r.p09_validation_losses(['a', 'b'], [[.8, .2], [.4, .6]], ['a', 'b'], {'a': 3., 'b': 1.}, 'raw_probability_not_calibrated')
        self.assertAlmostEqual(loss['unweighted_CE_without_L2'], (-math.log(.8) - math.log(.6)) / 2)
        self.assertAlmostEqual(loss['weighted_CE_without_L2'], (-3 * math.log(.8) - math.log(.6)) / 4)
        self.assertFalse(loss['L2_included'])

    def test_SVC_signed_margins_are_hinge_scores_not_probabilities(self):
        loss = r.p09_validation_losses(['critical', 'high'], [[2., -2.], [1., -.5]], ['critical', 'high'],
            {'critical': 1., 'high': 3.}, 'raw_margin_confidence_null')
        self.assertAlmostEqual(loss['weighted_mean_OvR_squared_hinge_sum_over_classes_without_L2'], 4.6875)
        self.assertNotIn('weighted_CE_without_L2', loss)

    def test_probability_nonfinite_scores_or_zero_training_weights_are_rejected(self):
        for scores, weights in [([[1.2, -.2]], {'a': 1., 'b': 1.}),
                               ([[float('nan'), .5]], {'a': 1., 'b': 1.}),
                               ([[.5, .5]], {'a': 0., 'b': 1.})]:
            with self.assertRaises(ValueError): r.p09_validation_losses(['a'], scores, ['a', 'b'], weights, 'raw_probability_not_calibrated')

    def test_error_case_prioritizes_critical_FN_and_keeps_cause_unverified(self):
        rows = [dict(id='synthetic-alarm', subject='subject', text='body', priority='low', department='engineering'),
                dict(id='synthetic-FN', subject='subject', text='body', priority='critical', department='engineering')]
        case = r.p09_error_case(rows, dict(priority=['critical', 'low'], department=['engineering', 'engineering']))
        self.assertEqual(case['id'], 'synthetic-FN')
        self.assertEqual(case['kind'], 'critical_false_negative')
        self.assertFalse(case['cause_human_verified'])

    def test_no_selected_model_errors_does_not_invent_a_case(self):
        case = r.p09_error_case([dict(id='synthetic-ok', priority='low', department='engineering')],
            dict(priority=['low'], department=['engineering']))
        self.assertFalse(case['case_available'])
        self.assertTrue(case['no_error_fabricated'])

    def test_synthetic_parent_lifecycle_and_verify_do_not_read_original_CSV_or_load_models(self):
        with tempfile.TemporaryDirectory(prefix='polaris-validation-parent-') as temporary:
            root = Path(temporary).resolve()
            pins, grant, grant_sha = p09_validation_fixture(root)
            with patch.multiple(r, **pins), patch('src.process_monitor.run_worker', side_effect=p09_synthetic_validation_worker):
                result = r.p09_validation_run(root, grant['execution'], grant_sha)
            with patch.multiple(r, **pins), patch('src.artifact_bundle.verify_bundle', side_effect=AssertionError('model reread')), \
                    patch.object(r, 'p09_validation_authority', side_effect=AssertionError('live data authority replay')):
                verified = r.p09_validation_verify(root, grant['execution'])
            self.assertEqual(result['manifest_sha256'], verified['manifest_sha256'])
            self.assertEqual(result['policy']['completed_fits'], 402)
            self.assertEqual(result['policy']['unused_nested_inner_fits'], 24)
            self.assertEqual(result['policy']['new_fits'], 0)
            self.assertFalse((root / r.P09_VALIDATION_CSV).exists())

    def test_worker_failure_preserves_claim_and_never_automatically_retries(self):
        with tempfile.TemporaryDirectory(prefix='polaris-validation-failed-') as temporary:
            root = Path(temporary).resolve()
            pins, grant, grant_sha = p09_validation_fixture(root)
            with patch.multiple(r, **pins), patch('src.process_monitor.run_worker', side_effect=RuntimeError('synthetic worker failure')) as worker:
                with self.assertRaisesRegex(RuntimeError, 'synthetic worker failure'):
                    r.p09_validation_run(root, grant['execution'], grant_sha)
                with self.assertRaisesRegex(ValueError, 'already claimed'):
                    r.p09_validation_run(root, grant['execution'], grant_sha)
                self.assertEqual(worker.call_count, 1)
            folder = r.p09_freeze_folder(root, grant['execution'])
            self.assertTrue((folder / 'validation-failure.json').exists())
            self.assertFalse((folder / 'validation-receipt.json').exists())

    def test_resealed_scope_change_is_rejected_by_output_contract(self):
        with tempfile.TemporaryDirectory(prefix='polaris-validation-contract-') as temporary:
            root = Path(temporary).resolve()
            pins, grant, grant_sha = p09_validation_fixture(root)
            with patch.multiple(r, **pins), patch('src.process_monitor.run_worker', side_effect=p09_synthetic_validation_worker):
                r.p09_validation_run(root, grant['execution'], grant_sha)
                folder = r.p09_freeze_folder(root, grant['execution'])
                report = r.decode((folder / 'report.json').read_bytes())
                g1 = r.decode((folder / 'validation-worker/g1.json').read_bytes())
                g2 = r.decode((folder / 'validation-worker/g2.json').read_bytes())
                manifest = r.decode((folder / 'validation-manifest.json').read_bytes())
                files = {k.removeprefix('validation-worker/'): v for k, v in manifest['files'].items() if k.startswith('validation-worker/')}
                for key, value in [('independent_final_acceptance', True), ('selection_or_threshold_tuning', True),
                        ('native_score_types', dict(department='calibrated', priority='probability')),
                        ('passes_Polaris_development_targets', False)]:
                    with self.subTest(field=key), self.assertRaises(ValueError):
                        r.p09_validation_output_contract(g1, g2, dict(report, **{key: value}), files)

    def test_saved_prediction_row_count_and_priority_null_confidence_are_enforced(self):
        with tempfile.TemporaryDirectory(prefix='polaris-validation-csv-contract-') as temporary:
            root = Path(temporary).resolve()
            pins, grant, grant_sha = p09_validation_fixture(root)
            with patch.multiple(r, **pins), patch('src.process_monitor.run_worker', side_effect=p09_synthetic_validation_worker):
                r.p09_validation_run(root, grant['execution'], grant_sha)
                folder = r.p09_freeze_folder(root, grant['execution']) / 'validation-worker'
                raw = (folder / 'predictions.csv').read_bytes()
                docs = [r.decode((folder / name).read_bytes()) for name in ('g1.json', 'first-scores.json', 'g2.json', 'error-case.json')]
                for bad in (b'\n'.join(raw.splitlines()[:2]) + b'\n', raw.replace(b',0.8,\n', b',0.8,0\n', 1)):
                    with self.assertRaisesRegex(ValueError, 'row/ID/null-confidence'):
                        r.p09_saved_predictions_contract(bad, *docs)

    def test_saved_metrics_cannot_be_replaced_without_prediction_replay(self):
        with tempfile.TemporaryDirectory(prefix='polaris-validation-metric-replay-') as temporary:
            root = Path(temporary).resolve()
            pins, grant, grant_sha = p09_validation_fixture(root)
            with patch.multiple(r, **pins), patch('src.process_monitor.run_worker', side_effect=p09_synthetic_validation_worker):
                r.p09_validation_run(root, grant['execution'], grant_sha)
                folder = r.p09_freeze_folder(root, grant['execution']) / 'validation-worker'
                raw = (folder / 'predictions.csv').read_bytes()
                g1, first, g2, case = [r.decode((folder / name).read_bytes()) for name in ('g1.json', 'first-scores.json', 'g2.json', 'error-case.json')]
                g1['models']['priority']['metrics']['macro'] = .1
                with self.assertRaisesRegex(ValueError, 'do not replay'):
                    r.p09_saved_predictions_contract(raw, g1, first, g2, case)


if __name__ == '__main__':
    unittest.main()
