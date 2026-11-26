"""Запуск D00 и P00 без обращения к другим выборкам."""
import hashlib
import json
import platform
import subprocess
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
import scipy
import sklearn

from src.ml.config import FrequencyConfig
from src.ml.dataset import PRIOR, TARGETS, load_verified_splits, texts
from src.ml.evaluation import score
from src.ml.training import fit_frequency

ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILES = (
    'src/text.py', 'src/data_pipeline.py', 'src/ml/config.py',
    'src/ml/dataset.py', 'src/ml/training.py', 'src/ml/evaluation.py', 'src/ml/classification_metrics.py',
    'scripts/run_praktikum09_frequency.py', 'contracts/taxonomy.json',
    'configs/praktikum09-frequency.json', 'requirements-lock.txt',
)


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def main():
    config = FrequencyConfig.load(ROOT / 'configs/praktikum09-frequency.json')
    train, valid, classes, hashes = load_verified_splits(ROOT, config)
    env = {'python': platform.python_version(), 'platform': platform.platform(),
           'pandas': pd.__version__, 'numpy': np.__version__, 'scipy': scipy.__version__,
           'sklearn': sklearn.__version__, 'joblib': joblib.__version__}
    source = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in SOURCE_FILES}
    evidence = {'config': asdict(config), 'dataset_sha256': hashes, 'classes': classes,
                'environment': env, 'source_sha256': source}
    fingerprint = hashlib.sha256(json.dumps(evidence, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    run_id = f'p09-frequency-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid4().hex[:8]}'
    out = ROOT / 'runs' / run_id
    out.mkdir(parents=True, exist_ok=False)
    write_json(out / 'status.json', {'status': 'running'})
    try:
        xtr, xva = texts(train), texts(valid)
        predictions = valid[['id', *TARGETS]].copy().reset_index(drop=True)
        metrics, counts, modes = [], {}, {}
        for target in TARGETS:
            model, label = fit_frequency(xtr, train[target])
            p = model.predict(xva.to_frame())
            predictions[f'{target}_freq'] = p
            metrics.append(score(target, 'freq', valid[target], p, classes[target]))
            counts[target] = {name: {c: int(frame[target].eq(c).sum()) for c in classes[target]}
                              for name, frame in [('train', train), ('validation', valid)]}
            modes[target] = label
        if predictions.id.tolist() != valid.id.tolist():
            raise RuntimeError('Порядок validation ID изменился')
        for row in metrics:
            if row['target'] == 'priority' and row['tp'] + row['fn'] != counts['priority']['validation']['critical']:
                raise RuntimeError('Неверный подсчёт критических заявок')
        table = pd.DataFrame(metrics)
        for field in ('tp', 'fn', 'fp'):
            table[field] = table[field].astype('Int64')
        table.to_csv(out / 'validation.csv', index=False)
        predictions.to_csv(out / 'predictions.csv', index=False)
        write_json(out / 'config.json', asdict(config))
        meta = {**evidence, 'run': run_id, 'experiment_fingerprint': fingerprint,
                'git_commit': commit, 'historical_commit': PRIOR,
                'historical_source': 'reports/split_metadata.json:sha256',
                'train_n': len(train), 'valid_n': len(valid), 'holdout_read': False,
                'class_counts': counts, 'frequency_labels': modes, 'metrics': metrics,
                'stage': 'frequency_only', 'deployable': False}
        write_json(out / 'metadata.json', meta)
        write_json(out / 'status.json', {'status': 'completed'})
    except BaseException as exc:
        write_json(out / 'status.json', {'status': 'failed', 'error_type': type(exc).__name__})
        raise
    print(json.dumps({'run_directory': out.relative_to(ROOT).as_posix(),
                      'historical_byte_identity': True, 'holdout_read': False,
                      'train_n': len(train), 'validation_n': len(valid),
                      'class_counts': counts, 'frequency_labels': modes, 'metrics': metrics},
                     ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
