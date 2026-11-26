# Открытые задачи и владельцы

**Актуализация после 9.6.IMP.** [Baseline и локальная проверка](../../09-ml-prototype/verification-9.6.md) завершены; далее 9.7. Независимая рецензия не проведена и не планируется автором; полные ADR остаются архивным ограничением. Ниже сохранены исторические сведения 8R.8.

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** Актуальный статус: Локально сообщены 144 passed + 17 subtests (6.14 s), 25 targeted tests (2.42 s), pip check OK, все 4 OpenAPI OK, PostgreSQL 17 schema-v2 COMMIT и smoke ROLLBACK с exit 0. Повторные 9 baseline-метрик совпали. Exact prediction parity: Polaris frequency 4000/4000, department 4000/4000, Endava 41579/41579 строк выходного CSV, отличий 0; схемы совпали. Это не число уникальных Endava tickets. Источник: вывод пользователя от 26.11.2026; HTTP, конкурентные транзакции и production latency не проверены. Следующая задача 9.6; identity adapter, migration, HTTP, races, deployment, WCAG и runtime tests открыты. Peer review не проводился; полные оригиналы ADR не восстановлены. [Итог](../dual-profile/closure-8R8.md).

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

| Задача | Роль | Когда |
| --- | --- | --- |
| Сверить 81 ADR с оригиналами, включая точные 03/09 и 58–69 | Архитектор (автор проекта) | Архивное ограничение |
| Identity adapter/login, cursor defaults, deadline clock skew | Backend | До №10 implementation |
| DDL/migrations, grants, session store, epoch initialization | Backend | №10 |
| OpenAPI/HTTP runtime and concurrency verification | Backend/QA | №10–12 |
| Оптимизация, выбор моделей и проверенные bundles; baseline измерен | ML | №9.7-9.12 |
| Frontend compile, WCAG, browser E2E | Frontend/QA | №10–12 |
| Peer review (не выполнен; не планируется автором) | Независимый коллега | Академическое ограничение |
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
