# Architecture Quality Review

Lightweight ATAM, индивидуальная самооценка. Не является формальным ATAM с независимой группой или результатом peer review. Не измеряет фактическую надёжность. Приоритеты H/M/L и оценки рисков экспертные.

## Business drivers и utility tree

![ATAM Utility Tree](assets/quality-review/utility-tree.svg)

[Открыть SVG](assets/quality-review/utility-tree.svg)

| Ветка | Сценарии | Важность / сложность |
|---|---|---|
| Reliability | QA-01, QA-02 | H/M, H/H |
| Integrity | QA-03, QA-04 | H/H, H/M |
| Performance | QA-05, QA-06 | H/M, H/H |
| ML quality | QA-07, QA-08 | H/H, H/M |
| Modifiability | QA-09, QA-10 | H/M, M/M |
| Security / UX | QA-11, QA-12 | H/H, H/M |
| Operability | QA-13, QA-14 | M/M, M/H |

Драйверы: не пропускать critical, снизить ручную нагрузку, сохранить ручной режим и историю, получить быстрый воспроизводимый прототип, независимо менять модели. Ограничение: индивидуальная работа и сроки. H/H требуют приоритетной проверки.

## Quality attribute scenarios

![Optimistic Locking + Append-Only](assets/workflows/optimistic-locking.svg)

[Открыть SVG](assets/workflows/optimistic-locking.svg)

![Bounded Compute / Admission](assets/workflows/ml-compute.svg)

[Открыть SVG](assets/workflows/ml-compute.svg)

![Отказ модели / ручная обработка](assets/workflows/failure-sequence.svg)

[Открыть SVG](assets/workflows/failure-sequence.svg)

![Unknown Outcome Reconciliation](assets/workflows/unknown-outcome.svg)

[Открыть SVG](assets/workflows/unknown-outcome.svg)

![Prediction Latency Budget](assets/quality-review/latency-budget.svg)

[Открыть SVG](assets/quality-review/latency-budget.svg)

![Trace Explorer / 146 ms](assets/quality-review/trace-example.svg)

[Открыть SVG](assets/quality-review/trace-example.svg)

![System Failure Simulator / snapshots](assets/quality-review/failure-modes.svg)

[Открыть SVG](assets/quality-review/failure-modes.svg)

| ID | Источник / стимул | Среда | Артефакт | Реакция | Критерий |
|---|---|---|---|---|---|
| QA-01 | ML падает | БД и Core здоровы | API, UI | Ручной режим | Create/Get/Decide проходят, нет частичного прогноза |
| QA-02 | Core падает после первого commit | Restart | Operation store | Reconcile | После expiry и успешного bounded sweep terminal, без повторного ML |
| QA-03 | Клиент повторяет key | Потеря ответа, конкуренция | DB | Сверка | Один бизнес-результат; другой fingerprint отклонён |
| QA-04 | Два оператора с одной версией | Concurrent writes | Decision store | Version check | Один commit, один 409, история сохранена |
| QA-05 | Оператор запрашивает прогноз | Согласованная нормальная среда | Core/DB/ML | Успех после commit | Каждый контрольный запрос <=2 s; отдельно success rate |
| QA-06 | Поток прогнозов превышает capacity | Overload | ML, Core | Ограниченный отказ | Фактические задачи <= лимита; ручной режим доступен |
| QA-07 | ML инженер проверяет выбранную модель | Финальный holdout №13 | Pipelines | Отчёт | Macro F1 >=0,72; critical recall >=0,80; Weighted F1 обеих моделей |
| QA-08 | Одна строка в train/serving | Deploy | Preprocessing | Совпадение | Одинаковое представление и эквивалентные predictions |
| QA-09 | Новый совместимый bundle | Maintenance | ML | Restart/rollback | Core code unchanged, smoke succeeds |
| QA-10 | Новая функция | Development | Slices | Изолированное изменение | Нет запрещённых импортов; несвязанные сценарии проходят |
| QA-11 | Неавторизованный клиент | External deployment | API/DB | Отказ | Нет несанкционированного чтения/записи; secrets absent |
| QA-12 | Поздний ML response | Editing | XState | Раздельное отображение | Черновик и итог не перезаписаны |
| QA-13 | Ошибка inference | Monitoring | Telemetry | Диагностика | По trace ID найдены Core и ML spans; без raw text |
| QA-14 | Потерян диск | PITR profile | Backup | Restore | Целевые RPO <=5 min, RTO <=60 min; измерить drill |

Macro F1 отдельно для каждой модели является строгим проектным предложением, требует согласования с преподавателем. Test не используется для выбора модели или threshold. QA-05 не заменяется p95; измерить каждый контрольный запрос в согласованной среде. Предложение нагрузки: 200 последовательных запросов, 5/10/25 concurrent clients, отдельно healthy/degraded и monitoring off/on; фиксировать hardware, model version, warmed/cold и success rate.

