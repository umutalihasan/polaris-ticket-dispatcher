# Проверка артефактов проекта

<!-- POLARIS-9.7-IMP:BEGIN -->

**28.11.2026.** Завершено 387 fit; две full-train модели Polaris сохранены, synthetic reload2/2. Nested reserve24 нетронут. Bundle, formal validation reload и API integration открыты; Endava targets не достигнуты. [Текущий статус](STATUS.md). Validation/final закрыты.

<!-- POLARIS-9.7-IMP:END -->

<!-- POLARIS-9.6-IMP:BEGIN -->

**9.6.IMP (актуальный статус).** Защищённая регрессия: 159 passed, 1 deselected, 17 subtests. Оба notebook исполнены в локальных копиях; финальная проверка не проведена. [Локальная проверка](09-ml-prototype/verification-9.6.md).

<!-- POLARIS-9.6-IMP:END -->

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**История 8R.8 (26.11.2026, до 9.6.IMP).** Локально сообщены 144 passed + 17 subtests (6.14 s), 25 targeted tests (2.42 s), pip check OK, все 4 OpenAPI OK, PostgreSQL 17 schema-v2 COMMIT и smoke ROLLBACK с exit 0. Повторные 9 baseline-метрик совпали. Exact prediction parity: Polaris frequency 4000/4000, department 4000/4000, Endava 41579/41579 строк выходного CSV, отличий 0; схемы совпали. Это не число уникальных Endava tickets. Источник: вывод пользователя от 26.11.2026; HTTP, конкурентные транзакции и production latency не проверены. [Итог 8R.8](08-api-storage-ui/dual-profile/closure-8R8.md). Исторические результаты ниже сохранены.

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

Выполненные локальные проверки при подготовке репозитория:

- `python -m unittest discover -s tests -v`: 8 тестов, все прошли.
- `python -m pytest -q`: 11 тестов, все прошли (17 subtests).
- `python -m scripts.compare_prompts`: исходник 3/5, неопределённый запрос 2/5, уточнённый вариант 5/5.

Проверки относятся только к учебному коду, а не к будущей модели или серверу. Показатели Polaris ещё не измерены. Самостоятельное ревью упражнений №1 и согласование открытых требований не подменяются этими тестами.

## Проверка версии 0.2 (№5–6)

- Исходный CSV: 23 994 строки, 15 полей; SHA256 совпадает до и после обработки.
- Оба notebook исполнены без ошибок. Созданы 5 графиков и 3 JSON-отчёта.
- 19 тестов и 17 подтестов прошли на локальном наборе; тест воспроизводимости сравнивает порядок ID с сохранёнными выборками. При отсутствии локального CSV этот интеграционный тест пропускается.
- Проверены 16 153 train, 4 000 validation, 2 000 test, все классы; пересечений ID, нормализованных текстов и event_id нет.
- Проверены SHA256 выборок. Смысловые дубликаты не исключены; качество модели и API ещё не измерялось.

<!-- POLARIS-08-9:BEGIN -->
## Проверка проектных артефактов №7–8

Предыдущие результаты тестирования данных и упражнений сохраняются как исторические результаты. Проверки текущего проекта следует запускать в `.venv`; тесты обработки данных не доказывают качество моделей или работоспособность API.

| Группа | Статус | Источник |
|---|---|---|
| Статические проверки поставки №8 | Выполнены при подготовке исходного пакета, см. ограничения | [Отчёт](08-api-storage-ui/review/package-verification.md) |
| UI prototype | 8 локальных сценариев в Chromium; не интеграция | [Прототип](08-api-storage-ui/prototypes/operator-workspace/README.md) |
| CF-01–25 | Запланированы; runtime не проверен | [Fitness functions](08-api-storage-ui/review/fitness-functions.md) |
| SQL/HTTP/ML/XState integration, security, WCAG | Открыто | [Открытые задачи](08-api-storage-ui/review/open-items.md) |
| Независимая рецензия | Не проведена | [Peer review](08-api-storage-ui/review/peer-review.md) |
| Качество моделей | №9 validation; holdout №13 | [ML постановка](04-ml-task/README.md) |

