"""Synthetic ownership, permission and atomic intake checks. No live DB or ML."""
import copy
import unittest
from contextlib import contextmanager
from datetime import datetime, timezone
from unittest.mock import Mock, patch
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import ValidationError

from services import access
from services.core import create_app
from services.protocol import POLARIS, Problem
from services.store import PostgresStore, customer_ticket_dto


class CustomerHTTPTests(unittest.TestCase):
    def setUp(self):
        self.actor = {'principal_id': str(uuid4()), 'role': 'customer', 'username': 'customer',
                      'display_name': 'Клиент', 'csrf_token': 'synthetic-csrf'}
        self.store, self.ml = Mock(), Mock()
        self.store.epoch.return_value = str(uuid4())
        self.store.access_ready.return_value = True
        def session(token=None, create=False):
            if token != 'customer-token':
                raise Problem('AUTHENTICATION_REQUIRED')
            return self.actor, token
        self.store.session.side_effect = session
        self.client = self.enterContext(TestClient(create_app({'fingerprint_key': 'ab' * 32},
            lambda settings: self.store, lambda settings: self.ml, testing=True)))
        self.client.cookies.set('polaris_session', 'customer-token')
        self.headers = {'X-CSRF-Token': self.actor['csrf_token'], 'X-Recovery-Epoch': self.store.epoch.return_value,
                        'Idempotency-Key': str(uuid4())}
        self.body = {'subject': '  Account access  ', 'text': '  Please help restore access.  '}
        self.tid = str(uuid4())
        self.card = {'id': self.tid, **self.body, 'created_at': datetime.now(timezone.utc).isoformat(),
                     'status': 'received', 'routed_at': None}

    def test_anonymous_portal_is_rejected_before_data_access(self):
        self.client.cookies.clear()
        for path in ('/api/v2/customer/tickets', '/api/v2/customer/tickets/' + self.tid):
            self.assertEqual(self.client.get(path).status_code, 401)
        self.store.customer_inbox.assert_not_called()
        self.store.customer_detail.assert_not_called()

    def test_customer_cannot_read_staff_routes_or_operational_data(self):
        for path in ('/api/v2/workspaces', '/api/v2/operations/overview',
            '/api/v2/workspaces/' + POLARIS + '/tickets',
            '/api/v2/workspaces/' + POLARIS + '/tickets/' + self.tid,
            '/api/v2/workspaces/' + POLARIS + '/tickets/' + self.tid + '/intake'):
            self.assertEqual(self.client.get(path).status_code, 403, path)
        self.store.detail.assert_not_called()
        self.store.intake.assert_not_called()
        self.store.inbox.assert_not_called()

    def test_customer_cannot_admit_staff_create_predict_or_decision(self):
        prefix = '/api/v2/workspaces/' + POLARIS + '/tickets'
        for method, path in (('POST', prefix), ('POST', prefix + '/' + self.tid + '/predict'),
                             ('PUT', prefix + '/' + self.tid + '/decision')):
            self.assertEqual(self.client.request(method, path, headers=self.headers, json=self.body).status_code, 403)
        self.store.admit.assert_not_called()
        self.ml.predict.assert_not_called()

    def test_staff_cannot_use_customer_channel_to_impersonate_a_customer(self):
        for role in ('operator', 'manager'):
            self.actor['role'] = role
            self.assertEqual(self.client.post('/api/v2/customer/tickets', headers=self.headers, json=self.body).status_code, 403)
        self.store.admit.assert_not_called()

    def test_customer_creation_derives_owner_from_session_and_never_calls_ml(self):
        self.store.admit.return_value = {'response': (201, {'ticket_id': self.tid, 'profile_id': POLARIS})}
        result = self.client.post('/api/v2/customer/tickets', headers={**self.headers, 'X-Customer-ID': str(uuid4())}, json=self.body)
        self.assertEqual(result.status_code, 201)
        args = self.store.admit.call_args.args
        self.assertEqual(args[0], self.actor['principal_id'])
        self.assertEqual(args[3:], (POLARIS, 'create', None, self.body, True))
        self.ml.predict.assert_not_called()

    def test_customer_cannot_set_owner_profile_priority_or_status(self):
        for extra in ({'customer_id': str(uuid4())}, {'profile_id': 'endava-native-v1'},
                      {'priority': 'critical'}, {'status': 'routed'}):
            result = self.client.post('/api/v2/customer/tickets', headers=self.headers, json={**self.body, **extra})
            self.assertEqual(result.status_code, 422)
        self.store.admit.assert_not_called()

    def test_csrf_epoch_and_idempotency_are_required(self):
        for missing in self.headers:
            response = self.client.post('/api/v2/customer/tickets',
                headers={k: v for k, v in self.headers.items() if k != missing}, json=self.body)
            self.assertIn(response.status_code, (403, 409, 422, 400))
        self.store.admit.assert_not_called()

    def test_detail_lookup_always_receives_authenticated_owner(self):
        self.store.customer_detail.return_value = self.card
        response = self.client.get('/api/v2/customer/tickets/' + self.tid)
        self.assertEqual(response.status_code, 200)
        self.store.customer_detail.assert_called_once_with(self.actor['principal_id'], self.tid)
        self.assertEqual(set(response.json()), {'id', 'subject', 'text', 'created_at', 'status', 'routed_at'})

    def test_foreign_or_missing_ticket_returns_same_not_found(self):
        self.store.customer_detail.side_effect = Problem('TICKET_NOT_FOUND')
        response = self.client.get('/api/v2/customer/tickets/' + self.tid)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()['code'], 'TICKET_NOT_FOUND')

    def test_another_customer_cursor_never_reaches_the_store(self):
        cursor = access.customer_cursor('ab' * 32, str(uuid4()), last={
            'id': str(uuid4()), 'created_at': datetime.now(timezone.utc)})
        response = self.client.get('/api/v2/customer/tickets', params={'cursor': cursor})
        self.assertEqual(response.status_code, 422)
        self.store.customer_inbox.assert_not_called()

    def test_staff_permissions_remain_false_in_customer_session(self):
        response = self.client.get('/api/v2/auth/me')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(any(response.json()['session']['capabilities'].values()))

    def test_customer_receipts_are_scoped_to_owner_and_epoch(self):
        self.store.customer_command.side_effect = Problem('COMMAND_NOT_FOUND')
        response = self.client.get('/api/v2/customer/commands/' + self.headers['Idempotency-Key'], headers=self.headers)
        self.assertEqual(response.status_code, 404)
        self.store.customer_command.assert_called_once_with(self.actor['principal_id'], self.headers['X-Recovery-Epoch'],
            self.headers['Idempotency-Key'])


