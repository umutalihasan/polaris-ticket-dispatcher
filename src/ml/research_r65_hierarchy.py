"""R6.5 fixed two-node urgency experiment; no I/O or fitting on import."""
import os
from pathlib import Path
import sys
from time import perf_counter
import warnings

import numpy as np
from sklearn.exceptions import ConvergenceWarning

from src.ml.research_r6_preflight import require
from src.ml.research_r6_neural import LABELS, evaluate

POLICY = 'endava-r65-hierarchy-lr-v1'
NODES = ('A_U0_REST', 'B_U1_U2')
NODE_LABELS = {'A_U0_REST': ('0', 'rest'), 'B_U1_U2': ('1', '2')}
POLICIES = ('R65-HARD', 'R65-SOFT')
FIT_BUDGET = 6


def scopes(node, fold, truth, folds, groups, gate):
    require(node in NODES and fold in (0, 1, 2), 'unknown node/fold')
    require(set(truth) == set(folds) == set(groups) == set(gate), 'scope identity')
    tr = [i for i in truth if folds[i] != fold and truth[i][1] == '0'
          and (node == NODES[0] or truth[i][2] in ('1', '2'))]
    ev = [i for i in truth if folds[i] == fold and (truth[i][1] == '0' or gate[i] == '0')]
    require(tr and ev and not set(tr) & set(ev), 'empty scope or ID leakage')
    require(not {groups[i] for i in tr} & {groups[i] for i in ev}, 'group leakage')
    y = [target(node, truth[i]) for i in tr]
    require(set(y) == set(NODE_LABELS[node]), 'node missing training class')
    return tr, ev, y


def target(node, truth):
    require(node in NODES and truth[1] == '0' and truth[2] in LABELS['EU'], 'invalid training target')
    if node == NODES[0]:
        return '0' if truth[2] == '0' else 'rest'
    require(truth[2] in ('1', '2'), 'branch cannot train on U0')
    return truth[2]


def compose(root, branch):
    p = np.asarray(root, dtype=float)
    q = np.asarray(branch, dtype=float)
    require(p.ndim == 1 and len(p) > 0 and q.shape == (len(p), 2), 'composition shapes')
    require(np.isfinite(p).all() and np.isfinite(q).all()
            and ((p >= 0) & (p <= 1)).all() and ((q >= 0) & (q <= 1)).all()
            and np.allclose(q.sum(1), 1, atol=1e-6, rtol=0), 'composition probabilities')
    soft = np.column_stack((p, (1-p)*q[:, 0], (1-p)*q[:, 1]))
    require(np.allclose(soft.sum(1), 1, atol=1e-6, rtol=0), 'composition normalization')
    # Canonical ties: root p0=.5 selects U0, branch tie selects U1.
    hard = np.where(p >= .5, 0, 1 + q.argmax(1))
    return soft, hard


def evaluate_policy(truth, gate, raw, policy):
    require(policy in POLICIES, 'unknown decision policy')
    required = {i for i in truth if truth[i][1] == '0' or gate[i] == '0'}
    require(set(raw) == required, 'node prediction union coverage')
    ids = [i for i in truth if i in required]
    root = [raw[i][0] for i in ids]
    branch = [raw[i][1:] for i in ids]
    soft, hard = compose(root, branch)
    probabilities = dict(zip(ids, soft.tolist()))
    soft_metrics, soft_predictions = evaluate('EU', truth, gate, probabilities)
    if policy == 'R65-SOFT':
        return soft_metrics, soft_predictions
    # One-hot values are internal to confusion/decision metrics only.
    # Ranking AP always uses raw root p0, never one-hot hard predictions.
    one_hot = np.eye(3)[hard]
    hard_metrics, hard_predictions = evaluate('EU', truth, gate, dict(zip(ids, one_hot.tolist())))
    for key in ('oracle_ap', 'serving_rank_ap_full_positive_denominator'):
        hard_metrics[key] = soft_metrics[key]
    return hard_metrics, hard_predictions


def canonical_scores(value, node, n):
    require(node in NODES, 'unknown node')
    labels = NODE_LABELS[node]
    classes = value['classes']
    a = np.asarray(value['scores'], dtype=float)
    require(len(classes) == 2 and set(classes) == set(labels) and a.shape == (n, 2), 'node score classes/shape')
    require(np.isfinite(a).all() and ((a >= 0) & (a <= 1)).all()
            and np.allclose(a.sum(1), 1, atol=1e-6, rtol=0), 'node score probabilities')
    require(value['score_semantics'] == 'raw_probability'
            and np.array_equal(np.asarray(classes)[a.argmax(1)], value['predictions']), 'node argmax')
    return a[:, [classes.index(x) for x in labels]]


