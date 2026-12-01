"""Один CLI подготовки и проверки интеграции №10; команды исполняет пользователь."""
import hashlib
import json
import os
import secrets
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
POLARIS, ENDAVA = 'polaris-support-v1', 'endava-native-v1'

HOME = ROOT / 'artifacts/praktikum10'


def configure():
    path = HOME / 'settings.json'
    if path.exists():
        return {'status': 'already_configured'}
    dsn = os.environ.get('POLARIS_DATABASE_URL')
    if not dsn:
        from psycopg.conninfo import make_conninfo
        if not os.environ.get('PGPASSWORD'):
            raise ValueError('Set POLARIS_DATABASE_URL or PGUSER/PGPASSWORD for a separate empty database')
        dsn = make_conninfo(host=os.environ.get('PGHOST', '127.0.0.1'), port=os.environ.get('PGPORT', '5432'),
            dbname=os.environ.get('PGDATABASE', 'polaris_praktikum10'), user=os.environ.get('PGUSER', 'postgres'),
            password=os.environ['PGPASSWORD'])
    HOME.mkdir(parents=True, exist_ok=True)
    value = {'identity_adapter': 'local-development-single-operator', 'database_url': dsn,
             'operator_id': str(uuid4()), 'fingerprint_key': secrets.token_hex(32)}
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2)
    return {'status': 'configured', 'operator_id': value['operator_id'], 'credentials_printed': False}


def init_db():
    import psycopg
    from services.core import settings_file
    path = ROOT / 'docs/08-api-storage-ui/dual-profile/database/schema-v2.sql'
    raw = path.read_bytes()
    text = raw.decode('utf-8-sig').replace('\r\n', '\n')
    pin = hashlib.sha256(text.encode('utf-8')).hexdigest()
    with psycopg.connect(settings_file()['database_url']) as db:
        tables = db.execute("SELECT schemaname,tablename FROM pg_tables WHERE schemaname NOT IN "
                            "('pg_catalog','information_schema') AND schemaname NOT LIKE 'pg_%'").fetchall()
        if ('public', 'integration_schema') in tables:
            row = db.execute('SELECT canonical_sha256 FROM integration_schema WHERE singleton=true').fetchone()
            if row != (pin,):
                raise ValueError('Schema version mismatch; automatic migration is disabled')
            return {'status': 'already_initialized', 'canonical_schema_sha256': pin}
        if tables:
            raise ValueError('Database is not empty. Existing tables will not be changed; select a new database')
        lines = text.splitlines()
        if sum(v.strip() == 'BEGIN;' for v in lines) != 1 or sum(v.strip() == 'COMMIT;' for v in lines) != 1:
            raise ValueError('Unexpected canonical transaction wrapper')
        sql = '\n'.join(v for v in lines if v.strip() not in ('BEGIN;', 'COMMIT;'))
        db.execute(sql)
        db.execute('''CREATE TABLE runtime_sessions (
            token_hash bytea PRIMARY KEY CHECK(octet_length(token_hash)=32), principal_id uuid NOT NULL,
            csrf_token text NOT NULL, expires_at timestamptz NOT NULL, revoked_at timestamptz)''')
        db.execute('CREATE TABLE integration_schema(singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),canonical_sha256 text NOT NULL)')
        db.execute('INSERT INTO integration_schema(canonical_sha256) VALUES(%s)', (pin,))
        db.execute('INSERT INTO recovery_state(singleton,epoch) VALUES(true,%s)', (str(uuid4()),))
    return {'status': 'initialized', 'canonical_schema_sha256': pin, 'existing_data_modified': False}


