# Системная надёжность и восстановление

## Принятые решения

![Multi-Layered Recovery-Oriented Resilience](assets/architecture/resilience-system.svg)

[Открыть SVG](assets/architecture/resilience-system.svg)

![Circuit Breaker](assets/workflows/circuit-breaker.svg)

[Открыть SVG](assets/workflows/circuit-breaker.svg)

![Отказ модели / ручная обработка](assets/workflows/failure-sequence.svg)

[Открыть SVG](assets/workflows/failure-sequence.svg)

![System Failure Simulator / snapshots](assets/quality-review/failure-modes.svg)

[Открыть SVG](assets/quality-review/failure-modes.svg)

Policy-Based Recovery-Oriented Resilience; Durable State + Startup/Periodic Reconciliation; Transaction-Aware Adaptive Retry; Progressive OpenTelemetry-Native Observability; Multi-Layered Backup & Recovery. Эти составные названия описывают решения проекта, а не отдельные отраслевые стандарты.

| Отказ | Реакция | Восстановление |
|---|---|---|
| ML недоступен | Graceful degradation, ручное решение | Breaker, restart, новый прогноз по запросу |
| ML overload | Bulkhead, admission, ограниченное ожидание | Освобождение фактической capacity |
| Невалидная модель | All-or-Nothing; не сохранять частичный прогноз | Проверка bundle, rollback |
| Core crash | Сохранённый operation state | Restart, reconciliation |
| PostgreSQL недоступен | Fail-closed; не подтверждать запись | Reconnect, проверить результат |
| Ответ после commit потерян | Unknown outcome | Сверка с key и fingerprint |
| Concurrent decisions | 409, сохранить черновик | Обновить версию, явное решение оператора |
| Collector недоступен | Ограничить или отбросить telemetry | Restart, бизнес-история в БД |
| Потеря диска | Не принимать записи | Восстановить БД и artifacts из независимых копий |

## Политики повторов

![Transaction-Aware Adaptive Retry](assets/workflows/retry-policy.svg)

[Открыть SVG](assets/workflows/retry-policy.svg)

![Unknown Outcome Reconciliation](assets/workflows/unknown-outcome.svg)

[Открыть SVG](assets/workflows/unknown-outcome.svg)

![Retry amplification / snapshot](assets/quality-review/retry-amplification.svg)

[Открыть SVG](assets/quality-review/retry-amplification.svg)

| Вызов | Владелец | Автоматический повтор после первого |
|---|---|---|
| GET | TanStack Query | 1 при временной сетевой ошибке |
| Create / Decide / Predict | Core + клиентская сверка | 0 |
| Core -> ML | HTTP adapter | 0; до 1 только после benchmark и разрешения политики |
| DB transaction | UoW / orchestration | До 1 при подтверждённом rollback и безопасной повторяемости всей транзакции |
| Telemetry, backup | Отдельный operational policy | Ограничены независимо от бизнес-запросов |

Retry разрешается только при временной ошибке, доказанной безопасности, остатке deadline, доступном budget и capacity. Backoff и jitter не увеличивают общий deadline. Не повторять validation, version conflict, open breaker, overload и неизвестный commit автоматически. Для unknown outcome сохраняем тот же key и fingerprint, проверяем результат. При подтверждённом неуспехе новая попытка прогноза получает новый key. Не умножать повторы по слоям.

## Operation lifecycle

![Durable Operation State](assets/workflows/operation-state.svg)

[Открыть SVG](assets/workflows/operation-state.svg)

![Startup / Periodic Reconciliation](assets/workflows/recovery-supervisor.svg)

[Открыть SVG](assets/workflows/recovery-supervisor.svg)

Создание running фиксируется до HTTP-вызова ML. Вторая транзакция условно переводит running в succeeded и сохраняет прогноз при допустимом deadline. Failed и timed_out также terminal. Recovery Supervisor на startup и периодически выбирает просроченные running ограниченными batch и обновляет по условию status=running и deadline_at <= DB clock. Успешное завершение проверяет состояние и deadline в атомарной операции; при конфликте не создаёт запись. Успех определяется commit, а не получением ML response. Нет открытой транзакции во время ML вызова. Supervisor не вызывает ML и не возвращает terminal в running. Избегаем unbounded maintenance loops и защищаем гонку с финализацией. При недоступной БД повторяем проверку позже с ограниченным интервалом, не выдумываем терминальное состояние.

## Начальные параметры (предложения, не результаты измерений)

![Prediction Latency Budget](assets/quality-review/latency-budget.svg)

[Открыть SVG](assets/quality-review/latency-budget.svg)