class Budget:
    def __init__(self):
        self.attempts = []

    def record(self, node, fold):
        require(node in NODES and fold in (0, 1, 2), 'unknown attempt')
        require((node, fold) not in self.attempts and len(self.attempts) < FIT_BUDGET,
                'duplicate attempt or exhausted budget')
        self.attempts.append((node, fold))
        return len(self.attempts)


def worker_guard(root):
    data = (Path(root) / 'data').resolve()
    runs = (Path(root) / 'runs').resolve()
    def hook(event, args):
        if event != 'open' or not isinstance(args[0], (str, bytes, os.PathLike)):
            return
        p = Path(os.fsdecode(args[0])).resolve()
        flags = args[2] if len(args) > 2 and isinstance(args[2], int) else 0
        writing = bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
        if p.is_relative_to(data) or (writing and p.is_relative_to(runs)):
            raise PermissionError('R65 WORKER FILE ACCESS BLOCKED')
    sys.addaudithook(hook)


def pipeline_contract(node, y):
    """Instantiate and inspect the historical factory without fitting anything."""
    from src.ml.optimization import Candidate, pipeline_factory
    require(node in NODES and set(y) == set(NODE_LABELS[node]), 'node target support')
    pipe, kwargs, weights = pipeline_factory(Candidate('EU', 'F05', 'W03', 'R00', 'M00', 'N00'), y)
    params = pipe['classifier'].get_params()
    require(params['C'] == 1 and params['max_iter'] == 500 and params['random_state'] == 42
            and params['class_weight'] is None and params['solver'] == 'lbfgs', 'historical M00/R00 drift')
    require(set(kwargs) == {'classifier__sample_weight'}, 'W03 fit parameters')
    sample_weight = kwargs['classifier__sample_weight']
    require(np.isfinite(sample_weight).all() and (sample_weight > 0).all()
            and abs(float(sample_weight.mean()) - 1) < 1e-10, 'normalized W03 weights')
    features = pipe['features']
    text_input = features.steps[0][1]
    vectorizer, normalizer = [step[1] for step in features.steps[1][1].steps]
    vp = vectorizer.get_params()
    require(text_input.field == 'join' and text_input.policy == 'N00'
            and vp['ngram_range'] == (1,2) and vp['min_df'] == 2 and vp['max_features'] == 60000
            and vp['binary'] is False and vp['analyzer'] == 'word'
            and normalizer.norm == 'l2', 'historical EU-F05 feature contract drift')
    return pipe, kwargs, weights, params


def fit_worker(root, node, x, y, ev, dense_train, dense_eval):
    """Exactly one classifier fit. All data are passed by the controller."""
    worker_guard(root)
    from src.ml.research_r4 import fuse, specs
    require(list(x.columns) == list(ev.columns) == ['subject', 'text'], 'feature fields')
    require(len(x) == len(y) == len(dense_train) and len(ev) == len(dense_eval), 'worker row alignment')
    pipe, kwargs, weights, params = pipeline_contract(node, y)
    model = pipe['classifier']; features = pipe['features']
    sample_weight = kwargs['classifier__sample_weight']
    anchor = next(s for s in specs() if s['id'] == 'R4-EU04')
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter('always', ConvergenceWarning)
        started = perf_counter()
        matrix = fuse(features.fit_transform(x, y), dense_train, anchor)
        feature_count = matrix.shape[1]
        model.fit(matrix, y, sample_weight=sample_weight)
        fit_seconds = perf_counter() - started
    require(not any(issubclass(v.category, ConvergenceWarning) for v in caught), 'convergence warning; no retry')
    del matrix
    started = perf_counter()
    matrix = fuse(features.transform(ev), dense_eval, anchor)
    scores = model.predict_proba(matrix)
    predictions = model.predict(matrix)
    require(np.isfinite(scores).all(), 'nonfinite classifier scores')
    return dict(classes=model.classes_.tolist(), scores=scores.tolist(), predictions=predictions.tolist(),
                score_semantics='raw_probability', weights=weights, classifier_params=params,
                resources=dict(fit_seconds=fit_seconds, prediction_seconds=perf_counter()-started,
                               feature_count=feature_count, sparse_feature_count=feature_count-768,
                               fit_rows=len(x), eval_rows=len(ev), convergence_warning=False,
                               latency_scope='cached embeddings; not API benchmark'))
