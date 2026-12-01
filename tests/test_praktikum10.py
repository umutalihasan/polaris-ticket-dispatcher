"""Synthetic HTTP/contract checks. No PostgreSQL connection, real models or datasets."""
import asyncio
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
from services.core import create_app, MLClient, VERSION
from services.ml import create_app as create_ml_app
from services.protocol import BodyLimit, POLARIS, ENDAVA, Problem, ticket_text, validate


def inference():
    return {'profile_id': POLARIS, 'bundle_id': 'polaris-p09-0.1.0-prep.2',
        'taxonomy_version': '1.0.0', 'score_type': 'raw_class_probability',
        'task_model_versions': {'department': VERSION, 'priority': VERSION}, 'model_version': VERSION,
        'department': 'engineering', 'priority': 'high', 'department_confidence': .75, 'priority_confidence': None}


class CoreHTTPTests(unittest.TestCase):
    def setUp(self):
        self.store = Mock()
        self.principal, self.epoch = str(uuid4()), str(uuid4())
        self.store.epoch.return_value = self.epoch
        self.store.recover_expired.return_value = 0
        actor = {'principal_id': self.principal, 'csrf_token': 'synthetic-csrf'}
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
        for body in ({**self.body, 'subject': '\ufeff'}, {**self.body, 'profile_id': ENDAVA},
                     {**self.body, 'text': 'x' * 2049}):
            response = self.client.post(self.prefix + '/tickets', headers=self.headers, json=body)
            self.assertEqual(response.status_code, 422)
            self.assertEqual(response.json()['effect_status'], 'unknown')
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



if __name__ == '__main__':
    unittest.main()
