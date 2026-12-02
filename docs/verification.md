<a id="history"></a>
# Проверка артефактов проекта

**02.12.2026, №10: технические проверки пройдены.** В существующем CLI добавлены compare по
сохранённому UUID и экспорт локального ZIP доказательств. Smoke расширен до 38 checks:
пустой ввод, неизвестный ID/priority, прежнее решение после 422 и сравнение всех полей
решения после recovery. В UI добавлены сохранённые значения и HTTP/error code.
Пользователь выполнил 32 tests: OK за 2.172s; UI build: 77 modules / 612ms,
с предупреждениями MODULE_LEVEL_DIRECTIVE. Для существующего UUID обе метки и версия
API/direct совпали. Расширенный smoke: passed, 38 checks, в том числе полное равенство
решения до/после recovery и сохранение прежнего решения после 422.
ZIP из 4 файлов создан: SHA a911171e03c1bd0b9cbf755f82f9d349c70cdeafdd93fd08e803e934c77cce4e.
Статически сверены manifest, вложенный JSON и 28 source fingerprints; всё совпало.
Ручной UI recovery подтверждён сообщением и скриншотом пользователя: поздний прогноз
предлагал другое подразделение, но сохранённый выбор, ревизия, оператор, время и ручное
основание сохранились. Снимок и provenance оставлены локально. Затем пользователь
подтвердил обычный UI-маршрут с отличающимся приоритетом после F5. Independent review
остаётся not_run. ZIP отражает состояние до UI наблюдений и не переписан. 429 fits/reserve24 прежние;
validation/final не читались. Предыдущий отчёт 27 checks не переписан.

**01.12.2026, №10.** Пользователь выполнил 22 synthetic tests: OK за 1.271s;
frontend dependencies установлены. После исправления TS2882 (vite/client) пользователь
успешно собрал UI: 77 modules, built in 216ms. Предупреждения MODULE_LEVEL_DIRECTIVE
сохранены в выводе. Пользователь выполнил configure/init-db/models-prepare/check:
все четыре P10 marker OK; canonical DDL SHA d108555028c1…645cb56, исходные данные
не менялись. Bundle polaris-p09-0.1.0-prep.2 подготовлен, на подготовке model loading0.
В локальном отчёте runtime-smoke пользователя: passed, 27 checks, new fits0,
validation_read=false/final_test_read=false. Проверены API/direct parity, повтор
решения с прежним временем/ревизией, CAS, исходный прогноз, отказ ML, ручное решение,
восстановление и границы профилей. Пользователь также показал UI с прогнозом и первым
решением; сообщил, что исходный прогноз после повторного открытия не изменился.
Полный UI review и явное подтверждение выбранного приоритета открыты; smoke не измеряет accuracy.
Ассистент читал source, metadata и отчёт без повторного execution.
[Порядок проверки](10-integration/README.md).

<!-- POLARIS-9.7-IMP:BEGIN -->

