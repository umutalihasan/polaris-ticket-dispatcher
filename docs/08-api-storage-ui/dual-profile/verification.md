# Проверка и traceability

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** Локально сообщены 144 passed + 17 subtests (6.14 s), 25 targeted tests (2.42 s), pip check OK, все 4 OpenAPI OK, PostgreSQL 17 schema-v2 COMMIT и smoke ROLLBACK с exit 0. Повторные 9 baseline-метрик совпали. Exact prediction parity: Polaris frequency 4000/4000, department 4000/4000, Endava 41579/41579 строк выходного CSV, отличий 0; схемы совпали. Это не число уникальных Endava tickets. Источник: вывод пользователя от 26.11.2026; HTTP, конкурентные транзакции и production latency не проверены. [Итог](closure-8R8.md). Ниже исторические reference-environment checks, не текущие локальные ограничения.

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

| Scope | Evidence | Status |
|---|---|---|
| 5R | full word/char audit, frozen development hashes | локально сообщено |
| 6R | EDA01..12, 122 passed + 17 subtests | локально сообщено |
| 7R | AR01..12 / AF01..15 | дизайн принят, integration pending |
| 8R | DP-CT01..20 / CF01..25 / EF01..16 | спецификации + новые unit checks |
| №10 | HTTP/SQL/React runtime | pending |
| №12 | fault injection и concurrency | pending |
| №13 | final evaluation | запрещено сейчас |

| DP | Acceptance |
|---|---|
| 01 | Cross-profile resource 404; no data leak |
| 02 | v1 contract byte freeze and runtime response regression |
| 03 | immutable ticket profile |
| 04 | mixed payload rejected; route variant validation |
| 05 | SQL typed CHECK, NULL rejection |
| 06 | basis same ticket/profile |
| 07 | type 0 urgency required |
| 08 | type 1 urgency null |
| 09 | no partial prediction on failure/timeout |
| 10 | pre-deserialization cross-profile rejection |
| 11 | one profile invalid bundle, other ready |
| 12 | shared ML down, manual decision both |
| 13 | concurrent cross-profile same key -> one effect |
| 14 | concurrent same-revision CAS -> one save |
| 15 | workspace switch / stale response fencing |
| 16 | immutable prediction and draft preservation |
| 17 | original scoped receipt, unknown commit recovery |
| 18 | no real text/vocabulary in public export |
| 19 | development allowlist, no final test read |
| 20 | measured concurrent CPU/RAM/latency |

DP04/07/08 schema tests, DP02 file freeze, ML factory parity and profile task unit tests are included; actual HTTP, concurrency, SQL execution and resource claims remain pending unless locally measured. CF/AF/EF are design plans, not count of passed tests. Peer review from №8 slide 10 not performed (individual project); independent review not claimed. No actual Endava text in examples; fixture only. Source ADR cards verified against shipped archive, originals not recovered. Original Polaris train example remains unchanged. Endava example intentionally synthetic for API testing only, not training data or proof of actual ticket classification.

## Проверка пакета 8R.8

Reference environment: Python 3.13.5, scikit-learn 1.8.0. 22 новых unit cases и 3 прежних department cases: 25 passed. JSON Schema Draft 2020-12, ссылки схем и совпадение error catalog проверены; полноценный OpenAPI validator не запускался (dependency отсутствует). Chromium inline smoke: создание, переключение workspace, условный ввод, сохранение draft при новом прогнозе, unknown/recovery, dark mode, mobile viewport; JS ошибок нет. File URL заблокирован политикой среды, проверялось то же содержимое HTML/CSS/JS in memory. 8 SVG XML parse. PostgreSQL server отсутствует; smoke-v2.sql не запускался. Полный локальный pytest и replay на реальных данных не выполнены. [Reported local evidence](local-development-evidence.json) не является новым экспериментом.
