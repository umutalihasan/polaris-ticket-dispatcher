# Обоснования 81 ADR: дополнение 8.10.2

Новые пояснения на основе принятого baseline и контрактов. Это аналитическая реконструкция, не дословные оригиналы и не новые утверждённые ADR. Исходные имена и CR сохранены. [Реестр](../adr-index.md), [поправки](corrections.md), [матрицы 8.7](decision-matrices-8.7.md).

| ADR | Принятое решение | Обоснование | Ограничение / проверка |
|---|---|---|---|
| ADR-01 | Hybrid modular monolith + isolated ML | Core владеет бизнес-транзакциями, ML изолирован от БД; независимый жизненный цикл моделей. | Сетевой отказ требует timeout и recovery. |
| ADR-02 | Hexagonal + Vertical Slice | Порты отделяют домен от инфраструктуры; вертикальные срезы локализуют изменения use case. | Дополнительные интерфейсы оправданы только на границах. |
| ADR-03 | Workflow-Oriented Resilient Pipeline (F) | Явные этапы workflow отделяют admission, inference и settlement. | Нужны строгие переходы и тесты отказов. |
| ADR-04 | Use-Case-Specific Ports + Unit of Work | Порты отражают конкретный use case, UoW ограничивает транзакцию. | Не удерживать UoW во время ML вызова. |
| ADR-05 | Resilient Hybrid ASGI Backend | ASGI подходит для I/O, вычисления ML отделены. | Блокирующие операции требуют отдельной ёмкости. |
| ADR-06 | Resilient Workflow-Oriented FSD / React + TS / XState + TanStack Query | FSD разделяет UI по ответственности; XState управляет workflow, Query хранит server projection. | Не дублировать server state. |
| ADR-07 | Transactional CQRS + History / PostgreSQL / ORM + Core / Optimistic Locking | История и current pointer сохраняют прогноз и правку независимо; CAS защищает от потерянных обновлений. | Проверять транзакционные инварианты. |
| ADR-08 | Versioned Hexagonal Graph / sequential default / immutable registry / restart rollback / all-or-nothing | Два классификатора работают последовательно по умолчанию; immutable bundle обеспечивает согласованность. | Нет частичного результата, цена последовательности измеряется. |
| ADR-09 | Policy-Based Recovery-Oriented Resilience (F) | Recovery policy учитывает тип отказа и известность исхода. | Не повторять неизвестную запись новым ключом. |
| ADR-10 | Durable State + Startup/Periodic Reconciliation | Долговечный registry восстанавливает состояние после рестарта. | Reconciliation должен быть идемпотентным. |
| ADR-11 | Transaction-Aware Adaptive Retry | Retry допустим только при подтверждённом безопасном исходе и бюджете. | Не скрывать неопределённый commit. |
| ADR-12 | Progressive OpenTelemetry-Native Observability | Метрики и трассировки вводятся по мере необходимости. | Не собирать текст заявки и секреты. |
| ADR-13 | Multi-Layered Backup & Recovery | Резервные копии и восстановление защищают историю; epoch ограждает старые команды. | Нужна репетиция restore. |
| ADR-14 | Role-Based UUID Identity | Runtime ID не зависит от dataset ID; UUID поддерживает самостоятельные сущности. | Не использовать ID как авторизацию. |
| ADR-15 | Selective Behavioral Domain + DTO | Поведение домена отдельно от transport DTO; preprocessing общий для обучения и inference. | Не применять runtime admission к историческим пустым subject. |
| ADR-16 | Contract-Aware Multi-Layered Validation | Boundary, domain и DB защищают вход разными слоями; 128/2048/32768. | Согласовать Unicode и HTTP byte gate. |
| ADR-17 | Versioned Classification Contract | Версионированная taxonomy обеспечивает одни labels во всех слоях. | Изменения требуют compatibility review. |
| ADR-18 | Federated Contract Governance | Общее владение контрактами позволяет локально развивать API, ML и UI. | Нужна автоматическая сверка полей. |
| ADR-19 | Multi-Axis Compatibility-Aware Versioning | API, taxonomy, model и schema имеют разные циклы изменения. | Не смешивать версии. |
| ADR-20 | Resource-Oriented REST + Explicit Workflow Actions | REST ресурсы и explicit predict отражают операторский workflow. | Не добавлять лишние endpoints P0. |
| ADR-21 | Transaction-Aware Resource Semantics | HTTP статусы отражают создание и обновление; CAS и replay различаются. | Ответ после commit; no-op только под lock. |
| ADR-22 | Typed Resource DTO + Problem Details | Typed DTO и Problem Details позволяют однозначно обрабатывать ошибки. | Не смешивать request rejection и command outcome. |
| ADR-23 | Durable Bounded Sync + Reconciliation | Bounded synchronous path удобен оператору, durable registry переживает потерю ответа. | Не обещать commit при timeout. |
| ADR-24 | Bounded Aggregate + History Resources | Один detail возвращает согласованный snapshot, историю расширять позже. | Basis должен быть видим сразу. |
| ADR-25 | Contract-Aware Cursor-Keyset Pagination | Keyset обеспечивает устойчивую навигацию списка. | Cursor и сортировка должны согласовываться. |
| ADR-26 | URI Major + Compatibility Governance | URI major позволяет эволюцию breaking changes. | Не менять контракт без проверки потребителей. |
| ADR-27 | Transactional Idempotency + Recovery-Aware Reconciliation | Idempotency key защищает конкретный scope и fingerprint. | Не обещать глобальный exactly-once. |
| ADR-28 | Resilient Port-Based HTTP/JSON | HTTP/JSON и порты изолируют ML транспорт. | Не передавать Core authority в ML. |
| ADR-29 | Minimal Typed Dual-Result Contract | Минимальные subject/text и два typed результата позволяют простую интеграцию. | Отсутствие одной части означает отказ всего прогноза. |
| ADR-30 | Hierarchical Bounded Deadline | Иерархический deadline оставляет бюджет на settlement. | Проверять clock после lock, не обещать hard commit deadline. |
| ADR-31 | Execution-Owned Capacity + Fail-Fast Backpressure | Ёмкость принадлежит реальному выполнению, а не HTTP ожиданию. | Перегрузка отклоняется; cancellation не освобождает занятый слот раньше времени. |
| ADR-32 | Versioned Score Semantics + Human-in-the-Loop | Два raw score с nullable confidence не являются вероятностью правильности. | Не выдавать score за калибровку. |
| ADR-33 | Verified Immutable Model Bundle | Immutable bundle с проверкой hash и версий загружается целиком. | Rollback через restart; hash не является аутентификацией. |
| ADR-34 | Lifecycle-Aware Health + Admission | Readiness зависит от загрузки bundle и доступности inference. | Liveness не равна readiness. |
| ADR-35 | Policy-Based Error Translation + Progressive Layered Trust Boundary | Core переводит ML errors в публичную семантику; граница доверия явная. | Internal error не завершает durable command самостоятельно. |
| ADR-36 | Transactional Relational Schema + Selective Operational Metadata | Реляционная модель хранит ticket, operation, prediction, decision, command. | Технические таблицы не должны раздувать бизнес-домен. |
| ADR-37 | Layered Declarative Integrity + Contextual Composite Foreign Keys | Composite FK защищают same-ticket links и current revision. | Часть межтабличных условий остаётся в UoW. |
| ADR-38 | Typed Transactional Command Registry | Registry хранит durable outcome, fingerprint и ссылки на receipt. | Данные registry требуют retention и приватности. |
| ADR-39 | Append-Only History + Versioned Current Pointer | Append-only сохраняет исходные версии и отдельный current pointer. | No-op не создаёт новую историю. |
| ADR-40 | Read-Committed Hybrid Transaction Control + Explicit Revision CAS | READ COMMITTED и CAS дают простую конкурентную запись; detail одним snapshot. | Единый порядок lock обязателен. |
| ADR-41 | Deadline-Aware Transactional Terminalization + Durable Reconciliation | Terminalization связывает operation, prediction и command атомарно. | Timeout и commit race требуют тестов. |
| ADR-42 | Constraint-First + Progressive Workload Indexing | Уникальные constraints раньше оптимизационных индексов. | Индексы по реальной нагрузке. |
| ADR-43 | Shared-Metadata Hybrid Mapping + Use-Case-Specific Unit of Work | Shared metadata и ORM/Core разделяют обычные записи и точные SQL операции. | Одна UoW на транзакцию. |
| ADR-44 | Compatibility-Aware Alembic Evolution | Миграции с проверкой совместимости защищают существующие записи. | Не заменять работающую БД проектным DDL. |
| ADR-45 | Progressive Layered Database Integrity & Security | Права, constraints и epoch дополняют application security. | Runtime role не должен изменять историю. |
| ADR-46 | Multi-Axis Policy-Based Error Taxonomy | Error taxonomy отделяет источник, эффект и knowledge клиента. | Один HTTP code не определяет retry. |
| ADR-47 | Contract-Aware Problem Details + Typed Recovery Extensions | Typed Problem Details несёт поля и recovery hints. | Не раскрывать чувствительные данные. |
| ADR-48 | Transaction-Aware Adaptive Retry + Bounded Retry Budget | Retry budget ограничивает повторные операции. | Не автоматически повторять неизвестный write. |
| ADR-49 | Dependency-Specific Circuit Breaker + Bulkhead + Configuration Fault Isolation | Breaker и bulkhead ограничивают влияние зависимостей. | Не путать конфигурационную ошибку с временной. |
| ADR-50 | Lifecycle-Aware Hierarchical Deadline + Cooperative Cancellation | Deadline и cooperative cancellation учитывают реальный lifecycle. | Нельзя принудительно гарантировать завершение вычисления. |
| ADR-51 | Versioned Canonical HMAC Fingerprint + Immutable Reference Retention | Версионированный HMAC связывает payload и key без сохранения сырого текста в registry. | Управление ключами и retention обязательны. |
| ADR-52 | Durable Command Reconciliation + Explicit Client Recovery State | Durable reconciliation различает running, terminal и неизвестность. | Absent не доказывает rollback. |
| ADR-53 | Restore-Aware Random Epoch + Controlled Writer Fencing | Restore epoch отделяет команды до и после восстановления. | Остановить writers и инвалидировать sessions. |
| ADR-54 | Same-Origin Server-Side Session + Pluggable Identity Provider + Resource-Level Authorization | Same-origin session и CSRF ограничивают browser writes. | Lookup доступен владельцу команды; не доверять client principal. |
| ADR-55 | Capability-Based Graceful Degradation + Explicit Recovery | Manual fallback сохраняет работоспособность без ML. | Failure не меняет draft или basis самовольно. |
| ADR-56 | SLO-Driven Progressive OpenTelemetry + Privacy-Aware Instrumentation | SLO-driven observability помогает измерять реальные budgets. | Не считать проектные бюджеты измерениями. |
| ADR-57 | Progressive Deterministic Fault Injection + Invariant-Based Verification | Fault injection проверяет инварианты в контролируемых условиях. | Static tests не заменяют runtime races. |
| ADR-58 | D. Adaptive Professional + Navy & Gold Brand Identity (Muted Amethyst secondary) | Navy/Gold формирует спокойную рабочую идентичность, Amethyst выделяет ML. | Контраст и темы проверять отдельно. |
| ADR-59 | D. Semantic Token-Driven Design System + Accessible Primitives | Semantic tokens и доступные primitives дают единообразие. | Не плодить компоненты без повторного применения. |
| ADR-60 | D. Workspace-First + Contextual Navigation | Workspace-first navigation уменьшает переключения оператора. | Route ownership и recovery сохраняются. |
| ADR-61 | D. Adaptive Contextual Workspace + Master–Detail | Master-detail связывает список и карточку, адаптивно перестраивается. | Mobile не должен скрывать recovery. |
| ADR-62 | C. Priority-Aware Hybrid List + Server-Side Keyset Navigation | Priority-aware list и keyset поддерживают triage. | Сортировка и фильтры не меняют смысл labels. |
| ADR-63 | D. Route-Owned Adaptive Form + Inline Validation | Route-owned form с inline validation показывает 422 до сохранения. | JS считает Unicode code points, server authoritative. |
| ADR-64 | D. Evidence-Aware Dual Recommendation + Explicit Score Semantics | Dual recommendation показывает источник и nullable score отдельно. | Не имитировать уверенность модели. |
| ADR-65 | D. Explicit Human-in-the-Loop Comparison | Явное применение рекомендации и сохранение решения сохраняют human authority. | Новый прогноз не перезаписывает draft. |
| ADR-66 | D. Contextual Timeline + Immutable Record Details | Timeline показывает immutable records и basis; полная история P1. | Basis нужен в P0. |
| ADR-67 | D. Contextual Recovery + Persistent Unknown Outcome | Recovery UX сохраняет неизвестный исход и предлагает безопасные действия. | Не превращать timeout в подтверждённый rollback. |
| ADR-68 | D. Adaptive Responsive + WCAG 2.2 AA-Oriented Design | Responsive layout и WCAG-oriented design ориентированы на клавиатуру и контраст. | Полная WCAG проверка после реализации. |
| ADR-69 | D. FSD + Selective Headless Primitives | FSD и selective headless components ограничивают зависимость UI. | Не строить универсальную библиотеку раньше необходимости. |
| ADR-70 | Explicit Multi-Authority Ownership | Query, XState, command registry и session имеют отдельные authority. | Не копировать projection или frozen payload между владельцами. |
| ADR-71 | Composed Hierarchical Statecharts | Composed hierarchy описывает локальные lifecycle и общий workflow. | Не создавать гигантскую машину всех состояний. |
| ADR-72 | Coordinated Parallel Regions | Parallel regions разделяют draft, command и query status. | Failure не должен разрушать независимые регионы. |
| ADR-73 | Durable-Aware Command Lifecycle | Durable-aware lifecycle отличает transport response от terminal receipt. | Unknown блокирует замену новым key. |
| ADR-74 | Typed Mutation Bridge | Typed bridge выполняет synchronous admission до await, settle до refresh. | Не использовать paused mutation queue. |
| ADR-75 | Typed Selective Actor Topology | Selective actors дают ясные event contracts. | Не заводить отдельного actor на каждую кнопку. |
| ADR-76 | Composable Pure Policies | Pure policies упрощают тесты guard и admission. | Side effects остаются в orchestration. |
| ADR-77 | Command-Aware Navigation | Command-aware navigation защищает draft и unresolved write. | Journal содержит metadata, не payload. |
| ADR-78 | Three-Way Review + Explicit Rebase | Three-way review и explicit rebase защищают правки оператора. | Не автоматически повторять CAS с новой revision. |
| ADR-79 | Scoped Recovery Coordinator | Scoped coordinator выполняет bounded lookup и same-key recovery. | При потере payload только manual review. |
| ADR-80 | Scope-Aware Session Coordinator | Session coordinator ограждает principal, epoch и workspace. | Logout, expiry и restore различаются. |
| ADR-81 | Progressive Model-Based Verification | Model-based verification покрывает transitions и инварианты. | Постепенно добавлять runtime integration tests. |

## Доступность оригиналов

ADR-01..13: сверить с оригинальными файлами №7 в репозитории. ADR-14..69: краткие карточки, полные исходные оценки и SWOT отсутствуют в доступном архиве. ADR-70..81: 12 ранее восстановленных матриц доступны по ссылке выше.

Из прежнего обсуждения 8.1 доступны направления альтернатив: ID BIGINT/UUID v4/UUID v7/ULID; domain dataclasses/Pydantic/Rich Domain/combined; validation boundary/domain/multilayer; classification String Enum/Value Object/reference table; contract-first/code-first/schema-driven hybrid; versioning API/model/schema. Исходные числовые оценки и точные последствия не восстановлены. Новые оценки не присваиваются.
