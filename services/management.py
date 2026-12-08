"""Один CLI подготовки и проверки интеграции №10; команды исполняет пользователь."""
import hashlib
import html
import importlib.metadata
import json
import math
import os
import platform
import secrets
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
POLARIS, ENDAVA = 'polaris-support-v1', 'endava-native-v1'

HOME = ROOT / 'artifacts/praktikum10'
EVIDENCE_FORMAT = 'polaris-praktikum10-evidence/2'
EVIDENCE_SOURCES = (
    'services/__init__.py', 'services/management.py', 'services/core.py', 'services/store.py', 'services/protocol.py',
    'services/access.py', 'tests/test_access.py', 'frontend/src/pages/dashboard/Dashboard.tsx',
    'tests/test_customer_portal.py', 'frontend/src/pages/customer/CustomerPortal.tsx',
    'services/ml.py', 'services/ml_runtime.py', 'scripts/project.py', 'tests/test_praktikum10.py',
    'frontend/src/pages/workspace/Workspace.tsx', 'frontend/src/shared/api.ts',
    'frontend/src/entities/ticket.ts', 'frontend/src/app/main.tsx', 'frontend/src/app/style.css',
    'frontend/src/features/command/machine.ts', 'frontend/index.html', 'frontend/tsconfig.json',
    'frontend/package.json', 'frontend/package-lock.json',
    'contracts/public-api-v2.openapi.yaml', 'contracts/internal-ml-v2.openapi.yaml',
    'contracts/domain-profiles.json', 'contracts/validation-policy.json', 'contracts/errors-v2.json',
    'contracts/public-api.openapi.yaml',
    'docs/08-api-storage-ui/dual-profile/database/schema-v2.sql', 'requirements-integration.txt', 'requirements-lock.txt',
)


def source_fingerprints():
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in EVIDENCE_SOURCES}


def write_evidence(prefix, result):
    HOME.mkdir(parents=True, exist_ok=True)
    revision = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True,
                              text=True, timeout=10, check=False)
    result.update(format=EVIDENCE_FORMAT, recorded_at=datetime.now(timezone.utc).isoformat(),
        git_commit=revision.stdout.strip() if revision.returncode == 0 else None,
        source_sha256=source_fingerprints(), new_fits=0, new_feature_fits=0, calibration_fits=0,
        validation_read=False, final_test_read=False, independent_review='not_run')
    result['environment'] = {'python': platform.python_version(), 'packages': {
        name: importlib.metadata.version(name) for name in
        ('fastapi', 'uvicorn', 'starlette', 'pydantic', 'psycopg', 'scikit-learn', 'pandas', 'joblib', 'argon2-cffi')}}
    name = prefix + '-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8] + '.json'
    path = HOME / name
    with path.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
    return path


def direct_prediction(payload):
    process = subprocess.run([sys.executable, '-B', '-I', str(ROOT / 'services/ml_runtime.py'), '--direct'],
        input=json.dumps(payload, ensure_ascii=False).encode('utf-8'), capture_output=True, timeout=45, check=True)
    return json.loads(process.stdout)


def prediction_parity(prediction, direct):
    version = direct['model_version']
    if prediction.get('profile_id') != POLARIS or prediction.get('bundle_id') != 'polaris-p09-0.1.0-prep.2' \
            or prediction.get('taxonomy_version') != '1.0.0' or prediction.get('score_type') != 'raw_class_probability' \
            or prediction.get('task_model_versions') != {'department': version, 'priority': version} \
            or direct.get('score_type') != 'raw_class_probability' or direct.get('native_score_types') != {
                'department': 'raw_probability_not_calibrated', 'priority': 'raw_margin_confidence_null'}:
        raise ValueError('API/direct provenance or score semantics mismatch')
    for task in ('department', 'priority'):
        if prediction[task] != direct[task]:
            raise ValueError('API/direct label mismatch: ' + task)
    if prediction['model_version'] != direct['model_version']:
        raise ValueError('API/direct model version mismatch')
    a, b = prediction['department_confidence'], direct['scores']['department']
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
           or not 0 <= v <= 1 for v in (a, b)) or abs(a - b) > 1e-12:
        raise ValueError('API/direct LR probability mismatch')
    if prediction['priority_confidence'] is not None or direct['scores']['priority'] is not None:
        raise ValueError('SVC confidence must remain null')
    return [{'task': task, 'api': prediction[task], 'direct': direct[task], 'matches': True}
            for task in ('department', 'priority')]


