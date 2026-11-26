"""Запуск обязательного D01 и дополнительного D02 на фиксированных выборках."""
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pandas as pd
from threadpoolctl import threadpool_limits

from scripts.run_praktikum09_frequency import SOURCE_FILES, write_json
from src.ml.config import FrequencyConfig
from src.ml.dataset import PRIOR, load_verified_splits, texts
from src.ml.department import run_department

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = 'p09-frequency-20261126T060854Z-7863af1d'
CONFIG = {'experiment':'p09-department','random_seed':42,'preprocessing':'text-join-v1',
          'vectorizer':'TfidfVectorizer defaults','max_iter':500,'methods':['freq','text','balanced']}


def main():
    from importlib.metadata import version
    import platform
    config_path = 'configs/praktikum09-department.json'
    config = json.loads((ROOT / config_path).read_text(encoding='utf-8'))
    if config != CONFIG or type(config.get('random_seed')) is not int or type(config.get('max_iter')) is not int:
        raise ValueError('Конфигурация D01/D02 не совпадает с протоколом')
    base = FrequencyConfig.load(ROOT / 'configs/praktikum09-frequency.json')
    train, valid, classes, hashes = load_verified_splits(ROOT, base)
    labels = classes['department']
    source_files = (*SOURCE_FILES, config_path, 'src/ml/department.py', 'src/ml/classifiers.py', 'scripts/run_praktikum09_department.py')
    source = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in source_files}
    env = {p:version(p) for p in ('pandas','numpy','scipy','scikit-learn','joblib','threadpoolctl')}
    env.update(python=platform.python_version(), platform=platform.platform(), thread_limit=1)
    evidence = dict(config=config, dataset_sha256=hashes, labels=labels, taxonomy_version=base.taxonomy_version,
                    environment=env, source_sha256=source)
    fingerprint = hashlib.sha256(json.dumps(evidence, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    commit = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    run_id = f'p09-department-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid4().hex[:8]}'
    out = ROOT / 'runs' / run_id
    out.mkdir(parents=True, exist_ok=False)
    write_json(out / 'status.json', {'status':'running'})
    try:
        with threadpool_limits(limits=1):
            metrics, details, predictions, errors = run_department(train, valid, texts(train), texts(valid), labels)
        if abs(metrics[0]['macro'] - .1425997425997426) > 1e-12 or abs(metrics[0]['weighted'] - .395001287001287) > 1e-12:
            raise ValueError('D00 не совпадает с зафиксированным результатом')
        if details['freq']['constant'] != 'kb_autoresolve':
            raise ValueError('D00: неверная метка')
        pd.DataFrame(metrics).to_csv(out / 'validation.csv', index=False)
        predictions.to_csv(out / 'predictions.csv', index=False)
        errors.to_csv(out / 'minority-errors.csv', index=False)
        pd.DataFrame([dict(method=m, **r) for m,d in details.items() for r in d['per_class']]).to_csv(out / 'per-class.csv',index=False)
        write_json(out / 'config.json', config)
        result = dict(run_directory=out.relative_to(ROOT).as_posix(), historical_byte_identity=True,
                      holdout_read=False, train_n=len(train), validation_n=len(valid),
                      d00_reference=REFERENCE, d00_matches=True, labels=labels, metrics=metrics, diagnostics=details)
        write_json(out / 'metadata.json', {**evidence, **result, 'run':run_id, 'git_commit':commit,
                   'historical_commit':PRIOR, 'experiment_fingerprint':fingerprint,
                   'stage':'department_comparison','deployable':False})
        write_json(out / 'status.json', {'status':'completed'})
    except BaseException as exc:
        write_json(out / 'status.json', {'status':'failed','error_type':type(exc).__name__})
        raise
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
