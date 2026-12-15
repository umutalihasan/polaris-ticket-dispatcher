"""Local password access and read-only operational projections. No model execution."""
import hashlib
import base64
import hmac
import json
import re
import secrets
import time
from threading import BoundedSemaphore
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID, uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from pydantic import BaseModel, ConfigDict

from services.protocol import ROOT, Problem

PASSWORDS = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)
# Unknown accounts perform the same expensive verification as known accounts.
DUMMY_HASH = PASSWORDS.hash(secrets.token_urlsafe(32))
HASH_SLOTS = BoundedSemaphore(2)


class DTO(BaseModel):
    model_config = ConfigDict(extra='forbid')


class UserDTO(DTO):
    id: str
    username: str
    display_name: str
    role: Literal['operator', 'manager', 'customer']


class PermissionsDTO(DTO):
    read_tickets: bool
    create_ticket: bool
    request_prediction: bool
    save_decision: bool


class SessionDTO(DTO):
    principal_id: str
    recovery_epoch: str
    csrf_token: str
    capabilities: PermissionsDTO


class IdentityDTO(DTO):
    user: UserDTO
    session: SessionDTO


class ChallengeDTO(DTO):
    csrf_token: str


class TotalsDTO(DTO):
    total: int
    waiting: int
    decided: int
    manual: int
    my_decisions: int
    new_today: int


class CountDTO(DTO):
    label: str
    count: int


class DailyDTO(DTO):
    day: str
    count: int


class RecentDTO(DTO):
    id: str
    subject: str
    created_at: datetime
    decision_id: str | None
    operator_name: str


class MemberDTO(UserDTO):
    active: bool
    last_login_at: datetime | None
    decisions: int


class OverviewDTO(DTO):
    profile_id: Literal['polaris-support-v1', 'endava-native-v1']
    as_of: datetime
    scope: Literal['current_saved_decisions']
    totals: TotalsDTO
    distribution: list[CountDTO]
    priorities: list[CountDTO]
    daily: list[DailyDTO]
    recent: list[RecentDTO]
    team: list[MemberDTO]


class CustomerTicketDTO(DTO):
    id: str
    subject: str
    text: str
    created_at: datetime
    status: Literal['received', 'routed']
    routed_at: datetime | None


class CustomerInboxDTO(DTO):
    items: list[CustomerTicketDTO]
    next_cursor: str | None


class CustomerCreatedDTO(DTO):
    ticket_id: str
    profile_id: Literal['polaris-support-v1']


class IntakeDTO(DTO):
    channel: Literal['staff', 'customer_portal']
    customer: UserDTO | None
    received_at: datetime | None