def unchanged_decision(before, after):
    fields = ('id', 'profile_id', 'department', 'priority', 'prediction_id', 'operator_id', 'created_at', 'revision')
    if not before or not after or any(field not in before or before[field] != after.get(field) for field in fields):
        raise ValueError('Manual decision changed after model recovery')
    return True


def compare_ticket(ticket_id):
    """Вход, чтение существующего ID и отдельный predict; без бизнес-записей или CSV."""
    import httpx
    from services.protocol import validate
    tid = str(UUID(str(ticket_id)))
    with httpx.Client(base_url='http://127.0.0.1:8000', trust_env=False, timeout=15) as client:
        authenticated(client)
        response = client.get('/api/v2/workspaces/' + POLARIS + '/tickets/' + tid)
        response.raise_for_status()
        detail = validate('PolarisDetail', response.json())
    if detail['ticket']['id'] != tid:
        raise ValueError('Unexpected ticket ID')
    prediction = detail['latest_prediction']
    if prediction is None:
        raise ValueError('The ticket has no prediction. Request it in the application first.')
    payload = {name: detail['ticket'][name] for name in ('subject', 'text')}
    comparisons = prediction_parity(prediction, direct_prediction(payload))
    for item in comparisons:
        print(item['task'], item['direct'], 'совпало')
    path = write_evidence('compare', {'stage': '10.existing-ticket-comparison', 'status': 'passed',
        'ticket_id': tid, 'stored_input_used': True, 'model_version': prediction['model_version'],
        'comparisons': comparisons, 'ticket_snapshot': detail,
        'scope': 'existing runtime ticket; read-only API plus isolated direct inference; not accuracy'})
    return {'status': 'passed', 'ticket_id': tid, 'report': str(path), 'comparisons': comparisons, 'new_fits': 0}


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


