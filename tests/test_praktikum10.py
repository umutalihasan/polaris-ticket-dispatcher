"""Synthetic HTTP/contract checks. No PostgreSQL connection, real models or datasets."""
import asyncio
import copy
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch
from uuid import uuid4

import httpx
from fastapi.testclient import TestClient

from services import ml_runtime as runtime
from services import management
from services.core import create_app, MLClient, VERSION
from services.ml import create_app as create_ml_app
from services.protocol import BodyLimit, POLARIS, ENDAVA, Problem, ticket_text, validate


def inference():
    return {'profile_id': POLARIS, 'bundle_id': 'polaris-p09-0.1.0-prep.2',
        'taxonomy_version': '1.0.0', 'score_type': 'raw_class_probability',
        'task_model_versions': {'department': VERSION, 'priority': VERSION}, 'model_version': VERSION,
        'department': 'engineering', 'priority': 'high', 'department_confidence': .75, 'priority_confidence': None}


class DemoEndavaTests(unittest.TestCase):
    def test_benchmark_c_reuses_one_vector_and_gates_urgency(self):
        import numpy as np
        from scipy.sparse import csr_matrix
        from services.demo import DemoEndava, ENDAVA_MODELS

        type_pipeline = Mock()
        category, urgency = {}, {}
        for pipeline, classes in ((category, ['4', '5']), (urgency, ['0', '1'])):
            features = Mock()
            features.transform.return_value = csr_matrix([[2.0]])
            classifier = Mock(n_features_in_=769, classes_=classes)
            classifier.predict_proba.return_value = np.array([[0.25, 0.75]])
            pipeline.update(features=features, classifier=classifier)

        demo = DemoEndava()
        demo.encoder = Mock(return_value=[1.0] + [0.0] * 767)
        models = {'category': category, 'ticket_type': type_pipeline, 'urgency': urgency}
        with patch('services.demo.endava_demo_models', return_value=models):
            type_pipeline.predict.return_value = ['1']
            request = demo.suggest('New access', 'Please create an account.')
            self.assertEqual((request['category'], request['ticket_type'], request['urgency']), ('5', '1', None))
            urgency['classifier'].predict_proba.assert_not_called()
            demo.encoder.assert_called_once_with('New access', 'Please create an account.')

            demo.encoder.reset_mock()
            type_pipeline.predict.return_value = ['0']
            incident = demo.suggest('Service outage', 'The application is down.')
            self.assertEqual((incident['category'], incident['ticket_type'], incident['urgency']), ('5', '0', '1'))
            self.assertEqual(incident['models'], ENDAVA_MODELS)
            demo.encoder.assert_called_once_with('Service outage', 'The application is down.')
            for pipeline in (category, urgency):
                matrix = pipeline['classifier'].predict_proba.call_args.args[0]
                self.assertEqual((matrix.shape, matrix[0, 0], matrix[0, 1]), ((1, 769), 2.0, 1.0))

    def test_encoder_keeps_subject_head_and_body_head_tail(self):
        from services.demo_encoder import chunk_ranges

        self.assertEqual(chunk_ranges(2800, 1), [(0, 510)])
        self.assertEqual(chunk_ranges(2800, 4), [(0, 510), (510, 1020), (2040, 2550), (2550, 2800)])


