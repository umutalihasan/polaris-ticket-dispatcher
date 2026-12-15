"""Synthetic access boundaries only: no PostgreSQL, models, inference or training."""
import hashlib
import json
import tempfile
import unittest
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock, patch
from uuid import uuid4

from argon2.exceptions import VerifyMismatchError
from fastapi.testclient import TestClient

from services import access
from services.core import create_app
from services.protocol import ENDAVA, POLARIS, ROOT, Problem
from services.store import PostgresStore


class AccessHTTPTests(unittest.TestCase):
    def setUp(self):
        self.actor = {'principal_id': str(uuid4()), 'role': 'operator', 'username': 'synthetic',
                      'display_name': 'Тестовый оператор', 'csrf_token': 'synthetic-csrf'}
        self.store = Mock()
        self.store.epoch.return_value = str(uuid4())
        self.store.recover_expired.return_value = 0
        self.tokens = {'synthetic-token': self.actor}
        def session(token=None, create=False):
            if token not in self.tokens:
                raise Problem('AUTHENTICATION_REQUIRED')
            return self.tokens[token], token
        self.store.session.side_effect = session
        self.store.logout.side_effect = lambda token: self.tokens.pop(token, None)
        self.ml = Mock()
        self.ml.ready.return_value = True
        self.client = self.enterContext(TestClient(create_app({'fingerprint_key': 'ab' * 32},
            lambda settings: self.store, lambda settings: self.ml, testing=True)))
        self.prefix = '/api/v2/workspaces/' + POLARIS
        self.headers = {'X-CSRF-Token': self.actor['csrf_token'], 'X-Recovery-Epoch': self.store.epoch.return_value,
                        'Idempotency-Key': str(uuid4())}

    def signed_in(self, role='operator'):
        self.actor['role'] = role
        self.client.cookies.set('polaris_session', 'synthetic-token')

    def test_bootstrap_never_creates_an_anonymous_session(self):
        response = self.client.get('/api/v1/session')
        self.assertEqual(response.status_code, 401)
        self.assertNotIn('polaris_session', response.cookies)
        self.store.session.assert_called_once_with(None)

    def test_me_does_not_expose_passwords_or_hashes(self):
        self.signed_in()
        self.actor['password_hash'] = 'not-for-clients'
        result = self.client.get('/api/v2/auth/me')
        self.assertEqual(result.status_code, 200)
        self.assertEqual(set(result.json()['user']), {'id', 'username', 'display_name', 'role'})
        self.assertNotIn('not-for-clients', result.text)

    def test_manager_write_boundaries_are_checked_before_admission(self):
        self.signed_in('manager')
        for path in ('/tickets', '/tickets/' + str(uuid4()) + '/predict'):
            response = self.client.post(self.prefix + path, headers=self.headers, json={})
            self.assertEqual(response.status_code, 403)
        self.store.admit.assert_not_called()
        self.ml.predict.assert_not_called()

    def test_manager_can_save_under_own_identity_with_version_and_basis(self):
        self.signed_in('manager')
        tid = str(uuid4())
        decision = {'id': str(uuid4()), 'profile_id': POLARIS, 'operator_id': self.actor['principal_id'],
            'prediction_id': None, 'revision': '2', 'created_at': datetime.now(timezone.utc).isoformat(),
            'department': 'engineering', 'priority': 'high'}
        self.store.admit.return_value = {'response': (201, {'decision': decision, 'decision_version': '2'})}
        body = {'expected_version': '1', 'prediction_id': None, 'department': 'engineering', 'priority': 'high'}
        response = self.client.put(self.prefix + '/tickets/' + tid + '/decision', headers=self.headers, json=body)
        self.assertEqual(response.status_code, 201)
        args = self.store.admit.call_args.args
        self.assertEqual(args[0], self.actor['principal_id'])
        self.assertEqual(args[4:], ('save_decision', tid, body))

    def test_manager_capabilities_match_backend_permissions(self):
        self.signed_in('manager')
        result = self.client.get(self.prefix + '/capabilities').json()
        self.assertFalse(result['can_create'])
        self.assertTrue(result['can_decide'])

    def test_demo_manager_can_request_predictions_for_both_profiles(self):
        from services.demo import DemoEndava

        self.actor['role'] = 'manager'
        client = self.enterContext(TestClient(create_app({'fingerprint_key': 'ab' * 32},
            lambda settings: self.store, lambda settings: self.ml, testing=True, demo_accounts={})))
        client.cookies.set('polaris_demo_session', 'synthetic-token')
        capabilities = client.get('/api/v2/auth/me').raise_for_status().json()['session']['capabilities']
        self.assertTrue(capabilities['request_prediction'])
        self.assertFalse(capabilities['create_ticket'])

        tid = str(uuid4())
        self.store.admit.return_value = {'response': (200, {'operation_id': str(uuid4()), 'prediction': {
            'id': str(uuid4()), 'profile_id': POLARIS, 'bundle_id': 'polaris-p09-0.1.0-prep.2',
            'taxonomy_version': '1.0.0', 'score_type': 'raw_class_probability',
            'task_model_versions': {'department': 'synthetic', 'priority': 'synthetic'}, 'model_version': 'synthetic',
            'department': 'engineering', 'priority': 'medium', 'department_confidence': .8,
            'priority_confidence': None, 'created_at': datetime.now(timezone.utc).isoformat()}})}
        polaris_path = f'{self.prefix}/tickets/{tid}/predict'
        self.assertEqual(client.post(polaris_path, headers=self.headers).status_code, 200)
        self.assertEqual(self.store.admit.call_args.args[0], self.actor['principal_id'])

        self.store.detail.return_value = {'ticket': {'subject': 'Outage', 'text': 'Service is unavailable'}}
        endava_path = f'/api/v2/demo/endava/tickets/{tid}/suggestion'
        with patch.object(DemoEndava, 'suggest', return_value={'category': '4', 'ticket_type': '0', 'urgency': '1'}) as suggest:
            self.assertEqual(client.get(endava_path).raise_for_status().json()['urgency'], '1')
            self.store.detail.assert_called_once_with(ENDAVA, tid)
            suggest.assert_called_once_with('Outage', 'Service is unavailable')
            self.actor['role'] = 'customer'
            self.assertEqual(client.get(endava_path).status_code, 403)
            self.assertEqual(client.post(polaris_path, headers=self.headers).status_code, 403)
            self.store.admit.assert_called_once()
            suggest.assert_called_once()

    def test_portfolio_gateway_requires_the_bound_peer_host_and_key(self):
        origin = 'https://polaris.umutyagcioglu.com'
        gateway = {'origin': origin, 'peer': '10.0.2.2', 'key': 'a' * 64}
        app = create_app({'fingerprint_key': 'ab' * 32}, lambda settings: self.store, lambda settings: self.ml,
                         testing=True, demo_accounts={}, demo_gateway=gateway, demo_endava_factory=Mock)
        with TestClient(app, base_url=origin, client=('10.0.2.2', 16000)) as client:
            path = '/api/v2/auth/challenge'
            self.assertEqual(client.get(path).status_code, 403)
            headers = {'X-Polaris-Demo-Gateway': gateway['key']}
            self.assertEqual(client.get(path, headers={**headers, 'Host': 'umutyagcioglu.com'}).status_code, 403)
            self.assertEqual(client.get(path, headers={**headers, 'Origin': 'https://files.umutyagcioglu.com'}).status_code, 403)
            response = client.get(path, headers=headers)
            self.assertEqual(response.status_code, 200)
            self.assertIn('Secure', response.headers['set-cookie'])
        with TestClient(app, base_url=origin, client=('127.0.0.1', 16000)) as client:
            self.assertEqual(client.get(path, headers=headers).status_code, 403)

    def test_anonymous_overview_never_queries_business_data(self):
        with patch.object(access, 'overview') as overview:
            self.assertEqual(self.client.get('/api/v2/operations/overview').status_code, 401)
        overview.assert_not_called()

    def test_login_requires_valid_challenge_before_password_verification(self):
        with patch.object(access, 'login') as login:
            self.assertEqual(self.client.post('/api/v2/auth/login', json={
                'username': 'operator', 'password': 'synthetic-password'}).status_code, 403)
        login.assert_not_called()

    def test_successful_login_uses_http_only_cookie_and_consumes_challenge(self):
        challenge = self.client.get('/api/v2/auth/challenge').json()['csrf_token']
        with patch.object(access, 'login', return_value=(self.actor, 'rotated-token')):
            response = self.client.post('/api/v2/auth/login', headers={'X-CSRF-Token': challenge},
                json={'username': 'synthetic', 'password': 'synthetic-password'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.cookies.get('polaris_session'), 'rotated-token')
        self.assertIsNone(self.client.cookies.get('polaris_login'))
        self.assertIn('HttpOnly', response.headers.get_list('set-cookie')[0])
        self.assertIn('SameSite=strict', response.headers.get_list('set-cookie')[0])
        self.assertNotIn('synthetic-password', response.text)

    def test_foreign_origin_cannot_log_in(self):
        with patch.object(access, 'login') as login:
            result = self.client.post('/api/v2/auth/login', headers={'Origin': 'https://example.org'}, json={})
        self.assertEqual(result.status_code, 403)
        login.assert_not_called()

    def test_logout_revokes_session_and_requires_csrf(self):
        self.signed_in()
        self.assertEqual(self.client.post('/api/v1/session/logout').status_code, 403)
        self.assertIn('synthetic-token', self.tokens)
        self.assertEqual(self.client.post('/api/v1/session/logout', headers=self.headers).status_code, 204)
        self.assertEqual(self.client.get('/api/v2/auth/me').status_code, 401)

    def test_openapi_preserves_business_contract_and_includes_access(self):
        spec = self.client.get('/openapi.json').json()
        self.assertIn('/auth/login', spec['paths'])
        self.assertIn('Session', spec['components']['schemas'])
        self.assertTrue(spec['paths']['/auth/login']['post']['requestBody']['required'])
        self.assertEqual(spec['paths']['/auth/login']['post']['security'], [])


class CredentialTests(unittest.TestCase):
    def setUp(self):
        self.row = {'id': str(uuid4()), 'username': 'operator', 'display_name': 'Оператор', 'role': 'operator',
                    'active': True, 'auth_version': 1, 'password_hash': 'synthetic-hash'}
        self.db = Mock()
        self.statements = []
        def execute(sql, params=()):
            self.statements.append((sql, params))
            result = Mock()
            result.fetchone.return_value = {'attempts': 1} if 'RETURNING attempts' in sql else self.row
            return result
        self.db.execute.side_effect = execute
        self.store = Mock()
        @contextmanager
        def transaction():
            yield self.db
        self.store.transaction.side_effect = transaction

    def test_success_rotates_session_and_only_persists_token_digest(self):
        with patch.object(access, 'PASSWORDS') as passwords:
            passwords.verify.return_value = True
            actor, token = access.login(self.store, 'OPERATOR', 'synthetic password', 'old-token')
        self.assertEqual(actor['principal_id'], self.row['id'])
        insertion = next(params for sql, params in self.statements if 'INSERT INTO runtime_sessions' in sql)
        self.assertEqual(insertion[0], hashlib.sha256(token.encode()).digest())
        self.assertNotIn(token, insertion)
        self.assertTrue(any('revoked_at' in sql for sql, _ in self.statements))
        self.assertFalse(any('synthetic password' in str(params) for _, params in self.statements))

    def test_wrong_password_cannot_create_session(self):
        with patch.object(access, 'PASSWORDS') as passwords:
            passwords.verify.side_effect = VerifyMismatchError('synthetic mismatch')
            with self.assertRaises(Problem) as caught:
                access.login(self.store, 'operator', 'wrong')
        self.assertEqual(caught.exception.data['code'], 'AUTHENTICATION_REQUIRED')
        self.assertFalse(any('INSERT INTO runtime_sessions' in sql for sql, _ in self.statements))

    def test_disabled_account_cannot_create_session(self):
        self.row['active'] = False
        with patch.object(access, 'PASSWORDS') as passwords:
            passwords.verify.return_value = True
            with self.assertRaises(Problem):
                access.login(self.store, 'operator', 'synthetic')
        self.assertFalse(any('INSERT INTO runtime_sessions' in sql for sql, _ in self.statements))

    def test_rate_limit_precedes_password_work(self):
        self.db.execute.return_value.fetchone.return_value = {'attempts': 21}
        self.db.execute.side_effect = None
        with patch.object(access, 'PASSWORDS') as passwords:
            with self.assertRaises(Problem) as caught:
                access.login(self.store, 'operator', 'synthetic')
        self.assertEqual(caught.exception.data['code'], 'RATE_LIMITED')
        passwords.verify.assert_not_called()

    def test_unknown_account_still_checks_dummy_hash(self):
        self.row = None
        with patch.object(access, 'PASSWORDS') as passwords:
            passwords.verify.side_effect = VerifyMismatchError('synthetic mismatch')
            with self.assertRaises(Problem):
                access.login(self.store, 'unknown', 'synthetic')
        passwords.verify.assert_called_once_with(access.DUMMY_HASH, 'synthetic')

    def test_challenge_tampering_and_expiration_are_rejected(self):
        nonce, cookie = access.challenge('ab' * 32)
        access.verify_challenge('ab' * 32, cookie, nonce)
        for bad_cookie, bad_nonce in ((cookie + 'x', nonce), (cookie, 'wrong'), (None, nonce)):
            with self.assertRaises(Problem):
                access.verify_challenge('ab' * 32, bad_cookie, bad_nonce)
        with patch.object(access.time, 'time', return_value=10**12):
            with self.assertRaises(Problem):
                access.verify_challenge('ab' * 32, cookie, nonce)

    def test_real_argon2_hash_is_salted_and_verifies(self):
        first = access.PASSWORDS.hash('synthetic password for test')
        second = access.PASSWORDS.hash('synthetic password for test')
        self.assertNotEqual(first, second)
        self.assertTrue(first.startswith('$argon2id$'))
        self.assertTrue(access.PASSWORDS.verify(first, 'synthetic password for test'))

    def test_old_or_revoked_session_never_creates_an_account(self):
        store = PostgresStore({'fingerprint_key': 'ab' * 32})
        self.db.execute.side_effect = None
        self.db.execute.return_value.fetchone.return_value = None
        store.transaction = self.store.transaction
        with self.assertRaises(Problem):
            store.session('legacy-token', create=True)
        sql = self.db.execute.call_args.args[0]
        self.assertIn('u.auth_version=s.auth_version', sql)
        self.assertIn('s.revoked_at IS NULL', sql)
        self.assertIn('u.active', sql)
        self.assertIn('s.expires_at>clock_timestamp()', sql)


class AccountMigrationTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.users, self.statements = {}, []
        schema = (ROOT / 'docs/08-api-storage-ui/dual-profile/database/schema-v2.sql').read_text(encoding='utf-8-sig')
        self.marker = {'canonical_sha256': hashlib.sha256(schema.replace('\r\n', '\n').encode()).hexdigest()}
        def execute(sql, params=()):
            self.statements.append((sql, params))
            result = Mock()
            row = None
            if 'SELECT canonical_sha256' in sql:
                row = self.marker
            elif 'SELECT id,role' in sql:
                row = self.users.get(params[0])
            elif 'INSERT INTO runtime_users' in sql:
                self.users[params[1]] = {'id': params[0], 'role': params[3]}
            result.fetchone.return_value = row
            return result
        connect = self.enterContext(patch('psycopg.connect'))
        connect.return_value.__enter__.return_value.execute.side_effect = execute
        self.passwords = self.enterContext(patch.object(access, 'PASSWORDS'))
        self.passwords.hash.return_value = 'synthetic-argon2-hash'

    def test_repeat_setup_keeps_passwords_ids_and_all_business_history(self):
        first = access.initialize_accounts(self.home, {'database_url': 'synthetic'})
        content = (self.home / 'accounts.json').read_bytes()
        inserts = sum('INSERT INTO runtime_users' in sql for sql, _ in self.statements)
        access.initialize_accounts(self.home, {'database_url': 'synthetic'})
        self.assertEqual((self.home / 'accounts.json').read_bytes(), content)
        self.assertEqual(sum('INSERT INTO runtime_users' in sql for sql, _ in self.statements), inserts)
        self.assertEqual(set(self.users), {'operator', 'manager', 'customer'})
        self.assertTrue(all(not any(word in sql for word in ('UPDATE tickets', 'UPDATE predictions',
            'UPDATE decisions', 'UPDATE commands', 'DELETE FROM tickets', 'UPDATE recovery_state')) for sql, _ in self.statements))
        self.assertTrue(any('auth_version IS NULL' in sql for sql, _ in self.statements))
        self.assertFalse(first['passwords_printed'])
        for account in json.loads(content)['accounts']:
            self.assertNotIn(account['password'], repr(self.statements))

    def test_foreign_schema_is_rejected_before_database_mutations(self):
        self.marker = {'canonical_sha256': 'foreign'}
        with self.assertRaisesRegex(ValueError, 'fingerprint mismatch'):
            access.initialize_accounts(self.home, {'database_url': 'synthetic'})
        self.assertFalse(any('CREATE TABLE' in sql or 'ALTER TABLE' in sql or 'INSERT INTO' in sql
                             for sql, _ in self.statements))

    def test_conflicting_account_is_never_overwritten(self):
        self.users['operator'] = {'id': str(uuid4()), 'role': 'operator'}
        with self.assertRaisesRegex(ValueError, 'no overwrite'):
            access.initialize_accounts(self.home, {'database_url': 'synthetic'})
        self.assertFalse(any('UPDATE runtime_users' in sql for sql, _ in self.statements))

    def test_customer_upgrade_preserves_existing_credentials_and_ids(self):
        accounts = [{'id': str(uuid4()), 'username': role, 'display_name': role, 'role': role,
                     'password': 'synthetic-password-for-' + role} for role in ('operator', 'manager')]
        (self.home / 'accounts.json').write_text(json.dumps({'format': 'polaris-local-accounts/1',
            'created_at': 'synthetic', 'accounts': accounts}), encoding='utf-8')
        self.users.update({a['username']: {'id': a['id'], 'role': a['role']} for a in accounts})
        access.initialize_accounts(self.home, {'database_url': 'synthetic'})
        upgraded = json.loads((self.home / 'accounts.json').read_text(encoding='utf-8'))
        self.assertEqual(upgraded['accounts'][:2], accounts)
        self.assertEqual(upgraded['accounts'][2]['role'], 'customer')
        self.assertEqual(len({a['id'] for a in upgraded['accounts']}), 3)


if __name__ == '__main__':
    unittest.main()
