"""Конфигурация первого частотного эксперимента."""
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FrequencyConfig:
    experiment: str = 'p09-frequency'
    random_seed: int = 42
    train_n: int = 16153
    validation_n: int = 4000
    taxonomy_version: str = '1.0.0'
    preprocessing: str = 'text-join-v1'

    @classmethod
    def load(cls, path: Path):
        raw = json.loads(path.read_text(encoding='utf-8'))
        expected = cls()
        if not isinstance(raw, dict) or set(raw) != set(vars(expected)):
            raise ValueError('Некорректные поля конфигурации')
        for name, value in vars(expected).items():
            if type(raw[name]) is not type(value) or raw[name] != value:
                raise ValueError(f'Неподдерживаемое значение: {name}')
        return cls(**raw)
