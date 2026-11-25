# Компоненты, интерфейсы и ответственные

Проект выполняется индивидуально. Владелец **каждого** компонента и следующего шага: Ягджиоглу Умут (UMUT YAĞCIOĞLU). Роли ниже описывают область работы, а не отдельных участников.

| Компонент | Вход | Выход | Интерфейс / ответственность | Роль |
|---|---|---|---|---|
| Frontend / workspace | Тема, текст, действия оператора | Запросы, карточка, ошибки | React, FSD: UI и проверка формы | Frontend |
| XState | События UI и результаты запросов | Переходы, допустимые действия, черновик | Параллельные области прогноза и решения; не хранит копию server state | Frontend |
| TanStack Query / API adapter | Типизированный запрос | Cache, ответ или ошибка | REST, ограниченный GET retry, сверка | Frontend |
| Core HTTP API | JSON, key, версия | HTTP response, error | Проверка строк, безопасность, маппинг ошибок | Backend |
| CreateTicket | Тема, текст, ключ | ID сохранённой заявки | Порт записи + UoW, идемпотентность | Backend |
| PredictTicket / coordinator | ID, ключ, deadline | Сохранённый прогноз или ошибка | Две транзакции; вызов PredictorPort между ними | Backend |
| SaveDecision | ID, метки, expected_version, key | Ревизия и новая версия | Проверка версии и атомарное сохранение | Backend |
| GetTicket | ID | Read DTO | Query-specific port, согласованное чтение | Backend |
| Recovery Supervisor | Просроченные running операции | Число исправленных записей | Startup и periodic reconciliation, не запускает ML | Backend |
| Persistence adapter | Команды и запросы через порты | Данные, commit/rollback | SQLAlchemy ORM + Core / Async UoW | Backend / DB |
| PostgreSQL | SQL | Долговременные записи | ACID, FK, CHECK, UNIQUE, история | DB |
| Resilient ML adapter | Subject, text, бюджет | Prediction DTO / typed error | HTTP, breaker, bulkhead, retry policy | Backend |
| ML API / admission | Запрос, лимиты | Принятие, отказ, ответ | FastAPI, validation, ограничение вычислений | ML |
| Text preparation | Subject, text | Каноническая строка | Общая чистая функция из src/text.py | ML |
| Inference coordinator | Строка, bundle | Два результата | Fixed graph, sequential default, parallel extension | ML |
| Department / priority adapters | Строка, fitted pipeline | Метка и оценка при наличии | ClassifierPort, scikit-learn | ML |
| Aggregator | Два результата | Полный ответ или ошибка | All-or-Nothing, проверка классов и оценок | ML |
| Bundle provider / validator | Версия, manifest, файлы | Проверенный bundle | File registry, доверенная загрузка, startup smoke | ML |
| Offline training | Train и validation | Две модели и manifest | Воспроизводимый pipeline, без финального test | ML |
| Telemetry | Технические события | Логи, метрики, traces | Structured logs / OTel; без текстов и секретов | DevOps |
| Backup / restore | БД, WAL, artifacts | Копии и восстановленная среда | pg_dump, pgBackRest (P2), проверка восстановления | DevOps |

Компоненты логические: не каждый требует отдельного класса, файла или процесса. Для прототипа обязательны Core, PostgreSQL, ML и UI. Backup jobs и monitoring имеют отдельный операционный контур.

## Интерфейсы для №8

| Операция | Запрос | Успешный результат | Ошибка / восстановление |
|---|---|---|---|
| POST /tickets | subject и text, обязательные непустые строки; key | 201, ID | 422 для невалидного поля; 503 при недоступной БД |
| POST /tickets/{id}/predict | ID, key | 200, сохранённые две метки, версия, prediction ID | 404, 503; ручная обработка |
| PUT /tickets/{id}/decision | Метки, expected_version, key, optional prediction_id | 200, решение и версия | 404, 409, 422, 503; черновик остаётся |
| GET /tickets/{id} | ID | 200, исходная заявка, прогноз, решение | 404, 503 |
| POST /internal/v1/predict | subject, text; technical deadline and trace headers | 200, department, priority, nullable scores, bundle version | 422, 503, 500; частичный прогноз не выдаётся |

Имена расширенных полей, способ передачи ключей, status lookup и схема ошибки подлежат уточнению в №8. Идентификатор оператора выводится из проверенной идентичности, не из произвольной строки клиента. Для приватного однопользовательского демо допустим явно обозначенный локальный actor; публичный запуск без аутентификации запрещён.

## Визуальные материалы

### Use-Case-Specific Ports + Unit of Work

![Use-Case-Specific Ports + Unit of Work](assets/architecture/ports-uow.svg)

[Открыть SVG](assets/architecture/ports-uow.svg)
