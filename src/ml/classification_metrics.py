"""Метрики классификации с явным покрытием целевых классов."""
import numpy as np
from sklearn.metrics import f1_score


def classification_metrics(truth, predicted, labels):
    y, p = np.asarray(truth), np.asarray(predicted)
    if y.ndim != 1 or p.ndim != 1 or len(y) != len(p) or not len(y):
        raise ValueError('Несовпадение числа прогнозов')
    if not set(y).issubset(labels) or not set(p).issubset(labels):
        raise ValueError('Неизвестный класс')
    return {avg: float(f1_score(y, p, average=avg, labels=labels, zero_division=0))
            for avg in ('macro', 'weighted')}