Принятые [23 поправки](08-api-storage-ui/review/corrections.md) определяют целевой контракт; их принятие не означает прохождение тестов. Перед commit выполнить `git diff --check`, проверить ссылки и запустить существующие тесты. Не открывать `data/test.csv` для проектных решений.
<!-- POLARIS-08-9:END -->

<!-- POLARIS-08-10:BEGIN -->
## Closure 8.10

Новый файл `tests/test_praktikum08_contracts.py`: в среде подготовки 54 passed, 2 skipped (full OAS validator отсутствовал). 42 SVG render; 8 браузерных проверок HTML simulation. Локальный результат пока не зафиксирован. [Отчёт](08-api-storage-ui/review/closure-8.10.md). Реальные CF-01–25, независимый peer review и PostgreSQL runtime не заявлены.
<!-- POLARIS-08-10:END -->

<!-- POLARIS-08-10-1:BEGIN -->
## Уточнение 8.10.1

Автор сообщил 75 passed, 17 subtests passed, pip check OK до патча. В среде подготовки после патча 76 passed, 2 skipped (full OAS validator absent), 42 SVG render, 12 UI boundary cases и сценарий train/override/manual. Повторить локально 78 contract tests; PostgreSQL и peer review не выполнены. [Отчёт](08-api-storage-ui/review/closure-8.10.1.md).
<!-- POLARIS-08-10-1:END -->

<!-- POLARIS-08-10-2-evidence:BEGIN -->
## Дополнение 8.10.2

Итог: исторические SHA-256 train/validation совпали с метаданными commit `83ed27e0e541dc9db507c82d517fffcbba3ca981`; PostgreSQL 17.9 DDL + smoke прошли (exit code 0). Holdout не читался. Независимый peer review и недоступные оригиналы ADR остаются открытыми.

Локально сообщены 97 passed, 17 subtests passed, 8.92 s и pip check OK до последнего обновления; повторный запуск необходим. SQL smoke не подтверждает конкурентные транзакции и полноценный API. [Отчёт](08-api-storage-ui/review/final-review-8.10.2.md) · [Доказательства](08-api-storage-ui/review/local-evidence-8.10.2.json).
<!-- POLARIS-08-10-2-evidence:END -->

<!-- 96-closure-start -->

## Статус этапа 9.6.IMP

Базовые эксперименты и локальная проверка завершены: 15 методов для пяти задач, 5 conditional chains, 14 joint evaluations. Следующий этап: 9.7 Controlled Optimization.

[Результаты и ограничения](09-ml-prototype/verification-9.6.md). Окончательный выбор моделей, итоговые bundles, runtime и финальная оценка ещё не выполнены.

<!-- 96-closure-end -->

## Сверка перед commit28.11.2026

Выполнен source/document review, Python AST/JSON parsing и статическая сверка
ссылок/commit inventory. Tests, ML runners, inference, SQL и notebooks ассистент
не запускал. Прежние pass counts выше относятся к своим датам и scopes.

User artifact export подтверждает 2 completed full-train fits,387 total,reserve24,
convergence warnings0,synthetic reload2/2. [Model evidence и дефект monitor](09-ml-prototype/polaris-artifact-results-20261128.md).
Тестовый suite F0 содержит 19 synthetic contracts; отдельный console test log в
данном export отсутствует, поэтому новый pass count не приписывается.

Ни bundle/API readiness, ни formal validation reload, ни independent final quality
не подтверждены. Endava acceptance targets сохраняются и остаются открытыми.

Статическая сверка checkpoint: 162 Python sources компилируются без исполнения;
77 JSON/notebook файлов разобраны, локальные source links разрешаются. В known
secret-key patterns совпадений нет. Два исторических whitespace-only отклонения
сохранены побайтово и отмечены точечными Git attributes; это не ML test result.
