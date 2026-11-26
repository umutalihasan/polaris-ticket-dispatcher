# Открытые задачи и владельцы

| Задача | Роль | Когда |
| --- | --- | --- |
| Сверить 81 ADR с оригиналами, включая точные 03/09 и 58–69 | Архитектор (автор проекта) | Архивное ограничение |
| Identity adapter/login, cursor defaults, deadline clock skew | Backend | До №10 implementation |
| DDL/migrations, grants, session store, epoch initialization | Backend | №10 |
| OpenAPI/HTTP runtime and concurrency verification | Backend/QA | №10–12 |
| Fit two classifiers, validation metrics; threshold scope уточнить | ML | №9 |
| Frontend compile, WCAG, browser E2E | Frontend/QA | №10–12 |
| Peer review | Независимый коллега | №8 |
| Restore rehearsal / epoch rotation | Deployment | №14 |

## 8.10 - не закрыто автоматически
- 8.10.1/2: анализ, пример, лимиты и provenance train/validation подтверждены; holdout не читать.
- Сверка 81 оригинального ADR, альтернатив и числовых матриц; независимый peer review.
- 8.10.2: локально 97 passed + 17 subtests, полный OpenAPI validator и PostgreSQL smoke пройдены; повторить pytest после финального обновления.
- Exhaustion BIGINT остаётся открытым; лимиты и 413 утверждены в 8.10.1.
- Проверить фактический checkout после применения; тесты реализации CF-01–25 остаются будущими.

<!-- POLARIS-08-10-2-status:BEGIN -->
## Дополнение 8.10.2

Итог: исторические SHA-256 train/validation совпали с метаданными commit `83ed27e0e541dc9db507c82d517fffcbba3ca981`; PostgreSQL 17.9 DDL + smoke прошли (exit code 0). Holdout не читался. Независимый peer review и недоступные оригиналы ADR остаются открытыми.

Открыты только оставшиеся архивные/академические задачи и будущая реализация из таблицы. [Итоговый контроль](final-review-8.10.2.md).
<!-- POLARIS-08-10-2-status:END -->