def init_db(*, database_url=None):
    import psycopg
    if database_url is None:
        from services.core import settings_file
        database_url = settings_file()['database_url']
    path = ROOT / 'docs/08-api-storage-ui/dual-profile/database/schema-v2.sql'
    raw = path.read_bytes()
    text = raw.decode('utf-8-sig').replace('\r\n', '\n')
    pin = hashlib.sha256(text.encode('utf-8')).hexdigest()
    with psycopg.connect(database_url) as db:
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
    checks, timings, check_results, cases = [], [], [], {}
    def expect(condition, name):
        if not condition:
            raise ValueError('Integration check failed: ' + name)
        checks.append(name)
        check_results.append({'check': name, 'expected': True, 'actual': True})
    with httpx.Client(base_url='http://127.0.0.1:8000', trust_env=False, timeout=15) as client:
        session = authenticated(client)['session']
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
        path = prefix + '/tickets/' + tid
        response = client.get(path)
        expect(response.status_code == 200, 'created ticket can be read')
        initial = response.json()
        expect(initial['ticket']['subject'] == payload['subject'] and initial['ticket']['text'] == payload['text']
               and initial['latest_prediction'] is None and initial['current_decision'] is None,
               'text is stored before prediction and decision')
        blank = request('POST', prefix + '/tickets', {**payload, 'text': ' '})
        expect(blank.status_code == 422 and any(e['field'] == 'text' for e in blank.json().get('errors', [])),
               'blank text rejected with field explanation')
        missing = client.get(prefix + '/tickets/' + str(uuid4()))
        expect(missing.status_code == 404 and missing.json()['code'] == 'TICKET_NOT_FOUND',
               'unknown valid ticket ID returns 404')
        expect(request('POST', prefix + '/tickets', payload, key).json() == created.json(), 'create replay keeps ticket ID')
        mismatch = request('POST', prefix + '/tickets', {**payload, 'subject': payload['subject'] + '!'}, key)
        expect(mismatch.status_code == 422 and mismatch.json()['code'] == 'IDEMPOTENCY_KEY_MISMATCH', 'changed payload rejected')
        predict_key = str(uuid4())
        predicted = request('POST', path + '/predict', key=predict_key)
        expect(predicted.status_code == 200, 'normal prediction')
        prediction = predicted.json()['prediction']
        expect(prediction['priority_confidence'] is None, 'SVC confidence stays null')
        expect(request('POST', path + '/predict', key=predict_key).json() == predicted.json(), 'prediction replay keeps operation')
        receipt = client.get(prefix + '/commands/' + predict_key, headers=headers)
        expect(receipt.status_code == 200 and receipt.json()['status'] == 'succeeded'
               and receipt.json()['result'] == predicted.json(), 'command lookup returns original prediction receipt')
        predicted_detail = client.get(path).json()
        expect(predicted_detail['latest_prediction'] == prediction and predicted_detail['current_decision'] is None,
               'prediction is persisted before operator decision')
        stored_input = {name: predicted_detail['ticket'][name] for name in ('subject', 'text')}
        direct = direct_prediction(stored_input)
        comparisons = prediction_parity(prediction, direct)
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
        invalid = request('PUT', path + '/decision', {**decision,
            'expected_version': detail['decision_version'], 'priority': 'очень срочно'})
        expect(invalid.status_code == 422 and any(e['field'] == 'priority' for e in invalid.json().get('errors', [])),
               'unknown priority rejected with 422')
        after_invalid = client.get(path).json()
        expect(after_invalid['current_decision'] == detail['current_decision']
               and after_invalid['latest_prediction'] == prediction,
               'invalid decision preserves previous decision and prediction')
        cases['normal'] = {'after_creation': initial, 'after_prediction': predicted_detail,
            'after_decision': detail, 'after_invalid_decision': after_invalid,
            'invalid_decision_status': invalid.status_code, 'comparisons': comparisons,
            'direct_input_source': 'stored_ticket_GET'}
        second = request('POST', prefix + '/tickets', payload).json()['ticket_id']
        second_path = prefix + '/tickets/' + second
        nonce = secrets.token_hex(16)
        with flag.open('x', encoding='utf-8') as stream:
            stream.write(nonce)
        try:
            cached = request('POST', path + '/predict', key=predict_key)
            expect(cached.status_code == 200 and cached.json() == predicted.json(),
                   'saved prediction command replay survives outage')
            failed_key = str(uuid4())
            failed = request('POST', second_path + '/predict', key=failed_key)
            expect(failed.status_code == 503 and failed.json()['effect_status'] == 'not_applied', 'ML failure terminalized')
            expect(request('POST', second_path + '/predict', key=failed_key).json() == failed.json(),
                   'failed prediction replay keeps terminal outcome')
            receipt = client.get(prefix + '/commands/' + failed_key, headers=headers)
            expect(receipt.status_code == 200 and receipt.json()['status'] == 'failed'
                   and receipt.json()['result'] == failed.json(), 'failed command is durably discoverable')
            failure_card = client.get(second_path).json()
            expect(failure_card['ticket']['subject'] == payload['subject']
                   and failure_card['ticket']['text'] == payload['text']
                   and failure_card['latest_prediction'] is None and failure_card['current_decision'] is None,
                   '503 leaves stored text and no prediction or decision')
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
        recovered = client.get(second_path).json()
        expect(recovered['current_decision']['prediction_id'] is None,
               'new prediction does not rewrite manual decision basis')
        expect(unchanged_decision(row['current_decision'], recovered['current_decision']),
               'full manual decision survives recovery')
        expect(recovered['latest_prediction'] == restored.json()['prediction'],
               'restored prediction is persisted')
        cases['manual'] = {'failure_status': failed.status_code, 'after_503': failure_card,
            'before_recovery': row, 'after_recovery': recovered}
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
    result = {'stage': '10.integration-smoke', 'status': 'passed', 'checks': checks,
              'check_results': check_results, 'cases': cases, 'request_timings': timings,
              'ticket_ids': [tid, second, endava_id], 'new_fits': 0, 'validation_read': False, 'final_test_read': False,
              'browser_review': 'pending', 'demonstration_input': 'published_anonymized_contract_example_not_demo10',
              'scope': 'local integration; not accuracy, load testing, independent peer review or production acceptance'}
    report = write_evidence('smoke', result)
    return {'status': 'passed', 'checks': len(checks), 'report': str(report), 'new_fits': 0}