def username(value):
    if not isinstance(value, str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{3,32}', value):
        raise Problem('AUTHENTICATION_REQUIRED', 'Неверное имя пользователя или пароль')
    return value.lower()


def permissions(role, *, demo=False):
    return {'read_tickets': role in ('operator', 'manager'), 'create_ticket': role == 'operator',
            'request_prediction': role == 'operator' or (demo and role == 'manager'),
            'save_decision': role in ('operator', 'manager')}


def user_dto(row):
    return {'id': str(row.get('id', row.get('principal_id'))), 'username': row['username'],
            'display_name': row['display_name'], 'role': row['role']}


def challenge(secret):
    nonce = secrets.token_urlsafe(32)
    body = str(int(time.time()) + 600) + '.' + nonce
    signature = hmac.new(bytes.fromhex(secret), body.encode(), hashlib.sha256).hexdigest()
    return nonce, body + '.' + signature


def verify_challenge(secret, cookie, nonce):
    try:
        expires, expected_nonce, signature = cookie.split('.')
        body = expires + '.' + expected_nonce
        expected = hmac.new(bytes.fromhex(secret), body.encode(), hashlib.sha256).hexdigest()
        if int(expires) < time.time() or not hmac.compare_digest(signature, expected) \
                or not hmac.compare_digest(nonce, expected_nonce):
            raise ValueError()
    except (ValueError, AttributeError, TypeError):
        raise Problem('CSRF_VALIDATION_FAILED') from None


def login(store, name, password, old_token=None):
    name = username(name)
    if not isinstance(password, str) or not 1 <= len(password) <= 128 \
            or any(0xD800 <= ord(c) <= 0xDFFF for c in password):
        raise Problem('AUTHENTICATION_REQUIRED', 'Неверное имя пользователя или пароль')
    # Commit the attempt before verification, including failures. No password or raw IP is stored.
    bucket = int(time.time()) // 900
    with store.transaction() as db:
        for key, limit in ((name, 20), ('*local-total*', 100)):
            result = db.execute('INSERT INTO runtime_login_limits(bucket,username,attempts) VALUES(%s,%s,1) '
                'ON CONFLICT(bucket,username) DO UPDATE SET attempts=runtime_login_limits.attempts+1 RETURNING attempts',
                (bucket, key)).fetchone()
            limited = result['attempts'] > limit
            if limited:
                break
        db.execute('DELETE FROM runtime_login_limits WHERE bucket<%s', (bucket - 2,))
    if limited:
        raise Problem('RATE_LIMITED', 'Слишком много попыток входа. Повторите через 15 минут.')
    with store.transaction() as db:
        row = db.execute('SELECT * FROM runtime_users WHERE username=%s', (name,)).fetchone()
    if not HASH_SLOTS.acquire(blocking=False):
        raise Problem('RATE_LIMITED', 'Вход временно занят. Повторите попытку позже.')
    try:
        try:
            verified = PASSWORDS.verify(row['password_hash'] if row else DUMMY_HASH, password)
        except (VerificationError, InvalidHashError):
            verified = False
    finally:
        HASH_SLOTS.release()
    if not verified or not row or not row['active']:
        raise Problem('AUTHENTICATION_REQUIRED', 'Неверное имя пользователя или пароль')
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    with store.transaction() as db:
        # Recheck account state/version after the expensive hash verification.
        current = db.execute('SELECT * FROM runtime_users WHERE id=%s FOR UPDATE', (row['id'],)).fetchone()
        if not current or not current['active'] or current['auth_version'] != row['auth_version']:
            raise Problem('AUTHENTICATION_REQUIRED')
        if old_token:
            db.execute('UPDATE runtime_sessions SET revoked_at=clock_timestamp() WHERE token_hash=%s',
                       (hashlib.sha256(old_token.encode()).digest(),))
        db.execute("INSERT INTO runtime_sessions(token_hash,principal_id,csrf_token,expires_at,auth_version) "
            "VALUES(%s,%s,%s,clock_timestamp()+interval '8 hours',%s)",
            (hashlib.sha256(token.encode()).digest(), row['id'], csrf, row['auth_version']))
        db.execute('UPDATE runtime_users SET last_login_at=clock_timestamp() WHERE id=%s', (row['id'],))
    return {**current, 'principal_id': current['id'], 'csrf_token': csrf}, token


def initialize_accounts(home, settings, *, display_names=None):
    """Explicit user-run additive migration; preserves original business schema and authors."""
    import psycopg
    from psycopg.rows import dict_row
    home.mkdir(parents=True, exist_ok=True)
    path = home / 'accounts.json'
    if not path.exists():
        names = display_names or {}
        value = {'format': 'polaris-local-accounts/2', 'created_at': datetime.now(timezone.utc).isoformat(),
            'accounts': [{'id': str(uuid4()), 'username': name, 'display_name': names.get(role, display), 'role': role,
                          'password': secrets.token_urlsafe(18)} for name, display, role in
                         [('operator', 'Оператор поддержки', 'operator'), ('manager', 'Руководитель операций', 'manager'),
                          ('customer', 'Клиент Polaris', 'customer')]]}
        with path.open('x', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
    value = json.loads(path.read_text(encoding='utf-8'))
    if value.get('format') not in ('polaris-local-accounts/1', 'polaris-local-accounts/2'):
        raise ValueError('Unexpected local account seed')
    expected_accounts = {('operator', 'operator'), ('manager', 'manager')}
    if value['format'].endswith('/2'):
        expected_accounts.add(('customer', 'customer'))
    if len(value.get('accounts', [])) != len(expected_accounts) \
            or {(a.get('username'), a.get('role')) for a in value['accounts']} != expected_accounts \
            or any(not isinstance(a.get('password'), str) or not 20 <= len(a['password']) <= 128 for a in value['accounts']):
        raise ValueError('Invalid local account seed')
    for account in value['accounts']:
        UUID(account['id'])
    if value['format'].endswith('/1'):
        # Upgrade the local seed without changing either existing ID or password.
        value['accounts'].append({'id': str(uuid4()), 'username': 'customer', 'display_name': 'Клиент Polaris',
                                  'role': 'customer', 'password': secrets.token_urlsafe(18)})
        value['format'] = 'polaris-local-accounts/2'
        temporary = home / ('accounts-' + uuid4().hex + '.tmp')
        with temporary.open('x', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
        temporary.replace(path)
    hashes = {a['id']: PASSWORDS.hash(a['password']) for a in value['accounts']}
    with psycopg.connect(settings['database_url'], row_factory=dict_row) as db:
        db.execute("SET LOCAL lock_timeout='2s'")
        db.execute('SELECT pg_advisory_xact_lock(710021)')
        schema = (ROOT / 'docs/08-api-storage-ui/dual-profile/database/schema-v2.sql').read_text(encoding='utf-8-sig')
        expected = hashlib.sha256(schema.replace('\r\n', '\n').encode()).hexdigest()
        marker = db.execute('SELECT canonical_sha256 FROM integration_schema WHERE singleton=true').fetchone()
        if not marker or marker['canonical_sha256'] != expected:
            raise ValueError('Integration schema fingerprint mismatch; no migration allowed')
        if db.execute("SELECT 1 FROM commands WHERE status='running' LIMIT 1").fetchone():
            raise ValueError('Stop admission and resolve running commands before account migration')
        db.execute('''CREATE TABLE IF NOT EXISTS runtime_users (
            id uuid PRIMARY KEY, username text NOT NULL UNIQUE CHECK(username ~ '^[a-z0-9_.-]{3,32}$'),
            display_name text NOT NULL, role text NOT NULL CHECK(role IN ('operator','manager','customer')),
            password_hash text NOT NULL, active boolean NOT NULL DEFAULT true,
            auth_version integer NOT NULL DEFAULT 1, last_login_at timestamptz)''')
        db.execute('ALTER TABLE runtime_users DROP CONSTRAINT IF EXISTS runtime_users_role_check')
        db.execute("ALTER TABLE runtime_users ADD CONSTRAINT runtime_users_role_check CHECK(role IN ('operator','manager','customer'))")
        db.execute('ALTER TABLE runtime_sessions ADD COLUMN IF NOT EXISTS auth_version integer')
        db.execute('''CREATE TABLE IF NOT EXISTS runtime_login_limits (
            bucket bigint NOT NULL,username text NOT NULL,attempts integer NOT NULL,
            PRIMARY KEY(bucket,username))''')
        db.execute('''CREATE TABLE IF NOT EXISTS runtime_ticket_intake (
            ticket_id uuid PRIMARY KEY, profile_id text NOT NULL CHECK(profile_id='polaris-support-v1'),
            customer_id uuid NOT NULL REFERENCES runtime_users(id),
            channel text NOT NULL DEFAULT 'customer_portal' CHECK(channel='customer_portal'),
            received_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            FOREIGN KEY(ticket_id,profile_id) REFERENCES tickets(id,profile_id))''')
        db.execute('CREATE INDEX IF NOT EXISTS ix_intake_customer ON runtime_ticket_intake(customer_id,ticket_id)')
        db.execute('''CREATE TABLE IF NOT EXISTS runtime_customer_commands (
            principal_id uuid NOT NULL REFERENCES runtime_users(id),epoch uuid NOT NULL,key uuid NOT NULL,
            PRIMARY KEY(principal_id,epoch,key), FOREIGN KEY(principal_id,epoch,key) REFERENCES commands(principal_id,epoch,key))''')
        db.execute('''CREATE TABLE IF NOT EXISTS runtime_intake_limits (
            bucket bigint NOT NULL,customer_id uuid NOT NULL REFERENCES runtime_users(id),attempts integer NOT NULL,
            PRIMARY KEY(bucket,customer_id))''')
        for account in value['accounts']:
            existing = db.execute('SELECT id,role FROM runtime_users WHERE username=%s', (account['username'],)).fetchone()
            if existing:
                if str(existing['id']) != account['id'] or existing['role'] != account['role']:
                    raise ValueError('Existing account differs from local seed; no overwrite allowed')
            else:
                db.execute('INSERT INTO runtime_users(id,username,display_name,role,password_hash) VALUES(%s,%s,%s,%s,%s)',
                    (account['id'], account['username'], account['display_name'], account['role'], hashes[account['id']]))
        db.execute('UPDATE runtime_sessions SET revoked_at=clock_timestamp() WHERE auth_version IS NULL AND revoked_at IS NULL')
    return {'status': 'accounts_initialized', 'usernames': ['operator', 'manager', 'customer'],
            'credentials_file': str(path), 'passwords_printed': False, 'business_records_modified': False}


def overview(store, profile, actor):
    """Current decisions, not model accuracy, assignments or SLA estimates."""
    with store.transaction() as db:
        db.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        totals = db.execute('''SELECT count(*) AS total,
            count(*) FILTER(WHERE t.current_decision_id IS NULL) AS waiting,
            count(*) FILTER(WHERE t.current_decision_id IS NOT NULL) AS decided,
            count(*) FILTER(WHERE d.id IS NOT NULL AND d.prediction_id IS NULL) AS manual,
            count(*) FILTER(WHERE d.operator_id=%s) AS my_decisions,
            count(*) FILTER(WHERE t.created_at>=clock_timestamp()-interval '24 hours') AS new_today
            FROM tickets t LEFT JOIN decisions d ON d.id=t.current_decision_id
            WHERE t.profile_id=%s''', (actor['principal_id'], profile)).fetchone()
        distribution = db.execute('''SELECT coalesce(d.department,d.category) AS label,count(*) AS count
            FROM tickets t JOIN decisions d ON d.id=t.current_decision_id WHERE t.profile_id=%s
            GROUP BY 1 ORDER BY count(*) DESC,label''', (profile,)).fetchall()
        priorities = db.execute('''SELECT coalesce(d.priority,d.urgency,'not_applicable') AS label,count(*) AS count
            FROM tickets t JOIN decisions d ON d.id=t.current_decision_id WHERE t.profile_id=%s
            GROUP BY 1 ORDER BY count(*) DESC,label''', (profile,)).fetchall()
        daily = db.execute('''SELECT to_char(day,'DD.MM') AS day,count(t.id) AS count
            FROM generate_series(date_trunc('day',CURRENT_TIMESTAMP AT TIME ZONE 'UTC')-interval '6 days',
                date_trunc('day',CURRENT_TIMESTAMP AT TIME ZONE 'UTC'),interval '1 day') AS series(day)
            LEFT JOIN tickets t ON t.profile_id=%s AND t.created_at>=(day AT TIME ZONE 'UTC')
                AND t.created_at<((day+interval '1 day') AT TIME ZONE 'UTC')
            GROUP BY day ORDER BY day''', (profile,)).fetchall()
        recent = db.execute('''SELECT t.id,t.subject,t.created_at,d.id AS decision_id,
            coalesce(u.display_name,'Исторический оператор') AS operator_name
            FROM tickets t LEFT JOIN decisions d ON d.id=t.current_decision_id
            LEFT JOIN runtime_users u ON u.id=d.operator_id WHERE t.profile_id=%s
            ORDER BY t.created_at DESC,t.id DESC LIMIT 8''', (profile,)).fetchall()
        team = []
        if actor['role'] == 'manager':
            team = db.execute('''SELECT u.id,u.username,u.display_name,u.role,u.active,u.last_login_at,
                count(d.id) AS decisions FROM runtime_users u LEFT JOIN decisions d ON d.operator_id=u.id
                AND d.profile_id=%s AND EXISTS(SELECT 1 FROM tickets t WHERE t.current_decision_id=d.id)
                WHERE u.role IN ('operator','manager') GROUP BY u.id ORDER BY u.role,u.username''', (profile,)).fetchall()
    return {'profile_id': profile, 'as_of': datetime.now(timezone.utc).isoformat(),
        'scope': 'current_saved_decisions', 'totals': totals, 'distribution': distribution,
        'priorities': priorities, 'daily': daily, 'recent': [{**r, 'id': str(r['id']),
            'decision_id': str(r['decision_id']) if r['decision_id'] else None,
            'created_at': r['created_at'].isoformat()} for r in recent],
        'team': [{**r, 'id': str(r['id']), 'last_login_at': r['last_login_at'].isoformat() if r['last_login_at'] else None} for r in team]}


def customer_cursor(secret, principal, cursor=None, last=None):
    if cursor:
        try:
            if len(cursor) > 2048:
                raise ValueError()
            encoded, signature = cursor.split('.')
            expected = hmac.new(bytes.fromhex(secret), encoded.encode(), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(signature, expected):
                raise ValueError()
            value = json.loads(base64.urlsafe_b64decode(encoded + '=' * (-len(encoded) % 4)))
            if value['principal'] != principal or value['purpose'] != 'customer-inbox-v1':
                raise ValueError()
            created = datetime.fromisoformat(value['created'])
            if created.tzinfo is None:
                raise ValueError()
            return created, str(UUID(value['id']))
        except (ValueError, TypeError, KeyError):
            raise Problem('VALIDATION_ERROR', 'Недействительный cursor') from None
    if last:
        value = {'principal': principal, 'purpose': 'customer-inbox-v1',
                 'created': last['created_at'].isoformat(), 'id': str(last['id'])}
        encoded = base64.urlsafe_b64encode(json.dumps(value, sort_keys=True).encode()).decode().rstrip('=')
        return encoded + '.' + hmac.new(bytes.fromhex(secret), encoded.encode(), hashlib.sha256).hexdigest()
    return None
