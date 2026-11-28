# 8R.8: итоговый контракт двух профилей

**28.11.2026.** Две full-train модели Polaris сохранены; acceptance и runtime остаются открытыми. [Текущий статус](../../STATUS.md). Исторические решения ниже сохраняются.

<!-- POLARIS-9.6-IMP:BEGIN -->

**9.6.IMP (актуальный статус).** 9.6.IMP сохраняет API/DDL, не меняет inference contract. [ML baseline](../../09-ml-prototype/baseline-contract-9.6.md). Offline full urgency predictions не означают runtime вызов для Type 1. [Локальная проверка](../../09-ml-prototype/verification-9.6.md).

<!-- POLARIS-9.6-IMP:END -->

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**История 8R.8 (26.11.2026, до 9.6.IMP).** Локально сообщены 144 passed + 17 subtests (6.14 s), 25 targeted tests (2.42 s), pip check OK, все 4 OpenAPI OK, PostgreSQL 17 schema-v2 COMMIT и smoke ROLLBACK с exit 0. Повторные 9 baseline-метрик совпали. Exact prediction parity: Polaris frequency 4000/4000, department 4000/4000, Endava 41579/41579 строк выходного CSV, отличий 0; схемы совпали. Это не число уникальных Endava tickets. Источник: вывод пользователя от 26.11.2026; HTTP, конкурентные транзакции и production latency не проверены. [Закрытие 8R.8](closure-8R8.md).

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

Статус: решения приняты, спецификации и локальные контрактные проверки; не реализованный HTTP runtime. Предыдущие v1 OpenAPI сохраняются как действующие legacy контракты; schema.sql сохраняется как исторический baseline; новая целевая схема для пустой БД находится в database/schema-v2.sql. Не применять к рабочей БД. Migration после introspection в №10. Не дублировать Core use cases.

| DP-CT | Принятое решение |
|---|---|
| 01 | Два одновременных workspace, один deployment |
| 02 | Неизменяемая привязка ticket к domain profile major |
| 03 | Native taxonomy; без semantic mapping |
| 04 | Общий runtime input; исторические тексты не обрезать |
| 05 | V1 Polaris-only, v2 workspace URI |
| 06 | Typed internal v2, отдельные графы |
| 07 | Urgency только при type 0 |
| 08 | При изменении type очистить urgency draft |
| 09 | Shared relational tables и checked variants |
| 10 | Composite same-ticket/same-profile FK |
| 11 | Global principal/epoch/key, v2 HMAC scope |
| 12 | Trusted profile-scoped bundle |
| 13 | Scoped readiness и shared dependency failure |
| 14 | Shared auth/CSRF, backend scope authorization |
| 15 | Shared design system, typed UI |
| 16 | Route/query/draft/registry fencing |
| 17 | Независимая оценка oracle и cascade |
| 18 | CPU-first, datasets вне production |
| 19 | Compatibility, concurrency и failure verification |
| 20 | Source-matched ADR addendum и traceability |

## Канонические файлы

- `contracts/public-api.openapi.yaml`, `internal-ml.openapi.yaml`: v1 frozen.
- `contracts/public-api-v2.openapi.yaml`, `internal-ml-v2.openapi.yaml`: v2; `contracts/errors-v2.json` расширяет только v2 error catalog.
- `contracts/domain-profiles.json`: domain labels и eligibility; actual trained labels только из verified bundle.
- [ADR impact](adr-impact.md), [transactions](transactions.md), [statechart](statechart.md), [verification](verification.md), [consistency/risk](consistency.md), [SVG](assets/README.md), [prototype](prototype/index.html), [SQL](database/schema-v2.sql).

P0: Endava hard argmax gate, no abstention threshold until 9.9. Technical fail любого required step не создаёт prediction. Type 1: `not_applicable`, label/confidence null, source urgency 3 остаётся только offline. Manual category 0/2/10 допустима, не supported текущим model. Unknown-class detection не предполагается. Gate score и urgency score не объединяются. Endava labels не имеют подтверждённой шкалы важности.

Public route является authority. DTO decision не содержит второго profile_id; Core сверяет вариант с маршрутом. V2 detail, inbox, receipt и nested result однотипны. V1 endpoints фильтруют Polaris и возвращают старый формат, не принимают v2 commands. V1 session/bootstrap/logout используются обоими workspace; login adapter остаётся в №10, новый login протокол не придуман. V2 capability возвращает только разрешённые профили, trained labels только для активного проверенного bundle, при manual-only bundle_id null и trained_labels пусты. Cursor привязан к principal/profile/ordering/filter, проверяется Core. Неизвестный профиль: 404 WORKSPACE_NOT_FOUND (v2 only); чужой resource: 404 TICKET_NOT_FOUND или COMMAND_NOT_FOUND; отсутствие прав на известный workspace: 403. Profile check до side effects.

Политика score/label provenance: DB проверяет domain, Core проверяет trained vocabulary и profile/task/bundle версии перед записью. Bundle approval вне manifest; trusted digest до deserialize, path/symlink/TOCTOU protection и smoke после. P0 controlled restart, один bundle целиком на profile. Ошибка одного bundle не блокирует другой; shared process failure затрагивает оба. Private artifacts не публикуются.

Новые модели и API integration относятся к №9.6-10; не читать holdout до №13. Исторические run hashes не переписывать; replay старого run выполнять на его Git revision. Новые run fingerprints включают общие модули. Профили пока не являются универсальным plugin framework.