def validate_submission(report):
    if report.get('format') != EVIDENCE_FORMAT or report.get('stage') != '10.integration-smoke' \
            or report.get('status') != 'passed':
        raise ValueError('A successful expanded smoke report is required; historical reports remain unchanged')
    if any(report.get(name) != 0 for name in ('new_fits', 'new_feature_fits', 'calibration_fits')) \
            or report.get('validation_read') is not False or report.get('final_test_read') is not False:
        raise ValueError('Unexpected evidence scope')
    required = {'blank text rejected with field explanation', 'unknown valid ticket ID returns 404',
        'unknown priority rejected with 422', 'invalid decision preserves previous decision and prediction',
        '503 leaves stored text and no prediction or decision', 'full manual decision survives recovery',
        'restored prediction is persisted', 'API/direct labels and version parity'}
    checks = report.get('check_results', [])
    if not checks or any(c.get('expected') is not True or c.get('actual') is not True for c in checks) \
            or not required.issubset({c['check'] for c in checks}):
        raise ValueError('Required lesson checks are missing')
    normal, manual = report['cases']['normal'], report['cases']['manual']
    card = normal['after_decision']
    if normal['direct_input_source'] != 'stored_ticket_GET' or normal['invalid_decision_status'] != 422 \
            or normal['after_invalid_decision']['current_decision'] != card['current_decision'] \
            or card['latest_prediction']['priority'] == card['current_decision']['priority']:
        raise ValueError('Normal route or invalid-priority evidence is incomplete')
    if len(normal['comparisons']) != 2 or {c['task'] for c in normal['comparisons']} != {'department', 'priority'} \
            or any(c.get('matches') is not True or c['api'] != c['direct'] for c in normal['comparisons']):
        raise ValueError('Both target comparisons are required')
    before, after = manual['before_recovery'], manual['after_recovery']
    if manual['failure_status'] != 503 or manual['after_503']['latest_prediction'] is not None \
            or after['latest_prediction'] is None or before['ticket'] != after['ticket'] \
            or before['ticket']['id'] != manual['after_503']['ticket']['id']:
        raise ValueError('Failure/recovery snapshots are inconsistent')
    unchanged_decision(before['current_decision'], after['current_decision'])


def submission_html(report):
    esc = lambda value: html.escape(str(value))
    environment = report.get('environment', {})
    normal, manual = report['cases']['normal'], report['cases']['manual']
    card = normal['after_decision']
    pred = card['latest_prediction']
    def table(rows):
        return '<table>' + ''.join('<tr><th>' + esc(name) + '</th><td>' + esc(value) + '</td></tr>'
                                  for name, value in rows) + '</table>'
    def decision_rows(decision):
        return [(name, decision[name]) for name in ('department', 'priority', 'operator_id', 'created_at', 'revision', 'prediction_id')]
    comparison = '; '.join(c['task'] + ': ' + c['api'] + ' = ' + c['direct'] + ' (совпало)'
                           for c in normal['comparisons'])
    checks = '<details><summary>Проверки: ' + str(len(report['check_results'])) + '</summary>' + table(
        [(c['check'], 'ожидалось: true; получено: true') for c in report['check_results']]) + '</details>'
    return ('<!doctype html><html lang="ru"><meta charset="utf-8"><title>Практикум 10: проверка интеграции</title>'
        '<style>body{font:16px/1.5 system-ui;max-width:980px;margin:32px auto;padding:0 20px;color:#17263d}'
        'table{border-collapse:collapse;width:100%;margin:12px 0}th,td{border:1px solid #c8ceda;padding:8px;text-align:left;overflow-wrap:anywhere}'
        'th{width:32%}pre{white-space:pre-wrap;overflow-wrap:anywhere}h1,h2{line-height:1.2}</style>'
        '<h1>Практикум 10: проверка интеграции</h1>'
        '<p>Свои frozen модели Polaris №9; опубликованный обезличенный пример контракта №8. Demo-10 не использовалась.</p>'
        + table([('Дата проверки UTC', report['recorded_at']), ('Базовый commit', report['git_commit']),
                 ('Python', environment.get('python', 'см. JSON')),
                 ('Библиотеки', '; '.join(name + ' ' + version for name, version in environment.get('packages', {}).items())),
                 ('Версия моделей', pred['model_version']), ('Bundle', pred['bundle_id']),
                 ('Новые обучения', 0), ('Browser review / проверка другим участником', 'не подтверждены')])
        + '<h2>Обычный маршрут</h2>' + table([('ID', card['ticket']['id']),
            ('Тема', card['ticket']['subject']), ('Текст', card['ticket']['text']),
            ('Модель: department / priority', pred['department'] + ' / ' + pred['priority']),
            ('Department: оценка без калибровки', pred['department_confidence']),
            ('Priority: оценка', 'null; LinearSVC decision margin не превращается в confidence'),
            ('API / прямой вызов', comparison)]) + table(decision_rows(card['current_decision']))
        + '<p>Неизвестный приоритет: 422; прежнее корректное решение и прогноз сохранены.</p>'
        '<h2>Отказ и восстановление</h2>' + table([('ID', manual['before_recovery']['ticket']['id']),
            ('После отказа', '503; текст сохранён; latest_prediction=null'),
            ('После восстановления', '200; прогноз с версией сохранён; решение полностью совпало')])
        + '<h3>Ручное решение до восстановления</h3>' + table(decision_rows(manual['before_recovery']['current_decision']))
        + '<h3>То же решение после восстановления</h3>' + table(decision_rows(manual['after_recovery']['current_decision']))
        + checks + '<h2>Границы результата</h2><p>Это проверка интеграции, не accuracy, нагрузочная проверка '
        'или независимая рецензия. Значения в HTML получены из API; browser reload проверяется отдельно. '
        'Git commit указан на момент запуска; точные исполненные источники закреплены SHA в JSON. '
        'Новых fit, calibration и доступа к validation/final нет.</p></html>')


