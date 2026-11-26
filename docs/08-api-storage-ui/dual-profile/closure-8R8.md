# Итог 8R.8: локальная проверка

Локально сообщены 144 passed + 17 subtests (6.14 s), 25 targeted tests (2.42 s), pip check OK, все 4 OpenAPI OK, PostgreSQL 17 schema-v2 COMMIT и smoke ROLLBACK с exit 0. Повторные 9 baseline-метрик совпали. Exact prediction parity: Polaris frequency 4000/4000, department 4000/4000, Endava 41579/41579 строк выходного CSV, отличий 0; схемы совпали. Это не число уникальных Endava tickets. Источник: вывод пользователя от 26.11.2026; HTTP, конкурентные транзакции и production latency не проверены.

[Машиночитаемые доказательства](closure-evidence.json). Исходные отчёты не переписываются.

| Experiment | Old run | New run | Rows | Differences |
|---|---|---|---:|---:|
| Polaris Frequency | `p09-frequency-20261126T060854Z-7863af1d` | `p09-frequency-20261126T091341Z-45852df7` | 4000 | 0 |
| Polaris Department | `p09-department-20261126T063213Z-509d597c` | `p09-department-20261126T091344Z-872dfc04` | 4000 | 0 |
| Endava-real | `e09-20261126T073603Z-2d4f3f56` | `e09-20261126T091357Z-3c14fabf` | 41579 | 0 |

## Следующий этап

9.6: Polaris priority standard/balanced; Endava type и conditional urgency standard/balanced; oracle и predicted-gate метрики отдельно. №10 runtime; №12 HTTP/concurrency/fault/resource; №13 отдельная final оценка. Полные оригиналы ADR не восстановлены; peer review не проведён. Commit/push пока не подтверждены.
