"""Synthetic fixtures only: no real F0 model, dataset, fit or validation access."""
import copy
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import zipfile

from src import artifact_bundle as a


class BundleFixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='polaris-bundle-unit-')
        self.root = Path(self.temp.name).resolve()
        self.assertTrue(self.root.is_relative_to(Path(tempfile.gettempdir()).resolve()))
        self.addCleanup(self.temp.cleanup)
        self.config = json.loads((a.ROOT / a.CONFIG).read_text(encoding='utf-8'))
        models = {}
        sources = {}
        for name in a.RUNTIME_ALLOWED:
            raw = ('# synthetic source: ' + name + '\n').encode()
            a.write_new(self.root / name, raw)
            sources[name] = a.sha(raw)
        for name in a.IMPLEMENTATION:
            a.write_new(self.root / name, b'# synthetic implementation\n')
        for name in a.CONTRACTS:
            raw = b'{"synthetic_contract":true}\n'
            a.write_new(self.root / 'contracts' / name, raw)
            self.config['contract_sha256']['contracts/' + name] = a.sha(raw)
        for key, item in self.config['adr_evidence'].items():
            raw = b'Versioned Score Semantics CR-06 fixture\n'
            a.write_new(self.root / item['path'], raw)
            item['sha256'] = a.sha(raw)
        registry = []
        for index, candidate in enumerate(a.CANDIDATES):
            registry.append(dict(id=candidate, status='completed', metrics=dict(n=16153,
                macro=.9984098980256801 if index == 1 else .9970306128593743,
                operational=dict(tp=557 if index == 1 else 559, fn=3 if index == 1 else 1,
                    fp=0 if index == 1 else 3, recall=557 / 560 if index == 1 else 559 / 560,
                    precision=1.0 if index == 1 else 559 / 562))))
        raw = a.encode(registry)
        a.write_new(self.root / self.config['registry']['path'], raw)
        self.config['registry']['sha256'] = a.sha(raw)
        registry_trust = patch.object(a, 'REGISTRY_SHA', a.sha(raw))
        registry_trust.start()
        self.addCleanup(registry_trust.stop)
        files = {name: a.encode(dict(synthetic_fixture=True)) for name in a.F0_FILES}
        for name, candidate in zip(a.MODEL_NAMES, a.CANDIDATES):
            raw = ('synthetic artifact, never unpickle: ' + name).encode()
            files['models/' + name + '.joblib'] = raw
            models[name] = dict(candidate=candidate, classes=a.CLASSES[name], model_sha256=a.sha(raw),
                model_bytes=len(raw), score_semantics='raw_probability_not_calibrated' if name == 'department' else 'raw_margin_confidence_null')
        files['metadata.json'] = a.encode(dict(profile_id='polaris-support-v1', cumulative_completed_97_fits=387,
            model_version='synthetic-unit', taxonomy_version='1.0.0', models=models,
            environment=dict(python='3.15.2', joblib='1.6.0'), source_sha256=sources))
        for name, raw in files.items():
            a.write_new(self.root / a.F0_RUN / name, raw)
        manifest = a.encode(dict(status='completed', cumulative_completed_97_fits=387,
            unused_nested_inner_fits=24, files={n: a.sha(b) for n, b in files.items()}))
        a.write_new(self.root / a.F0_RUN / 'manifest.json', manifest)
        self.config['f0_manifest_sha256'] = a.sha(manifest)
        a.write_new(self.root / a.CONFIG, a.encode(self.config))
        self.trust = patch.object(a, 'TRUSTED_F0', a.sha(manifest))
        self.trust.start()
        self.addCleanup(self.trust.stop)
        self.id = 'synthetic-unit-prep.1'

    def prepare(self):
        with patch.dict('sys.modules', {'joblib': None, 'sklearn': None}):
            return a.prepare(self.root, self.id)

    def rewrite_payload(self, name, raw):
        bundle, receipt = a.roots(self.root, self.id)
        (bundle / name).write_bytes(raw)
        manifest = a.decode((bundle / 'manifest.json').read_bytes())
        manifest['files'][name] = dict(sha256=a.sha(raw), bytes=len(raw))
        manifest_raw = a.encode(manifest)
        (bundle / 'manifest.json').write_bytes(manifest_raw)
        record = a.decode(receipt.read_bytes())
        record['manifest_sha256'] = a.sha(manifest_raw)
        receipt.write_bytes(a.encode(record))

    def test_prepare_and_verify_without_ML_imports_or_fits(self):
        before = (self.root / a.F0_RUN / 'models/priority.joblib').read_bytes()
        result = self.prepare()
        _, bundle, manifest, meta, _ = a.verify_bundle(self.root, self.id)
        self.assertEqual(result['policy'], a.POLICY)
        self.assertEqual(manifest['state'], 'prepared')
        self.assertEqual(meta['models']['priority']['classes'], a.CLASSES['priority'])
        self.assertEqual((bundle / 'models/priority.joblib').read_bytes(), before)
        self.assertEqual((self.root / a.F0_RUN / 'models/priority.joblib').read_bytes(), before)

    def test_no_dataset_content_read_in_F1(self):
        original = Path.read_bytes
        def guarded(p):
            if p.suffix == '.csv':
                raise AssertionError('Dataset content must not be read')
            return original(p)
        with patch.object(Path, 'read_bytes', guarded):
            self.prepare()
            a.verify_bundle(self.root, self.id)

    def test_no_overwrite_of_existing_bundle(self):
        self.prepare()
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.prepare()

    def test_bad_F0_artifact_rejected_before_output(self):
        p = self.root / a.F0_RUN / 'models/priority.joblib'
        p.write_bytes(p.read_bytes() + b'corruption')
        with self.assertRaisesRegex(ValueError, 'Fingerprint'):
            self.prepare()
        self.assertFalse(a.roots(self.root, self.id)[0].exists())

    def test_external_receipt_detects_manifest_change(self):
        self.prepare()
        bundle, _ = a.roots(self.root, self.id)
        (bundle / 'manifest.json').write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError, 'Fingerprint'):
            a.verify_bundle(self.root, self.id)

    def test_rehashed_model_still_rejected_by_F0_anchor(self):
        self.prepare()
        self.rewrite_payload('models/priority.joblib', b'corruption')
        with self.assertRaisesRegex(ValueError, 'Fingerprint'):
            a.verify_bundle(self.root, self.id)

    def test_rehashed_class_order_metadata_rejected(self):
        self.prepare()
        bundle, _ = a.roots(self.root, self.id)
        meta = a.decode((bundle / 'metadata.json').read_bytes())
        meta['models']['priority']['classes'].reverse()
        self.rewrite_payload('metadata.json', a.encode(meta))
        with self.assertRaisesRegex(ValueError, 'metadata'):
            a.verify_bundle(self.root, self.id)

    def test_unlisted_payload_rejected(self):
        self.prepare()
        bundle, _ = a.roots(self.root, self.id)
        (bundle / 'secrets.env').write_bytes(b'synthetic, not a real secret')
        with self.assertRaisesRegex(ValueError, 'Unexpected'):
            a.verify_bundle(self.root, self.id)

    def test_runtime_allowlist_cannot_include_secrets(self):
        self.config['runtime_source_allowlist'].append('.env')
        (self.root / a.CONFIG).write_bytes(a.encode(self.config))
        with self.assertRaisesRegex(ValueError, 'allowlist'):
            self.prepare()

    def test_freeze_permission_cannot_be_enabled_by_config(self):
        self.config['policy']['formal_freeze_authorized'] = True
        (self.root / a.CONFIG).write_bytes(a.encode(self.config))
        with self.assertRaisesRegex(ValueError, 'policy'):
            self.prepare()

    def test_registry_path_cannot_point_to_any_dataset(self):
        self.config['registry']['path'] = 'data/synthetic-forbidden.csv'
        (self.root / a.CONFIG).write_bytes(a.encode(self.config))
        with self.assertRaisesRegex(ValueError, 'registry allowlist'):
            self.prepare()

    def test_minimum_acceptance_targets_cannot_be_lowered(self):
        self.config['acceptance_targets']['polaris_macro_F1'] = .5
        (self.root / a.CONFIG).write_bytes(a.encode(self.config))
        with self.assertRaisesRegex(ValueError, 'acceptance targets'):
            self.prepare()

    def test_source_hash_drift_rejected(self):
        p = self.root / 'src/text.py'
        p.write_bytes(p.read_bytes() + b'# changed\n')
        with self.assertRaisesRegex(ValueError, 'Fingerprint'):
            self.prepare()

    def legacy_configuration(self, **changes):
        legacy = copy.deepcopy(self.config)
        legacy['adr_evidence']['ADR-32']['path'] = 'legacy-source-cache/ADR-32.md'
        legacy.update(changes)
        raw = a.encode(legacy)
        self.rewrite_payload('configuration.json', raw)
        _, receipt_path = a.roots(self.root, self.id)
        receipt = a.decode(receipt_path.read_bytes())
        receipt['input_sha256'][a.CONFIG] = a.sha(raw)
        receipt_path.write_bytes(a.encode(receipt))
        return raw

    def test_sealed_legacy_config_allows_only_canonical_adr_path_migration(self):
        self.prepare()
        raw = self.legacy_configuration()
        bundle, _ = a.roots(self.root, self.id)
        models = {task: (bundle / 'models' / (task + '.joblib')).read_bytes() for task in a.MODEL_NAMES}
        with patch.object(a, 'LEGACY_CONFIG_SHA', a.sha(raw)):
            a.verify_bundle(self.root, self.id)
        self.assertEqual((bundle / 'configuration.json').read_bytes(), raw)
        self.assertEqual({task: (bundle / 'models' / (task + '.joblib')).read_bytes()
                          for task in a.MODEL_NAMES}, models)
        self.assertEqual((self.root / a.CONFIG).read_bytes(), a.encode(self.config))

    def test_unapproved_resealed_configuration_drift_is_rejected(self):
        self.prepare()
        self.legacy_configuration()
        with self.assertRaisesRegex(ValueError, 'Bundle/configuration drift'):
            a.verify_bundle(self.root, self.id)

    def test_legacy_config_migration_cannot_hide_other_metadata_changes(self):
        self.prepare()
        raw = self.legacy_configuration(version='0.1.0-prep.99')
        with patch.object(a, 'LEGACY_CONFIG_SHA', a.sha(raw)), \
                self.assertRaisesRegex(ValueError, 'beyond the archived ADR path'):
            a.verify_bundle(self.root, self.id)

    def test_resealed_configuration_requires_original_preparation_pin(self):
        self.prepare()
        changed = copy.deepcopy(self.config)
        changed['version'] = '0.1.0-prep.99'
        self.rewrite_payload('configuration.json', a.encode(changed))
        with self.assertRaisesRegex(ValueError, 'Fingerprint mismatch'):
            a.verify_bundle(self.root, self.id)

    def test_runtime_zip_rejects_extra_member(self):
        raw = io.BytesIO()
        with zipfile.ZipFile(raw, 'w') as archive:
            archive.writestr('../.env', b'synthetic')
        with self.assertRaisesRegex(ValueError, 'unlisted'):
            a.check_runtime_zip(raw.getvalue(), {})

    def test_review_requires_completed_technical_execution(self):
        self.prepare()
        with self.assertRaises(ValueError):
            a.review(self.root, self.id, 'missing-synthetic-execution')

    def test_historical_selection_tradeoff_and_cost_model(self):
        rows = a.decode((self.root / self.config['registry']['path']).read_bytes())
        result = a.selection_review(rows)
        self.assertEqual(result['selected'], a.CANDIDATES[1])
        self.assertGreater(result['macro_advantage_SVC'], 0)
        self.assertGreater(result['critical_recall_advantage_LR'], 0)
        self.assertEqual(result['alternatives'][0]['precision'], 1.)
        self.assertEqual(result['cost_model']['SVC'], '3*C_FN')
        self.assertFalse(result['alternative_full_train_fit_authorized'])

    def test_F3_rejects_incomplete_F2_inventory(self):
        self.prepare()
        digest = a.verify_bundle(self.root, self.id)[-1]
        folder = self.root / 'artifacts/praktikum09/reviews' / self.id / 'incomplete'
        a.write_new(folder / 'execution-manifest.json', a.encode(dict(stage='9.7.F2', status='completed',
            policy=a.POLICY, execution='incomplete', manifest_sha256=digest, files={})))
        with self.assertRaisesRegex(ValueError, 'Incomplete F2'):
            a.review(self.root, self.id, 'incomplete')

    def test_rehashed_dependency_lock_drift_rejected(self):
        self.prepare()
        self.rewrite_payload('environment/requirements-lock.txt', b'joblib==0.0.0\n')
        with self.assertRaisesRegex(ValueError, 'lock drift'):
            a.verify_bundle(self.root, self.id)

    def test_F2_F3_orchestration_with_synthetic_payloads_only(self):
        from src.process_monitor import MonitorError
        self.prepare()
        def worker(command, **kwargs):
            if '--synthetic-worker' in command:
                mode = command[command.index('--synthetic-worker') + 1]
                if mode != 'tree':
                    message = dict(missing='Worker timeout', timeout='Worker timeout',
                                   orphan='Descendant survived worker completion',
                                   **{'wrong-token': 'Invalid worker handshake'})[mode]
                    raise MonitorError(message, dict(cleanup_verified_for_observed_processes=True))
                return dict(payload=dict(descendant_pids=[11, 12]), monitor=dict(status='passed',
                    observed_processes=3, observed_process_identities=[dict(pid=i) for i in (10, 11, 12)]))
            request = a.decode(Path(command[command.index('--worker') + 1]).read_bytes())
            models = {}
            for task in a.MODEL_NAMES:
                classes = a.CLASSES[task]
                models[task] = dict(model_sha256=a.sha(('synthetic artifact, never unpickle: ' + task).encode()),
                    controls={k: True for k in a.MODEL_CONTROLS},
                    batch=dict(classes=classes, labels=[classes[0]], scores=[[1.] + [0.] * (len(classes) - 1)],
                               semantics='raw_probability_not_calibrated' if task == 'department' else 'raw_margin_confidence_null'),
                    reserialization=dict(status='passed', original_artifact_mutated=False,
                        historical_pre_save_evidence_created=False, formal_validation_check=False, new_fits=0,
                        serialized_sha256='b' * 64, before_save_prediction_sha256='c' * 64,
                        after_load_prediction_sha256='c' * 64))
            return dict(monitor=dict(status='passed'), payload=dict(models=models, source=request['source'],
                offline_loading=True, bundled_source_imports=True, model_objects_loaded=4,
                original_artifact_objects_loaded=2, reserialized_objects_loaded=2,
                fresh_reserialization_performed=True, new_fits=0, calibration_fits=0))
        with patch('src.process_monitor.run_worker', side_effect=worker), \
                patch.object(a, 'execution_environment', return_value={}), \
                patch.object(a, 'contract_checks', return_value=dict(status='passed')), \
                patch.dict('sys.modules', {'joblib': None, 'sklearn': None}):
            technical = a.technical(self.root, self.id, 'synthetic-execution', 'pid-tree')
            review = a.review(self.root, self.id, 'synthetic-execution')
        self.assertEqual(technical['model_objects_loaded'], 8)
        self.assertTrue(technical['fresh_reserialization_performed'])
        self.assertEqual(review['status'], 'reviewed_with_limitations')
        self.assertEqual(review['nested_defer_or_waiver_decision'], 'pending')