def submission(report_path=None):
    candidates = sorted(HOME.glob('smoke-*.json'))
    if report_path is None:
        if not candidates:
            raise ValueError('Run the expanded smoke check first')
        report_path = candidates[-1]
    path = Path(report_path).absolute()
    if not path.resolve().is_relative_to(HOME.resolve()) or path.is_symlink() \
            or not path.name.startswith('smoke-') or path.suffix != '.json' or path.stat().st_size > 4 * 1024**2:
        raise ValueError('Select a local integration smoke report')
    raw = path.read_bytes()
    report = json.loads(raw)
    validate_submission(report)
    if report['source_sha256'] != source_fingerprints():
        raise ValueError('Execution sources changed after the smoke report; evidence cannot be relabelled')
    content = {
        'summary.html': submission_html(report).encode('utf-8'),
        'evidence/smoke.json': raw,
        'README.txt': ('Пакет доказательств №10; код и модели запускаются из repository по docs/10-integration/README.md.\n'
            'Модели, пароли и datasets в этот ZIP не входят.\n'
            'Откройте summary.html. В evidence/smoke.json сохранены фактические состояния двух заявок.\n'
            'Проверка другим участником и полный UI review ещё не подтверждены.\n').encode('utf-8'),
    }
    manifest = {'format': 'polaris-praktikum10-submission-evidence/1',
        'status': 'evidence_prepared_reviews_pending',
        'files': {name: {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()} for name, data in content.items()},
        'new_fits': 0, 'validation_read': False, 'final_test_read': False, 'independent_review': 'not_run'}
    content['manifest.json'] = json.dumps(manifest, ensure_ascii=False, indent=2).encode('utf-8')
    name = 'Polaris_Praktikum10_Evidence_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid4().hex[:8] + '.zip'
    destination = HOME / 'submission'
    destination.mkdir(parents=True, exist_ok=True)
    archive = destination / name
    with ZipFile(archive, 'x', compression=ZIP_DEFLATED) as z:
        for member, data in content.items():
            z.writestr(member, data)
    with ZipFile(archive) as z:
        if set(z.namelist()) != set(content) or any(z.read(name) != data for name, data in content.items()):
            raise ValueError('Submission ZIP readback mismatch')
    return {'status': manifest['status'], 'zip': str(archive), 'sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
            'files': len(content), 'new_fits': 0, 'report': str(path)}


def authenticated(client, role='operator'):
    accounts = json.loads((HOME / 'access/accounts.json').read_text(encoding='utf-8'))['accounts']
    account = next(a for a in accounts if a['role'] == role)
    response = client.get('/api/v2/auth/challenge')
    response.raise_for_status()
    response = client.post('/api/v2/auth/login', json={k: account[k] for k in ('username', 'password')},
        headers={'X-CSRF-Token': response.json()['csrf_token']})
    if response.status_code != 200:
        raise ValueError('Account login failed; verify local access configuration')
    identity = response.json()
    if identity['user']['role'] != role or identity['session']['principal_id'] != account['id']:
        raise ValueError('Unexpected authenticated identity')
    return identity


