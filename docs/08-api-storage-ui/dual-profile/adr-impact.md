# Проверка 68 ADR по поставленному реестру

Источник: ADR-14..81 и adr-index.md из пакетов 8.9, 8.10, 8.10.1. Это восстановленные карточки прежней поставки, не оригинальные полные записи альтернатив. Установщик сверяет их с локальным репозиторием. R = Retain, E = Extend, V = Revise.

| ADR | Поставленное решение | Статус | Изменение |
|---|---|---|---|
| ADR-14 | Role-Based UUID Identity | R | UUID runtime, source ID отдельно |
| ADR-15 | Selective Behavioral Domain + DTO | E | Ticket profile неизменяем, общие use cases и typed DTO |
| ADR-16 | Contract-Aware Multi-Layered Validation | E | Общая admission policy, проверка варианта на всех слоях |
| ADR-17 | Versioned Classification Contract | V | Два независимых native taxonomy; capability отдельно |
| ADR-18 | Federated Contract Governance | E | V1 frozen; v2 schemas и profile catalog |
| ADR-19 | Multi-Axis Compatibility-Aware Versioning | E | API major, domain, taxonomy, bundle и task версии раздельно |
| ADR-20 | Resource-Oriented REST + Explicit Workflow Actions | E | Workspace URI и общие lifecycle actions |
| ADR-21 | Transaction-Aware Resource Semantics | E | Replay-first CAS, те же 201/200 |
| ADR-22 | Typed Resource DTO + Problem Details | E | Закрытые typed DTO v2, Problem Details без смены v1 |
| ADR-23 | Durable Bounded Sync + Reconciliation | E | Bounded sync; атомарный результат графа или отказ |
| ADR-24 | Bounded Aggregate + History Resources | E | Scoped detail/history с неизменным basis |
| ADR-25 | Contract-Aware Cursor-Keyset Pagination | E | Profile-bound cursor; Endava chronological |
| ADR-26 | URI Major + Compatibility Governance | E | URI v2, v1 только Polaris |
| ADR-27 | Transactional Idempotency + Recovery-Aware Reconciliation | E | Глобальный key, profile и contract в fingerprint |
| ADR-28 | Resilient Port-Based HTTP/JSON | E | Один HTTP/JSON ML port с typed dispatch |
| ADR-29 | Minimal Typed Dual-Result Contract | V | Два typed inference variants вместо фиксированных двух полей |
| ADR-30 | Hierarchical Bounded Deadline | E | Один deadline на весь условный граф |
| ADR-31 | Execution-Owned Capacity + Fail-Fast Backpressure | E | Profile admission и глобальный CPU guard |
| ADR-32 | Versioned Score Semantics + Human-in-the-Loop | E | Отдельные raw scores, без вероятности цепочки |
| ADR-33 | Verified Immutable Model Bundle | E | Trusted digest и immutable bundle на профиль |
| ADR-34 | Lifecycle-Aware Health + Admission | E | Global liveness, profile readiness |
| ADR-35 | Policy-Based Error Translation + Progressive Layered Trust Boundary | E | N/A не ошибка; technical fail не создаёт prediction |
| ADR-36 | Transactional Relational Schema + Selective Operational Metadata | E | Одна схема, checked variants |
| ADR-37 | Layered Declarative Integrity + Contextual Composite Foreign Keys | E | Composite FK ticket/profile для всех ссылок |
| ADR-38 | Typed Transactional Command Registry | E | Command scope и contract_version; глобальная уникальность |
| ADR-39 | Append-Only History + Versioned Current Pointer | E | History immutable, current pointer с profile |
| ADR-40 | Read-Committed Hybrid Transaction Control + Explicit Revision CAS | R | Read committed, revision CAS и lock order сохраняются |
| ADR-41 | Deadline-Aware Transactional Terminalization + Durable Reconciliation | E | Atomic terminalization всех обязательных task |
| ADR-42 | Constraint-First + Progressive Workload Indexing | E | Profile inbox index; один running на ticket |
| ADR-43 | Shared-Metadata Hybrid Mapping + Use-Case-Specific Unit of Work | E | Общие ORM/Core mappings, typed policies |
| ADR-44 | Compatibility-Aware Alembic Evolution | E | V2 fresh schema; migration отдельно после introspection |
| ADR-45 | Progressive Layered Database Integrity & Security | E | Backend scope, INSERT/SELECT history, immutable profile |
| ADR-46 | Multi-Axis Policy-Based Error Taxonomy | E | Profile fault и global dependency fault отдельно |
| ADR-47 | Contract-Aware Problem Details + Typed Recovery Extensions | E | Problem semantics v1 сохранены; v2 scope |
| ADR-48 | Transaction-Aware Adaptive Retry + Bounded Retry Budget | R | Retry budgets без изменений |
| ADR-49 | Dependency-Specific Circuit Breaker + Bulkhead + Configuration Fault Isolation | E | Profile breaker и global bulkhead |
| ADR-50 | Lifecycle-Aware Hierarchical Deadline + Cooperative Cancellation | E | Один deadline; cooperative cancellation |
| ADR-51 | Versioned Canonical HMAC Fingerprint + Immutable Reference Retention | E | Fingerprint v2 включает profile/contract; v1 прежний |
| ADR-52 | Durable Command Reconciliation + Explicit Client Recovery State | E | Receipt lookup по profile и contract |
| ADR-53 | Restore-Aware Random Epoch + Controlled Writer Fencing | R | Общий restore epoch |
| ADR-54 | Same-Origin Server-Side Session + Pluggable Identity Provider + Resource-Level Authorization | E | Backend authorization профиля, одна session |
| ADR-55 | Capability-Based Graceful Degradation + Explicit Recovery | E | Manual-only отдельно по profile |
| ADR-56 | SLO-Driven Progressive OpenTelemetry + Privacy-Aware Instrumentation | E | Low-cardinality profile/task dimensions, без текста |
| ADR-57 | Progressive Deterministic Fault Injection + Invariant-Based Verification | E | Cross-profile, stale response и cascade tests |
| ADR-58 | D. Adaptive Professional + Navy & Gold Brand Identity (Muted Amethyst secondary) | R | Navy & Gold, light/dark |
| ADR-59 | D. Semantic Token-Driven Design System + Accessible Primitives | R | Общие semantic tokens |
| ADR-60 | D. Workspace-First + Contextual Navigation | E | Route-owned workspace selector |
| ADR-61 | D. Adaptive Contextual Workspace + Master–Detail | R | Master-detail shared |
| ADR-62 | C. Priority-Aware Hybrid List + Server-Side Keyset Navigation | E | Polaris priority, Endava chronological |
| ADR-63 | D. Route-Owned Adaptive Form + Inline Validation | E | Общий form, immutable profile route |
| ADR-64 | D. Evidence-Aware Dual Recommendation + Explicit Score Semantics | V | Typed multi-task renderer и N/A |
| ADR-65 | D. Explicit Human-in-the-Loop Comparison | E | Type change сбрасывает urgency draft |
| ADR-66 | D. Contextual Timeline + Immutable Record Details | E | Typed history без переинтерпретации |
| ADR-67 | D. Contextual Recovery + Persistent Unknown Outcome | E | N/A, manual-only и unknown различаются |
| ADR-68 | D. Adaptive Responsive + WCAG 2.2 AA-Oriented Design | R | Responsive WCAG-oriented |
| ADR-69 | D. FSD + Selective Headless Primitives | E | Typed feature modules, не dynamic form engine |
| ADR-70 | Explicit Multi-Authority Ownership | E | Route scope; Query и registry сохраняют authority |
| ADR-71 | Composed Hierarchical Statecharts | E | Shared chart, профильные pure policies |
| ADR-72 | Coordinated Parallel Regions | R | Без новой параллельной region для applicability |
| ADR-73 | Durable-Aware Command Lifecycle | E | Frozen command содержит profile/contract |
| ADR-74 | Typed Mutation Bridge | E | Один typed mutation bridge |
| ADR-75 | Typed Selective Actor Topology | E | Scoped actor inputs |
| ADR-76 | Composable Pure Policies | E | Pure conditional validation |
| ADR-77 | Command-Aware Navigation | E | Guard switch, pending command продолжает reconciliation |
| ADR-78 | Three-Way Review + Explicit Rebase | E | Type/urgency merge как связанная пара |
| ADR-79 | Scoped Recovery Coordinator | E | Recovery в исходном profile/contract |
| ADR-80 | Scope-Aware Session Coordinator | E | Principal/session/epoch/profile cache fencing |
| ADR-81 | Progressive Model-Based Verification | E | Dual-profile model-based verification |
