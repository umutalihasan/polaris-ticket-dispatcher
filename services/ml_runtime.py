"""Polaris №10: копирование и загрузка готового bundle, без обучения."""
from __future__ import annotations

import hashlib
import importlib
import importlib.metadata
import io
import json
import math
import platform
import struct
import sys
import tempfile
import threading
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = 'artifacts/praktikum09/bundles/polaris-p09-0.1.0-prep.2'
BUNDLE_SHA = 'ff1cc57b5a183efa9f9920b3faeafdb73d70fb74c8019600b5667994fc8e64f5'
F0_SHA = '72e91740c75bd47220b5ac4a8d25e5fed3311dfa4d94e729f5a8ee4a3ec7724b'
FREEZE = ('artifacts/praktikum09/closure/polaris-p09-0.1.0-prep.2/'
          'p09-f4-20261129T141005-e6d54267/freeze.json')
FREEZE_SHA = 'ec33f2eb33e51da6457fc788a293a273bb57ce65d14a87c7487856691e890bbb'
TARGETS = ('department', 'priority')
CLASSES = {
    'department': ['engineering', 'kb_autoresolve', 'retention', 'sales_success', 'security_incident'],
    'priority': ['critical', 'high', 'low', 'medium'],
}
SOURCES = ('src/__init__.py', 'src/text.py', 'src/data_pipeline.py', 'src/ml/__init__.py',
           'src/ml/optimization.py', 'src/ml/baseline96.py', 'src/ml/classifiers.py',
           'src/ml/classification_metrics.py', 'src/ml/evaluation.py', 'src/ml/profiles.py',
           'src/ml/cv_protocol.py', 'src/ml/endava_data.py')
PAYLOAD = ('metadata.json', 'environment/training-environment.json',
           'evidence/f0/manifest.json', 'runtime/source-manifest.json', 'runtime/source.zip',
           'models/department.joblib', 'models/priority.joblib')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def checked(base, name, expected=None):
    base = Path(base).absolute()
    relative = Path(name)
    require(not relative.is_absolute() and '..' not in relative.parts, 'Unsafe package path')
    path = base
    for part in relative.parts:
        path /= part
        require(not path.is_symlink() and not (getattr(path.lstat(), 'st_file_attributes', 0) & 0x400),
                'Linked package path')
    require(path.stat().st_size <= 32 * 1024**2, 'Oversized package member')
    raw = path.read_bytes()
    require(expected is None or sha(raw) == expected, 'Fingerprint mismatch: ' + name)
    return raw


def inspect(package, *, extracted=True):
    """Только bytes/metadata, без joblib, CSV, predict или fit."""
    manifest = json.loads(checked(package, 'manifest.json', BUNDLE_SHA))
    require(manifest['bundle_id'] == 'polaris-p09-0.1.0-prep.2', 'Unexpected bundle')
    files = {name: checked(package, name.removeprefix('models/') if extracted and name.startswith('models/') else name,
                           manifest['files'][name]['sha256']) for name in PAYLOAD}
    f0 = json.loads(files['evidence/f0/manifest.json'])
    require(sha(files['evidence/f0/manifest.json']) == F0_SHA, 'Untrusted historical F0')
    freeze = json.loads(checked(package, 'freeze.json', FREEZE_SHA)) if extracted else None
    if freeze is not None:
        require(freeze['bundle_id'] == manifest['bundle_id']
                and freeze['manifest_sha256'] == BUNDLE_SHA, 'Freeze/bundle mismatch')
    metadata = json.loads(files['metadata.json'])
    for task in TARGETS:
        name = 'models/' + task + '.joblib'
        require(sha(files[name]) == f0['files'][name] == metadata['models'][task]['model_sha256'],
                'Model is not the selected F0 artifact')
        require(metadata['models'][task]['classes'] == CLASSES[task], 'Class ordering drift')
    require(metadata['native_score_types'] == {
        'department': 'raw_probability_not_calibrated', 'priority': 'raw_margin_confidence_null'},
        'Score semantics drift')
    pins = json.loads(files['runtime/source-manifest.json'])
    require(set(pins) == set(SOURCES), 'Runtime source allowlist drift')
    with zipfile.ZipFile(io.BytesIO(files['runtime/source.zip'])) as archive:
        require(len(archive.infolist()) == len(SOURCES) and set(archive.namelist()) == set(SOURCES),
                'Runtime ZIP inventory drift')
        sources = {}
        for name in SOURCES:
            require(archive.getinfo(name).file_size <= 2 * 1024**2, 'Oversized runtime source')
            raw = archive.read(name)
            require(sha(raw) == pins[name], 'Runtime source fingerprint drift')
            if extracted:
                require(checked(package, 'runtime/code/' + name, pins[name]) == raw, 'Extracted source drift')
            sources[name] = raw
    return manifest, metadata, files, sources