def smoke():
    import httpx
    HOME.mkdir(parents=True, exist_ok=True)
    flag = HOME / 'offline.flag'
    if flag.exists():
        raise ValueError('Disable the existing offline flag before the smoke check')
    checks, timings = [], []
    def expect(condition, name):
        if not condition:
            raise ValueError('Integration check failed: ' + name)
        checks.append(name)
    with httpx.Client(base_url='http://127.0.0.1:8000', trust_env=False, timeout=15) as client:
        session = client.get('/api/v1/session')
        session.raise_for_status()
        session = session.json()
        headers = {'X-Recovery-Epoch': session['recovery_epoch'], 'X-CSRF-Token': session['csrf_token']}
        def request(method, path, body=None, key=None):
            start = time.perf_counter()
            response = client.request(method, path, json=body if body is not None else None,
                headers={**headers, 'Idempotency-Key': key or str(uuid4())})
            timings.append({'method': method, 'seconds': time.perf_counter() - start, 'status': response.status_code})
            return response
        prefix = '/api/v2/workspaces/' + POLARIS
        capability = client.get(prefix + '/capabilities').json()
        expect(capability['prediction_ready'], 'Polaris readiness')
        # Already published anonymized train example from the approved public contract; no CSV is opened.
        import yaml
        original = yaml.safe_load((ROOT / 'contracts/public-api.openapi.yaml').read_text(encoding='utf-8'))
        payload = original['paths']['/tickets']['post']['requestBody']['content']['application/json']['example']
        key = str(uuid4())
        created = request('POST', prefix + '/tickets', payload, key)
        expect(created.status_code == 201, 'create ticket')
        tid = created.json()['ticket_id']
        expect(request('POST', prefix + '/tickets', payload, key).json() == created.json(), 'create replay keeps ticket ID')
        mismatch = request('POST', prefix + '/tickets', {**payload, 'subject': payload['subject'] + '!'}, key)
        expect(mismatch.status_code == 422 and mismatch.json()['code'] == 'IDEMPOTENCY_KEY_MISMATCH', 'changed payload rejected')
        path = prefix + '/tickets/' + tid
        predict_key = str(uuid4())
        predicted = request('POST', path + '/predict', key=predict_key)
        expect(predicted.status_code == 200, 'normal prediction')
        prediction = predicted.json()['prediction']
        expect(prediction['priority_confidence'] is None, 'SVC confidence stays null')
        expect(request('POST', path + '/predict', key=predict_key).json() == predicted.json(), 'prediction replay keeps operation')
        receipt = client.get(prefix + '/commands/' + predict_key, headers=headers)
        expect(receipt.status_code == 200 and receipt.json()['status'] == 'succeeded'
               and receipt.json()['result'] == predicted.json(), 'command lookup returns original prediction receipt')
        process = subprocess.run([sys.executable, '-B', '-I', str(ROOT / 'services/ml_runtime.py'), '--direct'],
            input=json.dumps(payload).encode('utf-8'), capture_output=True, timeout=45, check=True)
        direct = json.loads(process.stdout)
        expect(all(prediction[k] == direct[k] for k in ('department', 'priority', 'model_version')), 'API/direct labels and version parity')
        expect(abs(prediction['department_confidence'] - direct['scores']['department']) <= 1e-12,
               'API/direct probability parity')
        decision = {'expected_version': '0', 'prediction_id': prediction['id'], 'department': prediction['department'],
                    'priority': 'low' if prediction['priority'] != 'low' else 'high'}
        decision_key = str(uuid4())
        saved = request('PUT', path + '/decision', decision, decision_key)
        expect(saved.status_code == 201, 'operator correction')
        expect(request('PUT', path + '/decision', decision, decision_key).json() == saved.json(), 'decision command replay')
        same = request('PUT', path + '/decision', {**decision, 'expected_version': saved.json()['decision_version']})
        expect(same.status_code == 200 and same.json() == saved.json(), 'identical decision preserves timestamp/revision')
        same_uuid = request('PUT', path + '/decision', {**decision, 'expected_version': saved.json()['decision_version'],
            'prediction_id': prediction['id'].upper()})
        expect(same_uuid.status_code == 200 and same_uuid.json() == saved.json(), 'equivalent UUID keeps decision unchanged')
        stale = request('PUT', path + '/decision', decision)
        expect(stale.status_code == 409 and stale.json()['code'] == 'VERSION_CONFLICT', 'stale revision rejected')
        detail = client.get(path).json()
        expect(detail['latest_prediction'] == prediction and detail['decision_basis_prediction'] == prediction,
               'original prediction and decision basis preserved')
        second = request('POST', prefix + '/tickets', payload).json()['ticket_id']
        second_path = prefix + '/tickets/' + second
        nonce = secrets.token_hex(16)
        with flag.open('x', encoding='utf-8') as stream:
            stream.write(nonce)
        try:
            failed_key = str(uuid4())
            failed = request('POST', second_path + '/predict', key=failed_key)
            expect(failed.status_code == 503 and failed.json()['effect_status'] == 'not_applied', 'ML failure terminalized')
            expect(request('POST', second_path + '/predict', key=failed_key).json() == failed.json(),
                   'failed prediction replay keeps terminal outcome')
            receipt = client.get(prefix + '/commands/' + failed_key, headers=headers)
            expect(receipt.status_code == 200 and receipt.json()['status'] == 'failed'
                   and receipt.json()['result'] == failed.json(), 'failed command is durably discoverable')
            manual = request('PUT', second_path + '/decision', {'expected_version': '0', 'prediction_id': None,
                'department': 'engineering', 'priority': 'high'})
            expect(manual.status_code == 201, 'manual decision during ML failure')
            row = client.get(second_path).json()
            expect(row['latest_prediction'] is None and row['ticket']['subject'] == payload['subject'], 'ticket survives ML failure')
        finally:
            if flag.exists() and flag.read_text(encoding='utf-8') == nonce:
                flag.unlink()
        restored = request('POST', second_path + '/predict')
        expect(restored.status_code == 200, 'model restored')
        expect(client.get(second_path).json()['current_decision']['prediction_id'] is None,
               'new prediction does not rewrite manual decision basis')
        endava = '/api/v2/workspaces/' + ENDAVA
        cap = client.get(endava + '/capabilities').json()
        expect(not cap['prediction_ready'] and all(not t['trained_labels'] for t in cap['tasks']), 'Endava manual-only capability')
        endava_id = request('POST', endava + '/tickets', payload).json()['ticket_id']
        expect(request('PUT', endava + '/tickets/' + endava_id + '/decision', {
            'expected_version': '0', 'prediction_id': None, 'category': '0', 'ticket_type': '1', 'urgency': None}).status_code == 201,
            'Endava native manual decision')
        expect(client.get(endava + '/tickets/' + tid).status_code == 404, 'cross-profile ticket hidden')
        expect(client.get(endava + '/commands/' + predict_key, headers=headers).status_code == 404,
               'cross-profile command hidden')
    result = {'stage': '10.integration-smoke', 'status': 'passed', 'checks': checks, 'request_timings': timings,
              'ticket_ids': [tid, second, endava_id], 'new_fits': 0, 'validation_read': False, 'final_test_read': False,
              'scope': 'local integration; not accuracy, load testing, independent peer review or production acceptance'}
    name = 'smoke-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8] + '.json'
    with (HOME / name).open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
    return {'status': 'passed', 'checks': len(checks), 'report': str(HOME / name), 'new_fits': 0}


