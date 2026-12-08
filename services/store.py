"""PostgreSQL UoW: immutable predictions/decisions, CAS и durable commands."""
import hashlib
import hmac
import json
import secrets
from contextlib import contextmanager
from datetime import timedelta
from uuid import UUID, uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from services.protocol import POLARIS, Problem


def ticket_dto(row):
    return {k: str(row[k]) if k == 'id' else row[k].isoformat() if k == 'created_at' else row[k]
            for k in ('id', 'subject', 'text', 'created_at', 'profile_id')}


def prediction_dto(row):
    fields = ('profile_id', 'bundle_id', 'taxonomy_version', 'score_type', 'task_model_versions',
              'model_version', 'department', 'priority', 'department_confidence', 'priority_confidence')
    result = {k: row[k] for k in fields}
    result.update(id=str(row['id']), created_at=row['created_at'].isoformat())
    return result


def decision_dto(row):
    fields = ('department', 'priority') if row['profile_id'] == POLARIS else ('category', 'ticket_type', 'urgency')
    return {'id': str(row['id']), 'profile_id': row['profile_id'],
            'operator_id': str(row['operator_id']), 'prediction_id': str(row['prediction_id']) if row['prediction_id'] else None,
            'revision': str(row['revision']), 'created_at': row['created_at'].isoformat(), **{k: row[k] for k in fields}}