def accounts_init():
    from services.access import initialize_accounts
    from services.core import settings_file
    settings = settings_file()
    result = initialize_accounts(HOME / 'access', settings)
    path = HOME / 'settings.json'
    if settings['identity_adapter'] != 'local-password-roles':
        backup = HOME / 'access/settings-before-access.json'
        if not backup.exists():
            with backup.open('x', encoding='utf-8') as stream:
                json.dump(settings, stream, indent=2)
        settings['identity_adapter'] = 'local-password-roles'
        temporary = HOME / ('settings-' + uuid4().hex + '.tmp')
        with temporary.open('x', encoding='utf-8') as stream:
            json.dump(settings, stream, indent=2)
        temporary.replace(path)
    return {**result, 'new_fits': 0}


def access_smoke():
    import httpx
    checks = []
    def expect(condition, name):
        if not condition:
            raise ValueError('Access check failed: ' + name)
        checks.append(name)
    with httpx.Client(base_url='http://127.0.0.1:8000', trust_env=False, timeout=15) as client:
        expect(client.get('/api/v2/auth/me').status_code == 401, 'anonymous identity rejected')
        expect(client.get('/api/v2/operations/overview').status_code == 401, 'anonymous dashboard rejected')
        operator = authenticated(client)
        expect(operator['user']['role'] == 'operator', 'operator identity')
        overview = client.get('/api/v2/operations/overview')
        expect(overview.status_code == 200 and overview.json()['team'] == [], 'operator cannot read team directory')
        csrf = {'X-CSRF-Token': operator['session']['csrf_token']}
        expect(client.post('/api/v1/session/logout', headers=csrf).status_code == 204, 'operator logout')
        expect(client.get('/api/v2/auth/me').status_code == 401, 'logout invalidates session')
        manager = authenticated(client, 'manager')
        expect(manager['user']['role'] == 'manager', 'manager identity')
        expect(manager['session']['capabilities']['save_decision'], 'manager decision permission')
        headers = {'X-CSRF-Token': manager['session']['csrf_token'],
            'X-Recovery-Epoch': manager['session']['recovery_epoch'], 'Idempotency-Key': str(uuid4())}
        response = client.post('/api/v2/workspaces/' + POLARIS + '/tickets',
                               headers=headers, json={'subject': 'Role check', 'text': 'Must not be created'})
        expect(response.status_code == 403, 'manager cannot create operator tickets')
        dashboard = client.get('/api/v2/operations/overview')
        expect(dashboard.status_code == 200 and len(dashboard.json()['team']) >= 2, 'manager team dashboard')
        client.post('/api/v1/session/logout', headers={'X-CSRF-Token': manager['session']['csrf_token']}).raise_for_status()
    report = write_evidence('access', {'stage': 'local-role-access', 'status': 'passed', 'checks': checks,
        'scope': 'authentication, role boundaries and read-only operational projection; no inference'})
    return {'status': 'passed', 'checks': len(checks), 'report': str(report), 'new_fits': 0}


