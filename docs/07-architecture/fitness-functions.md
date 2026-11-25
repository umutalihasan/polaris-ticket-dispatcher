# Architecture fitness functions

План, не результаты выполненных тестов. Быстрые проверки при commit/CI; реальная PostgreSQL для concurrency; тяжёлые fault/performance/restore отдельно перед выпуском.

| ID | Правило | Механизм / доказательство |
|---|---|---|
| FF-01 | Domain не импортирует FastAPI, SQLAlchemy, HTTPX | AST / dependency graph, включая косвенные зависимости |
| FF-02 | Application зависит от портов, не concrete adapters | Import contract |
| FF-03 | Core не импортирует ML internals | Import graph, HTTP contract |
| FF-04 | ML не имеет доступа к business DB | Network/credentials + integration check |
| FF-05 | Нет cross-slice private imports | Import checks |
| FF-06 | FSD imports по разрешённому направлению | ESLint / TypeScript |
| FF-07 | Нет циклов модулей | Graph cycle check |
| FF-08 | Нет секретов и raw/test files в Git | Secret scan, git ignore / tracked files |
| FF-09 | ML outage не блокирует manual decision | Fault injection / E2E |
| FF-10 | Нет DB transaction во время ML HTTP | Transaction trace / test double |
| FF-11 | Один key = один результат, включая concurrent retries | PostgreSQL duplicate, conflict, lost response tests |
| FF-12 | История immutable для runtime | Проверка ролей и сохранённых ревизий |
| FF-13 | CAS защищает решение | Две сессии PostgreSQL, одна 409 |
| FF-14 | All-or-Nothing | Один classifier падает; нет prediction |
| FF-15 | Terminal state не меняется | Race между finalize/reconcile и late response |
| FF-16 | Реальная capacity ограничена | Timeout, worker still busy, overload test |
| FF-17 | Collector outage не блокирует API | Disable exporter/collector test |
| FF-18 | Prediction хранит фактическую bundle version | Compare manifest/response/DB |
| FF-19 | Training/serving preprocessing equivalent | Golden examples, reload prediction equality |
| FF-20 | Latency <=2s в согласованной среде | Benchmark + success/timeout rate |
| FF-21 | Финальный test не используется при разработке | Проверка training paths и журнала экспериментов; test только №13 |
| FF-22 | Backup восстанавливается; старые запросы не воспроизводятся после PITR | Isolated restore, consistency, epoch verification |

Проверки импортов не доказывают отсутствие всех runtime зависимостей. Статическая проверка holdout дополняется контролем экспериментов, а не заменяет его. Дополнительные acceptance tests: invalid input 422; отсутствующий ID 404; failed DB commit не показывается как success; потерянный ответ повторно выдаёт тот же ID; ML startup без одного файла не ready; rollback восстанавливает совместимый runtime; некорректные label/score не сохраняются; draft сохраняется при 409/503; поздний ответ не перезаписывает решение.

## Визуальные материалы

### Hexagonal + Vertical Slice

![Hexagonal + Vertical Slice](assets/architecture/hexagonal-vertical-slice.svg)

[Открыть SVG](assets/architecture/hexagonal-vertical-slice.svg)

### Architecture Fitness Functions

![Architecture Fitness Functions](assets/quality-review/fitness-gates.svg)

[Открыть SVG](assets/quality-review/fitness-gates.svg)
