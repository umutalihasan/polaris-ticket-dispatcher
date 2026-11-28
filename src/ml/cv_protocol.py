"""9.7: фиксированный план folds и изолированный доступ к development."""
import hashlib
import io
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from src.ml.baseline96 import PINS, ROOT, safe, require, check_config, texts, LABELS
from src.ml.profiles import POLARIS, ENDAVA, tasks, select_scope
from src.data_pipeline import normalize, FIELDS
from src.ml.endava_data import validate_frame, EXPECTED, COLUMNS
from src.ml.baseline96 import read_json

TASKS = {'PD': (POLARIS, 'department'), 'PP': (POLARIS, 'priority'),
         'EC': (ENDAVA, 'category'), 'ET': (ENDAVA, 'ticket_type'), 'EU': (ENDAVA, 'urgency')}
SIZES = {POLARIS: {'train': 16153, 'validation': 4000}, ENDAVA: {'train': 33995, 'validation': 9704}}


def load_split(root, profile, split, *, validation_authorized=False):
    require(profile in PINS and (split == 'train' or (split == 'validation' and validation_authorized)), 'Split not authorized')
    check_config(root)
    base = 'data' if profile == POLARIS else 'data/external/endava-real/prepared'
    if profile == ENDAVA:
        meta = read_json(safe(root, base+'/metadata.json'))
        require(meta['config'] == EXPECTED and meta['splits'][split]['sha256'] == PINS[profile][split], 'Endava metadata mismatch')
    path = safe(root, base+'/'+split+'.csv')
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == PINS[profile][split] and b'\x00' not in raw, 'Development fingerprint mismatch')
    f = pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False, encoding='utf-8-sig')
    require(len(f) == SIZES[profile][split] and f.id.is_unique and not f.id.str.strip().eq('').any(), 'Invalid split size or IDs')
    if profile == POLARIS:
        require(list(f.columns) == FIELDS and not f.text.str.strip().eq('').any(), 'Polaris schema')
        require(not normalize(f.text).duplicated().any() and not normalize(texts(f)).duplicated().any(), 'Polaris duplicate input')
    else:
        require(list(f.columns) == COLUMNS, 'Endava schema')
        validate_frame(f)
        require(((f.ticket_type == '1') == (f.urgency == '3')).all(), 'Endava applicability')
    for (p, _), task in tasks(root).items():
        if p == profile:
            scoped, _ = select_scope(f, task)
            require(set(scoped[task.task_id]) == set(task.eligible_labels), 'Missing eligible class')
            if split == 'validation':
                require(len(scoped) == (2763 if task.task_id == 'urgency' else len(f)), 'Validation eligibility')
    return f.reset_index(drop=True)


def group_ids(frame, profile, *, lexical=True):
    """Exact canonical body/join union; Endava additionally reuses 6R lexical groups."""
    parent = list(range(len(frame)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    def union(a, b):
        a, b = find(a), find(b)
        if a != b:
            parent[max(a, b)] = min(a, b)
    sources = [normalize(frame.text), normalize(texts(frame))]
    if profile == ENDAVA and lexical:
        from scripts.audit_endava_eda import lexical_groups
        g, _ = lexical_groups(texts(frame))
        sources.append(g)
    for source in sources:
        seen = {}
        for i, value in enumerate(source):
            if value in seen:
                union(i, seen[value])
            else:
                seen[value] = i
    return np.array([find(i) for i in range(len(frame))])


def build_plan(frame, profile, registry, *, lexical=True):
    frame = frame.reset_index(drop=True)
    g = group_ids(frame, profile, lexical=lexical)
    cols = ['department', 'priority'] if profile == POLARIS else ['category', 'ticket_type', 'urgency']
    strata = frame[cols].agg('|'.join, axis=1)
    # Rare joint strata are not silently merged; marginal task support checked below.
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always')
        split = list(StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=907).split(frame, strata, g))
    fold = np.full(len(frame), -1, dtype=int)
    for i, (a, b) in enumerate(split):
        require(not set(g[a]) & set(g[b]), 'Group overlap')
        require((fold[b] == -1).all(), 'Duplicate evaluation rows')
        fold[b] = i
    plan = pd.DataFrame({'id': frame.id, 'fold': fold, 'group': g})
    info = validate_plan(frame, profile, registry, plan)
    info['split_warnings'] = [str(w.message) for w in caught]
    info['lexical_policy'] = '6R cosine >= 0.90 plus canonical exact' if profile == ENDAVA and lexical else 'canonical body/join exact; no template IDs'
    return plan, info


def validate_plan(frame, profile, registry, plan):
    require(plan.id.tolist() == frame.id.tolist() and plan.id.is_unique, 'Fold ID mismatch')
    require(set(plan.fold) == {0, 1, 2} and plan.groupby('group').fold.nunique().max() == 1, 'Invalid folds or groups')
    rows = []
    for (p, target), task in registry.items():
        if p != profile:
            continue
        for i in range(3):
            for role, mask in [('train', plan.fold != i), ('evaluation', plan.fold == i)]:
                scoped, _ = select_scope(frame.loc[mask.to_numpy()], task)
                counts = scoped[target].value_counts().to_dict()
                require(set(counts) == set(task.eligible_labels), f'Fold {i} {target} {role}: missing class')
                rows.append(dict(task=target, fold=i, role=role, counts={k:int(v) for k,v in counts.items()}))
    return dict(n=len(frame), groups=int(plan.group.nunique()), max_group=int(plan.groupby('group').size().max()), support=rows)
