"""Local, isolated fixtures for the three-role Polaris demo."""

import importlib.metadata
import io
import json
import os
import platform
import re
import secrets
import struct
from functools import lru_cache
from threading import Lock
from uuid import NAMESPACE_URL, uuid4, uuid5

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.errors import DuplicateDatabase

from services.demo_encoder import EncoderProcess
from services.protocol import ENDAVA, POLARIS, ROOT, ticket_text, validate


HOME = ROOT / 'artifacts/polaris-demo'
SETTINGS = HOME / 'settings.json'
NAMES = {'customer': 'Анна Волкова', 'operator': 'Илья Морозов', 'manager': 'Марина Белова'}
TICKETS = (
    (POLARIS, 'sign-in', 'Sign-in link has expired',
     'The sign-in link for my demo workspace expired before I could use it.', None),
    (POLARIS, 'invoice', 'Download a sample invoice',
     'I need a copy of my sample invoice for the team workspace.', {'department': 'sales_success', 'priority': 'low'}),
    (ENDAVA, 'endava-print', 'Office printer is offline',
     'The training office printer is offline after a restart. Please route this sample incident.', None),
    (ENDAVA, 'endava-vpn', 'VPN drops in the training office',
     'The demo VPN disconnects every few minutes while using the training workspace.',
     {'category': '4', 'ticket_type': '0', 'urgency': '1'}),
    (ENDAVA, 'endava-access', 'Request access to the training workspace',
     'Please grant read access to the training workspace for a new member of our demo team.', None),
    (ENDAVA, 'endava-outlook-failure', 'Outlook fails to send and receive email',
     'Since this morning Outlook shows error 0x8004010F on send and receive. '
     'The mailbox worked yesterday. The problem still occurs after restarting Outlook and the computer.', None),
    (ENDAVA, 'endava-desktop-crash', 'Windows blue screen on startup',
     'My workstation crashes with a blue screen after the latest Windows update. '
     'It restarts repeatedly and I cannot log in. There is no workaround.', None),
    (ENDAVA, 'endava-application-outage', 'Application unavailable for the whole team',
     'The application returns an internal server error when we sign in. '
     'Everyone in the office is affected, and the service was working this morning.', None),
)

BENCHMARK = ROOT / 'runs/p097r5fit-20261127T092105Z-066a06d8'
BENCHMARK_SHA = 'e664c29d2e4ee656ed31c8edb695d3a49d879e47ab529f67eb73e1d837ca4e63'
ENDAVA_MODELS = {'category': 'R4-EC04', 'ticket_type': 'ET-F03-W04-R00-M01-N00', 'urgency': 'R4-EU04'}
ENDAVA_ANCHORS = {'category': ('EC', 'R02', 'R2-EC01', 90000),
                  'urgency': ('EU', 'R00', 'EU-F05-W03-R00-M00-N00', 60000)}
ENDAVA_SOURCES = (
    'src/data_pipeline.py', 'src/text.py', 'src/ml/optimization.py', 'src/ml/baseline96.py',
    'src/ml/classification_metrics.py', 'src/ml/classifiers.py', 'src/ml/config.py',
    'src/ml/cv_protocol.py', 'src/ml/dataset.py', 'src/ml/endava_data.py',
    'src/ml/evaluation.py', 'src/ml/profiles.py',
)


