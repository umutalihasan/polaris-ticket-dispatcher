# Согласованный baseline 8.8

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** 8R.8: два одновременно доступных профиля, один Core, ML Service, PostgreSQL и React. V1 сохраняется для Polaris; v2 обслуживает оба профиля. Runtime ещё не реализован; интеграция №10, конкурентные и fault tests №12, финальная оценка №13. [DP-CT01..20](dual-profile/README.md) имеют приоритет в вопросах профилей. Старые 81 ADR и CR01..23 сохраняются как база.

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

81 ADR, CR-01–23, CF-01–25. Hybrid modular monolith + отдельный ML; Hexagonal + Vertical Slice; Core FastAPI, PostgreSQL Transactional CQRS + history, React/TS FSD + XState + TanStack Query. ML - два классификатора, sequential default, immutable verified bundle, all-or-nothing, restart/rollback.

P0 - четыре обязательные операции, inbox, command lookup, session bootstrap/logout, пять бизнес-таблиц, contextual FK, CAS, idempotency, ручное решение при отказе ML, scoped recovery и UI. P1 - полная история, search/filters, расширенные model-based/fault tests. P2 - cross-tab orchestration, advanced telemetry, PITR/HA только по необходимости. Отдельный login endpoint зависит от identity adapter. Не добавлять generic event bus, broker, offline queue, Redux, Kubernetes.

Источники истины: [taxonomy](../../contracts/taxonomy.json), [validation](../../contracts/validation-policy.json), [public API](../../contracts/public-api.openapi.yaml), [ML API](../../contracts/internal-ml.openapi.yaml), [errors](../../contracts/errors.json), [SQL](database/schema.sql), [ADR](adr-index.md), [CR](review/corrections.md), [CF](review/fitness-functions.md). SQL - проект до Alembic. Прототип и диаграммы не доказывают выполнение runtime-контрактов.

## 8.10.1
Приняты пределы 128 / 2048 code points и 32768 bytes. Источник - [локальный анализ](review/data-evidence-8.10.1.json) train/validation. Пример TCK-000054, prediction medium → operator high, scores null.