class CustomerStoreTests(unittest.TestCase):
    def setUp(self):
        self.owner, self.other, self.epoch, self.key = (str(uuid4()) for _ in range(4))
        self.store = PostgresStore({'fingerprint_key': 'ab' * 32})
        self.db = Mock()
        self.statements = []
        @contextmanager
        def transaction():
            yield self.db
        self.store.transaction = transaction

    def test_read_query_excludes_other_customers_and_internal_tickets(self):
        self.db.execute.return_value.fetchone.return_value = None
        with self.assertRaises(Problem):
            self.store.customer_detail(self.owner, self.key)
        sql, params = self.db.execute.call_args.args
        self.assertIn('WHERE i.customer_id=%s AND i.profile_id=%s AND i.ticket_id=%s', sql)
        self.assertEqual(params, (self.owner, POLARIS, self.key))

    def test_list_query_is_owner_filtered_and_bounded(self):
        self.db.execute.return_value.fetchall.return_value = []
        self.assertEqual(self.store.customer_inbox(self.owner), ([], None))
        sql, params = self.db.execute.call_args.args
        self.assertIn('WHERE i.customer_id=%s AND i.profile_id=%s', sql)
        self.assertIn('LIMIT 21', sql)
        self.assertEqual(params, [self.owner, POLARIS])

    def test_public_projection_does_not_leak_internal_fields_or_claim_resolution(self):
        row = {'id': uuid4(), 'subject': 'synthetic', 'text': 'synthetic', 'created_at': datetime.now(timezone.utc),
            'current_decision_id': uuid4(), 'routed_at': datetime.now(timezone.utc), 'operator_id': uuid4(),
            'priority': 'critical', 'department_confidence': .9, 'password_hash': 'not-public'}
        result = customer_ticket_dto(row)
        self.assertEqual(result['status'], 'routed')
        self.assertEqual(set(result), {'id', 'subject', 'text', 'created_at', 'status', 'routed_at'})
        access.CustomerTicketDTO.model_validate(result)
        with self.assertRaises(ValidationError):
            access.CustomerTicketDTO.model_validate({**result, 'operator_id': str(row['operator_id'])})

    def test_customer_command_lookup_requires_customer_channel_marker(self):
        self.db.execute.return_value.fetchone.return_value = None
        with self.assertRaises(Problem):
            self.store.customer_command(self.owner, self.epoch, self.key)
        sql, params = self.db.execute.call_args.args
        self.assertIn('JOIN runtime_customer_commands', sql)
        self.assertEqual(params, (self.owner, self.epoch, self.key, POLARIS))

    def test_cursor_is_authenticated_and_bound_to_customer(self):
        last = {'id': uuid4(), 'created_at': datetime.now(timezone.utc)}
        cursor = access.customer_cursor('ab' * 32, self.owner, last=last)
        self.assertEqual(access.customer_cursor('ab' * 32, self.owner, cursor=cursor), (last['created_at'], str(last['id'])))
        for owner, value in ((self.other, cursor), (self.owner, cursor + 'x')):
            with self.assertRaises(Problem):
                access.customer_cursor('ab' * 32, owner, cursor=value)

    def atomic_fixture(self, fail_owner=False):
        state = {'tickets': [], 'owners': [], 'commands': []}
        @contextmanager
        def transaction():
            previous = copy.deepcopy(state)
            try:
                yield self.db
            except Exception:
                state.clear(); state.update(previous)
                raise
        self.store.transaction = transaction
        def execute(sql, params=()):
            self.statements.append((sql, params))
            result = Mock()
            row = None
            if 'SELECT epoch FROM recovery_state' in sql:
                row = {'epoch': self.epoch}
            elif sql.startswith('INSERT INTO commands'):
                state['commands'].append(params)
                row = {'principal_id': self.owner, 'epoch': self.epoch, 'key': self.key}
            elif 'RETURNING attempts' in sql:
                row = {'attempts': 1}
            elif sql.startswith('INSERT INTO tickets'):
                state['tickets'].append(params[0])
            elif sql.startswith('INSERT INTO runtime_ticket_intake'):
                if fail_owner:
                    raise RuntimeError('synthetic ownership write failure')
                state['owners'].append(params)
            result.fetchone.return_value = row
            return result
        self.db.execute.side_effect = execute
        self.store._finish = lambda db, cmd, status, **values: {**cmd, **values}
        self.store._result = lambda db, cmd: (201, {'ticket_id': cmd['ticket_id'], 'profile_id': POLARIS})
        return state

    def test_intake_atomically_binds_ticket_to_authenticated_owner(self):
        state = self.atomic_fixture()
        result = self.store.admit(self.owner, self.epoch, self.key, POLARIS, 'create', None,
                                 {'subject': 'synthetic', 'text': 'synthetic'}, customer=True)
        ticket = result['response'][1]['ticket_id']
        self.assertEqual(state['tickets'], [ticket])
        self.assertEqual(state['owners'], [(ticket, POLARIS, self.owner)])
        self.assertTrue(any('runtime_customer_commands' in sql for sql, _ in self.statements))

    def test_ownership_write_failure_rolls_back_ticket_and_command(self):
        state = self.atomic_fixture(fail_owner=True)
        with self.assertRaisesRegex(RuntimeError, 'ownership write failure'):
            self.store.admit(self.owner, self.epoch, self.key, POLARIS, 'create', None,
                             {'subject': 'synthetic', 'text': 'synthetic'}, customer=True)
        self.assertEqual(state, {'tickets': [], 'owners': [], 'commands': []})


if __name__ == '__main__':
    unittest.main()