## Trade-offs и sensitivity points

| Решение | Выигрыш | Цена / чувствительный параметр |
|---|---|---|
| Отдельный ML | Lifecycle, изоляция | HTTP latency; deadline и capacity |
| Hexagonal + slice | Изменяемость | Количество портов и модулей |
| Append-only | Аудит | Индексы, рост истории, retention |
| All-or-Nothing | Полный контракт | Отказ при ошибке одной модели |
| Breaker / retry | Защита от каскада | Threshold, cooldown, retry budget |
| Recovery | Терминальные состояния | Period, deadline, гонки |
| Optimistic lock | Нет silent overwrite | Conflict handling, idempotency lifetime |
| OTel | Диагностика | Sampling, queue, CPU/RAM/disk |
| PITR | Потенциально меньший RPO | WAL lag и целая backup chain |
| XState + Query | Управляемый UX | Два вида state; чёткое владение |

## Согласованные исправления

![Startup / Periodic Reconciliation](assets/workflows/recovery-supervisor.svg)

[Открыть SVG](assets/workflows/recovery-supervisor.svg)

| ID | Решение | Проверка |
|---|---|---|
| CR01 | Capacity до фактического завершения вычисления, без nested pool deadlock | FF-16 |
| CR02 | Условная атомарная финализация и recovery, проверка deadline в БД | FF-15 |
| CR03 | Query server cache, XState workflow/draft; единый владелец вызова | QA-12 |
| CR04 | Persistent key, fingerprint, scope, concurrent key и клиентская lifecycle | FF-11; контракт №8 |
| CR05 | Recovery Epoch после возврата в прошлое, серверная проверка записи | FF-22; P2 |
| CR06 | Лимиты CPU/RAM/disk на уровне deployment | QA-06, benchmark |
| CR07 | Security boundary, проверенная идентичность оператора, authz, TLS, private network | QA-11; до внешнего запуска |
| CR08 | ML quality отдельно от telemetry и operator corrections | QA-07, FF-21 |

Все восемь приняты автором. Отклонённых нет. Числа, конкретные реализации и доказательства остаются открытыми.

## Overengineering review

![Architecture Fitness Functions](assets/quality-review/fitness-gates.svg)

[Открыть SVG](assets/quality-review/fitness-gates.svg)

![Progressive Architecture](assets/quality-review/progressive-roadmap.svg)

[Открыть SVG](assets/quality-review/progressive-roadmap.svg)

![Варианты стратегии реализации](assets/swot/implementation-options.svg)

[Открыть SVG](assets/swot/implementation-options.svg)

![Матрица стратегии реализации](assets/decision-matrices/implementation-matrix.svg)

[Открыть SVG](assets/decision-matrices/implementation-matrix.svg)

![Architecture Risk Heatmap](assets/quality-review/risk-heatmap.svg)

[Открыть SVG](assets/quality-review/risk-heatmap.svg)

![Weighted Implementation Decision](assets/decision-matrices/progressive-decision.svg)

[Открыть SVG](assets/decision-matrices/progressive-decision.svg)

Сохраняем 13 ADR, но coordinator только для прогноза, fixed graph вместо DAG engine, UoW делегирует ORM, один DB, минимальные порты, FSD по потребности, одна политика для конкретной границы, maintenance supervisor только для reconciliation. Не вводим Kafka/RabbitMQ, Redis, Temporal, Kubernetes, service mesh, physical CQRS, Event Sourcing, feature store, MLflow, microfrontends или HA в MVP. Полный monitoring и PITR по профилям. Parallel Strategy benchmark-gated. Progressive Architecture принята. P0: короткий вертикальный сценарий, integrity, manual fallback, базовые breaker/bulkhead/recovery/logs. P1: expanded fault tests, OTel monitoring, logical restore, ресурсные замеры. P2: full observability, external physical backup/WAL/PITR, Recovery Epoch. До публичного запуска необходимы security и независимая проверенная копия; P2 не является основанием откладывать эти меры.

Итог: архитектура условно пригодна к реализации; нет подтверждённых независимых результатов ATAM, performance или security tests. Главный риск - объём реализации одним человеком. Открытые риски в [реестре](risks.md).

## Визуальные материалы

### Recovery / Finalization Race

![Recovery / Finalization Race](assets/workflows/recovery-race.svg)

[Открыть SVG](assets/workflows/recovery-race.svg)

### Recovery Epoch / после PITR

![Recovery Epoch / после PITR](assets/workflows/recovery-epoch.svg)

[Открыть SVG](assets/workflows/recovery-epoch.svg)

### Overengineering Analysis

![Overengineering Analysis](assets/quality-review/overengineering.svg)

[Открыть SVG](assets/quality-review/overengineering.svg)
