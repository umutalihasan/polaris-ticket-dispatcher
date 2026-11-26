"""Метрики на фиксированном наборе классов."""
import numpy as np
from src.ml.classification_metrics import classification_metrics


def score(target, method, truth, predicted, labels):
    y, p = np.asarray(truth), np.asarray(predicted)
    if len(y) != len(p) or not len(y):
        raise ValueError('Несовпадение числа прогнозов')
    if not set(y).issubset(labels) or not set(p).issubset(labels):
        raise ValueError('Неизвестный класс')
    row = {'target': target, 'method': method, 'n': len(y)}
    row.update(classification_metrics(y, p, labels))
    row.update(tp=None, fn=None, fp=None, recall=None)
    if target == 'priority':
        a, b = y == 'critical', p == 'critical'
        tp, fn, fp = int((a & b).sum()), int((a & ~b).sum()), int((~a & b).sum())
        row.update(tp=tp, fn=fn, fp=fp, recall=tp/(tp+fn) if tp+fn else None)
    return row
