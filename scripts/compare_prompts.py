"""Воспроизводимая демонстрация из практикума №1."""
from src.text import combine_text


def original(subject, text):
    return (subject + ' ' + text).strip()


def vague(subject, text):
    return ' '.join((subject + ' ' + text).lower().split())


CASES = [
    ('payment', 'failed', 'payment failed'),
    (None, 'Help', 'Help'),
    ('Question', None, 'Question'),
    ('  A', 'B  C  ', 'A B  C'),
    (' ', '', ''),
]

if __name__ == '__main__':
    for name, function in [('Исходник', original), ('Плохой промпт', vague), ('Хороший промпт', combine_text)]:
        passed = 0
        for subject, text, expected in CASES:
            try:
                passed += function(subject, text) == expected
            except TypeError:
                pass
        print(f'{name}: {passed}/{len(CASES)}')