@lru_cache(maxsize=2)
def endava_demo_models(*, linux_probe=False):
    import joblib
    from services.ml_runtime import checked, require

    manifest = json.loads(checked(BENCHMARK, 'manifest.json', BENCHMARK_SHA))
    files = manifest['files']
    metadata = json.loads(checked(BENCHMARK, 'metadata.json', files['metadata.json']))
    previous = metadata['previous']
    environment = previous['cpu_environment']
    target = ('Linux', 'x86_64') if linux_probe else ('Windows', 'AMD64')
    require((platform.system(), platform.machine()) == target and struct.calcsize('P') == 8
            and platform.python_implementation() == 'CPython'
            and platform.python_version() == environment['python'], 'Endava benchmark platform mismatch')
    for package, version in environment.items():
        if package not in ('platform', 'python'):
            require(importlib.metadata.version(package) == version, 'Endava benchmark package mismatch: ' + package)
    source_pins = previous['historical']['legacy']['source_sha256']
    for name in ENDAVA_SOURCES:
        checked(ROOT, name, source_pins[name])

    registry = json.loads(checked(BENCHMARK, 'registry.json', files['registry.json']))
    records = {row['id']: row for row in registry}
    result = {}
    for field, model_id in ENDAVA_MODELS.items():
        record = records[model_id]
        require(record['status'] == 'completed' and 'C' in record['common_runtime_benchmark_profile_ids'],
                'Endava candidate is not part of benchmark C')
        expected_spec = None
        if field in ENDAVA_ANCHORS:
            task, regularization, anchor, _ = ENDAVA_ANCHORS[field]
            recipe = dict(task=task, encoder='S02', representation='J02', multiplier=1.0,
                          sparse_anchor=anchor, weight='W03', reg=regularization, model='M00', norm='N00')
            require(record['spec'] == recipe, 'Endava registry feature recipe mismatch: ' + model_id)
            expected_spec = {'id': model_id, **recipe}
        name = 'artifacts/' + model_id + '.joblib'
        artifact = joblib.load(io.BytesIO(checked(BENCHMARK, name, files[name])))
        require(artifact['id'] == model_id and artifact['spec'] == expected_spec, 'Unexpected Endava benchmark pipeline')
        pipeline = artifact['pipeline']
        require(set(map(str, pipeline['classifier'].classes_)) == set(record['metrics']['labels']),
                'Unexpected Endava benchmark output classes')
        result[field] = pipeline
    return result


class DemoEndava:
    def __init__(self, *, linux_probe=False):
        self.encoder = EncoderProcess(linux_probe=linux_probe)
        self.linux_probe = linux_probe
        self.lock = Lock()

    def close(self):
        with self.lock:
            self.encoder.close()

    def predict_labels(self, subject, text, *, include_ungated_urgency=False):
        import numpy as np
        import pandas as pd
        from scipy.sparse import csr_matrix, hstack, issparse
        from threadpoolctl import threadpool_limits
        from services.ml_runtime import require

        frame = pd.DataFrame([{'subject': subject, 'text': text}])
        with self.lock, threadpool_limits(limits=1):
            models = endava_demo_models(linux_probe=self.linux_probe)
            ticket_type = str(models['ticket_type'].predict(frame)[0])
            require(ticket_type in ('0', '1'), 'Unexpected Endava ticket type')
            embedding = np.asarray(self.encoder(subject, text), dtype=np.float32).reshape(1, -1)
            require(embedding.shape == (1, 768) and np.isfinite(embedding).all()
                    and np.isclose(np.linalg.norm(embedding), 1, atol=2e-5), 'Invalid Endava S02/J02 vector')

            def hybrid(field):
                pipeline = models[field]
                sparse = pipeline['features'].transform(frame)
                classifier = pipeline['classifier']
                require(issparse(sparse) and 0 < sparse.shape[1] <= ENDAVA_ANCHORS[field][3]
                        and np.isfinite(sparse.data).all() and (sparse.data >= 0).all()
                        and sparse.shape[1] + 768 == classifier.n_features_in_, 'Invalid Endava feature dimensions')
                combined = hstack((sparse, csr_matrix(embedding)), format='csr', dtype=sparse.dtype)
                index = classifier.predict_proba(combined)[0].argmax()
                return str(classifier.classes_[index])

            category = hybrid('category')
            urgency = hybrid('urgency') if ticket_type == '0' or include_ungated_urgency else None
            values = {'category': category, 'ticket_type': ticket_type,
                      'urgency': urgency if ticket_type == '0' else None}
        if include_ungated_urgency:
            values['urgency_before_type_gate'] = urgency
        return values

    def suggest(self, subject, text):
        values = self.predict_labels(subject, text)
        validate('EndavaDecisionInput', {**values, 'expected_version': '0', 'prediction_id': None})
        reason = ('Срочность рассчитана для инцидента.' if values['ticket_type'] == '0'
                  else 'Для запроса на обслуживание срочность не применяется.')
        return {**values, 'models': ENDAVA_MODELS, 'reason': reason}


