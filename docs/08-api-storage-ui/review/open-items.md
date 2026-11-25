# Открытые задачи и владельцы

| Задача | Роль | Когда |
| --- | --- | --- |
| Сверить 81 ADR с оригиналами, включая точные 03/09 и 58–69 | Архитектор (автор проекта) | 8.9 merge |
| Сверить provenance фиксированных split с артефактами №6 | Data engineer | №8 |
| Identity adapter/login, cursor defaults, deadline clock skew | Backend | До №10 implementation |
| DDL/migrations, grants, session store, epoch initialization | Backend | №10 |
| OpenAPI/HTTP runtime and concurrency verification | Backend/QA | №10–12 |
| Fit two classifiers, validation metrics; threshold scope уточнить | ML | №9 |
| Frontend compile, WCAG, browser E2E | Frontend/QA | №10–12 |
| Peer review | Независимый коллега | №8 |
| Restore rehearsal / epoch rotation | Deployment | №14 |

## 8.10 — не закрыто автоматически
- 8.10.1: анализ и выбор завершены по отчёту автора; сверить provenance №6, holdout не читать.
- Сверка 81 оригинального ADR, альтернатив и числовых матриц; независимый peer review.
- 8.10: локально 75 passed + 17 subtests, включая полный OpenAPI validator. После 8.10.1 повторить тесты; PostgreSQL DDL выполнить только в одноразовой БД.
- Exhaustion BIGINT остаётся открытым; лимиты и 413 утверждены в 8.10.1.
- Проверить фактический checkout после применения; тесты реализации CF-01–25 остаются будущими.
