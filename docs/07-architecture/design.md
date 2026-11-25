# Техническая архитектура

## Core

![Hexagonal + Vertical Slice](assets/architecture/hexagonal-vertical-slice.svg)

[Открыть SVG](assets/architecture/hexagonal-vertical-slice.svg)

![Workflow-Oriented Resilient Pipeline](assets/architecture/workflow-pipeline.svg)

[Открыть SVG](assets/architecture/workflow-pipeline.svg)

![Use-Case-Specific Ports + Unit of Work](assets/architecture/ports-uow.svg)

[Открыть SVG](assets/architecture/ports-uow.svg)

![Resilient Hybrid ASGI](assets/architecture/backend-asgi.svg)

[Открыть SVG](assets/architecture/backend-asgi.svg)

Resilient Hybrid ASGI на FastAPI: сетевой и DB I/O асинхронный, блокирующие операции не выполняются в event loop. Hexagonal + Vertical Slice: четыре сценария create/get/predict/decide; сценарий прогноза имеет собственный coordinator, без общего workflow engine. Use-case-specific ports определяют необходимый контракт, адаптеры реализуют его. Composition root связывает зависимости. UoW делегирует commit/rollback SQLAlchemy; новая AsyncSession на независимую задачу. Конкретные версии зависимостей проверяются в чистой Python 3.15 venv.

## Frontend

![Resilient Workflow-Oriented FSD](assets/architecture/frontend-fsd.svg)

[Открыть SVG](assets/architecture/frontend-fsd.svg)

![Parallel Hierarchical Statechart](assets/architecture/frontend-statechart.svg)

[Открыть SVG](assets/architecture/frontend-statechart.svg)

React + TypeScript strict, CSR/SPA, FSD с постепенным выделением слоёв. XState parallel hierarchical statechart управляет отдельными областями prediction и decision. TanStack Query владеет копией server state; XState хранит только состояния взаимодействия и черновик. Запрос запускается одним владельцем. Поздний прогноз не меняет решение или черновик, ответы привязываются к ticket ID и operation ID. Неизвестный результат записи требует сверки; автоматические write retries выключены. Сохранение черновика в памяти обязательно; поведение после reload и хранение минимального client metadata уточняются в №8. Не обещаем offline-first. Typed client на основе OpenAPI; runtime validation на сервере обязательна.

## Persistence

![Transactional CQRS + Versioned History](assets/architecture/database-cqrs.svg)

[Открыть SVG](assets/architecture/database-cqrs.svg)

![Логическая ER-модель](assets/architecture/database-er.svg)

[Открыть SVG](assets/architecture/database-er.svg)

![Optimistic Locking + Append-Only](assets/workflows/optimistic-locking.svg)

[Открыть SVG](assets/workflows/optimistic-locking.svg)

Одна PostgreSQL БД, логический CQRS: ORM/Data Mapper для команд, SQLAlchemy Core/read DTO для чтения. Нет отдельной read DB или event sourcing. Три категории бизнес-записей (tickets, predictions, decisions) и prediction_operations. Append-only прогнозы и ревизии; runtime-роли без обычных UPDATE/DELETE для истории. Для административных операций отдельные права и политика retention. Текущее решение задаётся ссылкой и версией. При сохранении решения atomically: проверка key и fingerprint; условное увеличение версии; вставка ревизии; изменение ссылки; commit. Повтор успешного key проверяется до проверки stale version. Конкурирующие одинаковые ключи защищаются уникальным ограничением и атомарной обработкой конфликта. Простая проверка SELECT перед INSERT недостаточна. Составные FK ограничивают принадлежность прогнозов и решений заявке. Labels, score ranges и непустой ввод проверяются на уровне БД и API. Чтение одним SQL statement, при нескольких запросах необходим согласованный snapshot. Alembic; выбор async driver (Psycopg 3 кандидат), UUID/BIGINT и точных DDL в №8. Миграции не запускаются произвольно при каждом запросе.

## ML

![Versioned Hexagonal Inference Graph](assets/architecture/ml-graph.svg)

[Открыть SVG](assets/architecture/ml-graph.svg)

![Training / Serving Separation](assets/workflows/ml-training.svg)

[Открыть SVG](assets/workflows/ml-training.svg)

![Restart-Based Deployment + Rollback](assets/workflows/ml-lifecycle.svg)

[Открыть SVG](assets/workflows/ml-lifecycle.svg)

![Bounded Compute / Admission](assets/workflows/ml-compute.svg)

[Открыть SVG](assets/workflows/ml-compute.svg)

![Sequential vs Parallel / snapshot](assets/quality-review/execution-example.svg)

[Открыть SVG](assets/quality-review/execution-example.svg)

![All-or-Nothing / snapshot](assets/quality-review/all-or-nothing.svg)

[Открыть SVG](assets/quality-review/all-or-nothing.svg)

Versioned Hexagonal Inference Graph: два независимых scikit-learn pipeline, общая функция объединения темы и текста. `kb_autoresolve`, `engineering`, `sales_success`, `retention`, `security_incident` - маршруты; `low`, `medium`, `high`, `critical` - приоритеты. `kb_autoresolve` означает направление на базу знаний, не закрытие заявки. Выбор модели по validation в №9; исходный baseline TF-IDF + LR, варианты class weighting для priority. Частотный baseline не является runtime fallback. Финальный holdout 2 000 не используется для настройки. Score при наличии является оценкой модели, не гарантией вероятности правильного ответа. Calibration и threshold требуют отдельных экспериментов.

Sequential execution по умолчанию, Parallel Strategy после benchmark и проверки эквивалентности. Bounded compute учитывает реально выполняемые задачи и внутренние native threads. После timeout вычисление в thread может продолжаться; capacity slot освобождается после фактического завершения. Избегаем nested executor deadlock. Два результата обязательны для успеха, частичная запись запрещена. ML не имеет доступа к БД Core. В ответе возвращается immutable bundle version. Training и serving разделены.

Registry: каталог immutable version содержит `department.joblib`, `priority.joblib`, `manifest.json`, `validation_metrics.json` и `checksums.sha256`. Manifest содержит идентификаторы моделей, bundle version, hash набора и split, preprocessing version, git commit, Python/library versions, hashes, классы, validation metrics и дату обучения. Только доверенные файлы joblib; checksum не заменяет проверку происхождения. На startup проверяем manifest, совместимость, hashes, классы и smoke inference. Readiness требует обе модели; при неудаче не обслуживаем прогноз. Restart-based deployment, предыдущий совместимый bundle и runtime сохраняются для rollback. Нет hot swap и обязательного внешнего registry.

## Операционная граница

![Физическое размещение](assets/architecture/deployment.svg)

[Открыть SVG](assets/architecture/deployment.svg)

Целевое размещение: Core и статические файлы SPA, ML и PostgreSQL в private network; только необходимые входные точки Core открыты. TLS для внешнего доступа, проверенная идентичность и authorization до публикации. CPU/RAM/disk limits для ML, DB и monitoring определяются измерениями. Конфигурация, секреты и пароли вне Git. Приватный demo не выдаётся за production-ready. Обучение, миграции и backup выполняются отдельно. Нет обещания HA: потеря единственного хоста требует восстановления.

## Визуальные материалы

### Execution Strategy Pattern

![Execution Strategy Pattern](assets/workflows/execution-strategies.svg)

[Открыть SVG](assets/workflows/execution-strategies.svg)

### Model Confidence / snapshot

![Model Confidence / snapshot](assets/quality-review/confidence-example.svg)

[Открыть SVG](assets/quality-review/confidence-example.svg)