def add_cli(subparsers):
    parser = subparsers.add_parser('integration', help='Local Core/ML integration, no model training')
    parser.add_argument('action', choices=('configure', 'init-db', 'models-prepare', 'check', 'offline-on', 'offline-off', 'smoke'))


def dispatch(args, root):
    from services.ml_runtime import prepare, inspect, check_environment
    if args.action == 'configure':
        result = configure()
    elif args.action == 'init-db':
        result = init_db()
    elif args.action == 'models-prepare':
        result = prepare(ROOT, HOME / 'models')
    elif args.action == 'check':
        from services.core import settings_file
        from services.store import PostgresStore
        manifest, metadata, files, _ = inspect(HOME / 'models')
        check_environment(manifest, files)
        PostgresStore(settings_file()).epoch()
        result = {'status': 'configuration_and_artifacts_verified', 'model_objects_loaded': 0, 'new_fits': 0,
                  'validation_read': False, 'final_test_read': False}
    elif args.action in ('offline-on', 'offline-off'):
        HOME.mkdir(parents=True, exist_ok=True)
        flag = HOME / 'offline.flag'
        if args.action == 'offline-on':
            flag.touch(exist_ok=True)
        else:
            flag.unlink(missing_ok=True)
        result = {'status': args.action, 'new_fits': 0}
    else:
        result = smoke()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print('P10_' + args.action.upper().replace('-', '_') + '_OK_NO_FIT')
