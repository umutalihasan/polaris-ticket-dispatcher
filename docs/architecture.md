# Архитектура

<a id="architecture"></a>
Целевая система: модульный Core и отдельный ML service. Это принятый проект
архитектуры; рабочая вертикальная интеграция ещё не реализована.

| Компонент | Решение |
|---|---|
|Core|FastAPI, Hexagonal Architecture, Vertical Slice, Unit of Work|
|Frontend|React/TypeScript, FSD, XState, TanStack Query|
|Данные приложения|PostgreSQL, Transactional CQRS, append-only history, revision CAS|
|ML|Два профиля, отдельные verified bundles и native словари|
|Надёжность|Transactional idempotency, deadlines, reconciliation, rollback|

Polaris выполняет department/priority. Endava выполняет category/type и условную
urgency; type=1 не вызывает urgency. Оператор может изменить рекомендации,
исходный прогноз и его версия не перезаписываются. При отказе ML доступно ручное решение.
Bundle проверяется до загрузки, переключается целиком; частичное продвижение запрещено.

## Контракты, БД и интерфейс

- [Public v1](../contracts/public-api.openapi.yaml), [internal v1](../contracts/internal-ml.openapi.yaml).
- [Public v2](../contracts/public-api-v2.openapi.yaml), [internal v2](../contracts/internal-ml-v2.openapi.yaml).
- [Domain profiles](../contracts/domain-profiles.json), [taxonomy](../contracts/taxonomy.json), [validation](../contracts/validation-policy.json).
- [SQL v2](08-api-storage-ui/dual-profile/database/schema-v2.sql), [SQL smoke](08-api-storage-ui/dual-profile/database/smoke-v2.sql).
- [Polaris UI prototype](08-api-storage-ui/prototypes/operator-workspace/index.html), [dual-profile prototype](08-api-storage-ui/dual-profile/prototype/index.html).

Макеты моделируют сценарии локально и не доказывают интеграцию HTTP/ML/БД.
Identity adapter, migrations, persistence, concurrency/recovery и UI checks остаются открытыми.
Mixed LR/SVC score_type требует отдельной сверки с существующим API.

<a id="adr-registry"></a>
## Реестр решений

81 ADR сохранены. Часть карточек является реконструкцией; недоступные оригиналы
не считаются восстановленными. Полные старые пояснения и альтернативы доступны
через архив без изменения содержимого.

