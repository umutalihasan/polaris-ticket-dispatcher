"""Эксперименты D01 и D02: один фактор различия, class_weight."""
import warnings
from time import perf_counter

import numpy as np
import pandas as pd
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

from src.ml.evaluation import score
from src.ml.training import fit_frequency


from src.ml.classifiers import make_text_classifier

def make_department_model(weight=None):
    return make_text_classifier(weight)


def department_diagnostics(valid, predicted, labels):
    y = valid['department'].to_numpy()
    p = np.asarray(predicted)
    metrics = precision_recall_fscore_support(y, p, labels=labels, zero_division=0)
    matrix = confusion_matrix(y, p, labels=labels)
    per_class = []
    for i, label in enumerate(labels):
        tp = int(matrix[i, i])
        support = int(metrics[3][i])
        fp = int(matrix[:, i].sum()) - tp
        per_class.append(dict(label=label, precision=float(metrics[0][i]),
                              recall=float(metrics[1][i]), f1=float(metrics[2][i]),
                              support=support, tp=tp, fn=support-tp, fp=fp))
    errors = []
    for label in ('retention', 'security_incident'):
        for i, actual in enumerate(y):
            if actual != p[i] and (actual == label or p[i] == label):
                errors.append(dict(focus=label, id=str(valid.id.iloc[i]), actual=str(actual),
                                   predicted=str(p[i]), kind='FN' if actual == label else 'FP'))
    return per_class, matrix.tolist(), errors


def run_department(train, valid, xtr, xva, labels):
    results, details, errors = [], {}, []
    predictions = valid[['id', 'department']].copy().reset_index(drop=True)
    for method, weight in [('freq', None), ('text', None), ('balanced', 'balanced')]:
        start = perf_counter()
        if method == 'freq':
            model, label = fit_frequency(xtr, train.department)
            fit_seconds = perf_counter() - start
            start = perf_counter()
            p = model.predict(xva.to_frame())
            extra = {'constant': label}
        else:
            model = make_department_model(weight)
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always', ConvergenceWarning)
                model.fit(xtr, train.department)
            fit_seconds = perf_counter() - start
            start = perf_counter()
            p = model.predict(xva)
            extra = {'convergence_warning': any(issubclass(w.category, ConvergenceWarning) for w in caught),
                     'n_iter': model[-1].n_iter_.tolist()}
        predict_seconds = perf_counter() - start
        row = score('department', method, valid.department, p, labels)
        per_class, matrix, focused = department_diagnostics(valid, p, labels)
        if method != 'freq':
            z = model[0].transform(xva)
            extra.update(vocabulary_size=len(model[0].vocabulary_),
                         validation_zero_vectors=int((z.getnnz(axis=1)==0).sum()),
                         validation_nnz=int(z.nnz))
        results.append(row)
        details[method] = dict(accuracy=float(np.mean(valid.department.to_numpy()==p)),
                               fit_seconds=fit_seconds, validation_predict_seconds=predict_seconds,
                               per_class=per_class, confusion_matrix=matrix, **extra)
        predictions[f'department_{method}'] = p
        errors.extend(dict(method=method, **item) for item in focused)
    if predictions.id.tolist() != valid.id.tolist():
        raise RuntimeError('Порядок ID изменился')
    return results, details, predictions, pd.DataFrame(errors, columns=['method','focus','id','actual','predicted','kind'])