def prepare(repo, package):
    repo, package = Path(repo).resolve(), Path(package).absolute()
    if package.exists():
        inspect(package)
        return {'status': 'already_prepared', 'model_objects_loaded': 0, 'new_fits': 0}
    source = repo / BUNDLE
    manifest, _, files, sources = inspect(source, extracted=False)
    check_environment(manifest, files)
    freeze = checked(repo, FREEZE, FREEZE_SHA)
    package.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.models-', dir=package.parent) as temporary:
        staging = Path(temporary).resolve()
        require(staging.parent == package.parent.resolve(), 'Staging scope mismatch')
        payload = {**{n.removeprefix('models/') if n.startswith('models/') else n: raw for n, raw in files.items()},
                   'manifest.json': checked(source, 'manifest.json', BUNDLE_SHA),
                   'freeze.json': freeze,
                   **{'runtime/code/' + n: raw for n, raw in sources.items()}}
        for name, raw in payload.items():
            destination = staging / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(raw)
        receipt = {'stage': '10.integration-preparation', 'timestamp': datetime.now(timezone.utc).isoformat(),
                   'bundle_manifest_sha256': BUNDLE_SHA, 'freeze_sha256': FREEZE_SHA,
                   'new_fits': 0, 'new_feature_fits': 0, 'model_objects_loaded': 0,
                   'original_bundle_mutated': False, 'validation_read': False, 'final_test_read': False,
                   'web_dependencies': {n: importlib.metadata.version(n) for n in ('fastapi', 'uvicorn', 'starlette', 'pydantic')}}
        (staging / 'preparation.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8')
        inspect(staging)
        staging.rename(package)
    return {'status': 'prepared', 'bundle_id': 'polaris-p09-0.1.0-prep.2',
            'model_objects_loaded': 0, 'new_fits': 0, 'validation_read': False, 'final_test_read': False}


def check_environment(manifest, files, *, linux_probe=False):
    runtime = manifest['supported_runtime']
    target = ('Linux', 'x86_64') if linux_probe else (runtime['os'], runtime['machine'])
    require((platform.system(), platform.machine()) == target
            and platform.python_implementation() == runtime['implementation']
            and platform.python_version() == runtime['python']
            and struct.calcsize('P') * 8 == runtime['bits'], 'Training/runtime platform mismatch')
    versions = json.loads(files['environment/training-environment.json'])
    for name, expected in versions.items():
        actual = platform.python_version() if name == 'python' else importlib.metadata.version(name)
        require(actual == expected, 'Training dependency mismatch: ' + name)


class ModelRuntime:
    def __init__(self, package, *, linux_probe=False):
        package = Path(package).resolve()
        manifest, self.metadata, files, _ = inspect(package)
        check_environment(manifest, files, linux_probe=linux_probe)
        runtime = (package / 'runtime/code').resolve()
        for name, module in tuple(sys.modules.items()):
            if name == 'src' or name.startswith('src.'):
                location = getattr(module, '__file__', None)
                require(location is not None and Path(location).resolve().is_relative_to(runtime),
                        'A different src package is already imported; use a separate process')
        sys.path.insert(0, str(runtime))
        importlib.invalidate_caches()
        import joblib
        import pandas as pd
        self.pd = pd
        # All model bytes, source bytes and environment are verified before deserialization.
        self.models = {task: joblib.load(io.BytesIO(files['models/' + task + '.joblib'])) for task in TARGETS}
        for task, model in self.models.items():
            require([str(v) for v in model.classes_] == CLASSES[task], 'Loaded class ordering mismatch')
        self.lock = threading.Lock()

    def predict(self, item):
        from threadpoolctl import threadpool_limits
        frame = self.pd.DataFrame([{k: item[k] for k in ('subject', 'text')}], columns=['subject', 'text'])
        result = {'model_version': self.metadata['model_version'], 'scores': {'priority': None},
                  'score_type': 'raw_class_probability',
                  'native_score_types': self.metadata['native_score_types']}
        with self.lock, threadpool_limits(limits=1):
            for task, model in self.models.items():
                label = str(model.predict(frame)[0])
                require(label in CLASSES[task], 'Unexpected predicted label')
                result[task] = label
                if task == 'department':
                    value = float(model.predict_proba(frame)[0][CLASSES[task].index(label)])
                    require(math.isfinite(value) and 0 <= value <= 1, 'Invalid LR probability')
                    result['scores'][task] = value
        return result


if __name__ == '__main__':
    args = sys.argv[1:]
    require(args in (['--direct'], ['--demo-parity'], ['--demo-parity', '--linux-probe']),
            'Use the project integration CLI')
    raw = sys.stdin.buffer.read(32769)
    require(len(raw) <= 32768, 'Oversized direct request')
    body = json.loads(raw)
    rows = [body] if args == ['--direct'] else body
    require(isinstance(rows, list) and 1 <= len(rows) <= 20 and all(
        isinstance(row, dict) and set(row) == {'subject', 'text'} and all(isinstance(v, str) for v in row.values())
        for row in rows), 'Invalid direct input')
    runtime = ModelRuntime(ROOT / 'artifacts/praktikum10/models', linux_probe='--linux-probe' in args)
    predictions = [runtime.predict(row) for row in rows]
    result = predictions[0] if args == ['--direct'] else predictions
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
