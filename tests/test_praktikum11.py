"""Opt-in HTTP contract tests against a disposable local PostgreSQL database."""

import json
import os
import secrets
import unittest
from getpass import getpass
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from uuid import UUID, uuid4

import psycopg
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

from services.access import initialize_accounts
from services.core import create_app
from services.management import init_db
from services.protocol import POLARIS


@unittest.skipUnless(os.environ.get('POLARIS_P11_DB_TEST') == '1',
                     'Set POLARIS_P11_DB_TEST=1 to run the isolated PostgreSQL suite')
class TicketInputContractTests(unittest.TestCase):
    prefix = f'/api/v2/workspaces/{POLARIS}/tickets'
    valid_input = {'subject': 'Account access', 'text': 'The sign-in link has expired.'}

    @classmethod
    def setUpClass(cls):
        user = os.environ.get('PGUSER', 'postgres')
        port = os.environ.get('PGPORT', '5432')
        password = os.environ.get('PGPASSWORD')
        if password is None:
            password = getpass(f'Local PostgreSQL password for {user}: ')

        maintenance_dsn = make_conninfo(host='127.0.0.1', hostaddr='127.0.0.1', port=port,
            dbname='postgres', user=user, password=password, connect_timeout=5)
        maintenance = cls.enterClassContext(psycopg.connect(maintenance_dsn, autocommit=True))
        database = 'polaris_p11_' + uuid4().hex
        identifier = sql.Identifier(database)
        maintenance.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0 ENCODING 'UTF8'").format(identifier))
        # Register cleanup only after creation succeeds. TestClient closes first (LIFO).
        cls.addClassCleanup(maintenance.execute, sql.SQL('DROP DATABASE {}').format(identifier))
        cls.database_url = make_conninfo(maintenance_dsn, dbname=database)
        init_db(database_url=cls.database_url)

        settings = {'database_url': cls.database_url, 'identity_adapter': 'local-password-roles',
                    'fingerprint_key': secrets.token_hex(32)}
        with TemporaryDirectory(prefix='polaris-p11-') as directory:
            credentials_file = initialize_accounts(Path(directory), settings)['credentials_file']
            accounts = json.loads(Path(credentials_file).read_text(encoding='utf-8'))['accounts']
            operator = next(account for account in accounts if account['role'] == 'operator')

        cls.ml = Mock(spec_set=['ready', 'predict', 'close'])
        cls.ml.ready.side_effect = AssertionError('These checks must not check ML readiness')
        cls.ml.predict.side_effect = AssertionError('These checks must not invoke ML')
        app = create_app(settings=settings, ml_factory=lambda _: cls.ml)
        cls.client = cls.enterClassContext(TestClient(app, base_url='http://127.0.0.1:8000',
                                                     client=('127.0.0.1', 50000)))
        challenge = cls.client.get('/api/v2/auth/challenge')
        challenge.raise_for_status()
        login = cls.client.post('/api/v2/auth/login', headers={'X-CSRF-Token': challenge.json()['csrf_token']},
                                json={'username': operator['username'], 'password': operator['password']})
        login.raise_for_status()
        session = login.json()['session']
        cls.headers = {'X-CSRF-Token': session['csrf_token'], 'X-Recovery-Epoch': session['recovery_epoch']}

    def ticket_count(self):
        with psycopg.connect(self.database_url) as db:
            return db.execute('SELECT count(*) FROM tickets').fetchone()[0]

    def command_headers(self):
        return {**self.headers, 'Idempotency-Key': str(uuid4())}

    def check_creation(self, payload, status, field=None):
        before = self.ticket_count()
        response = self.client.post(self.prefix, json=payload, headers=self.command_headers())
        after = self.ticket_count()
        self.assertEqual(response.status_code, status, response.text)
        self.assertEqual(after - before, 1 if status == 201 else 0)
        body = response.json()
        if status == 201:
            ticket_id = UUID(body['ticket_id'])
            readback = self.client.get(f'{self.prefix}/{ticket_id}')
            self.assertEqual(readback.status_code, 200, readback.text)
            ticket = readback.json()['ticket']
            self.assertEqual(ticket['id'], str(ticket_id))
            self.assertEqual({key: ticket[key] for key in ('subject', 'text')}, payload)
            detail = 'GET preserved subject and text'
        else:
            self.assertEqual(body['code'], 'VALIDATION_ERROR')
            self.assertIn(field, [error['field'] for error in body['errors']])
            detail = f'field={field}'
        print(f'{self._testMethodName}: HTTP {status}, tickets {before} -> {after}, {detail}', flush=True)

    def test_valid_input_creates_one_ticket(self):
        self.check_creation(self.valid_input, 201)

    def test_outer_spaces_are_preserved(self):
        self.check_creation({'subject': '  Account access  ', 'text': '  The sign-in link has expired.  '}, 201)

    def test_blank_subject_creates_no_ticket(self):
        self.check_creation({**self.valid_input, 'subject': '   '}, 422, 'subject')

    def test_blank_text_creates_no_ticket(self):
        self.check_creation({**self.valid_input, 'text': '   '}, 422, 'text')

    def test_operator_edits_priority_without_changing_prediction(self):
        created = self.client.post(self.prefix, json=self.valid_input, headers=self.command_headers())
        self.assertEqual(created.status_code, 201, created.text)
        path = f"{self.prefix}/{UUID(created.json()['ticket_id'])}"

        version = 'p11-synthetic'
        model_reply = {'profile_id': POLARIS, 'bundle_id': version, 'taxonomy_version': '1.0.0',
                       'score_type': 'raw_class_probability', 'model_version': version,
                       'task_model_versions': {'department': version, 'priority': version},
                       'department': 'engineering', 'priority': 'high',
                       'department_confidence': 0.75, 'priority_confidence': None}
        # Only the model reply is synthetic. Core records the prediction through the regular API.
        with patch.object(self.ml, 'predict', return_value=model_reply) as predict:
            predicted = self.client.post(path + '/predict', headers=self.command_headers())
            predict.assert_called_once()
        self.assertEqual(predicted.status_code, 200, predicted.text)
        original_prediction = predicted.json()['prediction']
        self.assertEqual(original_prediction['priority'], model_reply['priority'])

        before = self.client.get(path)
        self.assertEqual(before.status_code, 200, before.text)
        previous = before.json()
        self.assertEqual(previous['latest_prediction'], original_prediction)
        self.assertIsNone(previous['current_decision'])

        new_priority = 'low'
        saved = self.client.put(path + '/decision', headers=self.command_headers(), json={
            'expected_version': previous['decision_version'],
            'prediction_id': original_prediction['id'],
            'department': original_prediction['department'],
            'priority': new_priority,
        })
        self.assertEqual(saved.status_code, 201, saved.text)

        reread = self.client.get(path)
        self.assertEqual(reread.status_code, 200, reread.text)
        current = reread.json()
        self.assertEqual(current['latest_prediction'], original_prediction)
        self.assertEqual(current['decision_basis_prediction'], original_prediction)
        self.assertEqual(current['current_decision'], saved.json()['decision'])
        self.assertEqual(current['current_decision']['prediction_id'], original_prediction['id'])
        self.assertEqual(current['current_decision']['priority'], new_priority)
        self.assertNotEqual(current['latest_prediction']['priority'], current['current_decision']['priority'])
        print('test_operator_edits_priority: predict HTTP 200, decision HTTP 201, GET HTTP 200, '
              f"prediction={current['latest_prediction']['priority']}, "
              f"decision={current['current_decision']['priority']}", flush=True)
