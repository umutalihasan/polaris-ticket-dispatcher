"""Типизированные границы двух профилей. Не открывает наборы данных."""
from dataclasses import dataclass
from pathlib import Path
import json

POLARIS = 'polaris-support-v1'
ENDAVA = 'endava-native-v1'
FEATURES = ('subject', 'text')

@dataclass(frozen=True)
class Task:
    profile_id: str
    task_id: str
    domain_labels: tuple[str, ...]
    eligible_labels: tuple[str, ...]
    scope: tuple[str, str] | None = None


def tasks(root: Path):
    config = json.loads((root / 'contracts/domain-profiles.json').read_text(encoding='utf-8'))
    if config['version'] != '1.0.0' or tuple(config['feature_columns']) != FEATURES:
        raise ValueError('Profile configuration mismatch')
    result = {}
    for p, profile in config['profiles'].items():
        for name, value in profile['tasks'].items():
            domain = tuple(value['domain_labels']); eligible = tuple(value['eligible_labels'])
            scope = value.get('scope')
            if not eligible or len(set(domain)) != len(domain) or len(set(eligible)) != len(eligible) or not set(eligible) <= set(domain):
                raise ValueError('Vocabulary mismatch')
            result[p, name] = Task(p, name, domain, eligible, (scope['column'], scope['value']) if scope else None)
    expected = {(POLARIS,'department'), (POLARIS,'priority'), (ENDAVA,'category'), (ENDAVA,'ticket_type'), (ENDAVA,'urgency')}
    if set(result) != expected or result[ENDAVA,'urgency'].scope != ('ticket_type','0') or any(t.scope is not None for k,t in result.items() if k != (ENDAVA,'urgency')):
        raise ValueError('Task scope mismatch')
    return result


def select_scope(frame, task: Task):
    scoped = frame if task.scope is None else frame.loc[frame[task.scope[0]] == task.scope[1]]
    unknown = sorted(set(scoped[task.task_id]) - set(task.domain_labels))
    if unknown:
        raise ValueError('Invalid source label')
    mask = scoped[task.task_id].isin(task.eligible_labels)
    return scoped.loc[mask], {'scope_n': len(scoped), 'eligible_n': int(mask.sum()),
                              'unsupported_n': int((~mask).sum())}
