"""Синтетические тесты: не читают данные проекта."""
import hashlib

import pandas as pd
import pytest

from src.ml.config import FrequencyConfig
from src.ml.dataset import read_split, texts, validate_splits
from src.ml.evaluation import score
from src.ml.training import fit_frequency

FIELDS = ['id', 'subject', 'text', 'department', 'priority']
CLASSES = {'department': ['a', 'b'], 'priority': ['low', 'critical']}


def frame(rows):
    return pd.DataFrame(rows, columns=FIELDS)


def test_frequency_uses_sorted_train_mode():
    model, label = fit_frequency(pd.Series(['foo', 'bar']), pd.Series(['b', 'a']))
    assert label == 'a'
    assert model.predict(pd.Series(['unseen', 'b']).to_frame()).tolist() == ['a', 'a']


def test_priority_metrics():
    result = score('priority', 'freq', ['critical', 'low', 'low'], ['low']*3, CLASSES['priority'])
    assert (result['tp'], result['fn'], result['fp'], result['recall']) == (0, 1, 0, 0)
    assert result['macro'] == pytest.approx(0.4)
    assert result['weighted'] == pytest.approx(8/15)


def test_no_critical_is_undefined():
    assert score('priority', 'freq', ['low'], ['critical'], CLASSES['priority'])['recall'] is None


def test_department_no_critical_fields():
    assert score('department', 'freq', ['a'], ['a'], CLASSES['department'])['tp'] is None


def test_read_split_preserves_literals(tmp_path):
    (tmp_path / 'data').mkdir()
    payload = b'id,subject,text,department,priority\n001,N/A,NA,a,low\n002,,null,b,critical\n'
    (tmp_path / 'data/train.csv').write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    result = read_split(tmp_path, 'train', digest, 2)
    assert result.id.tolist() == ['001', '002']
    assert texts(result).tolist() == ['N/A NA', 'null']
    with pytest.raises(ValueError, match='SHA-256'):
        read_split(tmp_path, 'train', '0'*64, 2)


def test_reject_unapproved_split_before_read(tmp_path):
    with pytest.raises(ValueError, match='Разрешены'):
        read_split(tmp_path, 'other', '', 0)


def test_split_guard():
    train = frame([['1', '', 'First', 'a', 'low'], ['2', 'Title', 'Second', 'b', 'critical']])
    valid = frame([['3', '', 'Third', 'a', 'low']])
    validate_splits(train, valid, CLASSES)
    with pytest.raises(ValueError, match='ID'):
        validate_splits(train, valid.assign(id='1'), CLASSES)
    with pytest.raises(ValueError, match='Пересечение'):
        validate_splits(train, valid.assign(text=' FIRST '), CLASSES)
    with pytest.raises(ValueError, match='неизвестный класс'):
        validate_splits(train, valid.assign(priority='unknown'), CLASSES)
    with pytest.raises(ValueError, match='пустой текст'):
        validate_splits(train, valid.assign(text=' '), CLASSES)


def test_config_is_strict(tmp_path):
    import json
    from dataclasses import asdict
    path = tmp_path / 'config.json'
    config = asdict(FrequencyConfig())
    path.write_text(json.dumps(config), encoding='utf-8')
    assert FrequencyConfig.load(path) == FrequencyConfig()
    config['random_seed'] = True
    path.write_text(json.dumps(config), encoding='utf-8')
    with pytest.raises(ValueError):
        FrequencyConfig.load(path)
