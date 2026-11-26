"""Общая фабрика текстовых моделей. Базовые параметры №9 неизменны."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline


def make_text_classifier(weight=None):
    if weight not in (None, 'balanced'):
        raise ValueError('Неподдерживаемый вес классов')
    return make_pipeline(TfidfVectorizer(), LogisticRegression(
        max_iter=500, class_weight=weight, random_state=42))