class ContractTests(unittest.TestCase):
    def test_fresh_save_load_records_actual_predictions_without_touching_original(self):
        model = dict(classes=['a', 'b'], labels=['a'], scores=[[.8, .2]], semantics='raw_probability_not_calibrated')
        def dump(value, stream):
            stream.write(a.encode(value))
        result = a.reserialization_check(model, lambda value: copy.deepcopy(value), dump,
                                         lambda stream: a.decode(stream.read()))
        self.assertEqual(result['before_save_prediction_sha256'], result['after_load_prediction_sha256'])
        self.assertFalse(result['historical_pre_save_evidence_created'])
        self.assertFalse(result['original_artifact_mutated'])
        self.assertFalse(result['formal_validation_check'])

    def test_fresh_save_load_rejects_prediction_drift(self):
        model = dict(classes=['a', 'b'], labels=['a'], scores=[[.8, .2]], semantics='fixture')
        changed = dict(model, labels=['b'], scores=[[.2, .8]])
        with self.assertRaisesRegex(ValueError, 'labels changed'):
            a.reserialization_check(model, lambda value: value,
                                   lambda value, stream: stream.write(a.encode(value)),
                                   lambda stream: changed)

    def test_missing_model_control_cannot_pass_by_empty_all(self):
        probe = dict(models=dict(priority=dict(model_sha256='a' * 64, controls={})))
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            a.verify_model_controls(probe, 'priority', 'a' * 64)

    def test_fresh_serialization_cannot_be_claimed_as_historical_or_validation(self):
        evidence = dict(status='passed', original_artifact_mutated=False,
            historical_pre_save_evidence_created=True, formal_validation_check=False, new_fits=0)
        probe = dict(models=dict(priority=dict(model_sha256='a' * 64,
            controls={k: True for k in a.MODEL_CONTROLS}, reserialization=evidence)))
        with self.assertRaisesRegex(ValueError, 'scope mismatch'):
            a.verify_model_controls(probe, 'priority', 'a' * 64)

    def test_corruption_rejected_without_calling_loader(self):
        loader = Mock()
        with self.assertRaisesRegex(ValueError, 'before deserialization'):
            a.verified_deserialize(b'corrupt', a.sha(b'original'), loader)
        loader.assert_not_called()

    def test_verified_bytes_passed_to_loader(self):
        loader = Mock(side_effect=lambda stream: stream.read())
        self.assertEqual(a.verified_deserialize(b'synthetic', a.sha(b'synthetic'), loader), b'synthetic')

    def test_null_confidence_is_unavailable_not_zero_or_failure(self):
        value = a.confidence_display(None)
        self.assertFalse(value['available'])
        self.assertFalse(value['prediction_failed'])
        self.assertNotIn('%', value['text'])

    def test_nonfinite_or_out_of_range_confidence_rejected(self):
        for value in (float('nan'), float('inf'), -1, 1.1, False):
            with self.subTest(value=value), self.assertRaises(ValueError):
                a.confidence_display(value)

    def test_margin_does_not_enter_probability_response(self):
        models = dict(department=dict(semantics='raw_probability_not_calibrated', labels=['engineering'], scores=[[.2, .8]]),
                      priority=dict(semantics='raw_margin_confidence_null', labels=['critical'], scores=[[9., -4., .3, 2.]]))
        wire = a.wire_output(models, dict(model_version='fixture', taxonomy_version='1.0.0'), 'fixture')
        self.assertEqual(wire['department_confidence'], .8)
        self.assertIsNone(wire['priority_confidence'])
        self.assertNotIn('scores', wire)

    def test_score_parity_class_order_and_finite_values(self):
        snapshot = dict(classes=['a', 'b'], semantics='raw_margin_confidence_null', labels=['a'], scores=[[2., -1.]])
        a.compare_snapshots(snapshot, copy.deepcopy(snapshot))
        bad = copy.deepcopy(snapshot)
        bad['classes'].reverse()
        with self.assertRaises(ValueError):
            a.compare_snapshots(snapshot, bad)
        bad = copy.deepcopy(snapshot)
        bad['scores'][0][0] = float('nan')
        with self.assertRaises(ValueError):
            a.compare_snapshots(snapshot, bad)

    def test_UTF8_transport_and_code_point_boundaries(self):
        policy = a.decode((a.ROOT / 'contracts/validation-policy.json').read_bytes())
        self.assertEqual(a.validate_input(a.encode(dict(subject='x' * 128, text='😀' * 2048)), policy), 200)
        self.assertEqual(a.validate_input(a.encode(dict(subject='x' * 129, text='x')), policy), 422)
        self.assertEqual(a.validate_input(b' ' * 32769, policy), 413)
        self.assertEqual(a.validate_input(a.encode(dict(subject='\ufeff', text='x')), policy), 422)
        self.assertEqual(a.validate_input(b'{"subject":"\\ud800","text":"x"}', policy), 422)

    def test_paths_reject_traversal_devices_and_aliases(self):
        for name in ('../x', '/x', 'C:/x', 'x\\y', 'x/CON.txt', 'x/name. ', 'x//y'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                a.safe_path(Path(tempfile.gettempdir()), name)

    def test_duplicate_and_nonfinite_JSON_rejected(self):
        for raw in (b'{"x":1,"x":2}', b'{"x":NaN}'):
            with self.assertRaises(ValueError):
                a.decode(raw)

    def test_endava_and_nested_statuses_remain_open(self):
        self.assertEqual(a.POLICY['nested_verification'], 'not_run')
        self.assertEqual(a.POLICY['unused_nested_inner_fits'], 24)
        self.assertEqual(a.POLICY['overall_dual_profile_acceptance'], 'acceptance_not_met')
        self.assertFalse(a.POLICY['formal_freeze_authorized'])

    def test_cooperative_guard_blocks_IO_and_network_before_operations(self):
        base = Path(tempfile.gettempdir()) / 'polaris-audit-fixture-only'
        hook = a.audit_guard_hook([base / 'libraries', base / 'scratch'], [], base / 'scratch')
        hook('open', (str(base / 'libraries/example.py'), 'r', 0))
        hook('open', (str(base / 'scratch/cache.json'), 'w', os.O_CREAT | os.O_WRONLY))
        for event, args in [('open', (str(base / 'forbidden/synthetic.csv'), 'r', 0)),
                            ('os.remove', (str(base / 'forbidden/synthetic.csv'),)),
                            ('os.scandir', (str(base / 'forbidden'),)),
                            ('socket.__new__', ()), ('subprocess.Popen', ())]:
            with self.subTest(event=event), self.assertRaises(PermissionError):
                hook(event, args)


class ArchiveSourceContracts(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='polaris-archive-source-unit-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.name = a.ADR32_SOURCE
        self.raw = b'raise AssertionError("source bytes must never execute")\n'
        self.pin = a.sha(self.raw)
        self.index = dict(schema='polaris-source-archive-v1', source_commit='a' * 40,
            files=[dict(path=self.name, group='docs', sha256=self.pin, bytes=len(self.raw))])
        self.path = self.root / 'docs/archive-manifest.json'
        a.write_new(self.path, a.encode(self.index))

    def test_git_blob_is_verified_without_import_restore_or_fetch(self):
        with patch('subprocess.run', return_value=Mock(returncode=0, stdout=self.raw)) as call:
            self.assertEqual(a.archived_source(self.root, self.name, self.pin), self.raw)
        self.assertEqual(call.call_args.args[0],
            ['git', '--no-replace-objects', 'show', 'a' * 40 + ':' + self.name])
        self.assertEqual(call.call_args.kwargs['cwd'], self.root)
        self.assertEqual(call.call_args.kwargs['timeout'], 15)
        self.assertFalse((self.root / self.name).exists())

    def test_corrupt_existing_source_cannot_fall_back_to_history(self):
        a.write_new(self.root / self.name, b'corrupted synthetic source')
        with patch('subprocess.run') as call, self.assertRaisesRegex(ValueError, 'Fingerprint mismatch'):
            a.archived_source(self.root, self.name, self.pin)
        call.assert_not_called()

    def test_unlisted_bad_pins_and_oversized_sources_stop_before_git(self):
        variants = [dict(files=[]), dict(source_commit='main'), dict(schema='unknown'),
            dict(files=[dict(path=self.name, sha256='f' * 64, bytes=len(self.raw))]),
            dict(files=[dict(path=self.name, sha256=self.pin, bytes=16 * 1024**2 + 1)]),
            dict(files=self.index['files'] * 2)]
        for changes in variants:
            with self.subTest(changes=changes):
                self.path.write_bytes(a.encode(dict(self.index, **changes)))
                with patch('subprocess.run') as call, self.assertRaises(ValueError):
                    a.archived_source(self.root, self.name, self.pin)
                call.assert_not_called()

    def test_missing_corrupt_and_wrong_sized_git_blobs_are_rejected(self):
        for code, raw in ((1, b''), (0, b'x' * len(self.raw)), (0, self.raw + b'extra')):
            with self.subTest(code=code, bytes=len(raw)), \
                    patch('subprocess.run', return_value=Mock(returncode=code, stdout=raw)), \
                    self.assertRaisesRegex(ValueError, 'Pinned historical source unavailable'):
                a.archived_source(self.root, self.name, self.pin)
            self.assertFalse((self.root / self.name).exists())

    def test_dataset_secret_and_traversal_paths_are_rejected_before_IO(self):
        for name in ('.env', 'data/train.csv', 'models/x.joblib', 'src/ml/../x.py', '/docs/x.md'):
            with self.subTest(name=name), patch.object(a, 'read', side_effect=AssertionError('unexpected IO')), \
                    patch('subprocess.run') as call, self.assertRaises(ValueError):
                a.archived_source(self.root, name, self.pin)
            call.assert_not_called()

    def test_archive_restore_verifies_all_sources_before_writing(self):
        from scripts import project
        other = dict(path='docs/synthetic-second.md', group='docs', sha256=self.pin, bytes=len(self.raw))
        self.path.write_bytes(a.encode(dict(self.index, files=[*self.index['files'], other])))
        results = [Mock(returncode=0, stdout=self.raw), Mock(returncode=0, stdout=b'corrupt')]
        with patch.object(project, 'ROOT', self.root), patch.object(project, 'MANIFEST', self.path), \
                patch('subprocess.run', side_effect=results) as call, \
                self.assertRaisesRegex(ValueError, 'Archive content mismatch'):
            project.archive('restore', 'docs')
        self.assertEqual(call.call_count, 2)
        self.assertFalse((self.root / self.name).exists())
        self.assertFalse((self.root / other['path']).exists())


if __name__ == '__main__':
    unittest.main()
