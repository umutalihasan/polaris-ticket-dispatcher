"""Частотный baseline по правилам практикума №9."""
from sklearn.dummy import DummyClassifier


def fit_frequency(x_train, y_train):
    if len(x_train) != len(y_train) or len(y_train) == 0:
        raise ValueError('Некорректная обучающая выборка')
    label = sorted(y_train.mode().tolist())[0]
    model = DummyClassifier(strategy='constant', constant=label)
    model.fit(x_train.to_frame(), y_train)
    return model, label
