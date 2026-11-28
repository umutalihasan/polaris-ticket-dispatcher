# 9.7. Матрица экспериментов

| Task | F00 | F01 | F02 | F03 | F04 | F05 | F06 | Feature configs |
|---|---|---|---|---|---|---|---|---:|
| PD | + | + | + | + | | | | 4 |
| PP | + | + | + | + | | | | 4 |
| EC | + | + | + | + | + | + | + | 7 |
| ET | + | + | + | + | | | | 4 |
| EU | + | + | + | + | + | + | + | 7 |

F00 historical TF-IDF defaults; F01 word (1,2), cap 60 000; F02 char_wb (3,5), cap 100 000; F03 FeatureUnion 1:1 F01/F02, cap 160 000; F04 separate subject/body word (1,2), caps 30 000/60 000; F05 L2 normalized count (1,2), F06 binary count (1,2), cap 60 000. Новые features min_df=2, nonnegative sparse. Каждая TF-IDF ветвь нормализуется L2, без дополнительной общей нормализации F03/F04. N00 historical join. N01 NFC + whitespace collapse по полям; только EC/EU.

W00..W04: alpha 0 / .25 / .5 / .75 / 1. Формула r=(N/(K*n_c))^alpha, w=r / sample-weighted mean(r). W00 и W04 используют historical None/balanced для LR/SVC; CNB sample_weight. R01=C0/3, R02=3*C0; R00 historical. M01 LinearSVC C=1, dual=auto, max_iter=5000, tol=0.0001, random_state=42; M02 ComplementNB alpha=1, norm=False. LR regularization не переносится в SVC/NB. SGD disabled.

| Stage | Max configurations | Max CV fit |
|---|---:|---:|
| features (26 + 5 anchors) | 31 | 93 |
| weights | 28 | 84 |
| regularization | 10 | 30 |
| classifiers | 10 | 30 |
| normalization | 2 | 6 |
| Всего CV | 81 | 243 |
| Validation shortlist | 10 | 10 full-train |

Общий максимум 253 fit на одну цепочку, до удаления duplicates. Матрица A фиксирована; B-E детерминированно разрешаются из предыдущих результатов. Пять balanced CV anchors включены для сравнения с F00 независимо от отбора. Failure учитывается в бюджете; число фактически начатых fit может быть меньше. Результаты не измерены на реальных данных в пакете реализации.

| Task | Max CV config | Max CV fit | Max full-train |
|---|---:|---:|---:|
| PD | 13 | 39 | 2 |
| PP | 13 | 39 | 2 |
| EC | 21 | 63 | 2 |
| ET | 13 | 39 | 2 |
| EU | 21 | 63 | 2 |

Конфигурация: `configs/praktikum09-optimization.json`. Подробности [протокола](optimization-protocol-9.7.md).
