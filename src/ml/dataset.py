"""Чтение только зафиксированных train и validation для №9."""
import csv
import hashlib
import io
import json
import subprocess
from pathlib import Path

import pandas as pd

from src.data_pipeline import FIELDS, PRIORITIES, ROUTES, normalize
from src.text import combine_text

PRIOR = '83ed27e0e541dc9db507c82d517fffcbba3ca981'
SPLIT_HASHES = {
    'train': '5961d63c3b532e8a28c0748a8def9b3f03d9cc7349435c0750ba9da44a639e8d',
    'validation': '2c44d23ba97bd6f9d64faba81c92ce4b4116503c10be1c234266c8f8f146dfcd',
}
TARGETS = ('department', 'priority')


def historical_hashes(root: Path):
    raw = subprocess.check_output(
        ['git', 'show', f'{PRIOR}:reports/split_metadata.json'], cwd=root
    )
    saved = json.loads(raw)['sha256']
    selected = {name: saved[name] for name in SPLIT_HASHES}
    if selected != SPLIT_HASHES:
        raise ValueError('Исторические контрольные суммы не совпадают')
    return selected


def load_taxonomy(root: Path, version: str):
    raw = json.loads((root / 'contracts/taxonomy.json').read_text(encoding='utf-8'))
    if raw['version'] != version:
        raise ValueError('Версия taxonomy не совпадает')
    classes = {target: list(raw[target]) for target in TARGETS}
    if set(classes['department']) != set(ROUTES) or set(classes['priority']) != set(PRIORITIES):
        raise ValueError('Несогласованные справочники №6 и №8')
    return classes


def read_split(root: Path, name: str, expected_sha: str, expected_n: int):
    if name not in SPLIT_HASHES:
        raise ValueError('Разрешены только train и validation')
    path = root.resolve() / 'data' / f'{name}.csv'
    if path.resolve() != path:
        raise ValueError('Неподдерживаемая ссылка на файл данных')
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != expected_sha:
        raise ValueError(f'{name}: SHA-256 не совпадает')
    if b'\x00' in raw:
        raise ValueError(f'{name}: недопустимый NUL')
    header = next(csv.reader(io.StringIO(raw.decode('utf-8-sig'))), None)
    if header != FIELDS:
        raise ValueError(f'{name}: неожиданная схема')
    frame = pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False, encoding='utf-8-sig')
    if list(frame.columns) != FIELDS or len(frame) != expected_n:
        raise ValueError(f'{name}: схема или размер не совпадает')
    return frame


def texts(frame):
    return pd.Series(
        [combine_text(s, t) for s, t in zip(frame['subject'], frame['text'], strict=True)],
        index=frame.index,
        dtype=str,
    )


def validate_splits(train, valid, classes):
    for name, frame in [('train', train), ('validation', valid)]:
        if frame.empty or list(frame.columns) != FIELDS or frame.isna().any().any():
            raise ValueError(f'{name}: пустая выборка, схема или пропуски')
        if frame.id.str.strip().eq('').any() or not frame.id.is_unique:
            raise ValueError(f'{name}: пустой или повторный ID')
        if frame.text.str.strip().eq('').any():
            raise ValueError(f'{name}: пустой текст')
        for target in TARGETS:
            if not frame[target].isin(classes[target]).all():
                raise ValueError(f'{name}: неизвестный класс {target}')
            if name == 'train' and set(frame[target]) != set(classes[target]):
                raise ValueError(f'train: представлены не все классы {target}')
    if not set(train.id).isdisjoint(valid.id):
        raise ValueError('Пересечение ID')
    if not set(normalize(texts(train))).isdisjoint(normalize(texts(valid))):
        raise ValueError('Пересечение нормализованных входов')
    if not set(normalize(train.text)).isdisjoint(normalize(valid.text)):
        raise ValueError('Пересечение нормализованных текстов')


def load_verified_splits(root: Path, config):
    hashes = historical_hashes(root)
    classes = load_taxonomy(root, config.taxonomy_version)
    train = read_split(root, 'train', hashes['train'], config.train_n)
    valid = read_split(root, 'validation', hashes['validation'], config.validation_n)
    validate_splits(train, valid, classes)
    return train, valid, classes, hashes