def customer_smoke():
    """Two new runtime examples; ownership and role checks only, no ML calls."""
    import httpx
    checks = []
    def expect(condition, name):
        if not condition:
            raise ValueError('Customer channel check failed: ' + name)
        checks.append(name)
    base = 'http://127.0.0.1:8000'
    with httpx.Client(base_url=base, trust_env=False, timeout=15) as customer:
        expect(customer.get('/api/v2/customer/tickets').status_code == 401, 'anonymous customer inbox rejected')
        identity = authenticated(customer, 'customer')
        expect(identity['user']['role'] == 'customer', 'customer identity')
        expect(not any(identity['session']['capabilities'].values()), 'customer has no staff permissions')
        headers = {'X-CSRF-Token': identity['session']['csrf_token'],
            'X-Recovery-Epoch': identity['session']['recovery_epoch'], 'Idempotency-Key': str(uuid4())}
        body = {'subject': 'Customer portal integration check',
                'text': 'Please verify account access. Synthetic integration example.'}
        response = customer.post('/api/v2/customer/tickets', headers=headers, json=body)
        expect(response.status_code == 201, 'customer creates ticket')
        created = response.json()
        tid = created['ticket_id']
        expect(customer.post('/api/v2/customer/tickets', headers=headers, json=body).json() == created,
               'same customer key returns same ticket')
        detail = customer.get('/api/v2/customer/tickets/' + tid)
        expect(detail.status_code == 200 and detail.json()['subject'] == body['subject']
               and detail.json()['status'] == 'received', 'customer reads saved original request')
        expect(set(detail.json()) == {'id', 'subject', 'text', 'created_at', 'status', 'routed_at'},
               'customer projection excludes internal prediction and author fields')
        inbox = customer.get('/api/v2/customer/tickets')
        expect(inbox.status_code == 200 and any(t['id'] == tid for t in inbox.json()['items']), 'customer inbox contains own ticket')
        receipt = customer.get('/api/v2/customer/commands/' + headers['Idempotency-Key'], headers=headers)
        expect(receipt.status_code == 200 and receipt.json()['status'] == 'succeeded'
               and receipt.json()['result'] == created, 'customer command can be reconciled')
        expect(customer.get('/api/v2/workspaces').status_code == 403, 'customer cannot enumerate staff workspaces')
        expect(customer.get('/api/v2/operations/overview').status_code == 403, 'customer cannot read operations dashboard')
        with httpx.Client(base_url=base, trust_env=False, timeout=15) as operator:
            staff = authenticated(operator)
            prefix = '/api/v2/workspaces/' + POLARIS + '/tickets'
            expect(operator.get(prefix + '/' + tid).status_code == 200, 'customer ticket is in existing staff workflow')
            intake = operator.get(prefix + '/' + tid + '/intake')
            expect(intake.status_code == 200 and intake.json()['channel'] == 'customer_portal'
                   and intake.json()['customer']['id'] == identity['user']['id'], 'staff sees authoritative intake owner')
            staff_headers = {'X-CSRF-Token': staff['session']['csrf_token'],
                'X-Recovery-Epoch': staff['session']['recovery_epoch'], 'Idempotency-Key': str(uuid4())}
            internal = operator.post(prefix, headers=staff_headers, json={**body, 'subject': 'Internal access boundary check'})
            expect(internal.status_code == 201, 'internal comparison ticket created')
            expect(customer.get('/api/v2/customer/tickets/' + internal.json()['ticket_id']).status_code == 404,
                   'customer cannot read internal ticket by guessed ID')
            operator.post('/api/v1/session/logout', headers={'X-CSRF-Token': staff['session']['csrf_token']}).raise_for_status()
        customer.post('/api/v1/session/logout', headers={'X-CSRF-Token': identity['session']['csrf_token']}).raise_for_status()
    report = write_evidence('customer', {'stage': 'customer-intake', 'status': 'passed', 'checks': checks,
        'new_runtime_tickets': 2, 'scope': 'customer intake, idempotency, authoritative ownership and staff/customer isolation; no ML'})
    return {'status': 'passed', 'checks': len(checks), 'new_runtime_tickets': 2, 'report': str(report), 'new_fits': 0}


def add_cli(subparsers):
    parser = subparsers.add_parser('integration', help='Local Core/ML integration, no model training')
    parser.add_argument('action', choices=('configure', 'init-db', 'models-prepare', 'check', 'offline-on', 'offline-off',
                                         'smoke', 'compare', 'submission', 'accounts-init', 'access-smoke', 'customer-smoke'))
    parser.add_argument('--ticket', help='Existing Polaris UUID for compare')
    parser.add_argument('--report', help='Local expanded smoke JSON for submission')


def dispatch(args, root):
    from services.ml_runtime import prepare, inspect, check_environment
    if (args.action != 'compare' and args.ticket) or (args.action != 'submission' and args.report):
        raise ValueError('--ticket is for compare; --report is for submission')
    if args.action == 'configure':
        result = configure()
    elif args.action == 'accounts-init':
        result = accounts_init()
    elif args.action == 'access-smoke':
        result = access_smoke()
    elif args.action == 'customer-smoke':
        result = customer_smoke()
    elif args.action == 'init-db':
        result = init_db()
    elif args.action == 'models-prepare':
        result = prepare(ROOT, HOME / 'models')
    elif args.action == 'check':
        from services.core import settings_file
        from services.store import PostgresStore
        settings = settings_file()
        if settings.get('identity_adapter') != 'local-password-roles':
            raise ValueError('Run integration accounts-init before check or Core startup')
        manifest, metadata, files, _ = inspect(HOME / 'models')
        check_environment(manifest, files)
        store = PostgresStore(settings)
        store.epoch()
        if not store.access_ready():
            raise ValueError('Run integration accounts-init to prepare the customer channel')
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
    elif args.action == 'compare':
        if not args.ticket:
            raise ValueError('Provide --ticket UUID')
        result = compare_ticket(args.ticket)
    elif args.action == 'submission':
        result = submission(args.report)
    else:
        result = smoke()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print('P10_' + args.action.upper().replace('-', '_') + '_OK_NO_FIT')
