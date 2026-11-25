# Backlog реализации

Ответственный за каждую задачу: Ягджиоглу Умут (UMUT YAĞCIOĞLU). Все задачи ниже запланированы, не реализованы. №7 закрывает проектирование T04 после сохранения и проверки артефактов; T05–T08 стартового backlog декомпозированы здесь. P0 - обязательный учебный вертикальный прототип и этапы курса, P1 - проверенная надёжность и расширенная эксплуатация, P2 - целевой расширенный deployment. Приоритет не определяет порядок практикумов. Независимые проверки безопасности и копий обязательны до внешней эксплуатации независимо от P1/P2.

| ID | Практикум | Приоритет | Задача | Зависимости | Критерий готовности | Связь |
|---|---|---|---|---|---|---|
| A01 | 8 | P0 | Уточнить публичный и внутренний API | Нет | OpenAPI: 4 endpoints, request/response/error examples, 422/404/409/503, unknown outcome, key scope и fingerprint, status lookup | FR01–13; CR04 |
| A02 | 8 | P0 | Физическая схема PostgreSQL | A01 | DDL/ER, FK принадлежности, UNIQUE, CHECK, nullable prediction_id, revision CAS, idempotency; миграция проверена на test DB | ADR-07; FF-11–13 |
| A03 | 8 | P0 | Прототип рабочего места оператора | A01 | Форма с 2 полями, карточка 2 меток, score или нет оценки, редактирование, ручной режим; Russian labels | FR01, FR06–11, FR13; QA-12 |
| A04 | 8–10 | P0 | Проверить окружение и границы безопасности | Нет | Чистая Python 3.15 venv + lock для новых зависимостей, Node/TS build, private DB/ML, local actor; запрет public без auth | R03, CR07 |
| A05 | 9 | P0 | Выполнить 5 baseline экспериментов | Данные №5–6 | Train-only fit; frequency и TF-IDF/LR для обеих целей, balanced priority; 5 строк validation metrics, confusion/error analysis, critical TP/FN/FP; test закрыт | ML01–05, QA-07 |
| A06 | 9 | P0 | Выбрать и упаковать две модели | A05 | Два joblib, manifest, hashes, metrics, reload equality, predictions with IDs; объяснить выбор и ошибку | ADR-08; FF-18–19 |
| A07 | 10 | P0 | Реализовать Create/Get, DB adapters и UoW | A01,A02,A04 | 201 с ID только после commit; 404/422; read projection; безопасный rollback | FR01–02, FR11; FF-10–11 |
| A08 | 10 | P0 | Реализовать SaveDecision | A07 | Версия, key, неизменяемая ревизия, optional prediction ID; один commit, 409 при конфликте | FR07–10; FF-11–13 |
| A09 | 10 | P0 | ML inference endpoint и lifecycle | A04,A06 | Две pipeline в read-only bundle, sequential, bounded execution, health, typed errors; нет partial result | ADR-08; FF-14,16,18 |
| A10 | 10 | P0 | PredictTicket / resilient workflow | A07,A09 | Две UoW, сохранение running, deadline, conditional finalization; 503 и ручной режим, breaker/bulkhead | QA-01, FF-09–10,15 |
| A11 | 10 | P0 | Startup/periodic reconciliation | A10 | Просроченные операции terminal; новые ML вызовы не создаются; batch limit, race safety | ADR-10; CR02 |
| A12 | 10 | P0 | Интеграция React workspace | A03,A07,A08,A10 | Create -> Predict -> Decide -> Get, state ownership, late response и unknown outcome; manual fallback | ADR-06; QA-12 |
| A13 | 10 | P0 | Пройти вертикальный сценарий и базовый отказ | A08,A10,A11,A12 | E2E с двумя режимами, сохранённая исходная заявка и независимый итог, журнал ошибки | QA-01, R01 |
| A14 | 11 | P0 | Ревью Git, build и dependency checks | A13 | История коммитов, clean build, инструкция запуска, статические правила, реальные замечания ревью | FF-01–08; NFR02–04 |
| A15 | 12 | P1 | Тестировать транзакции, сеть и recovery | A13,A14 | FF-09–19, real PostgreSQL race/duplicate/rollback, lost response, crash, overload; реестр дефектов | CR01–04, CR08 |
| A16 | 12 | P1 | Benchmark и limits | A13,A15 | Каждый контрольный запрос <=2s в согласованной среде, success rate; p50/p95/p99/max, CPU/RAM/disk; sequential vs parallel; лимиты конфигурации | NFR01; CR06; FF-20 |
| A17 | 13 | P0 | Финальная проверка ML | A06 | Один утверждённый протокол на 2000 holdout, Macro F1, Weighted F1, critical recall, confusion matrices; отчёт ошибок без подгонки | ML01–05; FF-21 |
| A18 | 14 | P0 | Воспроизводимый deployment и минимальная безопасность | A13,A14 | Запуск одной командой, config outside code, private ports; smoke test; auth/authz/TLS перед external access | NFR02–04; CR07 |
| A19 | 14 | P1 | Progressive monitoring | A18 | OTel context, structured logs, Prometheus/Grafana профиль, collector failure не блокирует API | ADR-12; FF-17 |
| A20 | 14 | P1 | Logical backup и restore drill | A18 | Независимая копия БД, roles, bundle и locks; restore в отдельной среде; проверка schema/data | ADR-13; FF-22 |
| A21 | 14+ | P2 | Full telemetry и PITR | A19,A20 | Loki/Tempo, pgBackRest physical+WAL, measured RPO/RTO, Recovery Epoch, restore drill; если нет ресурсов, явно отложить | CR05; QA-14 |
| A22 | 15 | P0 | Техническая и пользовательская документация | A13,A14,A17,A18 | Описание запуска, ручного режима, известных ограничений; runbooks, действительные тестовые доказательства | №15 |
| A23 | 16 | P0 | Репетиция защиты | A22 | Нормальный и аварийный сценарии, показ исходного прогноза и решения, метрики и ограничения; список незавершённого | №16 |

## Критический путь

```mermaid
flowchart LR
    A[№8: API + storage + UI] --> C[№10: create/get/decide]
    B[№9: model experiments] --> D[ML endpoint]
    C --> E[Predict / recovery]
    D --> E
    E --> F[Integrated workspace / demo]
    F --> G[№11–12: build and tests]
    B --> H[№13: final test]
    G --> I[№14: reproducible deploy]
    H --> J[№15–16: docs and rehearsal]
    I --> J
    I -.-> K[P1/P2 operational extensions]
```

## Definition of Ready / Done

Ready: понятен сценарий, интерфейс, зависимости, владелец и критерий; параметры, которые не согласованы, отмечены открытыми. Done: артефакт или код в Git, критерий проверен, evidence (файл, тест, лог, commit) записан; статус не меняется только потому, что создана папка. Модель и API не отмечаются готовыми до выполнения. Если P2 не реализован, он остаётся целью, а не скрытым обещанием.

Следующая задача: A01–A03 (№8). Сначала согласовать API и минимальный контракт хранения, затем интерфейс. Независимый peer review и согласование с преподавателем не имитируем.

## Визуальные материалы

### Progressive Architecture

![Progressive Architecture](assets/quality-review/progressive-roadmap.svg)

[Открыть SVG](assets/quality-review/progressive-roadmap.svg)
