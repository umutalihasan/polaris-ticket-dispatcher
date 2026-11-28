# 9.7. Реестр решений Controlled Optimization

Согласовано пользователем 26.11.2026: 9 новых решений, всего 57 с [48 решениями 9.6](decision-register-9.6.md). Статус: реализация подготовлена, локальные эксперименты ещё не выполнены.

| ID | Вариант | Решение |
|---|---|---|
| OPT-01 | C | Staged task-specific ablation |
| OPT-02 | B | Five-level normalized partial weighting |
| OPT-03 | C | Task-specific sparse ablation |
| OPT-04 | B | Baseline + controlled N01 for Category / Urgency |
| OPT-05 | B | LR + LinearSVC + ComplementNB; SGD conditional |
| OPT-06 | B | Bounded sequential tuning |
| OPT-07 | B | Hard gate + oracle + conditional + joint metrics |
| OPT-08 | B | Quality-resource Pareto + local profiling |
| OPT-09 | B | Train-only fixed 3-fold CV + frozen shortlist |

Не изменяются: taxonomy, scope, frozen splits, исторические модели и результаты 9.6. Не выбирается production model. Дополнительные SGD, calibration и interaction experiments требуют отдельного согласования.

[Протокол](optimization-protocol-9.7.md) | [Матрица](optimization-matrix-9.7.md) | [Проверка](verification-9.7.md).
