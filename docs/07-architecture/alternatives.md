# Архитектурные альтернативы и SWOT

Визуальный архив обсуждения. Составные названия описывают варианты проекта, не новые отраслевые стандарты. SWOT и оценки качественные; это не результаты тестов. Принятые решения зафиксированы в ADR-01–13. Схемы вручную скомпонованы в SVG для GitHub; интерактивные примеры представлены статическими снимками.

## Визуальные материалы

### Варианты системной архитектуры

![D · Hybrid Architecture](assets/swot/system-options/04.svg)

[Сравнить все варианты на одном SVG](assets/swot/system-options.svg)

Отдельные SVG: [A · Modular Monolith](assets/swot/system-options/01.svg) · [B · Microservices](assets/swot/system-options/02.svg) · [C · Service-Based Architecture](assets/swot/system-options/03.svg) · [D · Hybrid Architecture](assets/swot/system-options/04.svg).


### Варианты внутренней архитектуры

![Hexagonal + Vertical Slice](assets/swot/internal-options/04.svg)

[Сравнить все варианты на одном SVG](assets/swot/internal-options.svg)

Отдельные SVG: [Layered](assets/swot/internal-options/01.svg) · [Clean / Hexagonal](assets/swot/internal-options/02.svg) · [Vertical Slice](assets/swot/internal-options/03.svg) · [Hexagonal + Vertical Slice](assets/swot/internal-options/04.svg).


### Варианты координации запросов

![F · Resilient Pipeline](assets/swot/workflow-options/06.svg)

[Сравнить все варианты на одном SVG](assets/swot/workflow-options.svg)

Отдельные SVG: [A · Resilient Request-Reply](assets/swot/workflow-options/01.svg) · [B · Stateful Workflow](assets/swot/workflow-options/02.svg) · [C · Queue / Worker](assets/swot/workflow-options/03.svg) · [D · Event / Outbox](assets/swot/workflow-options/04.svg) · [E · Adaptive Dual Path](assets/swot/workflow-options/05.svg) · [F · Resilient Pipeline](assets/swot/workflow-options/06.svg).


### Варианты доступа к данным

![Use-Case Ports + UoW](assets/swot/persistence-options/04.svg)

[Сравнить все варианты на одном SVG](assets/swot/persistence-options.svg)

Отдельные SVG: [Generic Repository](assets/swot/persistence-options/01.svg) · [Entity-specific Ports](assets/swot/persistence-options/02.svg) · [Direct SQL / Active Record](assets/swot/persistence-options/03.svg) · [Use-Case Ports + UoW](assets/swot/persistence-options/04.svg).


### Варианты ASGI backend

![Resilient Hybrid ASGI](assets/swot/backend-options/03.svg)

[Сравнить все варианты на одном SVG](assets/swot/backend-options.svg)

Отдельные SVG: [Sync Backend](assets/swot/backend-options/01.svg) · [Unbounded Async](assets/swot/backend-options/02.svg) · [Resilient Hybrid ASGI](assets/swot/backend-options/03.svg).


### Варианты frontend architecture

![G · Resilient Workflow FSD](assets/swot/frontend-options/07.svg)

[Сравнить все варианты на одном SVG](assets/swot/frontend-options.svg)

Отдельные SVG: [A · Feature-Oriented Reactive](assets/swot/frontend-options/01.svg) · [B · Workflow-Oriented FSD](assets/swot/frontend-options/02.svg) · [C · Hexagonal FSD](assets/swot/frontend-options/03.svg) · [D · Actor-Based Stateful](assets/swot/frontend-options/04.svg) · [E · Vertical Slice + MVI](assets/swot/frontend-options/05.svg) · [F · Domain-Oriented Reactive](assets/swot/frontend-options/06.svg) · [G · Resilient Workflow FSD](assets/swot/frontend-options/07.svg).


### Варианты архитектуры хранения

![F · Transactional CQRS + History](assets/swot/database-options/06.svg)

[Сравнить все варианты на одном SVG](assets/swot/database-options.svg)

Отдельные SVG: [A · Traditional Relational](assets/swot/database-options/01.svg) · [B · Logical CQRS](assets/swot/database-options/02.svg) · [C · Full CQRS](assets/swot/database-options/03.svg) · [D · Event Sourcing](assets/swot/database-options/04.svg) · [E · Relational + History](assets/swot/database-options/05.svg) · [F · Transactional CQRS + History](assets/swot/database-options/06.svg).


### Database engine / persistence

![PostgreSQL](assets/swot/database-engine-options/02.svg)

![Data Mapper ORM + Core](assets/swot/database-engine-options/04.svg)

[Сравнить все варианты на одном SVG](assets/swot/database-engine-options.svg)

Отдельные SVG: [SQLite / WAL](assets/swot/database-engine-options/01.svg) · [PostgreSQL](assets/swot/database-engine-options/02.svg) · [Active Record](assets/swot/database-engine-options/03.svg) · [Data Mapper ORM + Core](assets/swot/database-engine-options/04.svg).


### Варианты inference architecture

![G · Versioned Hexagonal Graph](assets/swot/ml-options/07.svg)

[Сравнить все варианты на одном SVG](assets/swot/ml-options.svg)

Отдельные SVG: [A · Sequential Dual-Pipeline](assets/swot/ml-options/01.svg) · [B · Parallel Fan-Out / Fan-In](assets/swot/ml-options/02.svg) · [C · Shared Feature / Multi-Head](assets/swot/ml-options/03.svg) · [D · Cascade Inference](assets/swot/ml-options/04.svg) · [E · Plugin-Based Hexagonal](assets/swot/ml-options/05.svg) · [F · Distributed Serving](assets/swot/ml-options/06.svg) · [G · Versioned Hexagonal Graph](assets/swot/ml-options/07.svg).


