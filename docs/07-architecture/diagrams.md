# Архитектурные схемы

Версия 1.0. Все схемы отражают принятый проектный замысел, а не работающую систему.

## Контейнеры и эксплуатационные границы

![Hybrid Architecture](assets/architecture/system-overview.svg)

[Открыть SVG](assets/architecture/system-overview.svg)

![Multi-Layered Recovery-Oriented Resilience](assets/architecture/resilience-system.svg)

[Открыть SVG](assets/architecture/resilience-system.svg)

![Физическое размещение](assets/architecture/deployment.svg)

[Открыть SVG](assets/architecture/deployment.svg)

```mermaid
flowchart TB
    O[Оператор] <-->|Интерфейс| UI[React SPA / XState / Query]
    UI <-->|REST JSON| CORE[Core FastAPI / модульный монолит]
    CORE <-->|SQL / UoW| DB[(PostgreSQL)]
    CORE <-->|HTTP / JSON| ML[ML FastAPI / inference graph]
    B[(Версионные model bundles)] -->|Проверка и загрузка| ML
    TR[Offline training] -->|Пакет двух моделей| B
    CORE -.->|Логи и spans| OBS[Optional OTel / monitoring]
    ML -.->|Логи и spans| OBS
    DB -.->|Метрики| OBS
    DB -->|Logical backup / physical + WAL| BACK[(Независимое хранилище резервных копий)]
    B -->|Копии артефактов| BACK
    BACK -.->|Проверяемое восстановление| RESTORE[Изолированная среда восстановления]
```

Core, PostgreSQL и ML могут размещаться на одном хосте. Только Core обращается к БД в рабочем контуре; backup и миграции выполняются отдельными привилегированными операционными ролями. Мониторинг не находится на критическом пути запроса. PITR и полный профиль мониторинга относятся к целевому P2.

## Границы зависимостей Core (исходный код)

![Hexagonal + Vertical Slice](assets/architecture/hexagonal-vertical-slice.svg)

[Открыть SVG](assets/architecture/hexagonal-vertical-slice.svg)

```mermaid
flowchart TD
    BOOT[Composition root] --> API[HTTP inbound adapters]
    BOOT --> AD[SQLAlchemy / HTTP outbound adapters]
    API --> SL[Vertical slices / handlers]
    SL --> PO[Use-case-specific ports / UoW]
    AD --> PO
    SL --> DOM[Domain rules]
    PO --> DOM
```

Стрелки означают импорт или зависимость от контракта, не порядок исполнения. Runtime-вызов через порт направляется к адаптеру. Domain не импортирует инфраструктуру. Допускаются общие нейтральные типы и публичные контракты; прямой импорт внутренних модулей другого slice запрещён.

## Успешный сквозной сценарий

![Успешный сквозной сценарий](assets/workflows/success-sequence.svg)

[Открыть SVG](assets/workflows/success-sequence.svg)

```mermaid
sequenceDiagram
    participant UI as React UI
    participant C as Core API
    participant DB as PostgreSQL
    participant ML as ML service
    UI->>C: POST /tickets (subject, text, key)
    C->>DB: Validate and insert ticket; commit
    DB-->>C: ticket_id
    C-->>UI: 201 + ticket_id
    UI->>C: POST /tickets/id/predict (key)
    C->>DB: Read ticket, create running operation; commit
    DB-->>C: operation_id
    Note over C,ML: No open DB transaction
    C->>ML: subject, text + remaining budget
    ML-->>C: department, priority, scores, bundle version
    C->>DB: Conditional finalize + insert prediction; commit
    DB-->>C: prediction_id
    C-->>UI: Stored recommendation
    UI->>C: PUT /tickets/id/decision (key, expected_version, decision)
    C->>DB: Version check, insert revision, update pointer; commit
    DB-->>C: decision_id, version
    C-->>UI: 200 + saved decision
    UI->>C: GET /tickets/id
    C->>DB: Read projection
    DB-->>C: Ticket, prediction, decision
    C-->>UI: Current saved state
```

Маршруты и поля расширенной надёжности являются проектом контракта №8; статусы и форматы будут уточнены там.

## Отказ модели

![Отказ модели / ручная обработка](assets/workflows/failure-sequence.svg)

[Открыть SVG](assets/workflows/failure-sequence.svg)

