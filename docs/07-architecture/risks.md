# Реестр архитектурных рисков

Владелец всех рисков: Ягджиоглу Умут (UMUT YAĞCIOĞLU). Оценки L и I от 1 до 5, произведение L×I используется для приоритизации: 15–25 высокий, 8–14 средний, 1–7 низкий. Это качественная оценка, не измеренная вероятность. Все риски открыты до доказательства или явного принятия остаточного риска.

| ID | Риск | L | I | Балл | Снижение | Доказательство |
|---|---|---:|---:|---:|---|---|
| R01 | Превышение срока индивидуальной разработки | 5 | 5 | 25 | Вертикальный прототип прежде инфраструктуры | №10 E2E |
| R02 | Синтетические английские данные не представляют реальную поддержку | 4 | 5 | 20 | Ограничить область использования, отдельно проверить реальные данные | Документированная граница; независимая оценка |
| R03 | Python 3.15 dependency compatibility | 4 | 4 | 16 | Чистая venv, binary wheels, lock | Установка/import/smoke |
| R06 | CPU/RAM/disk contention | 4 | 4 | 16 | Limits и bounded compute | QA-06, FF-16 |
| R04 | Critical Recall ниже цели | 3 | 5 | 15 | Validation, class weighting | №9 validation, №13 holdout |
| R05 | Двойная запись / неизвестный commit | 3 | 5 | 15 | Unique key, fingerprint, atomic UoW | FF-11 |
| R07 | Недостаточная аутентификация / authorization | 3 | 5 | 15 | Private demo; verified actor до внешнего доступа | QA-11 |
| R08 | Гонка recovery/finalization | 3 | 5 | 15 | Conditional atomic update | FF-15 |
| R09 | Backup не восстанавливается | 3 | 5 | 15 | Restore drill в отдельной среде | FF-22 |
| R11 | XState/Query drift | 3 | 4 | 12 | State ownership, единственный вызов | QA-12 |
| R12 | Bundle/runtime несовместимы | 3 | 4 | 12 | Manifest, locks, smoke, rollback | QA-09 |
| R15 | Telemetry/WAL заполняет диск | 3 | 4 | 12 | Retention, alerts, limits | Disk/WAL tests |
| R17 | Избыточная абстракция | 4 | 3 | 12 | Минимальные ports и modules | Code review |
| R18 | Single host / DB outage | 3 | 4 | 12 | Recovery runbook, без HA обещаний | Restore drill |
| R10 | Старые команды после PITR | 2 | 5 | 10 | Recovery Epoch, ручная сверка | Epoch tests |
| R13 | Небезопасный joblib | 2 | 5 | 10 | Доверенное происхождение, least privilege | Artifact review |
| R16 | Holdout leakage | 2 | 5 | 10 | Отдельный test до №13 | FF-21 |
| R14 | Parallel медленнее sequential | 3 | 3 | 9 | Benchmark-gated strategy | PERF sequential/parallel |

## Визуальные материалы

### Architecture Risk Heatmap

![Architecture Risk Heatmap](assets/quality-review/risk-heatmap.svg)

[Открыть SVG](assets/quality-review/risk-heatmap.svg)