| ADR | Решение | Поправки | Происхождение |
|---|---|---|---|
| ADR-01 | Hybrid modular monolith + isolated ML | - | №7: сверить с оригиналом; не заменять |
| ADR-02 | Hexagonal + Vertical Slice | - | №7: сверить с оригиналом; не заменять |
| ADR-03 | Workflow-Oriented Resilient Pipeline (F) | - | №7: сверить с оригиналом; не заменять |
| ADR-04 | Use-Case-Specific Ports + Unit of Work | - | №7: сверить с оригиналом; не заменять |
| ADR-05 | Resilient Hybrid ASGI Backend | - | №7: сверить с оригиналом; не заменять |
| ADR-06 | Resilient Workflow-Oriented FSD / React + TS / XState + TanStack Query | - | №7: сверить с оригиналом; не заменять |
| ADR-07 | Transactional CQRS + History / PostgreSQL / ORM + Core / Optimistic Locking | - | №7: сверить с оригиналом; не заменять |
| ADR-08 | Versioned Hexagonal Graph / sequential default / immutable registry / restart rollback / all-or-nothing | CR-06 | №7: сверить с оригиналом; не заменять |
| ADR-09 | Policy-Based Recovery-Oriented Resilience (F) | - | №7: сверить с оригиналом; не заменять |
| ADR-10 | Durable State + Startup/Periodic Reconciliation | CR-14 | №7: сверить с оригиналом; не заменять |
| ADR-11 | Transaction-Aware Adaptive Retry | CR-23 | №7: сверить с оригиналом; не заменять |
| ADR-12 | Progressive OpenTelemetry-Native Observability | - | №7: сверить с оригиналом; не заменять |
| ADR-13 | Multi-Layered Backup & Recovery | CR-14 | №7: сверить с оригиналом; не заменять |
| ADR-14 | Role-Based UUID Identity | - | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-15 | Selective Behavioral Domain + DTO | CR-02 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-16 | Contract-Aware Multi-Layered Validation | CR-01, CR-02 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-17 | Versioned Classification Contract | CR-06 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-18 | Federated Contract Governance | - | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-19 | Multi-Axis Compatibility-Aware Versioning | - | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-20 | Resource-Oriented REST + Explicit Workflow Actions | CR-04 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-21 | Transaction-Aware Resource Semantics | CR-03, CR-12 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-22 | Typed Resource DTO + Problem Details | CR-01, CR-03, CR-13 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-23 | Durable Bounded Sync + Reconciliation | CR-10 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-24 | Bounded Aggregate + History Resources | CR-03, CR-04, CR-05, CR-17 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-25 | Contract-Aware Cursor-Keyset Pagination | CR-04 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-26 | URI Major + Compatibility Governance | - | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-27 | Transactional Idempotency + Recovery-Aware Reconciliation | CR-12, CR-13, CR-21 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-28 | Resilient Port-Based HTTP/JSON | - | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-29 | Minimal Typed Dual-Result Contract | CR-01, CR-02, CR-06 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-30 | Hierarchical Bounded Deadline | CR-09, CR-23 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-31 | Execution-Owned Capacity + Fail-Fast Backpressure | CR-23 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-32 | Versioned Score Semantics + Human-in-the-Loop | CR-06 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-33 | Verified Immutable Model Bundle | CR-02, CR-06 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-34 | Lifecycle-Aware Health + Admission | - | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-35 | Policy-Based Error Translation + Progressive Layered Trust Boundary | CR-16 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-36 | Transactional Relational Schema + Selective Operational Metadata | CR-07 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-37 | Layered Declarative Integrity + Contextual Composite Foreign Keys | CR-07 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-38 | Typed Transactional Command Registry | CR-10, CR-12 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-39 | Append-Only History + Versioned Current Pointer | CR-07, CR-12 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-40 | Read-Committed Hybrid Transaction Control + Explicit Revision CAS | CR-03, CR-05, CR-07, CR-11, CR-12 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-41 | Deadline-Aware Transactional Terminalization + Durable Reconciliation | CR-09, CR-10, CR-11 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-42 | Constraint-First + Progressive Workload Indexing | CR-08 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-43 | Shared-Metadata Hybrid Mapping + Use-Case-Specific Unit of Work | CR-05, CR-11 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-44 | Compatibility-Aware Alembic Evolution | - | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-45 | Progressive Layered Database Integrity & Security | CR-14, CR-16 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-46 | Multi-Axis Policy-Based Error Taxonomy | CR-13 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-47 | Contract-Aware Problem Details + Typed Recovery Extensions | CR-03, CR-13 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-48 | Transaction-Aware Adaptive Retry + Bounded Retry Budget | CR-23 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-49 | Dependency-Specific Circuit Breaker + Bulkhead + Configuration Fault Isolation | CR-23 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-50 | Lifecycle-Aware Hierarchical Deadline + Cooperative Cancellation | CR-09, CR-23 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-51 | Versioned Canonical HMAC Fingerprint + Immutable Reference Retention | CR-21 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-52 | Durable Command Reconciliation + Explicit Client Recovery State | CR-11, CR-13 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-53 | Restore-Aware Random Epoch + Controlled Writer Fencing | CR-14, CR-22 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-54 | Same-Origin Server-Side Session + Pluggable Identity Provider + Resource-Level Authorization | CR-15, CR-16, CR-22 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-55 | Capability-Based Graceful Degradation + Explicit Recovery | CR-18 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-56 | SLO-Driven Progressive OpenTelemetry + Privacy-Aware Instrumentation | CR-23 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-57 | Progressive Deterministic Fault Injection + Invariant-Based Verification | - | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-58 | D. Adaptive Professional + Navy & Gold Brand Identity (Muted Amethyst secondary) | - | 8.6: восстановленное краткое название; сверить оригинал |
| ADR-59 | D. Semantic Token-Driven Design System + Accessible Primitives | - | 8.6: восстановленное краткое название; сверить оригинал |
| ADR-60 | D. Workspace-First + Contextual Navigation | - | 8.6: восстановленное краткое название; сверить оригинал |
| ADR-61 | D. Adaptive Contextual Workspace + Master-Detail | - | 8.6: восстановленное краткое название; сверить оригинал |
| ADR-62 | C. Priority-Aware Hybrid List + Server-Side Keyset Navigation | - | 8.6: восстановленное краткое название; сверить оригинал |
| ADR-63 | D. Route-Owned Adaptive Form + Inline Validation | - | 8.6: восстановленное краткое название; сверить оригинал |
| ADR-64 | D. Evidence-Aware Dual Recommendation + Explicit Score Semantics | CR-06, CR-17 | 8.6: восстановленное краткое название; сверить оригинал |
| ADR-65 | D. Explicit Human-in-the-Loop Comparison | CR-17, CR-18 | 8.6: восстановленное краткое название; сверить оригинал |
| ADR-66 | D. Contextual Timeline + Immutable Record Details | CR-04, CR-17 | 8.6: восстановленное краткое название; сверить оригинал |
| ADR-67 | D. Contextual Recovery + Persistent Unknown Outcome | CR-18 | 8.6: восстановленное краткое название; сверить оригинал |
| ADR-68 | D. Adaptive Responsive + WCAG 2.2 AA-Oriented Design | - | 8.6: восстановленное краткое название; сверить оригинал |
| ADR-69 | D. FSD + Selective Headless Primitives | - | 8.6: восстановленное краткое название; сверить оригинал |
| ADR-70 | Explicit Multi-Authority Ownership | CR-03, CR-19 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-71 | Composed Hierarchical Statecharts | - | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-72 | Coordinated Parallel Regions | CR-18 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-73 | Durable-Aware Command Lifecycle | CR-13, CR-19, CR-21 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-74 | Typed Mutation Bridge | CR-20 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-75 | Typed Selective Actor Topology | CR-19, CR-20 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-76 | Composable Pure Policies | - | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-77 | Command-Aware Navigation | CR-21 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-78 | Three-Way Review + Explicit Rebase | CR-03 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-79 | Scoped Recovery Coordinator | CR-19, CR-21, CR-22 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-80 | Scope-Aware Session Coordinator | CR-14, CR-15, CR-22 | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
| ADR-81 | Progressive Model-Based Verification | - | Решение пользователя в истории 8.1-8.7; краткая реконструкция |