Core prediction deadline 2000 ms; ML max budget 1300 ms с учётом остатка; browser timeout 3000 ms; breaker 3 последовательные инфраструктурные ошибки, cooldown 10 s, half-open probe 1; recovery 5 s. Бюджет latency: API 150 ms, initial DB 150 ms, ML HTTP/wait/inference 1300 ms, final DB 150 ms, reserve 250 ms. Успешный ответ должен включать commit; дедлайн сам по себе не гарантирует успех. Не считать 422 ошибкой breaker, отдельно учитывать overload. Конкретные DB pool, compute slots, process count, limits и retry budget выбираются после нагрузочного теста. Тайм-аут потока не равен остановке вычисления.

## Наблюдаемость

![Progressive OpenTelemetry-Native Observability](assets/architecture/observability.svg)

[Открыть SVG](assets/architecture/observability.svg)

![Deployment profiles](assets/architecture/monitoring-profiles.svg)

[Открыть SVG](assets/architecture/monitoring-profiles.svg)

![Trace Explorer / 146 ms](assets/quality-review/trace-example.svg)

[Открыть SVG](assets/quality-review/trace-example.svg)

![Polaris Observability / dashboard](assets/quality-review/dashboard-example.svg)

[Открыть SVG](assets/quality-review/dashboard-example.svg)

Development: JSON logs, correlation/trace IDs, health endpoints, OTel instrumentation с локальным или отключённым экспортом. Monitoring: Collector, Prometheus, Grafana и DB metrics. Full: добавить Loki, Tempo и alerting. Профили меняют экспорт, не семантику продукта. W3C trace context между Core и ML, correlation ID для диагностики, operation ID для записи в БД. Метрики: latency p50/p95/p99/max, success/timeout/overload, active compute, pool wait, breaker state, retry attempts, recovered operations, conflicts, backup age, WAL lag. IDs и raw text не становятся metric labels; чувствительные поля исключаются из logs/spans. Очереди и экспорт ограничены; потеря технической telemetry допустима, потеря бизнес-истории нет. Liveness не равна readiness; ML недоступность не делает Core unready для ручной обработки при доступной БД. Model quality и операционные метрики разделены.

## Backup / Disaster Recovery

![Multi-Layered Backup & Recovery](assets/architecture/backup-recovery.svg)

[Открыть SVG](assets/architecture/backup-recovery.svg)

![Физическое размещение](assets/architecture/deployment.svg)

[Открыть SVG](assets/architecture/deployment.svg)

![Recovery Point / Recovery Time](assets/quality-review/rpo-rto.svg)

[Открыть SVG](assets/quality-review/rpo-rto.svg)

Persistent volume защищает от обычного restart, не от потери диска. P1: logical backup pg_dump/pg_restore, роли и конфигурация отдельно, независимое хранилище, проверка restore. P2: physical base/full/differential backup и непрерывный WAL archive через pgBackRest, PITR, независимые зашифрованные копии моделей, manifests, migrations, dependency locks и инструкции. Retention сохраняет целую цепочку base backup + WAL. Предложения: logical ежедневно (14 дней), full еженедельно (4 поколения), differential ежедневно, restore drill ежемесячно и после существенных изменений. RPO <=5 min и RTO <=60 min для PITR профиля являются целями, не гарантиями; измерить на выбранной инфраструктуре. 3-2-1 как целевая политика, проверить независимость копий. Следить за WAL lag и заполнением диска. Не хранить ключ шифрования только рядом с копией.

Восстановление: остановить записи; выбрать recovery target; восстановить БД в изолированной среде; проверить схему, роли, FK и данные; восстановить совместимый Core и model bundle; создать новый Recovery Epoch после возврата к backup/PITR, не менять при обычном restart; провести reconciliation и smoke tests; только после проверки открыть ручную обработку, затем ML при readiness. Recovery Epoch проверяется сервером на всех write paths. Старые невыясненные команды не повторяются автоматически после смены поколения. Реализация хранилища epoch и обмена с клиентом уточняется до P2; до этого восстановление требует ручного блокирования старых сессий и сверки. При failed restore система остаётся закрытой. Нет автоматического failover и гарантии нулевой потери данных.

## Визуальные материалы

### Restart-Based Deployment + Rollback

![Restart-Based Deployment + Rollback](assets/workflows/ml-lifecycle.svg)

[Открыть SVG](assets/workflows/ml-lifecycle.svg)

### All-or-Nothing / snapshot

![All-or-Nothing / snapshot](assets/quality-review/all-or-nothing.svg)

[Открыть SVG](assets/quality-review/all-or-nothing.svg)

### Recovery / Finalization Race

![Recovery / Finalization Race](assets/workflows/recovery-race.svg)

[Открыть SVG](assets/workflows/recovery-race.svg)

### Recovery Epoch / после PITR

![Recovery Epoch / после PITR](assets/workflows/recovery-epoch.svg)

[Открыть SVG](assets/workflows/recovery-epoch.svg)

### Logical Backup Interval / snapshot

![Logical Backup Interval / snapshot](assets/quality-review/backup-interval.svg)

[Открыть SVG](assets/quality-review/backup-interval.svg)