### Варианты model registry / deployment

![File-Based Registry](assets/swot/ml-lifecycle-options/01.svg)

![Restart + Rollback](assets/swot/ml-lifecycle-options/04.svg)

[Сравнить все варианты на одном SVG](assets/swot/ml-lifecycle-options.svg)

Отдельные SVG: [File-Based Registry](assets/swot/ml-lifecycle-options/01.svg) · [MLflow Registry](assets/swot/ml-lifecycle-options/02.svg) · [BentoML Serving](assets/swot/ml-lifecycle-options/03.svg) · [Restart + Rollback](assets/swot/ml-lifecycle-options/04.svg) · [Atomic Hot Swap](assets/swot/ml-lifecycle-options/05.svg) · [Blue-Green](assets/swot/ml-lifecycle-options/06.svg).


### Варианты системной надёжности

![F · Recovery-Oriented](assets/swot/resilience-options/06.svg)

[Сравнить все варианты на одном SVG](assets/swot/resilience-options.svg)

Отдельные SVG: [A · Defensive Request-Response](assets/swot/resilience-options/01.svg) · [B · Policy-Based](assets/swot/resilience-options/02.svg) · [C · Durable State / Recovery](assets/swot/resilience-options/03.svg) · [D · Queue Self-Healing](assets/swot/resilience-options/04.svg) · [E · High Availability](assets/swot/resilience-options/05.svg) · [F · Recovery-Oriented](assets/swot/resilience-options/06.svg).


### Варианты recovery architecture

![Startup + Periodic](assets/swot/recovery-options/03.svg)

[Сравнить все варианты на одном SVG](assets/swot/recovery-options.svg)

Отдельные SVG: [Manual Recovery](assets/swot/recovery-options/01.svg) · [Startup Reconciliation](assets/swot/recovery-options/02.svg) · [Startup + Periodic](assets/swot/recovery-options/03.svg) · [Durable Execution](assets/swot/recovery-options/04.svg).


### Варианты retry architecture

![F · Transaction-Aware Adaptive](assets/swot/retry-options/06.svg)

[Сравнить все варианты на одном SVG](assets/swot/retry-options.svg)

Отдельные SVG: [A · Manual](assets/swot/retry-options/01.svg) · [B · Bounded Backoff](assets/swot/retry-options/02.svg) · [C · Idempotency-Aware](assets/swot/retry-options/03.svg) · [D · Deadline / Budget](assets/swot/retry-options/04.svg) · [E · Deferred Retry](assets/swot/retry-options/05.svg) · [F · Transaction-Aware Adaptive](assets/swot/retry-options/06.svg).


### Варианты observability architecture

![F · Progressive OTel-Native](assets/swot/observability-options/06.svg)

[Сравнить все варианты на одном SVG](assets/swot/observability-options.svg)

Отдельные SVG: [A · Lightweight](assets/swot/observability-options/01.svg) · [B · Metrics-Driven](assets/swot/observability-options/02.svg) · [C · Logs + Metrics](assets/swot/observability-options/03.svg) · [D · Full Distributed](assets/swot/observability-options/04.svg) · [E · Progressive](assets/swot/observability-options/05.svg) · [F · Progressive OTel-Native](assets/swot/observability-options/06.svg).


### Варианты disaster recovery

![F · Multi-Layered Backup](assets/swot/disaster-options/06.svg)

[Сравнить все варианты на одном SVG](assets/swot/disaster-options.svg)

Отдельные SVG: [A · Persistent Volume](assets/swot/disaster-options/01.svg) · [B · Logical Backup](assets/swot/disaster-options/02.svg) · [C · PITR](assets/swot/disaster-options/03.svg) · [D · Warm Standby](assets/swot/disaster-options/04.svg) · [E · Automatic HA](assets/swot/disaster-options/05.svg) · [F · Multi-Layered Backup](assets/swot/disaster-options/06.svg).


### Варианты стратегии реализации

![B · Progressive](assets/swot/implementation-options/02.svg)

[Сравнить все варианты на одном SVG](assets/swot/implementation-options.svg)

Отдельные SVG: [A · MVP-First](assets/swot/implementation-options/01.svg) · [B · Progressive](assets/swot/implementation-options/02.svg) · [C · Full from Day One](assets/swot/implementation-options/03.svg).


### Матрица ML architecture

![Матрица ML architecture](assets/decision-matrices/ml-matrix.svg)


### Матрица архитектуры хранения

![Матрица архитектуры хранения](assets/decision-matrices/database-matrix.svg)


### Матрица resilience architecture

![Матрица resilience architecture](assets/decision-matrices/resilience-matrix.svg)


### Матрица observability architecture

![Матрица observability architecture](assets/decision-matrices/observability-matrix.svg)


### Матрица стратегии реализации

![Матрица стратегии реализации](assets/decision-matrices/implementation-matrix.svg)


### Weighted Implementation Decision

![Weighted Implementation Decision](assets/decision-matrices/progressive-decision.svg)


### Database / Weighted Decision

![Database / Weighted Decision](assets/decision-matrices/database-weighted.svg)


### ML / Weighted Decision

![ML / Weighted Decision](assets/decision-matrices/ml-weighted.svg)


### Resilience / Weighted Decision

![Resilience / Weighted Decision](assets/decision-matrices/resilience-weighted.svg)