**29.11.2026.** Завершено429 classifier fits; последние feature fits3+12+18 учтены отдельно. Пользователь выполнил38 focused `-k Final` tests: OK за27.660s после прежних408 tests OK. Repair, exact console grant, final run и sealed verify завершены. 9 classifiers +18 feature fits, warnings0/unresolved0, manifest4e115190…12ce2. Research ZIP SHA ba2a806d…f127a совпал с receipt; historical fallback, targets_not_met, бюджет0. Ассистент читал metadata/source и сверял hashes без project execution, model loading или original dataset replay. Polaris F4/G1/G2/H сохранены. Reserve24/not_run, Endava/overall acceptance_not_met; Endava validation и independent final закрыты. [Результат и границы](ml.md#endava-final-results).

<!-- POLARIS-9.7-IMP:END -->

Окончательный selection review: A02 / Type SVC / A06, EU04 отдельно по F1.
SHA-pinned R6.3 manifest и report/A02/A06 metadata hashes совпали; Oracle AP
дополнен из исходного report без изменения final decision/ZIP. Это static metadata
review, без model loading, dataset replay или нового test run. [Выбор и ограничения](ml.md#endava-final-selection).

<!-- POLARIS-9.6-IMP:BEGIN -->

**9.6.IMP (актуальный статус).** Защищённая регрессия: 159 passed, 1 deselected, 17 subtests. Оба notebook исполнены в локальных копиях; финальная проверка не проведена. [Локальная проверка](verification.md#history).

<!-- POLARIS-9.6-IMP:END -->

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**История 8R.8 (26.11.2026, до 9.6.IMP).** Локально сообщены 144 passed + 17 subtests (6.14 s), 25 targeted tests (2.42 s), pip check OK, все 4 OpenAPI OK, PostgreSQL 17 schema-v2 COMMIT и smoke ROLLBACK с exit 0. Повторные 9 baseline-метрик совпали. Exact prediction parity: Polaris frequency 4000/4000, department 4000/4000, Endava 41579/41579 строк выходного CSV, отличий 0; схемы совпали. Это не число уникальных Endava tickets. Источник: вывод пользователя от 26.11.2026; HTTP, конкурентные транзакции и production latency не проверены. [Итог 8R.8](verification.md#history). Исторические результаты ниже сохранены.

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

Выполненные локальные проверки при подготовке репозитория:

- `python -m unittest discover -s tests -v`: 8 тестов, все прошли.
- `python -m pytest -q`: 11 тестов, все прошли (17 subtests).
- `python -m scripts.compare_prompts`: исходник 3/5, неопределённый запрос 2/5, уточнённый вариант 5/5.

Проверки относятся только к учебному коду, а не к будущей модели или серверу. Показатели Polaris ещё не измерены. Самостоятельное ревью упражнений №1 и согласование открытых требований не подменяются этими тестами.

## Проверка версии 0.2 (№5-6)

- Исходный CSV: 23 994 строки, 15 полей; SHA256 совпадает до и после обработки.
- Оба notebook исполнены без ошибок. Созданы 5 графиков и 3 JSON-отчёта.
- 19 тестов и 17 подтестов прошли на локальном наборе; тест воспроизводимости сравнивает порядок ID с сохранёнными выборками. При отсутствии локального CSV этот интеграционный тест пропускается.
- Проверены 16 153 train, 4 000 validation, 2 000 test, все классы; пересечений ID, нормализованных текстов и event_id нет.
- Проверены SHA256 выборок. Смысловые дубликаты не исключены; качество модели и API ещё не измерялось.

<!-- POLARIS-08-9:BEGIN -->
## Проверка проектных артефактов №7-8

Предыдущие результаты тестирования данных и упражнений сохраняются как исторические результаты. Проверки текущего проекта следует запускать в `.venv`; тесты обработки данных не доказывают качество моделей или работоспособность API.

| Группа | Статус | Источник |
|---|---|---|
| Статические проверки поставки №8 | Выполнены при подготовке исходного пакета, см. ограничения | [Отчёт](verification.md#history) |
| UI prototype | 8 локальных сценариев в Chromium; не интеграция | [Прототип](architecture.md#architecture) |
| CF-01-25 | Запланированы; runtime не проверен | [Fitness functions](architecture.md#architecture) |
| SQL/HTTP/ML/XState integration, security, WCAG | Открыто | [Открытые задачи](backlog.md#current-status) |
| Независимая рецензия | Не проведена | [Peer review](architecture.md#architecture) |
| Качество моделей | №9 validation; holdout №13 | [ML постановка](requirements.md#requirements) |

Принятые [23 поправки](architecture.md#architecture) определяют целевой контракт; их принятие не означает прохождение тестов. Перед commit выполнить `git diff --check`, проверить ссылки и запустить существующие тесты. Не открывать `data/test.csv` для проектных решений.
<!-- POLARIS-08-9:END -->

<!-- POLARIS-08-10:BEGIN -->
## Closure 8.10

Новый файл `tests/test_praktikum08_contracts.py`: в среде подготовки 54 passed, 2 skipped (full OAS validator отсутствовал). 42 SVG render; 8 браузерных проверок HTML simulation. Локальный результат пока не зафиксирован. [Отчёт](verification.md#history). Реальные CF-01-25, независимый peer review и PostgreSQL runtime не заявлены.
<!-- POLARIS-08-10:END -->

<!-- POLARIS-08-10-1:BEGIN -->
## Уточнение 8.10.1

Автор сообщил 75 passed, 17 subtests passed, pip check OK до патча. В среде подготовки после патча 76 passed, 2 skipped (full OAS validator absent), 42 SVG render, 12 UI boundary cases и сценарий train/override/manual. Повторить локально 78 contract tests; PostgreSQL и peer review не выполнены. [Отчёт](verification.md#history).
<!-- POLARIS-08-10-1:END -->

<!-- POLARIS-08-10-2-evidence:BEGIN -->
## Дополнение 8.10.2

Итог: исторические SHA-256 train/validation совпали с метаданными commit `83ed27e0e541dc9db507c82d517fffcbba3ca981`; PostgreSQL 17.9 DDL + smoke прошли (exit code 0). Holdout не читался. Независимый peer review и недоступные оригиналы ADR остаются открытыми.

Локально сообщены 97 passed, 17 subtests passed, 8.92 s и pip check OK до последнего обновления; повторный запуск необходим. SQL smoke не подтверждает конкурентные транзакции и полноценный API. [Отчёт](architecture.md#architecture) · [Доказательства](architecture.md#architecture).
<!-- POLARIS-08-10-2-evidence:END -->

<!-- 96-closure-start -->

## Статус этапа 9.6.IMP

Базовые эксперименты и локальная проверка завершены: 15 методов для пяти задач, 5 conditional chains, 14 joint evaluations. Следующий этап: 9.7 Controlled Optimization.

[Результаты и ограничения](verification.md#history). Окончательный выбор моделей, итоговые bundles, runtime и финальная оценка ещё не выполнены.

<!-- 96-closure-end -->

## Сверка перед commit28.11.2026

Выполнен source/document review, Python AST/JSON parsing и статическая сверка
ссылок/commit inventory. Tests, ML runners, inference, SQL и notebooks ассистент
не запускал. Прежние pass counts выше относятся к своим датам и scopes.

User artifact export подтверждает 2 completed full-train fits,387 total,reserve24,
convergence warnings0,synthetic reload2/2. [Model evidence и дефект monitor](ml.md#research).
Тестовый suite F0 содержит 19 synthetic contracts; отдельный console test log в
данном export отсутствует, поэтому новый pass count не приписывается.

Ни bundle/API readiness, ни formal validation reload, ни independent final quality
не подтверждены. Endava acceptance targets сохраняются и остаются открытыми.

Статическая сверка checkpoint: 162 Python sources компилируются без исполнения;
77 JSON/notebook файлов разобраны, локальные source links разрешаются. В known
secret-key patterns совпадений нет. Два исторических whitespace-only отклонения
сохранены побайтово и отмечены точечными Git attributes; это не ML test result.