```mermaid
sequenceDiagram
    participant UI as Operator UI
    participant C as Core API
    participant DB as PostgreSQL
    participant ML as ML service
    UI->>C: Predict saved ticket
    C->>DB: Persist running operation
    C->>ML: Inference (bounded deadline)
    ML--xC: Failure / timeout
    C->>DB: Conditional terminal update
    C-->>UI: 503 + typed error, ticket preserved
    Note over UI: Manual handling enabled
    UI->>C: Save manual decision (no prediction_id)
    C->>DB: Insert decision revision; commit
    C-->>UI: Saved decision
```

Если БД недоступна при финализации, Core не утверждает, что ошибка или результат сохранены. Операция остаётся невыясненной для клиента до сверки с БД. Ошибки журналируются отдельно. Повторный прогноз после подтверждённого отказа использует новый ключ, но тот же ticket ID.

## ML: логическая схема

![Versioned Hexagonal Inference Graph](assets/architecture/ml-graph.svg)

[Открыть SVG](assets/architecture/ml-graph.svg)

```mermaid
flowchart TD
    A[ML API / validation] --> B[Admission / compute limits]
    B --> C[Canonical text preparation]
    C --> S[Coordinator / execution strategy]
    S --> D[Department port / fitted pipeline]
    S --> P[Priority port / fitted pipeline]
    D --> R[All-or-Nothing aggregator]
    P --> R
    R -->|Valid both| E[Response + bundle version]
    R -->|Any failure| F[Typed error]
    V[(Verified read-only bundle)] -.-> D
    V -.-> P
```

Два независимых классификатора; отдельные обученные TF-IDF. Последовательное выполнение по умолчанию, параллельное только после измерения. Нет обучения во время обработки запросов.

## Логическая модель хранения

![Transactional CQRS + Versioned History](assets/architecture/database-cqrs.svg)

[Открыть SVG](assets/architecture/database-cqrs.svg)

![Логическая ER-модель](assets/architecture/database-er.svg)

[Открыть SVG](assets/architecture/database-er.svg)

```mermaid
erDiagram
    TICKETS ||--o{ PREDICTION_OPERATIONS : has
    TICKETS ||--o{ PREDICTIONS : has
    PREDICTION_OPERATIONS ||--o| PREDICTIONS : produces
    TICKETS ||--o{ DECISIONS : has
    PREDICTIONS o|--o{ DECISIONS : referenced_by
    TICKETS {
        string id PK
        string subject
        string text
        int decision_version
        string current_decision_id FK
    }
    PREDICTION_OPERATIONS {
        string id PK
        string ticket_id FK
        string status
        datetime deadline_at
        string error_code
    }
    PREDICTIONS {
        string id PK
        string ticket_id FK
        string operation_id FK
        string department
        string priority
        float department_confidence
        float priority_confidence
        string model_version
    }
    DECISIONS {
        string id PK
        string ticket_id FK
        string prediction_id FK
        string department
        string priority
        string operator_id
        int revision
    }
```

Типы условные. В №8 определить физические типы, timestamps, fingerprints, ключи идемпотентности и область уникальности. Текущий указатель допускает NULL и должен ссылаться на ревизию той же заявки и версии. Бизнес-история неизменяема для runtime-ролей. Операции изменяемы только через допустимые переходы. Составные FK и ограничения предотвращают ссылки на чужую заявку.

## Состояние операции

![Workflow-Oriented Resilient Pipeline](assets/architecture/workflow-pipeline.svg)

[Открыть SVG](assets/architecture/workflow-pipeline.svg)

![Parallel Hierarchical Statechart](assets/architecture/frontend-statechart.svg)

[Открыть SVG](assets/architecture/frontend-statechart.svg)

![Durable Operation State](assets/workflows/operation-state.svg)

[Открыть SVG](assets/workflows/operation-state.svg)

```mermaid
stateDiagram-v2
    [*] --> running: Initial commit
    running --> succeeded: Atomic result commit before deadline
    running --> failed: Confirmed failure
    running --> timed_out: Deadline / reconciliation
    succeeded --> [*]
    failed --> [*]
    timed_out --> [*]
```

Терминальные состояния не открываются снова. Неизвестный результат для клиента не является отдельным терминальным состоянием записи. Источник истины PostgreSQL.