def local_connection(database_url):
    options = conninfo_to_dict(database_url)
    loopback = {'127.0.0.1', '::1', 'localhost'}
    if options.get('host') not in loopback or options.get('hostaddr', '127.0.0.1') not in loopback:
        raise ValueError('Demo requires a local PostgreSQL connection')
    return options


def demo_settings():
    if not SETTINGS.is_file():
        raise ValueError('Run integration demo-init first')
    settings = json.loads(SETTINGS.read_text(encoding='utf-8'))
    options = local_connection(settings['database_url'])
    if settings.get('demo') is not True or not re.fullmatch(r'polaris_demo_[0-9a-f]{20}', options.get('dbname', '')):
        raise ValueError('Demo requires its own generated database')
    return settings, options


def accounts_by_role():
    data = json.loads((HOME / 'access/accounts.json').read_text(encoding='utf-8'))
    accounts = {account['role']: account for account in data['accounts']}
    if len(data['accounts']) != len(NAMES) or set(accounts) != set(NAMES):
        raise ValueError('Unexpected demo accounts; run integration demo-init')
    return {role: accounts[role] for role in NAMES}


def initialize_demo():
    from services.access import initialize_accounts
    from services.core import settings_file
    from services.management import init_db
    from services.store import PostgresStore

    if not SETTINGS.exists():
        database_url = os.environ.get('POLARIS_DATABASE_URL') or settings_file()['database_url']
        options = local_connection(database_url)
        options['dbname'] = 'polaris_demo_' + uuid4().hex[:20]
        settings = {'identity_adapter': 'local-password-roles', 'database_url': make_conninfo(**options),
                    'demo': True, 'operator_id': str(uuid4()), 'fingerprint_key': secrets.token_hex(32)}
        HOME.mkdir(parents=True, exist_ok=True)
        with SETTINGS.open('x', encoding='utf-8') as stream:
            json.dump(settings, stream, indent=2)

    settings, options = demo_settings()
    database = options['dbname']
    with psycopg.connect(make_conninfo(**{**options, 'dbname': 'postgres'}), autocommit=True) as admin:
        try:
            admin.execute(sql.SQL('CREATE DATABASE {}').format(sql.Identifier(database)))
        except DuplicateDatabase:
            pass
    init_db(database_url=settings['database_url'])
    initialize_accounts(HOME / 'access', settings, display_names=NAMES)
    accounts = accounts_by_role()
    store = PostgresStore(settings)
    epoch = store.epoch()
    for profile, code, subject, text, assignment in TICKETS:
        customer = profile == POLARIS
        creator = accounts['customer' if customer else 'operator']
        body = ticket_text({'subject': subject, 'text': text})
        key = str(uuid5(NAMESPACE_URL, f'polaris-demo/{code}/create'))
        result = store.admit(creator['id'], epoch, key, profile, 'create', None, body, customer=customer)
        status, receipt = result['response']
        if status != 201:
            raise ValueError(f'Demo ticket {code} could not be created: {status}')
        if assignment is None:
            continue
        schema = 'PolarisDecisionInput' if customer else 'EndavaDecisionInput'
        decision = validate(schema, {**assignment, 'expected_version': '0', 'prediction_id': None})
        decision_key = str(uuid5(NAMESPACE_URL, f'polaris-demo/{code}/decision'))
        result = store.admit(accounts['operator']['id'], epoch, decision_key,
                             profile, 'save_decision', receipt['ticket_id'], decision)
        if result['response'][0] != 201:
            raise ValueError(f'Demo ticket {code}: decision could not be saved')
    return {'status': 'demo_ready', 'database': database, 'accounts': list(accounts), 'example_tickets': len(TICKETS),
            'url': 'http://127.0.0.1:8012/', 'new_fits': 0}


def create_demo_app():
    from services.core import create_app

    settings, _ = demo_settings()
    return create_app(settings=settings, demo_accounts=accounts_by_role())