class PostgresStore:
    def __init__(self, settings):
        self.settings = settings
        self.secret = bytes.fromhex(settings['fingerprint_key'])

    @contextmanager
    def transaction(self):
        with psycopg.connect(self.settings['database_url'], row_factory=dict_row, connect_timeout=3) as db:
            db.execute("SET LOCAL statement_timeout = '2000ms'")
            db.execute("SET LOCAL lock_timeout = '500ms'")
            yield db

    def epoch(self):
        with self.transaction() as db:
            row = db.execute('SELECT epoch FROM recovery_state WHERE singleton=true').fetchone()
            if not row:
                raise Problem('DATABASE_UNAVAILABLE', 'Сначала выполните integration init-db')
            return str(row['epoch'])

    def access_ready(self):
        with self.transaction() as db:
            row = db.execute("SELECT to_regclass('public.runtime_ticket_intake') IS NOT NULL "
                "AND to_regclass('public.runtime_customer_commands') IS NOT NULL "
                "AND to_regclass('public.runtime_intake_limits') IS NOT NULL AS ready").fetchone()
            return row['ready']

    def session(self, token=None, create=False):
        with self.transaction() as db:
            if token:
                row = db.execute('SELECT s.*,u.username,u.display_name,u.role FROM runtime_sessions s '
                    'JOIN runtime_users u ON u.id=s.principal_id AND u.auth_version=s.auth_version '
                    'WHERE s.token_hash=%s AND s.revoked_at IS NULL AND u.active '
                    'AND s.expires_at>clock_timestamp()', (hashlib.sha256(token.encode()).digest(),)).fetchone()
                if row:
                    return row, token
            raise Problem('AUTHENTICATION_REQUIRED')

    def logout(self, token):
        with self.transaction() as db:
            db.execute('UPDATE runtime_sessions SET revoked_at=clock_timestamp() WHERE token_hash=%s',
                       (hashlib.sha256(token.encode()).digest(),))

    def _ticket(self, db, profile, tid, lock=False):
        row = db.execute('SELECT * FROM tickets WHERE id=%s AND profile_id=%s' + (' FOR UPDATE' if lock else ''),
                         (tid, profile)).fetchone()
        if row is None:
            raise Problem('TICKET_NOT_FOUND')
        return row

    def _result(self, db, cmd):
        if cmd['status'] == 'failed':
            return cmd['http_status'], cmd['error_context']
        if cmd['status'] == 'running':
            error = Problem('COMMAND_IN_PROGRESS', command_status='running', effect_status='unknown')
            return 409, error.data
        if cmd['kind'] == 'create':
            return 201, {'ticket_id': str(cmd['ticket_id']), 'profile_id': cmd['profile_id']}
        if cmd['kind'] == 'predict':
            row = db.execute('SELECT * FROM predictions WHERE id=%s AND ticket_id=%s AND profile_id=%s',
                             (cmd['prediction_id'], cmd['ticket_id'], cmd['profile_id'])).fetchone()
            return 200, {'operation_id': str(cmd['operation_id']), 'prediction': prediction_dto(row)}
        row = db.execute('SELECT * FROM decisions WHERE id=%s AND ticket_id=%s AND profile_id=%s',
                         (cmd['decision_id'], cmd['ticket_id'], cmd['profile_id'])).fetchone()
        return cmd['http_status'], {'decision': decision_dto(row), 'decision_version': str(row['revision'])}

    def _finish(self, db, cmd, status, **values):
        allowed = {'ticket_id', 'operation_id', 'prediction_id', 'decision_id', 'http_status', 'error_code', 'error_context'}
        assert set(values).issubset(allowed)
        assignments = ','.join(k + '=%s' for k in values)
        params = [Jsonb(v) if k == 'error_context' else v for k, v in values.items()]
        db.execute('UPDATE commands SET status=%s,finished_at=clock_timestamp(),' + assignments +
                   ' WHERE principal_id=%s AND epoch=%s AND key=%s',
                   (status, *params, cmd['principal_id'], cmd['epoch'], cmd['key']))
        return db.execute('SELECT * FROM commands WHERE principal_id=%s AND epoch=%s AND key=%s',
                          (cmd['principal_id'], cmd['epoch'], cmd['key'])).fetchone()

    def _fail(self, db, cmd, error):
        error.data.update(command_status='failed', effect_status='not_applied')
        return self._finish(db, cmd, 'failed', http_status=error.data['status'], error_code=error.data['code'],
                            error_context=error.data)

    def admit(self, principal, epoch, key, profile, kind, tid, body, customer=False):
        if customer and (profile != POLARIS or kind != 'create'):
            raise Problem('ACCESS_DENIED')
        document = {'contract_version': 2, 'profile_id': profile, 'kind': kind,
                    'ticket_id': str(tid) if tid else None, 'body': body}
        if customer:
            document['origin'] = 'customer_portal'
        canonical = json.dumps(document, sort_keys=True, ensure_ascii=False,
            separators=(',', ':'), allow_nan=False).encode('utf-8')
        fingerprint = hmac.new(self.secret, canonical, hashlib.sha256).digest()
        lock_id = int.from_bytes(hashlib.sha256((principal + epoch + key).encode()).digest()[:8], 'big', signed=True)
        with self.transaction() as db:
            db.execute('SELECT pg_advisory_xact_lock(%s)', (lock_id,))
            current_epoch = db.execute('SELECT epoch FROM recovery_state WHERE singleton=true FOR SHARE').fetchone()
            if not current_epoch or str(current_epoch['epoch']) != epoch:
                raise Problem('RECOVERY_EPOCH_MISMATCH', effect_status='unknown')
            cmd = db.execute('SELECT * FROM commands WHERE principal_id=%s AND epoch=%s AND key=%s FOR UPDATE',
                             (principal, epoch, key)).fetchone()
            if cmd:
                if bytes(cmd['fingerprint']) != fingerprint or cmd['profile_id'] != profile or cmd['contract_version'] != 2:
                    raise Problem('IDEMPOTENCY_KEY_MISMATCH', effect_status='unknown')
                return {'response': self._result(db, cmd)}
            cmd = db.execute("INSERT INTO commands(principal_id,epoch,key,kind,fingerprint,fingerprint_version,"
                "fingerprint_key_id,status,profile_id,contract_version) VALUES(%s,%s,%s,%s,%s,2,'local-v1','running',%s,2) RETURNING *",
                (principal, epoch, key, kind, fingerprint, profile)).fetchone()
            if customer:
                db.execute('INSERT INTO runtime_customer_commands(principal_id,epoch,key) VALUES(%s,%s,%s)',
                           (principal, epoch, key))
            try:
                if kind == 'create':
                    if customer:
                        limit = db.execute('''INSERT INTO runtime_intake_limits(bucket,customer_id,attempts)
                            VALUES(floor(extract(epoch FROM clock_timestamp())/900)::bigint,%s,1)
                            ON CONFLICT(bucket,customer_id) DO UPDATE SET attempts=runtime_intake_limits.attempts+1
                            RETURNING attempts''', (principal,)).fetchone()
                        if limit['attempts'] > 15:
                            raise Problem('RATE_LIMITED', 'Лимит обращений исчерпан. Повторите через 15 минут.')
                        db.execute('DELETE FROM runtime_intake_limits WHERE bucket<floor(extract(epoch FROM clock_timestamp())/900)::bigint-2')
                    ticket_id = str(uuid4())
                    db.execute('INSERT INTO tickets(id,profile_id,subject,text) VALUES(%s,%s,%s,%s)',
                               (ticket_id, profile, body['subject'], body['text']))
                    if customer:
                        db.execute('INSERT INTO runtime_ticket_intake(ticket_id,profile_id,customer_id) VALUES(%s,%s,%s)',
                                   (ticket_id, profile, principal))
                    cmd = self._finish(db, cmd, 'succeeded', ticket_id=ticket_id, http_status=201)
                else:
                    ticket = self._ticket(db, profile, tid, lock=True)
                    db.execute('UPDATE commands SET ticket_id=%s WHERE principal_id=%s AND epoch=%s AND key=%s',
                               (tid, principal, epoch, key))
                    cmd['ticket_id'] = tid
                    if kind == 'predict':
                        if profile != POLARIS:
                            raise Problem('MODEL_UNAVAILABLE', 'Endava: только ручное решение')
                        if db.execute("SELECT 1 FROM prediction_operations WHERE ticket_id=%s AND status='running'", (tid,)).fetchone():
                            raise Problem('PREDICTION_IN_PROGRESS')
                        now = db.execute('SELECT clock_timestamp() AS now').fetchone()['now']
                        deadline = now + timedelta(seconds=2)
                        attempt = db.execute('SELECT COALESCE(MAX(attempt_no),0)+1 AS n FROM prediction_operations WHERE ticket_id=%s', (tid,)).fetchone()['n']
                        operation = str(uuid4())
                        db.execute("INSERT INTO prediction_operations(id,ticket_id,profile_id,status,deadline_at,attempt_no) "
                                   "VALUES(%s,%s,%s,'running',%s,%s)", (operation, tid, profile, deadline, attempt))
                        db.execute('UPDATE commands SET operation_id=%s WHERE principal_id=%s AND epoch=%s AND key=%s',
                                   (operation, principal, epoch, key))
                        return {'operation_id': operation, 'deadline': deadline,
                                'input': {'profile_id': profile, 'subject': ticket['subject'], 'text': ticket['text']}}
                    cmd = self._save_decision(db, cmd, ticket, body, principal)
            except Problem as error:
                cmd = self._fail(db, cmd, error)
            return {'response': self._result(db, cmd)}

    def _save_decision(self, db, cmd, ticket, body, principal):
        version = str(ticket['decision_version'])
        if body['expected_version'] != version:
            raise Problem('VERSION_CONFLICT', expected_version=body['expected_version'], current_version=version)
        fields = ('department', 'priority') if ticket['profile_id'] == POLARIS else ('category', 'ticket_type', 'urgency')
        basis = str(UUID(body['prediction_id'])) if body['prediction_id'] else None
        if basis:
            row = db.execute('SELECT id FROM predictions WHERE id=%s AND ticket_id=%s AND profile_id=%s',
                             (basis, ticket['id'], ticket['profile_id'])).fetchone()
            if row is None:
                raise Problem('VALIDATION_ERROR', 'Прогноз не принадлежит этой заявке')
        if ticket['current_decision_id']:
            old = db.execute('SELECT * FROM decisions WHERE id=%s', (ticket['current_decision_id'],)).fetchone()
            if str(old['operator_id']) == principal and (str(old['prediction_id']) if old['prediction_id'] else None) == basis \
                    and all(old[k] == body[k] for k in fields):
                return self._finish(db, cmd, 'succeeded', decision_id=old['id'], http_status=200)
        revision = ticket['decision_version'] + 1
        if revision > 9223372036854775807:
            raise Problem('INTERNAL_ERROR', 'Исчерпан диапазон ревизий')
        decision_id = str(uuid4())
        columns = ','.join(fields)
        placeholders = ','.join(['%s'] * len(fields))
        db.execute('INSERT INTO decisions(id,ticket_id,profile_id,prediction_id,operator_id,revision,' + columns +
                   ') VALUES(%s,%s,%s,%s,%s,%s,' + placeholders + ')',
                   (decision_id, ticket['id'], ticket['profile_id'], basis, principal, revision, *(body[k] for k in fields)))
        db.execute('UPDATE tickets SET current_decision_id=%s,decision_version=%s WHERE id=%s AND profile_id=%s',
                   (decision_id, revision, ticket['id'], ticket['profile_id']))
        return self._finish(db, cmd, 'succeeded', decision_id=decision_id, http_status=201)

    def complete_prediction(self, principal, epoch, key, prediction=None, error=None):
        with self.transaction() as db:
            cmd = db.execute('SELECT * FROM commands WHERE principal_id=%s AND epoch=%s AND key=%s FOR UPDATE',
                             (principal, epoch, key)).fetchone()
            if cmd['status'] != 'running':
                return self._result(db, cmd)
            operation = db.execute('SELECT * FROM prediction_operations WHERE id=%s FOR UPDATE', (cmd['operation_id'],)).fetchone()
            now = db.execute('SELECT clock_timestamp() AS now').fetchone()['now']
            if now >= operation['deadline_at']:
                error = Problem('MODEL_TIMEOUT')
            if error:
                state = 'timed_out' if error.data['code'] == 'MODEL_TIMEOUT' else 'failed'
                db.execute('UPDATE prediction_operations SET status=%s,finished_at=clock_timestamp() WHERE id=%s', (state, operation['id']))
                cmd = self._fail(db, cmd, error)
            else:
                prediction_id = str(uuid4())
                fields = ('department', 'priority', 'department_confidence', 'priority_confidence',
                          'score_type', 'model_version', 'taxonomy_version', 'bundle_id', 'task_model_versions')
                values = [Jsonb(prediction[k]) if k == 'task_model_versions' else prediction[k] for k in fields]
                db.execute('INSERT INTO predictions(id,ticket_id,operation_id,profile_id,' + ','.join(fields) +
                    ') VALUES(%s,%s,%s,%s,' + ','.join(['%s'] * len(fields)) + ')',
                    (prediction_id, cmd['ticket_id'], operation['id'], cmd['profile_id'], *values))
                db.execute("UPDATE prediction_operations SET status='succeeded',finished_at=clock_timestamp() WHERE id=%s", (operation['id'],))
                cmd = self._finish(db, cmd, 'succeeded', prediction_id=prediction_id, http_status=200)
            return self._result(db, cmd)

    def recover_expired(self):
        with self.transaction() as db:
            rows = db.execute("SELECT c.* FROM commands c JOIN prediction_operations o ON o.id=c.operation_id "
                "WHERE c.status='running' AND o.status='running' AND o.deadline_at<=clock_timestamp() "
                'ORDER BY o.deadline_at LIMIT 100 FOR UPDATE OF c SKIP LOCKED').fetchall()
            for cmd in rows:
                db.execute('SELECT id FROM prediction_operations WHERE id=%s FOR UPDATE', (cmd['operation_id'],))
                db.execute("UPDATE prediction_operations SET status='timed_out',finished_at=clock_timestamp() WHERE id=%s", (cmd['operation_id'],))
                self._fail(db, cmd, Problem('MODEL_TIMEOUT', 'Операция завершена восстановлением после deadline'))
        return len(rows)

    def command(self, principal, epoch, key, profile):
        self.recover_expired()
        with self.transaction() as db:
            cmd = db.execute('SELECT * FROM commands WHERE principal_id=%s AND epoch=%s AND key=%s '
                             'AND profile_id=%s AND contract_version=2', (principal, epoch, key, profile)).fetchone()
            if not cmd:
                raise Problem('COMMAND_NOT_FOUND')
            _, result = self._result(db, cmd)
            return {'key': str(cmd['key']), 'kind': cmd['kind'], 'status': cmd['status'],
                    'original_http_status': cmd['http_status'], 'result': None if cmd['status'] == 'running' else result,
                    'profile_id': profile, 'contract_version': 2}

    def detail(self, profile, tid):
        self.recover_expired()
        with self.transaction() as db:
            ticket = self._ticket(db, profile, tid)
            operation = db.execute('SELECT * FROM prediction_operations WHERE ticket_id=%s AND profile_id=%s '
                                   'ORDER BY attempt_no DESC LIMIT 1', (tid, profile)).fetchone()
            prediction = db.execute('SELECT * FROM predictions WHERE ticket_id=%s AND profile_id=%s '
                                    'ORDER BY created_at DESC,id DESC LIMIT 1', (tid, profile)).fetchone()
            decision = db.execute('SELECT * FROM decisions WHERE id=%s AND profile_id=%s',
                                  (ticket['current_decision_id'], profile)).fetchone() if ticket['current_decision_id'] else None
            basis = db.execute('SELECT * FROM predictions WHERE id=%s AND ticket_id=%s AND profile_id=%s',
                               (decision['prediction_id'], tid, profile)).fetchone() if decision and decision['prediction_id'] else None
            return {'ticket': ticket_dto(ticket), 'latest_operation': None if not operation else {
                'id': str(operation['id']), 'status': operation['status'],
                'deadline_at': operation['deadline_at'].isoformat(), 'created_at': operation['created_at'].isoformat()},
                'latest_prediction': prediction_dto(prediction) if prediction else None,
                'current_decision': decision_dto(decision) if decision else None,
                'decision_basis_prediction': prediction_dto(basis) if basis else None,
                'decision_version': str(ticket['decision_version'])}

    def inbox(self, profile, limit, before=None):
        with self.transaction() as db:
            args = [profile]
            where = ''
            if before:
                where = ' AND (created_at,id)<(%s,%s)'
                args.extend(before)
            rows = db.execute('SELECT * FROM tickets WHERE profile_id=%s' + where +
                              ' ORDER BY created_at DESC,id DESC LIMIT %s', (*args, limit + 1)).fetchall()
            return [ticket_dto(row) for row in rows[:limit]], rows[limit - 1] if len(rows) > limit else None

    def customer_command(self, principal, epoch, key):
        with self.transaction() as db:
            cmd = db.execute('SELECT c.* FROM commands c JOIN runtime_customer_commands r '
                'USING(principal_id,epoch,key) WHERE c.principal_id=%s AND c.epoch=%s AND c.key=%s '
                "AND c.kind='create' AND c.profile_id=%s AND c.contract_version=2",
                (principal, epoch, key, POLARIS)).fetchone()
            if not cmd:
                raise Problem('COMMAND_NOT_FOUND')
            _, result = self._result(db, cmd)
            return {'key': str(cmd['key']), 'kind': cmd['kind'], 'status': cmd['status'],
                    'original_http_status': cmd['http_status'], 'result': None if cmd['status'] == 'running' else result,
                    'profile_id': POLARIS, 'contract_version': 2}

    def customer_inbox(self, principal, before=None):
        with self.transaction() as db:
            where, args = '', [principal, POLARIS]
            if before:
                where = ' AND (t.created_at,t.id)<(%s,%s)'
                args.extend(before)
            rows = db.execute('''SELECT t.id,t.subject,t.text,t.created_at,t.current_decision_id,d.created_at AS routed_at
                FROM runtime_ticket_intake i JOIN tickets t ON t.id=i.ticket_id AND t.profile_id=i.profile_id
                LEFT JOIN decisions d ON d.id=t.current_decision_id
                WHERE i.customer_id=%s AND i.profile_id=%s''' + where +
                ' ORDER BY t.created_at DESC,t.id DESC LIMIT 21', args).fetchall()
            return [customer_ticket_dto(row) for row in rows[:20]], rows[19] if len(rows) > 20 else None

    def customer_detail(self, principal, tid):
        with self.transaction() as db:
            row = db.execute('''SELECT t.id,t.subject,t.text,t.created_at,t.current_decision_id,d.created_at AS routed_at
                FROM runtime_ticket_intake i JOIN tickets t ON t.id=i.ticket_id AND t.profile_id=i.profile_id
                LEFT JOIN decisions d ON d.id=t.current_decision_id
                WHERE i.customer_id=%s AND i.profile_id=%s AND i.ticket_id=%s''', (principal, POLARIS, tid)).fetchone()
            if not row:
                raise Problem('TICKET_NOT_FOUND')
            return customer_ticket_dto(row)

    def intake(self, profile, tid):
        with self.transaction() as db:
            self._ticket(db, profile, tid)
            row = db.execute('SELECT i.received_at,u.id,u.username,u.display_name,u.role FROM runtime_ticket_intake i '
                'JOIN runtime_users u ON u.id=i.customer_id WHERE i.ticket_id=%s AND i.profile_id=%s',
                (tid, profile)).fetchone()
            if not row:
                return {'channel': 'staff', 'customer': None, 'received_at': None}
            return {'channel': 'customer_portal', 'received_at': row['received_at'].isoformat(),
                    'customer': {k: str(row[k]) for k in ('id', 'username', 'display_name', 'role')}}


def customer_ticket_dto(row):
    return {'id': str(row['id']), 'subject': row['subject'], 'text': row['text'],
            'created_at': row['created_at'].isoformat(),
            'status': 'routed' if row['current_decision_id'] else 'received',
            'routed_at': row['routed_at'].isoformat() if row['routed_at'] else None}
