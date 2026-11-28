# Проверка 9.6.IMP

## Исторический план до локального запуска

| Группа | Проверка | Статус до локального запуска |
|---|---|---|
| V01 | Fixed path и pinned SHA, отказ при ссылке | Код и fixture; development preflight открыт |
| V02-04 | subject/text, join, Task scope и supports | Код; локальные данные не открывались |
| V05-06 | Параметры factory, независимые pipeline | Fixture без fit |
| V07-10 | Critical, applicability, outcome, failure rejection | Synthetic fixture |
| V11 | Probability shape, finite, sum, argmax | Synthetic fixture |
| V12 | Joint alignment | Synthetic fixture |
| V13 | Replay metrics, source runs, ID/labels | Fixture; реальные CSV на локальном ПК |
| V14 | Manifest completion and tamper rejection | Synthetic fixture |
| V15 | Fit/transform/predict, artifact, warning | Локальное измерение открыто; RSS NOT_MEASURED |
| V16 | Локальные результаты, отсутствие customer text в отчётах | Проверка staging перед commit |
| V17 | Пять официальных строк, восемь столбцов | Suite; локальный запуск открыт |
| V18 | Существующие тесты/контракты без изменений | Полная регрессия на ПК после проверки доступа к данным |

Не запускать автоматически все старые tests, пока не проверено отсутствие чтения закрытых данных. Fixture в `tests/test_ml_baseline96.py` не выполняют fit. Эта таблица отражает состояние до локального запуска. Актуальные результаты приведены ниже. Независимая peer review, runtime и финальная оценка не заявлены. Исторические source hashes и logs не заменяют текущий HEAD.

<!-- 96-closure-start -->

## Результаты локальной проверки 9.6.IMP (26.11.2026)

Источник: консольные результаты автора на Windows, Python 3.15.2, scikit-learn 1.9.1. Все показатели относятся к frozen development validation, а не к final test.

| Модель | Macro F1 | Weighted F1 | Accuracy | Validation |
|---|---:|---:|---:|---:|
| P01 | 0.993122 | 0.995750 | 0.995750 | 4000 |
| P02 | 0.996436 | 0.996255 | 0.996250 | 4000 |
| T01 | 0.984395 | 0.987357 | 0.987428 | 9704 |
| T02 | 0.989353 | 0.991335 | 0.991344 | 9704 |
| U01 | 0.501759 | 0.563970 | 0.575100 | 2763 |
| U02 | 0.531995 | 0.561093 | 0.553746 | 2763 |

### Обязательный отчёт Polaris

| Target | Method | Macro F1 | Weighted F1 | Critical TP | FN | FP | Recall |
|---|---|---:|---:|---:|---:|---:|---:|
| Department | freq | 0.142600 | 0.395001 | N/A | N/A | N/A | N/A |
| Department | text | 0.932873 | 0.995284 | N/A | N/A | N/A | N/A |
| Priority | freq | 0.179282 | 0.400874 | 0 | 214 | 0 | 0 |
| Priority | text | 0.993122 | 0.995750 | 210 | 4 | 0 | 0.981308 |
| Priority | balanced | 0.996436 | 0.996255 | 214 | 0 | 0 | 1.000000 |

D02 остаётся дополнительным экспериментом. Высокие показатели Polaris не доказывают переносимость синтетических данных на реальные обращения.

### Endava: applicability и conditional outcome

| Gate | TP | FN | FP | TN | Вызовы urgency (offline simulation) |
|---|---:|---:|---:|---:|---:|
| T01 | 2652 | 111 | 11 | 6930 | 2663 |
| T02 | 2712 | 51 | 33 | 6908 | 2745 |

| Chain | Type / urgency | Верно из 9704 | Wrong urgency | Missed | False |
|---|---|---:|---:|---:|---:|
| G00 | Frequency / Frequency | 6941 | 0 | 2763 | 0 |
| G01 | T01 / U01 | 8464 | 1118 | 111 | 11 |
| G02 | T01 / U02 | 8410 | 1172 | 111 | 11 |
| G03 | T02 / U01 | 8465 | 1155 | 51 | 33 |
| G04 | T02 / U02 | 8409 | 1211 | 51 | 33 |

G03: 1557 корректных applicable outcomes из 2763 (56.35%). Высокая общая accuracy частично обусловлена долей N/A. Urgency является основным источником ошибок цепочки. Native коды не переводятся в Polaris priority.

### Full-ticket joint exact match

| Polaris | Верно из 4000 | Endava | Верно из 9704 |
|---|---:|---|---:|
| D00+P00 | 1641 | E00+G00 | 4931 |
| D01+P01 | 3968 | E01+G01 | 7394 |
| D01+P02 | 3967 | E01+G02 | 7352 |
| D02+P01 | 3972 | E01+G03 | 7395 |
| D02+P02 | 3973 | E01+G04 | 7349 |
| | | E02+G01 | 6879 |
| | | E02+G02 | 6842 |
| | | E02+G03 | 6877 |
| | | E02+G04 | 6839 |

Максимумы на validation: Polaris 0.99325, Endava 0.762057 (округлено). Не являются окончательным выбором моделей.

### Проверка

- 48 согласованных проектных решений; 15 базовых методов; 5 conditional chains; 14 joint comparisons.
- Source-only preflight: 28 изменений, повторный check 0; оба development preflight успешны.
- Новые fixture: 16 passed.
- Защищённая регрессия: 159 passed, 1 deselected, 17 subtests passed (4.70 s).
- Первый защищённый запуск: 159 passed, 1 failed; audit hook заблокировал попытку открытия `data/cleaned.csv`. Тест `test_actual_splits_when_data_available` исключён в повторном запуске. Не считать его пройденным и не запускать reconstruction на полном наборе в development.
- Оба notebook исполнены в локальных копиях без нового обучения. Предупреждения Windows ZeroMQ и TCP без шифрования не привели к ошибке выполнения; изоляция kernel по сети отдельно не проверена.
- pip check: OK. Convergence warnings и validation zero vectors для шести моделей: 0.
- Суммарное измеренное fit time: около 4.32 s; модели около 1.16 MiB. Batch timing не равен HTTP latency. Peak RSS: NOT_MEASURED.

### Воспроизводимость

- Polaris: `runs/p09-priority-20261126T114846Z-15be356d`
- Endava: `data/external/endava-real/runs/e09-conditional-20261126T114855Z-708d2c23`
- Suite: `runs/p09-baseline-suite-20261126T115008Z-317432cc`
- Notebook review: `runs/p09-notebook-review-no2scrch`

Эти локальные каталоги исключены из Git. Данные, вероятности, ID ошибок и joblib не публикуются. Копии notebook исполнены; исходные notebook остаются параметризованными. Настоящее подтверждение относится к сообщённым локальным результатам, а не к повторному запуску при исправлении Markdown.

### Ограничения и следующие шаги

Закрытие 9.6.IMP относится к baseline и локальной проверке. Не заявлены: окончательный выбор моделей, итоговые bundles, runtime, peak RSS, production latency, независимая рецензия и финальная оценка. Разбор отдельной ошибки по требованиям практикума №9 и robustness остаются в дальнейшем плане. Независимая рецензия не планируется автором индивидуального проекта; это не подтверждение её выполнения или освобождения преподавателем. Полные оригиналы ADR не восстановлены, это архивное ограничение. Final split обоих профилей остаётся закрытым до №13. Следующий этап 9.7: согласование контролируемого плана оптимизации после baseline.

<!-- 96-closure-end -->