class CoreHTTPTests(unittest.TestCase):
    def setUp(self):
        self.store = Mock()
        self.principal, self.epoch = str(uuid4()), str(uuid4())
        self.store.epoch.return_value = self.epoch
        self.store.recover_expired.return_value = 0
        actor = {'principal_id': self.principal, 'csrf_token': 'synthetic-csrf', 'role': 'operator'}
        def session(token=None, create=False):
            if create or token == 'synthetic-token': return actor, 'synthetic-token'
            raise Problem('AUTHENTICATION_REQUIRED')
        self.store.session.side_effect = session
        self.ml = Mock()
        self.ml.ready.return_value = True
        self.client = self.enterContext(TestClient(create_app(
            {'fingerprint_key': 'ab' * 32}, lambda settings: self.store, lambda settings: self.ml, testing=True)))
        self.prefix = '/api/v2/workspaces/' + POLARIS
        self.body = {'subject': '  Synthetic request  ', 'text': ' Local test text '}
        self.headers = {'X-Recovery-Epoch': self.epoch, 'X-CSRF-Token': 'synthetic-csrf', 'Idempotency-Key': str(uuid4())}

    def bootstrap(self):
        self.client.cookies.set('polaris_session', 'synthetic-token')
        response = self.client.get('/api/v1/session')
        self.assertEqual(response.status_code, 200)
        validate('Session', response.json())

    def test_bootstrap_and_logout_are_typed(self):
        self.bootstrap()
        response = self.client.post('/api/v1/session/logout', headers={'X-CSRF-Token': 'synthetic-csrf'})
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b'')
        self.store.logout.assert_called_once()

    def test_unauthenticated_read_is_rejected(self):
        response = self.client.get('/api/v2/workspaces')
        self.assertEqual(response.status_code, 401)
        validate('Problem', response.json())

    def test_missing_csrf_epoch_or_key_never_admits_a_command(self):
        self.bootstrap()
        for missing, code in [('X-CSRF-Token', 'CSRF_VALIDATION_FAILED'),
                              ('X-Recovery-Epoch', 'RECOVERY_EPOCH_MISMATCH'),
                              ('Idempotency-Key', 'IDEMPOTENCY_KEY_REQUIRED')]:
            headers = {k: v for k, v in self.headers.items() if k != missing}
            response = self.client.post(self.prefix + '/tickets', headers=headers, json=self.body)
            self.assertEqual(response.json()['code'], code)
        self.store.admit.assert_not_called()

    def test_foreign_origin_never_admits_a_command(self):
        self.bootstrap()
        response = self.client.post(self.prefix + '/tickets', headers={**self.headers, 'Origin': 'https://example.org'}, json=self.body)
        self.assertEqual(response.status_code, 403)
        self.store.admit.assert_not_called()

    def test_creation_preserves_text_and_propagates_command_scope(self):
        self.bootstrap()
        tid = str(uuid4())
        self.store.admit.return_value = {'response': (201, {'ticket_id': tid, 'profile_id': POLARIS})}
        response = self.client.post(self.prefix + '/tickets', headers=self.headers, json=self.body)
        self.assertEqual(response.status_code, 201)
        args = self.store.admit.call_args.args
        self.assertEqual(args[:5], (self.principal, self.epoch, self.headers['Idempotency-Key'], POLARIS, 'create'))
        self.assertEqual(args[-1], self.body)
        self.assertEqual(response.headers['Cache-Control'], 'no-store')

    def test_invalid_body_has_unknown_previous_outcome_and_no_admission(self):
        self.bootstrap()
        for body in ({**self.body, 'subject': '\ufeff'}, {**self.body, 'text': ' '}, {**self.body, 'profile_id': ENDAVA},
                     {**self.body, 'text': 'x' * 2049}):
            response = self.client.post(self.prefix + '/tickets', headers=self.headers, json=body)
            self.assertEqual(response.status_code, 422)
            self.assertEqual(response.json()['effect_status'], 'unknown')
        self.store.admit.assert_not_called()

    def test_invalid_priority_is_rejected_before_decision_admission(self):
        self.bootstrap()
        response = self.client.put(self.prefix + '/tickets/' + str(uuid4()) + '/decision', headers=self.headers,
            json={'expected_version': '0', 'prediction_id': None, 'department': 'engineering', 'priority': 'очень срочно'})
        self.assertEqual(response.status_code, 422)
        self.assertTrue(any(e['field'] == 'priority' for e in response.json()['errors']))
        self.store.admit.assert_not_called()

    def test_oversized_request_reports_current_attempt_only(self):
        response = self.client.post(self.prefix + '/tickets', headers=self.headers, content=b' ' * 32769)
        self.assertEqual(response.status_code, 413)
        self.assertNotIn('command_status', response.json())
        self.assertEqual(response.json()['effect_status'], 'unknown')
        self.store.admit.assert_not_called()

    def test_unknown_workspace_is_not_admitted(self):
        self.bootstrap()
        response = self.client.post('/api/v2/workspaces/unknown/tickets', headers=self.headers, json=self.body)
        self.assertEqual(response.status_code, 404)
        self.store.admit.assert_not_called()

    def test_endava_capability_is_manual_only_even_if_client_is_ready(self):
        self.bootstrap()
        response = self.client.get('/api/v2/workspaces/' + ENDAVA + '/capabilities')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['prediction_ready'])
        self.assertIsNone(response.json()['bundle_id'])
        self.assertTrue(all(not task['trained_labels'] for task in response.json()['tasks']))

    def test_prediction_replay_does_not_call_ml(self):
        self.bootstrap()
        tid, op = str(uuid4()), str(uuid4())
        result = {**inference(), 'id': str(uuid4()), 'created_at': datetime.now(timezone.utc).isoformat()}
        self.store.admit.return_value = {'response': (200, {'operation_id': op, 'prediction': result})}
        response = self.client.post(self.prefix + '/tickets/' + tid + '/predict', headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.ml.predict.assert_not_called()

    def test_ml_failure_is_sent_to_durable_terminalization(self):
        self.bootstrap()
        tid = str(uuid4())
        self.store.admit.return_value = {'input': {**self.body, 'profile_id': POLARIS},
            'deadline': datetime.now(timezone.utc) + timedelta(seconds=2), 'operation_id': str(uuid4())}
        self.ml.predict.side_effect = Problem('MODEL_UNAVAILABLE')
        failure = Problem('MODEL_UNAVAILABLE', command_status='failed', effect_status='not_applied')
        self.store.complete_prediction.return_value = (503, failure.data)
        response = self.client.post(self.prefix + '/tickets/' + tid + '/predict', headers=self.headers)
        self.assertEqual(response.status_code, 503)
        self.assertIsNone(self.store.complete_prediction.call_args.args[-2])
        self.assertEqual(self.store.complete_prediction.call_args.args[-1].data['code'], 'MODEL_UNAVAILABLE')


class InternalMLTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.flag = Path(self.temp.name) / 'offline.flag'
        self.enterContext(patch('services.ml.OFFLINE', self.flag))
        self.runtime = Mock()
        self.runtime.predict.return_value = {'department': 'engineering', 'priority': 'high', 'model_version': VERSION,
                                            'scores': {'department': .75, 'priority': None}}
        self.client = self.enterContext(TestClient(create_ml_app(lambda package: self.runtime)))
        self.body = {'profile_id': POLARIS, 'subject': 'Synthetic', 'text': 'Example'}
        self.headers = {'X-Deadline-At': (datetime.now(timezone.utc) + timedelta(seconds=10)).isoformat()}

    def test_selected_native_scores_match_internal_contract(self):
        response = self.client.post('/internal/v2/predict', json=self.body, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        validate('InferenceResult', response.json(), 'internal')
        self.assertIsNone(response.json()['priority_confidence'])

    def test_missing_or_expired_deadline_does_not_infer(self):
        self.assertEqual(self.client.post('/internal/v2/predict', json=self.body).status_code, 422)
        response = self.client.post('/internal/v2/predict', json=self.body,
            headers={'X-Deadline-At': (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()['code'], 'MODEL_TIMEOUT')
        self.assertNotIn('command_status', response.json())
        self.runtime.predict.assert_not_called()

    def test_offline_and_endava_never_infer(self):
        self.flag.touch()
        self.assertEqual(self.client.post('/internal/v2/predict', json=self.body, headers=self.headers).status_code, 503)
        self.flag.unlink()
        response = self.client.post('/internal/v2/predict', json={**self.body, 'profile_id': ENDAVA}, headers=self.headers)
        self.assertEqual(response.status_code, 503)
        self.runtime.predict.assert_not_called()


class ProtocolTests(unittest.TestCase):
    def test_unicode_scalar_whitespace_and_unknown_fields(self):
        for value in ('\ufeff', '\x00', '\ud800'):
            with self.assertRaises(Problem): ticket_text({'subject': value, 'text': 'example'})
        with self.assertRaises(Problem): ticket_text({'subject': 'example', 'text': 'example', 'id': str(uuid4())})

    def test_endava_type_one_requires_null_urgency_and_keeps_native_category(self):
        body = {'expected_version': '0', 'prediction_id': None, 'category': '0', 'ticket_type': '1', 'urgency': None}
        validate('EndavaDecisionInput', body)
        with self.assertRaises(Problem): validate('EndavaDecisionInput', {**body, 'urgency': '0'})
        with self.assertRaises(Problem): validate('EndavaDecisionInput', {**body, 'expected_version': 0})

    def test_chunked_body_limit_does_not_depend_on_content_length(self):
        messages = iter([{'type': 'http.request', 'body': b'a' * 20000, 'more_body': True},
                         {'type': 'http.request', 'body': b'b' * 20000, 'more_body': False}])
        sent, calls = [], []
        async def receive(): return next(messages)
        async def send(message): sent.append(message)
        async def downstream(scope, receive, send): calls.append(True)
        asyncio.run(BodyLimit(downstream)({'type': 'http', 'method': 'POST', 'headers': []}, receive, send))
        self.assertEqual(sent[0]['status'], 413)
        self.assertFalse(calls)


class MLClientTests(unittest.TestCase):
    def client(self, handler):
        client = MLClient({})
        client.client.close()
        client.client = httpx.Client(transport=httpx.MockTransport(handler), base_url='http://127.0.0.1:8001')
        self.addCleanup(client.close)
        return client

    def test_foreign_bundle_and_margin_as_confidence_are_rejected(self):
        for changes in ({'bundle_id': 'foreign'}, {'priority_confidence': .8}):
            client = self.client(lambda request: httpx.Response(200, json={**inference(), **changes}))
            with self.assertRaises(Problem):
                client.predict({'profile_id': POLARIS, 'subject': 'example', 'text': 'example'},
                               datetime.now(timezone.utc) + timedelta(seconds=2))

    def test_timeout_is_not_retried(self):
        calls = []
        def handler(request):
            calls.append(request)
            raise httpx.ReadTimeout('synthetic')
        client = self.client(handler)
        with self.assertRaises(Problem) as error:
            client.predict({'profile_id': POLARIS, 'subject': 'example', 'text': 'example'},
                           datetime.now(timezone.utc) + timedelta(seconds=2))
        self.assertEqual(error.exception.data['code'], 'MODEL_TIMEOUT')
        self.assertEqual(len(calls), 1)


class RuntimeBoundaryTests(unittest.TestCase):
    def test_wrong_training_dependency_is_rejected(self):
        manifest = {'supported_runtime': {'os': runtime.platform.system(), 'machine': runtime.platform.machine(),
            'implementation': runtime.platform.python_implementation(), 'python': runtime.platform.python_version(),
            'bits': runtime.struct.calcsize('P') * 8}}
        files = {'environment/training-environment.json': json.dumps({'scikit-learn': 'expected'}).encode()}
        with patch.object(runtime.importlib.metadata, 'version', return_value='different'):
            with self.assertRaisesRegex(ValueError, 'Training dependency mismatch'):
                runtime.check_environment(manifest, files)

    def test_corrupt_manifest_is_rejected_before_any_loader(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'manifest.json').write_text('{}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Fingerprint mismatch'):
                runtime.inspect(Path(folder))

    def test_model_input_is_two_columns_and_svc_probability_is_never_called(self):
        import pandas as pd
        class Department:
            def predict(self, frame):
                self.frame = frame.copy()
                return ['engineering']
            def predict_proba(self, frame):
                return [[.8, .05, .05, .05, .05]]
        class Priority:
            def predict(self, frame):
                return ['high']
            def predict_proba(self, frame):
                raise AssertionError('SVC probability must not be requested')
        instance = runtime.ModelRuntime.__new__(runtime.ModelRuntime)
        instance.pd, instance.lock = pd, runtime.threading.Lock()
        instance.metadata = {'model_version': 'synthetic', 'native_score_types': {
            'department': 'raw_probability_not_calibrated', 'priority': 'raw_margin_confidence_null'}}
        instance.models = {'department': Department(), 'priority': Priority()}
        item = {'subject': '  Synthetic  ', 'text': ' Example ', 'id': 1}
        result = instance.predict(item)
        self.assertEqual(instance.models['department'].frame.to_dict('records'),
                         [{k: item[k] for k in ('subject', 'text')}])
        self.assertIsNone(result['scores']['priority'])
        self.assertEqual(result['scores']['department'], .8)



class ClosureEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = self.enterContext(tempfile.TemporaryDirectory())
        self.home = Path(self.temp)
        self.enterContext(patch.object(management, 'HOME', self.home))
        self.enterContext(patch.object(management, 'source_fingerprints', return_value={'synthetic_source.py': 'a' * 64}))
        self.enterContext(patch.object(management.subprocess, 'run', return_value=Mock(returncode=0, stdout='synthetic-commit\n')))

    def direct(self):
        return {'department': 'engineering', 'priority': 'high', 'model_version': VERSION,
            'scores': {'department': .75, 'priority': None}, 'score_type': 'raw_class_probability',
            'native_score_types': {'department': 'raw_probability_not_calibrated', 'priority': 'raw_margin_confidence_null'}}

    def card(self):
        prediction = {**inference(), 'id': str(uuid4()), 'created_at': '2026-12-02T00:00:00+00:00'}
        decision = {'id': str(uuid4()), 'profile_id': POLARIS, 'department': 'engineering', 'priority': 'low',
            'prediction_id': prediction['id'], 'operator_id': str(uuid4()), 'revision': '1',
            'created_at': '2026-12-02T00:01:00+00:00'}
        return {'ticket': {'id': str(uuid4()), 'profile_id': POLARIS, 'subject': '  Saved synthetic subject  ',
                'text': ' Saved synthetic text ', 'created_at': '2026-12-02T00:00:00+00:00'},
            'latest_operation': None, 'latest_prediction': prediction, 'current_decision': decision,
            'decision_basis_prediction': prediction, 'decision_version': '1'}

    def report(self):
        normal = self.card()
        before = self.card()
        before['latest_prediction'] = before['decision_basis_prediction'] = None
        before['current_decision']['prediction_id'] = None
        after = copy.deepcopy(before)
        after['latest_prediction'] = self.card()['latest_prediction']
        failure = copy.deepcopy(before)
        failure['current_decision'] = None
        failure['decision_version'] = '0'
        required = ['blank text rejected with field explanation', 'unknown valid ticket ID returns 404',
            'unknown priority rejected with 422', 'invalid decision preserves previous decision and prediction',
            '503 leaves stored text and no prediction or decision', 'full manual decision survives recovery',
            'restored prediction is persisted', 'API/direct labels and version parity']
        return {'format': management.EVIDENCE_FORMAT, 'stage': '10.integration-smoke', 'status': 'passed',
            'recorded_at': '2026-12-02T00:03:00+00:00', 'git_commit': 'synthetic-commit',
            'source_sha256': management.source_fingerprints(), 'new_fits': 0, 'new_feature_fits': 0,
            'calibration_fits': 0, 'validation_read': False, 'final_test_read': False,
            'check_results': [{'check': name, 'expected': True, 'actual': True} for name in required],
            'cases': {'normal': {'after_decision': normal, 'after_invalid_decision': copy.deepcopy(normal),
                'direct_input_source': 'stored_ticket_GET', 'invalid_decision_status': 422,
                'comparisons': management.prediction_parity(normal['latest_prediction'], self.direct())},
                'manual': {'failure_status': 503, 'after_503': failure, 'before_recovery': before, 'after_recovery': after}}}

    def test_parity_rejects_foreign_version_label_confidence_and_nonfinite_scores(self):
        for change in ({'model_version': 'foreign'}, {'priority': 'low'}, {'priority_confidence': .8},
                       {'department_confidence': float('nan')}, {'bundle_id': 'foreign'}):
            with self.subTest(change=change):
                with self.assertRaises(ValueError):
                    management.prediction_parity({**inference(), **change}, self.direct())

    def test_recovery_requires_all_manual_fields_and_time_to_match(self):
        before = self.card()['current_decision']
        self.assertTrue(management.unchanged_decision(before, copy.deepcopy(before)))
        for field in ('department', 'priority', 'operator_id', 'created_at', 'revision', 'prediction_id', 'id'):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    management.unchanged_decision(before, {**before, field: 'changed'})

    def compare_with_mock_api(self, card):
        calls = []
        client_type = httpx.Client
        def handler(request):
            calls.append((request.method, request.url.path))
            return httpx.Response(200, json={} if request.url.path == '/api/v1/session' else card)
        def client_factory(*args, **kwargs):
            return client_type(*args, **kwargs, transport=httpx.MockTransport(handler))
        self.enterContext(patch('httpx.Client', side_effect=client_factory))
        self.enterContext(patch.object(management, 'authenticated', side_effect=lambda client: client.get('/api/v1/session').json()))
        direct = self.enterContext(patch.object(management, 'direct_prediction', return_value=self.direct()))
        return calls, direct

    def test_existing_ticket_comparison_reads_saved_input_and_never_mutates_api(self):
        card = self.card()
        calls, direct = self.compare_with_mock_api(card)
        result = management.compare_ticket(card['ticket']['id'])
        self.assertEqual(result['status'], 'passed')
        self.assertEqual([method for method, _ in calls], ['GET', 'GET'])
        direct.assert_called_once_with({'subject': card['ticket']['subject'], 'text': card['ticket']['text']})
        report = json.loads(Path(result['report']).read_text(encoding='utf-8'))
        self.assertTrue(report['stored_input_used'])
        self.assertEqual(report['ticket_snapshot'], card)
        self.assertEqual(report['new_fits'], 0)

    def test_missing_prediction_never_starts_direct_inference_or_auto_requests_prediction(self):
        card = self.card()
        card['latest_prediction'] = None
        card['current_decision'] = card['decision_basis_prediction'] = None
        card['decision_version'] = '0'
        calls, direct = self.compare_with_mock_api(card)
        with self.assertRaisesRegex(ValueError, 'no prediction'):
            management.compare_ticket(card['ticket']['id'])
        direct.assert_not_called()
        self.assertEqual([method for method, _ in calls], ['GET', 'GET'])

    def test_legacy_or_incomplete_evidence_cannot_be_promoted(self):
        for mutation in ({'format': 'historical'}, {'check_results': []}, {'validation_read': True}, {'new_fits': 1}):
            with self.subTest(mutation=mutation):
                with self.assertRaises(ValueError):
                    management.validate_submission({**self.report(), **mutation})

    def test_export_validation_rejects_changed_recovery_timestamp(self):
        report = self.report()
        report['cases']['manual']['after_recovery']['current_decision']['created_at'] = '2026-12-02T00:02:00+00:00'
        with self.assertRaisesRegex(ValueError, 'decision changed'):
            management.validate_submission(report)

    def test_summary_escapes_runtime_text_and_keeps_reviews_pending(self):
        report = self.report()
        report['cases']['normal']['after_decision']['ticket']['subject'] = '<script>synthetic</script>'
        rendered = management.submission_html(report)
        self.assertNotIn('<script>', rendered)
        self.assertIn('&lt;script&gt;', rendered)
        self.assertIn('не подтверждены', rendered)

    def test_export_contains_only_evidence_and_hashes_without_model_or_settings_files(self):
        path = self.home / 'smoke-synthetic.json'
        path.write_text(json.dumps(self.report()), encoding='utf-8')
        settings = self.home / 'settings.json'
        settings.write_text('{"database_url":"synthetic-secret"}', encoding='utf-8')
        result = management.submission(path)
        with management.ZipFile(result['zip']) as z:
            self.assertEqual(set(z.namelist()), {'summary.html', 'README.txt', 'evidence/smoke.json', 'manifest.json'})
            manifest = json.loads(z.read('manifest.json'))
            for member, item in manifest['files'].items():
                self.assertEqual(management.hashlib.sha256(z.read(member)).hexdigest(), item['sha256'])
            self.assertNotIn(b'synthetic-secret', b''.join(z.read(name) for name in z.namelist()))
            self.assertEqual(manifest['independent_review'], 'not_run')

    def test_export_rejects_sources_changed_after_execution(self):
        report = self.report()
        report['source_sha256'] = {'synthetic_source.py': 'changed'}
        path = self.home / 'smoke-stale.json'
        path.write_text(json.dumps(report), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'sources changed'):
            management.submission(path)


if __name__ == '__main__':
    unittest.main()
