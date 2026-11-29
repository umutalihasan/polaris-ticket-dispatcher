"""9.7.F1-F3: упаковка готовых artifacts и технический review, без обучения."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import io
import json
import math
import os
from pathlib import Path, PurePosixPath
import platform
import re
import struct
import sys
import tempfile
import uuid
import zipfile
from datetime import datetime, timezone


ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'configs/praktikum09-delivery.json'
ADR32_SOURCE = 'docs/08-api-storage-ui/adr/ADR-32.md'
LEGACY_CONFIG_SHA = 'f394386826505dd328b4314065017b4546706a2b3359d7ba12e9a9e9f0599bb3'
F0_RUN = 'runs/p097polarisart-20261128T130614Z-6f748ae1'
TRUSTED_F0 = '72e91740c75bd47220b5ac4a8d25e5fed3311dfa4d94e729f5a8ee4a3ec7724b'
REGISTRY = 'runs/p097r5fix-20261127T103157Z-9d7d67e0/registry.json'
REGISTRY_SHA = '157bba6014cad38b082da17615c9d8f4db34fcb4619069ba88b64358f75e55d9'
FORMAT = 'polaris-course-bundle/1.0.0'
RUNTIME_ALLOWED = (
    'src/__init__.py', 'src/text.py', 'src/data_pipeline.py', 'src/ml/__init__.py',
    'src/ml/optimization.py', 'src/ml/baseline96.py', 'src/ml/classifiers.py',
    'src/ml/classification_metrics.py', 'src/ml/evaluation.py', 'src/ml/profiles.py',
    'src/ml/cv_protocol.py', 'src/ml/endava_data.py')
TASK_FILES = ('attempt.json', 'worker-started.json', 'fit-started.json',
              'fit-returned.json', 'result.json', 'monitor.json')
F0_FILES = {'metadata.json', 'plan.json', 'report.json', 'reload-smoke.json',
            'models/department.joblib', 'models/priority.joblib',
            *('tasks/' + t + '/' + n for t in ('PD', 'PP') for n in TASK_FILES)}
CANDIDATES = ('PD-F03-W04-R02-M00-N00', 'PP-F03-W03-R00-M01-N00', 'PP-F03-W03-R02-M00-N00')
MODEL_NAMES = ('department', 'priority')
MODEL_CONTROLS = {'batch_single_parity', 'input_order_invariance', 'deterministic_inference',
                  'F0_single_synthetic_golden_match', 'fresh_save_load_parity'}
CLASSES = {'department': ['engineering', 'kb_autoresolve', 'retention', 'sales_success', 'security_incident'],
           'priority': ['critical', 'high', 'low', 'medium']}
CONTRACTS = ('taxonomy.json', 'domain-profiles.json', 'validation-policy.json',
             'public-api.openapi.yaml', 'internal-ml.openapi.yaml',
             'public-api-v2.openapi.yaml', 'internal-ml-v2.openapi.yaml')
IMPLEMENTATION = ('src/artifact_bundle.py', 'src/process_monitor.py', 'scripts/project.py')
TARGETS = dict(polaris_macro_F1=.72, polaris_critical_recall=.8, category_macro=.72,
               type_macro=.72, urgency_macro=.72, oracle_u0_recall=.8, e2e_u0_recall=.8)
POLICY = dict(new_fits=0, calibration_fits=0, completed_fits=387, unused_nested_inner_fits=24,
              train_data_read=False, validation_read=False, final_test_read=False,
              formal_freeze_authorized=False, deployment_authorized=False, deployable=False,
              nested_verification='not_run', endava_research_cycle='completed', endava_acceptance='acceptance_not_met',
              overall_dual_profile_acceptance='acceptance_not_met')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')


def decode(raw):
    def reject(value):
        raise ValueError('Nonfinite JSON constant: ' + value)
    def pairs(values):
        result = {}
        for key, value in values:
            require(key not in result, 'Duplicate JSON key: ' + key)
            result[key] = value
        return result
    return json.loads(raw.decode('utf-8-sig'), parse_constant=reject, object_pairs_hook=pairs)


def safe_path(base, name):
    require(isinstance(name, str) and name, 'Empty path')
    p = PurePosixPath(name)
    require(not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name,
            'Unsafe relative path: ' + name)
    require(p.as_posix() == name and all(v not in ('', '.') for v in p.parts), 'Noncanonical path')
    base = Path(base).resolve()
    dest = base
    for part in p.parts:
        require(part == part.rstrip(' .'), 'Windows path alias')
        require(part.split('.')[0].upper() not in {'CON', 'PRN', 'AUX', 'NUL',
                *('COM' + str(i) for i in range(1, 10)), *('LPT' + str(i) for i in range(1, 10))}, 'Device path')
        dest /= part
        if dest.exists() or dest.is_symlink():
            stat = dest.lstat()
            require(not dest.is_symlink() and not getattr(stat, 'st_file_attributes', 0) & 0x400,
                    'Linked/reparse path: ' + name)
    require(dest.resolve().is_relative_to(base), 'Path escaped its root')
    return dest


def read(base, name, pin=None):
    p = safe_path(base, name)
    require(p.is_file() and p.stat().st_nlink == 1 and p.stat().st_size <= 16 * 1024 ** 2,
            'Missing/oversized/hardlinked file: ' + name)
    data = p.read_bytes()
    require(pin is None or sha(data) == pin, 'Fingerprint mismatch: ' + name)
    return data


def archived_source(base, name, pin):
    """Только SHA-pinned source: рабочая копия либо blob из локальной Git history."""
    suffix = PurePosixPath(name).suffix
    allowed = (name.startswith('docs/') and suffix == '.md') or (
        name.startswith(('src/ml/', 'scripts/', 'tests/', 'configs/'))
        and suffix in ('.py', '.txt', '.json'))
    require(allowed and isinstance(pin, str) and re.fullmatch('[0-9a-f]{64}', pin) is not None,
            'Unlisted historical source type or fingerprint')
    path = safe_path(base, name)
    if path.exists():
        return read(base, name, pin)
    index = decode(read(base, 'docs/archive-manifest.json'))
    entries = [item for item in index['files'] if item['path'] == name]
    require(index['schema'] == 'polaris-source-archive-v1'
            and re.fullmatch('[0-9a-f]{40}', index['source_commit']) is not None
            and len(entries) == 1 and entries[0]['sha256'] == pin
            and type(entries[0]['bytes']) is int and 0 <= entries[0]['bytes'] <= 16 * 1024**2,
            'Historical source not present in the source archive index')
    import subprocess
    result = subprocess.run(['git', '--no-replace-objects', 'show', index['source_commit'] + ':' + name],
                            cwd=base, capture_output=True, check=False, timeout=15)
    require(result.returncode == 0 and len(result.stdout) == entries[0]['bytes']
            and sha(result.stdout) == pin,
            'Pinned historical source unavailable; no automatic fetch, restore or execution')
    return result.stdout


def write_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(data)


def identifier(value):
    require(re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9._-]{0,78}[A-Za-z0-9])?', value) is not None,
            'Invalid bundle/execution ID')
    return value


def stamp():
    return datetime.now(timezone.utc).isoformat()


def configuration(root):
    c = decode(read(root, CONFIG))
    require(c['format'] == FORMAT and c['f0_run'] == F0_RUN and c['f0_manifest_sha256'] == TRUSTED_F0,
            'Untrusted F0/configuration identity')
    require(tuple(c['runtime_source_allowlist']) == RUNTIME_ALLOWED, 'Runtime source allowlist changed')
    require(c['policy'] == POLICY and c['selected_candidates'] == dict(zip(MODEL_NAMES, CANDIDATES[:2])),
            'Selection or zero-fit policy changed')
    require(c['acceptance_targets'] == TARGETS, 'Minimum acceptance targets changed')
    require(set(c['contract_sha256']) == {'contracts/' + n for n in CONTRACTS}, 'Contract allowlist changed')
    require(c['registry'] == dict(path=REGISTRY, sha256=REGISTRY_SHA), 'Historical registry allowlist changed')
    require(set(c['adr_evidence']) == {'ADR-32', 'CR-06'}
            and c['adr_evidence']['CR-06']['path'] == 'docs/08-api-storage-ui/review/corrections.md'
            and c['adr_evidence']['ADR-32']['path'] == ADR32_SOURCE, 'ADR evidence allowlist changed')
    require(re.fullmatch(r'\d+\.\d+\.\d+-prep\.\d+', c['version']) is not None, 'Invalid preparation version')
    require(c['supported_runtime'] == dict(os='Windows', machine='AMD64', implementation='CPython',
                                         python='3.15.2', bits=64, accelerator='cpu', threads=1),
            'Unsupported runtime declaration')
    require(c['score_tolerance'] == dict(rtol=0, atol=1e-12), 'Score tolerance changed')
    return c


def load_context(root):
    """Только точные источники и F0 artifacts. Нет dataset read/enumeration."""
    c = configuration(root)
    anchor = read(root, F0_RUN + '/manifest.json', TRUSTED_F0)
    f0 = decode(anchor)
    require(f0['status'] == 'completed' and f0['cumulative_completed_97_fits'] == 387
            and f0['unused_nested_inner_fits'] == 24 and set(f0['files']) == F0_FILES,
            'F0 completion/accounting mismatch')
    inputs = {F0_RUN + '/manifest.json': anchor, CONFIG: read(root, CONFIG)}
    files = {}
    for name, pin in f0['files'].items():
        raw = read(root, F0_RUN + '/' + name, pin)
        inputs[F0_RUN + '/' + name] = raw
        files[name] = raw
    metadata = decode(files['metadata.json'])
    for name, candidate in c['selected_candidates'].items():
        model = metadata['models'][name]
        require(model['candidate'] == candidate and model['classes'] == CLASSES[name], 'F0 model identity/order mismatch')
        require(model['model_sha256'] == f0['files']['models/' + name + '.joblib'], 'F0 model hash linkage')
    require(metadata['profile_id'] == 'polaris-support-v1' and metadata['cumulative_completed_97_fits'] == 387,
            'F0 scope mismatch')
    for name in RUNTIME_ALLOWED:
        inputs[name] = read(root, name, metadata['source_sha256'][name])
    for name, pin in c['contract_sha256'].items():
        if name in metadata['source_sha256']:
            require(pin == metadata['source_sha256'][name], 'F0 taxonomy/profile source pin changed')
        inputs[name] = read(root, name, pin)
    for ref in c['adr_evidence'].values():
        inputs[ref['path']] = archived_source(root, ref['path'], ref['sha256'])
    registry = read(root, c['registry']['path'], c['registry']['sha256'])
    inputs[c['registry']['path']] = registry
    by_id = {r['id']: r for r in decode(registry)}
    require(set(CANDIDATES) <= set(by_id), 'Historical alternatives missing')
    selected = [by_id[n] for n in CANDIDATES]
    for row in selected:
        require(row['status'] == 'completed' and row['metrics']['n'] == 16153, 'Historical OOF scope mismatch')
    for name in IMPLEMENTATION:
        inputs[name] = read(root, name)
    return c, anchor, files, metadata, inputs, selected


def roots(root, bundle_id):
    identifier(bundle_id)
    parent = safe_path(root, 'artifacts/praktikum09')
    return (safe_path(parent, 'bundles/' + bundle_id),
            safe_path(parent, 'receipts/' + bundle_id + '.json'))


def runtime_zip(inputs):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for name in RUNTIME_ALLOWED:
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, inputs[name])
    return stream.getvalue()


def check_runtime_zip(raw, source_pins):
    result = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        require(archive.namelist() == list(RUNTIME_ALLOWED), 'Runtime ZIP has unlisted/duplicate sources')
        for entry in archive.infolist():
            require(entry.file_size <= 1024 ** 2 and entry.external_attr >> 16 & 0o170000 != 0o120000,
                    'Invalid runtime ZIP member')
            content = archive.read(entry)
            require(sha(content) == source_pins[entry.filename], 'Runtime source fingerprint mismatch')
            result[entry.filename] = content
    return result


def prepare(root, bundle_id):
    c, anchor, files, f0_meta, inputs, selected = load_context(root)
    dest, receipt = roots(root, bundle_id)
    require(not dest.exists() and not receipt.exists(), 'Bundle ID already exists; no overwrite/retry')
    dest.mkdir(parents=True)
    payload = {'configuration.json': inputs[CONFIG], 'evidence/f0/manifest.json': anchor,
               'runtime/source.zip': runtime_zip(inputs),
               'runtime/source-manifest.json': encode({n: sha(inputs[n]) for n in RUNTIME_ALLOWED}),
               'environment/training-environment.json': encode(f0_meta['environment']),
               'environment/requirements-lock.txt': ('\n'.join(k + '==' + v for k, v in
                   sorted(f0_meta['environment'].items()) if k != 'python') + '\n').encode(),
               'evidence/historical-registry.json': inputs[c['registry']['path']],
               'evidence/historical-oof.json': encode(dict(scope='historical_adaptive_train_OOF',
                   independent_acceptance=False, source_sha256=c['registry']['sha256'], candidates=selected))}
    for name, raw in files.items():
        payload[name if name.startswith('models/') else 'evidence/f0/' + name] = raw
    for name in c['contract_sha256']:
        payload[name] = inputs[name]
    for key, ref in c['adr_evidence'].items():
        payload['evidence/' + key + '.md'] = inputs[ref['path']]
    payload['metadata.json'] = encode(dict(format=FORMAT, bundle_id=bundle_id,
        artifact_scope='polaris-support-v1', project_acceptance_scope='dual_profile',
        source_run=F0_RUN, source_manifest_sha256=TRUSTED_F0, models=f0_meta['models'],
        model_version=f0_meta['model_version'], taxonomy_version=f0_meta['taxonomy_version'],
        policy=POLICY, acceptance_targets=TARGETS, native_score_types=dict(department='raw_probability_not_calibrated',
            priority='raw_margin_confidence_null'),
        input_policy='historical_TextInput_join_N00; runtime admission is separate',
        train_pin_scope='inherited_F0_evidence_not_recomputed',
        implementation_sha256={n: sha(inputs[n]) for n in IMPLEMENTATION},
        training_authorization_from_F0_is_inert_historical_evidence=True))
    for name, raw in payload.items():
        write_new(safe_path(dest, name), raw)
    manifest = dict(format=FORMAT, bundle_id=bundle_id, version=c['version'], state='prepared',
                    supported_runtime=c['supported_runtime'], policy=POLICY,
                    files={n: dict(sha256=sha(b), bytes=len(b)) for n, b in sorted(payload.items())})
    manifest_bytes = encode(manifest)
    write_new(dest / 'manifest.json', manifest_bytes)
    adr_sources = {ref['path'] for ref in c['adr_evidence'].values()}
    for name, raw in inputs.items():
        reader = archived_source if name in adr_sources else read
        require(reader(root, name, sha(raw)) == raw, 'Input changed during bundle preparation')
    write_new(receipt, encode(dict(stage='9.7.F1', status='prepared', bundle_id=bundle_id,
        manifest_sha256=sha(manifest_bytes), timestamp=stamp(), policy=POLICY,
        input_sha256={n: sha(b) for n, b in inputs.items()}, model_objects_loaded=0)))
    return dict(bundle_id=bundle_id, manifest_sha256=sha(manifest_bytes), files=len(payload), policy=POLICY)


def verify_bundle(root, bundle_id):
    c = configuration(root)
    dest, receipt_path = roots(root, bundle_id)
    receipt = decode(read(receipt_path.parent, receipt_path.name))
    require(receipt['stage'] == '9.7.F1' and receipt['status'] == 'prepared'
            and receipt['bundle_id'] == bundle_id and receipt['policy'] == POLICY
            and receipt['model_objects_loaded'] == 0, 'Invalid preparation receipt')
    raw = read(dest, 'manifest.json', receipt['manifest_sha256'])
    manifest = decode(raw)
    require(manifest['format'] == FORMAT and manifest['state'] == 'prepared' and manifest['version'] == c['version']
            and manifest['policy'] == POLICY and manifest['bundle_id'] == bundle_id
            and manifest['supported_runtime'] == c['supported_runtime'], 'Bundle lifecycle/format mismatch')
    actual = set()
    for parent, dirs, names in os.walk(dest, followlinks=False):
        for name in dirs + names:
            safe_path(dest, (Path(parent) / name).relative_to(dest).as_posix())
        actual.update((Path(parent) / n).relative_to(dest).as_posix() for n in names)
    require(actual == set(manifest['files']) | {'manifest.json'}, 'Unexpected or missing bundle files')
    for name, item in manifest['files'].items():
        data = read(dest, name, item['sha256'])
        require(len(data) == item['bytes'], 'Bundle member size mismatch')
    prepared_config = read(dest, 'configuration.json', receipt['input_sha256'][CONFIG])
    if prepared_config != read(root, CONFIG):
        require(sha(prepared_config) == LEGACY_CONFIG_SHA, 'Bundle/configuration drift')
        migrated = decode(prepared_config)
        migrated['adr_evidence']['ADR-32']['path'] = ADR32_SOURCE
        require(migrated == c, 'Bundle/configuration drift beyond the archived ADR path')
    f0 = decode(read(dest, 'evidence/f0/manifest.json', TRUSTED_F0))
    require(set(f0['files']) == F0_FILES, 'F0 inventory drift')
    for name, pin in f0['files'].items():
        read(dest, name if name.startswith('models/') else 'evidence/f0/' + name, pin)
    f0_meta = decode(read(dest, 'evidence/f0/metadata.json'))
    meta = decode(read(dest, 'metadata.json'))
    require(meta['models'] == f0_meta['models'] and meta['policy'] == POLICY
            and meta['acceptance_targets'] == TARGETS, 'Model metadata changed')
    require(meta['format'] == FORMAT and meta['bundle_id'] == bundle_id
            and meta['artifact_scope'] == 'polaris-support-v1' and meta['project_acceptance_scope'] == 'dual_profile'
            and meta['source_run'] == F0_RUN and meta['source_manifest_sha256'] == TRUSTED_F0
            and meta['model_version'] == f0_meta['model_version']
            and meta['taxonomy_version'] == f0_meta['taxonomy_version'], 'Bundle metadata scope/version drift')
    require(meta['native_score_types'] == dict(department='raw_probability_not_calibrated',
            priority='raw_margin_confidence_null'), 'Native score metadata drift')
    for name, candidate in c['selected_candidates'].items():
        require(meta['models'][name]['candidate'] == candidate and meta['models'][name]['classes'] == CLASSES[name],
                'Selected model/class ordering drift')
    pins = decode(read(dest, 'runtime/source-manifest.json'))
    require(pins == {n: f0_meta['source_sha256'][n] for n in RUNTIME_ALLOWED}, 'Runtime source allowlist drift')
    check_runtime_zip(read(dest, 'runtime/source.zip'), pins)
    require(decode(read(dest, 'environment/training-environment.json')) == f0_meta['environment'], 'Training environment drift')
    lock = ('\n'.join(k + '==' + v for k, v in sorted(f0_meta['environment'].items()) if k != 'python') + '\n').encode()
    require(read(dest, 'environment/requirements-lock.txt') == lock, 'Dependency lock drift')
    for name, pin in c['contract_sha256'].items():
        if name in f0_meta['source_sha256']:
            require(pin == f0_meta['source_sha256'][name], 'F0 taxonomy/profile source pin changed')
        read(dest, name, pin)
    for key, ref in c['adr_evidence'].items():
        read(dest, 'evidence/' + key + '.md', ref['sha256'])
    registry = decode(read(dest, 'evidence/historical-registry.json', c['registry']['sha256']))
    expected = [next(r for r in registry if r['id'] == n) for n in CANDIDATES]
    oof = decode(read(dest, 'evidence/historical-oof.json'))
    require(oof == dict(scope='historical_adaptive_train_OOF', independent_acceptance=False,
                        source_sha256=c['registry']['sha256'], candidates=expected), 'Historical OOF drift')
    return c, dest, manifest, meta, sha(raw)


def confidence_display(value):
    if value is None:
        return dict(available=False, text='Оценка недоступна', prediction_failed=False)
    require(type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 1, 'Invalid confidence')
    return dict(available=True, text=f'{value:.1%}', prediction_failed=False)


def compare_snapshots(a, b, atol=1e-12):
    require(a['classes'] == b['classes'] and a['semantics'] == b['semantics'], 'Class/score semantics changed')
    require(len(a['labels']) == len(b['labels']) and a['labels'] == b['labels'], 'Prediction labels changed')
    require(len(a['scores']) == len(b['scores']) == len(a['labels']), 'Score row count changed')
    for x, y in zip(a['scores'], b['scores'], strict=True):
        require(len(x) == len(y) == len(a['classes']), 'Score columns changed')
        require(all(math.isfinite(v) and math.isfinite(w) and abs(v - w) <= atol for v, w in zip(x, y, strict=True)),
                'Prediction scores changed/nonfinite')


def selection_review(rows):
    by = {r['id']: r for r in rows}
    svc, lr = (by[n]['metrics'] for n in CANDIDATES[1:])
    a, b = svc['operational'], lr['operational']
    require(svc['n'] == lr['n'] == 16153 and a['tp'] + a['fn'] == b['tp'] + b['fn'] == 560,
            'Noncomparable historical scopes')
    require((a['fn'], a['fp'], b['fn'], b['fp']) == (3, 0, 1, 3), 'Historical cost-model inputs changed')
    return dict(selected=CANDIDATES[1], historical_alternative=CANDIDATES[2],
        scope='historical_adaptive_train_OOF_not_independent_acceptance',
        alternatives=[dict(id=n, macro=by[n]['metrics']['macro'], **{k: by[n]['metrics']['operational'][k]
                      for k in ('recall', 'precision', 'tp', 'fn', 'fp')}) for n in CANDIDATES[1:]],
        macro_advantage_SVC=svc['macro'] - lr['macro'], critical_recall_advantage_LR=b['recall'] - a['recall'],
        cost_model=dict(SVC='3*C_FN', LR='C_FN+3*C_FP',
            LR_lower_cost_when='C_FN/C_FP > 1.5, for C_FP>0', cost_weights_assigned=False,
            scope='observed critical FN/FP only; excludes other errors and real-world extrapolation'),
        alternative_full_train_fit_authorized=False, significance_claimed=False,
        rationale='Macro-first after recall eligibility; LR catches net two more critical, SVC has fewer FP; no dominance claim')


def validate_input(body, policy):
    if len(body) > policy['max_request_bytes']:
        return 413
    try:
        value = decode(body)
    except (ValueError, UnicodeError):
        return 422
    if not isinstance(value, dict) or set(value) != {'subject', 'text'}:
        return 422
    whitespace = {int(n[2:], 16) for n in policy['whitespace_codepoints']}
    for name, maximum in [('subject', policy['max_subject_chars']), ('text', policy['max_text_chars'])]:
        s = value[name]
        if not isinstance(s, str) or not s or len(s) > maximum:
            return 422
        if any(ord(v) == 0 or 0xD800 <= ord(v) <= 0xDFFF for v in s) or all(ord(v) in whitespace for v in s):
            return 422
    return 200


def wire_output(models, meta, bundle_id, *, v2=False):
    pd, pp = (models[n] for n in MODEL_NAMES)
    require(pd['semantics'] == 'raw_probability_not_calibrated'
            and pp['semantics'] == 'raw_margin_confidence_null', 'Native score types changed')
    result = dict(department=pd['labels'][0], priority=pp['labels'][0],
                  department_confidence=max(pd['scores'][0]), priority_confidence=None,
                  score_type='raw_class_probability', model_version=meta['model_version'],
                  taxonomy_version=meta['taxonomy_version'])
    if v2:
        result.update(profile_id='polaris-support-v1', bundle_id=bundle_id,
                      task_model_versions={n: 'sha256:' + meta['models'][n]['model_sha256'] for n in MODEL_NAMES})
    return result


def contract_checks(bundle, meta, models, bundle_id):
    import yaml
    from jsonschema import Draft202012Validator
    checks = []
    for name in CONTRACTS:
        if not name.endswith('.yaml'):
            continue
        doc = yaml.safe_load(read(bundle, 'contracts/' + name))
        schema = doc['components']['schemas']['PolarisInference' if '-v2.' in name else 'InferenceResult']
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(wire_output(models, meta, bundle_id, v2='-v2.' in name))
        require(schema['properties']['score_type']['const'] == 'raw_class_probability', 'Common score type changed')
        checks.append(name)
    policy = decode(read(bundle, 'contracts/validation-policy.json'))
    cases = [(encode(dict(subject='x', text='y')), 200),
             (encode(dict(subject='x' * 128, text='y' * 2048)), 200),
             (encode(dict(subject='', text='y')), 422),
             (encode(dict(subject=' \ufeff\u00a0', text='y')), 422),
             (encode(dict(subject='x\x00', text='y')), 422),
             (encode(dict(subject='x' * 129, text='y')), 422),
             (encode(dict(subject='x', text='y' * 2049)), 422),
             (b'{"subject":"\\ud800","text":"x"}', 422),
             (encode(dict(subject=1, text='y')), 422),
             (b' ' * 32769, 413)]
    for body, expected in cases:
        require(validate_input(body, policy) == expected, 'Runtime admission fixture failed')
    require(confidence_display(None) == dict(available=False, text='Оценка недоступна', prediction_failed=False),
            'Null confidence must not become 0% or failure')
    require(b'Versioned Score Semantics' in read(bundle, 'evidence/ADR-32.md')
            and b'CR-06' in read(bundle, 'evidence/CR-06.md'), 'ADR-32/CR-06 evidence missing')
    return dict(status='passed', schemas=checks, input_cases=len(cases),
        score_policy='common score_type describes non-null confidence fields; native SVC margins remain local',
        basis=['ADR-32', 'CR-06'], priority_confidence=None,
        null_confidence_display=confidence_display(None), production_UI_verified=False,
        HTTP_runtime_verified=False, OpenAPI_or_ADR_mutated=False)


def execution_environment(c, meta, *, technical_dependencies=True):
    actual = dict(os=platform.system(), machine=platform.machine().upper(), implementation=platform.python_implementation(),
                  python=platform.python_version(), bits=struct.calcsize('P') * 8, accelerator='cpu', threads=1)
    require(actual == c['supported_runtime'], 'Technical model probe requires the recorded Windows x64 CPython runtime')
    versions = {k: importlib.metadata.version(k) for k in meta['environment'] if k != 'python'}
    require(versions == {k: v for k, v in meta['environment'].items() if k != 'python'}, 'F0 dependency version drift')
    extra = {k: importlib.metadata.version(k) for k in c['technical_dependencies']} if technical_dependencies else {}
    require(not technical_dependencies or extra == c['technical_dependencies'], 'Contract verification dependency drift')
    return dict(runtime=actual, packages=versions, technical_dependencies=extra)


def verified_deserialize(raw, expected, loader):
    require(sha(raw) == expected, 'Model fingerprint rejected before deserialization')
    return loader(io.BytesIO(raw))


def reserialization_check(model, snapshot, dumper, loader):
    """Новые before/after predictions; исходный artifact не перезаписывается."""
    before = snapshot(model)
    before_raw = encode(before)
    stream = io.BytesIO()
    dumper(model, stream)
    raw = stream.getvalue()
    require(bool(raw), 'Empty reserialized artifact')
    restored = verified_deserialize(raw, sha(raw), loader)
    after = snapshot(restored)
    compare_snapshots(decode(before_raw), after)
    return dict(status='passed', scope='fresh_in_memory_save_load_authored_synthetic',
        serialized_sha256=sha(raw), serialized_bytes=len(raw),
        before_save_prediction_sha256=sha(before_raw), after_load_prediction_sha256=sha(encode(after)),
        predictions_compared_with_tolerance=True, original_artifact_mutated=False,
        byte_identity_to_original_required=False, historical_pre_save_evidence_created=False,
        formal_validation_check=False, new_fits=0)


def verify_model_controls(probe, task, expected_sha):
    model = probe['models'][task]
    require(model['model_sha256'] == expected_sha and set(model['controls']) == MODEL_CONTROLS
            and all(v is True for v in model['controls'].values()), 'Incomplete/failed model-specific controls')
    evidence = model['reserialization']
    require(evidence['status'] == 'passed' and evidence['original_artifact_mutated'] is False
            and evidence['historical_pre_save_evidence_created'] is False
            and evidence['formal_validation_check'] is False and evidence['new_fits'] == 0,
            'Fresh serialization scope mismatch')
    for key in ('serialized_sha256', 'before_save_prediction_sha256', 'after_load_prediction_sha256'):
        require(re.fullmatch('[0-9a-f]{64}', evidence[key]) is not None, 'Missing serialization fingerprint')


def audit_guard_hook(read_roots, exact_reads, scratch):
    allowed = [p.resolve() for p in read_roots]
    exact = {p.resolve() for p in exact_reads}
    scratch = scratch.resolve()
    def hook(event, args):
        if event == 'subprocess.Popen' or event == 'os.system' or event in (
                'socket.__new__', 'socket.connect', 'socket.bind', 'socket.getaddrinfo', 'socket.sendto'):
            raise PermissionError('Probe network/subprocess access blocked')
        if event in ('os.link', 'os.symlink'):
            raise PermissionError('Probe links are not allowed')
        if event in ('os.mkdir', 'os.remove', 'os.rename', 'os.rmdir', 'os.truncate'):
            for value in args[:2] if event == 'os.rename' else args[:1]:
                if isinstance(value, (str, bytes, os.PathLike)):
                    if not Path(os.fsdecode(value)).resolve().is_relative_to(scratch):
                        raise PermissionError('Probe mutation outside private scratch')
        if event in ('open', 'os.listdir', 'os.scandir') and args and isinstance(args[0], (str, bytes, os.PathLike)):
            p = Path(os.fsdecode(args[0])).resolve()
            if event == 'open':
                flags = args[2] if len(args) > 2 and isinstance(args[2], int) else 0
                if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
                    if not p.is_relative_to(scratch):
                        raise PermissionError('Probe write outside private scratch')
                    return
            if p not in exact and not any(p.is_relative_to(v) for v in allowed):
                raise PermissionError('Probe read/enumeration outside allowlist: ' + str(p))
    return hook


def inference_guard(read_roots, exact_reads, scratch):
    """Cooperative audit guard, не OS sandbox и не защита от вредоносного pickle."""
    sys.addaudithook(audit_guard_hook(read_roots, exact_reads, scratch))


def probe_worker(request_path, token):
    import psutil
    print(json.dumps(dict(kind='ready', token=token, pid=os.getpid(), created=psutil.Process().create_time())), flush=True)
    require(decode(sys.stdin.readline().encode()) == {'go': token}, 'Missing parent workload gate')
    request_file = Path(request_path).resolve()
    require(request_file.is_relative_to(safe_path(ROOT, 'artifacts/praktikum09/reviews'))
            and request_file.name in ('request-bundle.json', 'request-original.json'), 'Worker request outside allowlist')
    request = decode(read(request_file.parent, request_file.name))
    root = Path(request['root']).resolve()
    require(root == ROOT, 'Worker repository identity mismatch')
    c, bundle, manifest, meta, digest = verify_bundle(root, request['bundle_id'])
    require(digest == request['manifest_sha256'] and request['source'] in ('bundle', 'original'), 'Probe request identity')
    scratch = safe_path(root, request['scratch'])
    require(scratch.is_relative_to(safe_path(root, 'artifacts/praktikum09/reviews')), 'Probe scratch scope')
    scratch.mkdir(parents=True, exist_ok=False)
    sources = check_runtime_zip(read(bundle, 'runtime/source.zip'), decode(read(bundle, 'runtime/source-manifest.json')))
    runtime = scratch / 'runtime'
    for name, raw in sources.items():
        write_new(safe_path(runtime, name), raw)
    model_bytes = {}
    for name in MODEL_NAMES:
        origin = bundle if request['source'] == 'bundle' else safe_path(root, F0_RUN)
        model_bytes[name] = read(origin, 'models/' + name + '.joblib', meta['models'][name]['model_sha256'])
    golden = decode(read(bundle, 'evidence/f0/reload-smoke.json'))
    f0_env = decode(read(bundle, 'environment/training-environment.json'))
    execution_environment(c, dict(environment=f0_env), technical_dependencies=False)
    os.environ.update(MPLCONFIGDIR=str(scratch / 'mpl'), MPLBACKEND='Agg',
                      OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1',
                      NUMEXPR_NUM_THREADS='1', VECLIB_MAXIMUM_THREADS='1')
    sys.path.insert(0, str(runtime))
    roots_allowed = [Path(sys.base_prefix), Path(sys.prefix), scratch]
    if os.name == 'nt':
        roots_allowed.append(Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts')
        roots_allowed.extend(Path.home() / ('AppData/' + part + '/Microsoft/Windows/Fonts')
                             for part in ('Local', 'Roaming'))
    inference_guard(roots_allowed, [Path(__file__), root / 'src/process_monitor.py'], scratch)
    import joblib
    import numpy as np
    import pandas as pd
    from threadpoolctl import threadpool_limits
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import Pipeline, FeatureUnion
    from sklearn.svm import LinearSVC
    import src.ml.optimization as optimization
    import src.ml.cv_protocol as cv
    import src.ml.baseline96 as baseline
    require(Path(optimization.__file__).resolve().is_relative_to(runtime), 'Model source imported from checkout')
    blocked = {'fit_attempts': 0}
    def no_fit(*args, **kwargs):
        blocked['fit_attempts'] += 1
        raise PermissionError('Fit/calibration/dataset loader disabled in artifact probe')
    for cls in (Pipeline, FeatureUnion, CountVectorizer, TfidfVectorizer, LogisticRegression,
                LinearSVC, CalibratedClassifierCV, optimization.TextInput):
        for method in ('fit', 'fit_transform', 'partial_fit'):
            if hasattr(cls, method):
                setattr(cls, method, no_fit)
    optimization.pipeline_factory = cv.load_split = baseline.load = no_fit
    records = c['synthetic_inputs']
    base = records[0]
    variants = [dict(subject=base['subject'].upper(), text=base['text'].upper()),
                dict(subject='  ' + base['subject'] + '  ', text='\n' + base['text'] + '\n'),
                dict(subject=base['subject'].replace('Account', 'Acount'), text=base['text'] + ' !')]
    frame = pd.DataFrame(records + variants, columns=['subject', 'text'])
    def snapshot(model, data, task):
        classes = [str(v) for v in model.classes_]
        require(classes == CLASSES[task], 'Loaded model class order mismatch')
        labels = model.predict(data).tolist()
        scores = model.predict_proba(data) if task == 'department' else model.decision_function(data)
        require(scores.shape == (len(data), len(classes)) and np.isfinite(scores).all(), 'Invalid native score shape/finiteness')
        if task == 'department':
            require((scores >= 0).all() and (scores <= 1).all() and np.allclose(scores.sum(axis=1), 1, rtol=0, atol=1e-8),
                    'Invalid raw probabilities')
        require(labels == [classes[int(i)] for i in scores.argmax(axis=1)], 'Native score/label alignment')
        return dict(classes=classes, labels=labels, scores=scores.tolist(), semantics=meta['models'][task]['score_semantics'])
    output = {}
    with threadpool_limits(limits=1):
        for task in MODEL_NAMES:
            model = verified_deserialize(model_bytes[task], meta['models'][task]['model_sha256'], joblib.load)
            batch = snapshot(model, frame, task)
            single = [snapshot(model, frame.iloc[[i]], task) for i in range(len(frame))]
            joined = dict(classes=batch['classes'], semantics=batch['semantics'],
                          labels=[v['labels'][0] for v in single], scores=[v['scores'][0] for v in single])
            compare_snapshots(batch, joined)
            reversed_result = snapshot(model, frame.iloc[::-1], task)
            reversed_result['labels'].reverse()
            reversed_result['scores'].reverse()
            compare_snapshots(batch, reversed_result)
            compare_snapshots(batch, snapshot(model, frame, task))
            key = 'PD' if task == 'department' else 'PP'
            historical = golden['models'][key]['before']
            expected = dict(classes=historical['classes'], semantics=historical['score_semantics'],
                            labels=[historical['rows'][0]['predicted']], scores=[historical['rows'][0]['scores']])
            first = dict(classes=batch['classes'], semantics=batch['semantics'], labels=batch['labels'][:1], scores=batch['scores'][:1])
            compare_snapshots(expected, first)
            serialization = reserialization_check(model, lambda value: snapshot(value, frame, task),
                                                   joblib.dump, joblib.load)
            output[task] = dict(batch=batch, model_sha256=meta['models'][task]['model_sha256'],
                controls=dict(batch_single_parity=True, input_order_invariance=True, deterministic_inference=True,
                              F0_single_synthetic_golden_match=True, fresh_save_load_parity=True),
                reserialization=serialization,
                perturbations=dict(scope='authored_synthetic_without_ground_truth', accuracy_claimed=False,
                    changes=[batch['labels'][i] != batch['labels'][0] for i in range(len(records), len(frame))]))
    require(blocked['fit_attempts'] == 0, 'Training API attempted')
    payload = dict(models=output, model_objects_loaded=4, original_artifact_objects_loaded=2,
        reserialized_objects_loaded=2, new_fits=0, calibration_fits=0,
        input_fingerprint=sha(encode(records + variants)), offline_loading=True,
        bundled_source_imports=True, cooperative_network_and_file_guard=True,
        source=request['source'], fresh_reserialization_performed=True,
        formal_slide19_validation_check=False, validation_read=False, final_test_read=False)
    print(json.dumps(dict(kind='result', token=token, payload=payload), allow_nan=False), flush=True)


def child_environment(scratch):
    result = {k: v for k, v in os.environ.items() if k.upper() in (
        'SYSTEMROOT', 'WINDIR', 'COMSPEC', 'PATH', 'PATHEXT', 'USERPROFILE',
        'HOMEDRIVE', 'HOMEPATH', 'LOCALAPPDATA', 'APPDATA')}
    result.update(TEMP=str(scratch), TMP=str(scratch), PYTHONDONTWRITEBYTECODE='1',
                  PYTHONIOENCODING='utf-8', OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    return result


def technical(root, bundle_id, execution, backend):
    from src.process_monitor import run_worker, MonitorError
    c, bundle, manifest, meta, digest = verify_bundle(root, bundle_id)
    environment = execution_environment(c, dict(environment=decode(read(bundle, 'environment/training-environment.json'))))
    require(meta['implementation_sha256'] == {n: sha(read(root, n)) for n in IMPLEMENTATION}, 'Implementation changed after F1')
    identifier(execution)
    folder = safe_path(root, 'artifacts/praktikum09/reviews/' + bundle_id + '/' + execution)
    require(not folder.exists(), 'Execution ID already exists; no overwrite/retry')
    folder.mkdir(parents=True)
    evidence = {}
    def record(name, value):
        raw = encode(value)
        write_new(safe_path(folder, name), raw)
        evidence[name] = sha(raw)
    record('started.json', dict(stage='9.7.F2', timestamp=stamp(), bundle_id=bundle_id,
                               execution=execution, manifest_sha256=digest, environment=environment, backend=backend, policy=POLICY))
    scratch = folder / 'scratch'
    scratch.mkdir()
    env = child_environment(scratch)
    try:
        monitor_cases = {}
        for mode in ('tree', 'wrong-token', 'missing', 'timeout', 'orphan'):
            print('P09_F2_MONITOR_CASE', mode, flush=True)
            token = uuid.uuid4().hex
            command = [sys.executable, '-B', '-I', str(root / 'src/process_monitor.py'), '--synthetic-worker', mode, '--token', token]
            try:
                result = run_worker(command, cwd=scratch, env=env, token=token, backend=backend,
                                    timeout=10 if mode == 'tree' else 3)
                require(mode == 'tree' and result['monitor']['observed_processes'] >= 3, 'Expected synthetic process failure/tree coverage')
                require(set(result['payload']['descendant_pids']) <=
                        {p['pid'] for p in result['monitor']['observed_process_identities']}, 'Synthetic grandchild was not observed')
                monitor_cases[mode] = dict(expected='success', result=result, passed=True)
            except MonitorError as exc:
                expected = {'wrong-token': 'Invalid worker handshake', 'missing': 'Worker timeout',
                            'timeout': 'Worker timeout', 'orphan': 'Descendant survived worker completion'}
                require(mode in expected and str(exc).startswith(expected[mode])
                        and exc.report.get('cleanup_verified_for_observed_processes') is True,
                        'Unexpected monitor failure: ' + str(exc))
                monitor_cases[mode] = dict(expected=expected[mode], result=exc.report, passed=True)
            record('monitor-' + mode + '.json', monitor_cases[mode])
        probes = []
        for index, source in enumerate(('bundle', 'original')):
            print('P09_F2_MODEL_PROBE', source, 'NO_FIT', flush=True)
            token = uuid.uuid4().hex
            request = dict(root=str(root), bundle_id=bundle_id, manifest_sha256=digest, source=source,
                           scratch=(folder / ('probe-' + str(index))).relative_to(root).as_posix())
            record('request-' + source + '.json', request)
            result = run_worker([sys.executable, '-B', '-I', str(root / 'src/artifact_bundle.py'), '--worker',
                                 str(folder / ('request-' + source + '.json')), '--token', token],
                                cwd=scratch, env=env, token=token, backend=backend)
            require(result['payload']['new_fits'] == 0 and result['payload']['calibration_fits'] == 0,
                    'Probe fit ledger changed')
            require(result['payload']['source'] == source and result['payload']['offline_loading'] is True
                    and result['payload']['bundled_source_imports'] is True
                    and result['payload']['model_objects_loaded'] == 4
                    and result['payload']['original_artifact_objects_loaded'] == 2
                    and result['payload']['reserialized_objects_loaded'] == 2
                    and result['payload']['fresh_reserialization_performed'] is True,
                    'Probe provenance/loading scope mismatch')
            record('probe-' + source + '.json', result)
            probes.append(result['payload'])
        for task in MODEL_NAMES:
            for probe in probes:
                verify_model_controls(probe, task, meta['models'][task]['model_sha256'])
            compare_snapshots(probes[0]['models'][task]['batch'], probes[1]['models'][task]['batch'])
            raw = read(bundle, 'models/' + task + '.joblib')
            corrupted = raw[:-1] + bytes([raw[-1] ^ 1])
            called = []
            try:
                verified_deserialize(corrupted, meta['models'][task]['model_sha256'], lambda _: called.append(True))
            except ValueError:
                pass
            else:
                raise ValueError('Corrupted model was accepted')
            require(not called, 'Corrupted artifact reached a deserializer')
        models = {n: probes[0]['models'][n]['batch'] for n in MODEL_NAMES}
        record('output-contracts.json', contract_checks(bundle, meta, models, bundle_id))
        result = dict(stage='9.7.F2', status='passed', bundle_id=bundle_id, execution=execution, manifest_sha256=digest,
            independent_process_loading=True, original_bundled_prediction_parity=True,
            byte_identity_is_separate_from_prediction_parity=True, artifact_corruption_rejected_before_load=True,
            model_objects_loaded=8, dataset_rows_read=0, model_specific_scope='authored_synthetic_without_ground_truth',
            historical_resource_enforcement_verified=False, fresh_reserialization_performed=True,
            formal_slide19_validation_check=False, production_UI_verified=False, policy=POLICY)
        record('result.json', result)
        write_new(folder / 'execution-manifest.json', encode(dict(stage='9.7.F2', status='completed',
            execution=execution, manifest_sha256=digest, files=evidence, timestamp=stamp(), policy=POLICY)))
        return result
    except Exception as exc:
        write_new(folder / 'failure.json', encode(dict(status='failed', error=str(exc), timestamp=stamp(), policy=POLICY)))
        raise


def review(root, bundle_id, execution):
    c, bundle, manifest, meta, digest = verify_bundle(root, bundle_id)
    require(meta['implementation_sha256'] == {n: sha(read(root, n)) for n in IMPLEMENTATION}, 'Implementation changed after F1')
    identifier(execution)
    folder = safe_path(root, 'artifacts/praktikum09/reviews/' + bundle_id + '/' + execution)
    receipt_raw = read(folder, 'execution-manifest.json')
    receipt = decode(receipt_raw)
    require(receipt['stage'] == '9.7.F2' and receipt['status'] == 'completed' and receipt['policy'] == POLICY
            and receipt['manifest_sha256'] == digest and receipt['execution'] == execution, 'F2 execution/bundle mismatch')
    expected_files = {'started.json', 'result.json', 'output-contracts.json',
        'request-bundle.json', 'request-original.json', 'probe-bundle.json', 'probe-original.json',
        *('monitor-' + mode + '.json' for mode in ('tree', 'wrong-token', 'missing', 'timeout', 'orphan'))}
    require(set(receipt['files']) == expected_files, 'Incomplete F2 execution inventory')
    for name, pin in receipt['files'].items():
        read(folder, name, pin)
    result = decode(read(folder, 'result.json'))
    require(result['status'] == 'passed' and result['policy'] == POLICY, 'F2 did not pass')
    require(result['manifest_sha256'] == digest and result['execution'] == execution and result['model_objects_loaded'] == 8
            and result['fresh_reserialization_performed'] is True
            and result['formal_slide19_validation_check'] is False, 'F2 model/serialization scope drift')
    probes = [decode(read(folder, 'probe-' + source + '.json')) for source in ('bundle', 'original')]
    for task in MODEL_NAMES:
        for probe in probes:
            verify_model_controls(probe['payload'], task, meta['models'][task]['model_sha256'])
            require(probe['monitor']['status'] == 'passed'
                    and all(probe['payload']['models'][task]['controls'].values())
                    and probe['payload']['models'][task]['reserialization']['status'] == 'passed'
                    and probe['payload']['models'][task]['reserialization']['original_artifact_mutated'] is False
                    and probe['payload']['models'][task]['model_sha256'] == meta['models'][task]['model_sha256'],
                    'F2 per-model evidence mismatch')
        compare_snapshots(probes[0]['payload']['models'][task]['batch'], probes[1]['payload']['models'][task]['batch'])
    oof = decode(read(bundle, 'evidence/historical-oof.json'))
    direct = ['batch_single_parity', 'input_order_invariance', 'deterministic_inference',
              'independent_process_loading', 'offline_loading', 'artifact_corruption_rejection',
              'original_bundled_prediction_parity', 'fresh_save_load_parity']
    matrix = [dict(control=n, status='passed', scope='selected_F0_artifacts_synthetic_technical',
                   model_fingerprints={k: meta['models'][k]['model_sha256'] for k in MODEL_NAMES},
                   execution=execution, accuracy_or_generalization_evidence=False) for n in direct]
    matrix.extend([
        dict(control='F0_original_save_load', status='recorded', scope='one_synthetic_input_before_dump_and_after_load'),
        dict(control='perturbations', status='reported', scope='unlabelled_synthetic_changes_not_accuracy'),
        dict(control='historical_OOF', status='recorded', scope='adaptive_fold_models_not_final_full_train_objects'),
        dict(control='Endava_D02D', status='historical_only', scope='not_selected_Polaris_robustness'),
        dict(control='resource_monitor', status='synthetic_verified', scope='new_monitor_not_historical_F0_enforcement'),
        dict(control='real_training_memory_enforcement', status='unverified'),
        dict(control='formal_slide19_validation_parity', status='not_run'),
        dict(control='nested_verification', status='not_run'),
        dict(control='independent_generalization', status='not_assessed')])
    value = dict(stage='9.7.F3', status='reviewed_with_limitations', bundle_id=bundle_id, execution=execution,
        manifest_sha256=digest, F2_execution_manifest_sha256=sha(receipt_raw),
        selection=selection_review(oof['candidates']), robustness_matrix=matrix,
        polaris_artifact_review='technical_evidence_reviewed_not_frozen',
        polaris_artifact_freeze='not_authorized', overall_dual_profile_acceptance='acceptance_not_met',
        nested_defer_or_waiver_decision='pending', historical_resource_enforcement_verified=False,
        no_new_OPT_or_ADR_numbers=True, acceptance_targets=TARGETS, policy=POLICY)
    raw = encode(value)
    write_new(folder / 'review.json', raw)
    write_new(folder / 'review-receipt.json', encode(dict(stage='9.7.F3', review_sha256=sha(raw),
                                                       timestamp=stamp(), policy=POLICY)))
    return value


def add_cli(subparsers):
    parser = subparsers.add_parser('bundle', help='9.7.F1-F3: готовые artifacts, без fit/freeze/validation')
    parser.add_argument('action', choices=('preflight', 'prepare', 'verify', 'technical', 'review', 'status'))
    parser.add_argument('--id', default='polaris-p09-0.1.0-prep.2')
    parser.add_argument('--execution')
    parser.add_argument('--backend', choices=('job', 'pid-tree'), default='job')


def dispatch(args, root=ROOT):
    action = args.action
    if action == 'preflight':
        c, anchor, files, metadata, inputs, selected = load_context(root)
        result = dict(inputs_verified=len(inputs), model_objects_loaded=0, policy=POLICY)
        marker = 'P09_F1_PREFLIGHT_OK_NO_FIT'
    elif action == 'prepare':
        result = prepare(root, args.id)
        marker = 'P09_F1_PREPARED_NO_FIT'
    elif action == 'verify':
        c, bundle, manifest, meta, digest = verify_bundle(root, args.id)
        result = dict(bundle_id=args.id, manifest_sha256=digest, files=len(manifest['files']), model_objects_loaded=0, policy=POLICY)
        marker = 'P09_F1_VERIFY_OK_NO_FIT'
    elif action == 'technical':
        require(args.execution is not None, 'Explicit fresh --execution ID required')
        result = technical(root, args.id, args.execution, args.backend)
        marker = 'P09_F2_TECHNICAL_OK_NO_FIT'
    elif action == 'review':
        require(args.execution is not None, 'Explicit completed F2 --execution ID required')
        result = review(root, args.id, args.execution)
        marker = 'P09_F3_REVIEWED_WITH_LIMITATIONS_NO_FIT'
    else:
        bundle, receipt = roots(root, args.id)
        result = dict(bundle_id=args.id, folder_exists=bundle.exists(), prepared_receipt_exists=receipt.exists(), policy=POLICY)
        marker = 'P09_BUNDLE_STATUS_NO_FIT'
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    print(marker)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--worker', required=True)
    parser.add_argument('--token', required=True)
    args = parser.parse_args()
    probe_worker(args.worker, args.token)
