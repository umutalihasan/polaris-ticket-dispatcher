# Интеллектуальный диспетчер заявок

## Текущий статус (28.11.2026)

Завершено **387 fit**, сохранены две full-train модели Polaris: Department Logistic
Regression и Priority LinearSVC. Синтетическая проверка загрузки совпала 2/2.
**24 nested inner fit** остаются в резерве. Endava Category/Urgency пока не достигли
принятых целей. Bundle, formal validation reload и интеграция приложения открыты.

В parent RSS monitor найден дефект: измерялся launcher вместо actual worker.
Старые записи сохранены; live RSS enforcement не подтверждён, fit не повторяем.
SVC confidence остаётся `null`; согласование score semantics с API ещё впереди.

[Текущий статус](docs/STATUS.md) · [Результаты двух моделей](docs/09-ml-prototype/polaris-artifact-results-20261128.md) · [Backlog](docs/02-initiation/backlog.md)

<!-- POLARIS-9.6-IMP:BEGIN -->

**9.6.IMP (история baseline).** 48 решений согласованы. Все 15 baseline методов двух профилей измерены; затем выполнены исследования 9.7. [Контракт](docs/09-ml-prototype/baseline-contract-9.6.md), [реестр](docs/09-ml-prototype/decision-register-9.6.md). [Локальная проверка](docs/09-ml-prototype/verification-9.6.md).

<!-- POLARIS-9.6-IMP:END -->

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**История 8R.8 (26.11.2026, до 9.6.IMP).** 8R.8: два одновременно доступных профиля, один Core, ML Service, PostgreSQL и React. V1 сохраняется для Polaris; v2 обслуживает оба профиля. Runtime ещё не реализован; интеграция №10, конкурентные и fault tests №12, финальная оценка №13.

[Текущая архитектура](docs/07-architecture/dual-profile-addendum.md) | [Контракты v2](docs/08-api-storage-ui/dual-profile/README.md) | [ML-протокол](docs/09-ml-prototype/experiment-protocol.md) | [Endava](docs/09-ml-prototype/endava-real/README.md) | [Проверка](docs/08-api-storage-ui/dual-profile/closure-8R8.md).

Локально сообщены 144 passed + 17 subtests (6.14 s), 25 targeted tests (2.42 s), pip check OK, все 4 OpenAPI OK, PostgreSQL 17 schema-v2 COMMIT и smoke ROLLBACK с exit 0. Повторные 9 baseline-метрик совпали. Exact prediction parity: Polaris frequency 4000/4000, department 4000/4000, Endava 41579/41579 строк выходного CSV, отличий 0; схемы совпали. Это не число уникальных Endava tickets. Источник: вывод пользователя от 26.11.2026; HTTP, конкурентные транзакции и production latency не проверены. Следующий этап: 9.6, priority Polaris; ticket_type и conditional urgency Endava. Два комплекта моделей (2 + 3 задачи) пока не финализированы.

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

Учебный проект НИ ТГУ в рамках IT-практикума «Разработка интеллектуального программного продукта».

| Сведения о проекте | |
|---|---|
| Ответственный | Ягджиоглу Умут (UMUT YAĞCIOĞLU), группа 932301 |
| Формат работы | Индивидуальный проект |
| Преподаватель | Понятова Анастасия Романовна |
| Предметная область | Поддержка SaaS-платформы: технические проблемы, платежи, подписки, безопасность |
| Версия | 0.4; текущий ML-статус обновлён 28.11.2026 |
| Текущая задача | Собрать bundle из двух готовых моделей и завершить сдачу №9 |

## О проекте

Диспетчер службы поддержки вручную читает обращения, определяет направление обработки и приоритет. При большом количестве заявок возможны ошибки маршрутизации и задержки реакции на критические инциденты.

Цель проекта - разработать прототип, который по теме и тексту заявки предлагает маршрут и приоритет, показывает оценку уверенности модели и позволяет оператору подтвердить или изменить рекомендации. Исходный прогноз и окончательное решение сохраняются отдельно. Решение остаётся за оператором.

## Роли и ответственность

Проект выполняется индивидуально. Умут совмещает следующие роли:

| Роль | Ответственность |
|---|---|
| Координатор проекта | Планирование, backlog, сроки, риски и ведение репозитория |
| Аналитик | Паспорт проекта, требования, пользовательские сценарии, критерии приёмки |
| Специалист по данным | Проверка качества, очистка, EDA и разбиение данных |
| ML-инженер | Baseline пяти задач двух профилей, исследования, модели, метрики и анализ ошибок |
| Архитектор и разработчик | Архитектура, API, хранилище, интерфейс и интеграция |
| QA | Тестирование, проверка сценариев, воспроизводимый запуск и подготовка демонстрации |

## Границы первой версии (MVP)

В первую версию входят ввод и просмотр заявки, две рекомендации (маршрут и приоритет), оценка уверенности, ручное исправление, раздельное сохранение прогноза и решения, обработка ошибок. Поиск похожих заявок, детектор дубликатов как функция продукта, автоматическое закрытие заявок и автоматическое переобучение отложены.

## Ход работы

| № | Практикум | Результат / статус |
|---|---|---|
| 1 | Работа с ИИ-инструментами | Подготовлены [упражнения, промпты и тесты](docs/01-ai-tools/README.md), [домашнее задание](docs/01-ai-tools/homework.md) |
| 2 | Инициация проекта | Подготовлены [паспорт](docs/02-initiation/passport.md), [backlog](docs/02-initiation/backlog.md), [риски](docs/02-initiation/risks.md), [поля заявки](docs/02-initiation/ticket-fields.md); отдельно - [тренировочный кейс «Вектор»](docs/02-initiation/vector.md) |
| 3 | Анализ требований | Подготовлены [реестр требований](docs/03-requirements/requirements.md) и [сценарии](docs/03-requirements/scenarios.md) |
| 4 | Формализация ИИ-задачи | Подготовлены [постановка задачи, метрики и план эксперимента](docs/04-ml-task/README.md) |
| 5 | Контроль качества данных | Выполнено: [паспорт данных](docs/05-data-quality/data-card.md), [отчёт](docs/05-data-quality/quality-report.md), [дефекты](docs/05-data-quality/defects.md), [план очистки](docs/05-data-quality/cleaning-plan.md) |
| 6 | Разведочный анализ данных | Выполнено: [EDA](docs/06-eda/README.md), [5 графиков и выводы](docs/06-eda/findings.md), [разбиение](docs/06-eda/split-plan.md) |
| 7 | Архитектура | Dual-profile target принят: [7R](docs/07-architecture/dual-profile-addendum.md) |
| 8 | API, хранилище и интерфейс | 8R.8 локально проверен: [итог](docs/08-api-storage-ui/dual-profile/closure-8R8.md) |
| 9 | Первый ML-прототип | Baseline и исследования выполнены; [две Polaris модели сохранены](docs/09-ml-prototype/polaris-artifact-results-20261128.md). Bundle и formal validation reload открыты |
| 10 | Интеграция | Запланировано: рабочий вертикальный прототип |
| 11 | Git, ревью и сборка | Source checkpoint подготовлен; проверка чистой сборки и ревью остаются открытыми |
| 12 | Тестирование | Запланировано: тест-кейсы и реестр дефектов |
| 13 | Проверка качества модели | Запланировано: финальная оценка на отложенной выборке |
| 14 | Развёртывание | Запланировано: демонстрационная версия |
| 15 | Документация | Запланировано: техническая и пользовательская документация |
| 16 | Генеральная репетиция | Запланировано: проверка готовности к защите |

Статусы отражают готовность артефактов и локальных проверок, не приёмку преподавателем. ML baseline двух профилей выполнен, две full-train модели Polaris сохранены. Итоговый bundle, приёмка Endava и рабочее приложение ещё не готовы.

<!-- POLARIS-08-9:BEGIN -->
## Архитектура системы и контракты

![Dual-profile target](docs/08-api-storage-ui/dual-profile/assets/01-system.svg)

Целевая архитектура: гибридный модульный монолит Core и отдельный ML-сервис. Решения согласованы на этапе проектирования; реализация и проверка работающей системы предстоят.

| Компонент | Решение |
|---|---|
| Core | FastAPI, Hexagonal Architecture + Vertical Slice, Unit of Work |
| Frontend | React, TypeScript, Feature-Sliced Design, XState, TanStack Query |
| Хранилище | PostgreSQL, Transactional CQRS, append-only history, revision CAS |
| ML | Два графа: Polaris department/priority и Endava category/type/conditional urgency; отдельные immutable bundles |
| Надёжность | Transactional idempotency, bounded deadlines, durable reconciliation |
| Интерфейс | Navy & Gold, Muted Amethyst, светлая и тёмная темы |

- [Практикум №7 - архитектура](docs/07-architecture/) и [поправки 8.8 к решениям №7](docs/07-architecture/contract-review-addendum.md).
- [Практикум №8 - API, хранилище и интерфейс](docs/08-api-storage-ui/README.md).
- [Реестр 81 ADR](docs/08-api-storage-ui/adr-index.md), [23 поправки](docs/08-api-storage-ui/review/corrections.md), [25 fitness functions](docs/08-api-storage-ui/review/fitness-functions.md).
- [Public v1](contracts/public-api.openapi.yaml), [Internal v1](contracts/internal-ml.openapi.yaml), [Public v2](contracts/public-api-v2.openapi.yaml), [Internal v2](contracts/internal-ml-v2.openapi.yaml), [taxonomy](contracts/taxonomy.json), [валидация](contracts/validation-policy.json), [каталог ошибок](contracts/errors.json).
- [Legacy DDL](docs/08-api-storage-ui/database/schema.sql), [целевой DDL v2](docs/08-api-storage-ui/dual-profile/database/schema-v2.sql), [42 legacy SVG](docs/08-api-storage-ui/svg-index.md), [8 dual-profile SVG](docs/08-api-storage-ui/dual-profile/assets/README.md), [макет рабочего места](docs/08-api-storage-ui/prototypes/operator-workspace/README.md).
- [Проверки пакета](docs/08-api-storage-ui/review/package-verification.md), [открытые задачи](docs/08-api-storage-ui/review/open-items.md).

Оператор может изменить рекомендации своего профиля: department/priority или category/type/conditional urgency. Исходный прогноз и решение сохраняются отдельно; ручное решение возможно без прогноза. Прототип интерфейса моделирует сценарии локально, без реального API и БД. Исходные ADR №7 сохраняются, 68 карточек №8 являются краткими реконструкциями. Пример train, лимиты и исторические SHA-256 подтверждены; независимая оценка остаётся открытой.
- [Итоговая проверка 8.10](docs/08-api-storage-ui/review/closure-8.10.md) - исправления контрактов, автоматические тесты и открытые проверки.
- [8.10.1 - Final Data Contract Integration](docs/08-api-storage-ui/review/closure-8.10.1.md).
<!-- POLARIS-08-9:END -->

## Ближайшие задачи

| Задача | Ответственный (роль) | Приоритет | Критерий готовности |
|---|---|---|---|
| P9-03 - Controlled Optimization | Умут / ML | Высокий | Исследования до D02D выполнены; Endava targets остаются открытыми |
| P9-04 - Упаковка моделей | Умут / ML | Высокий | Собрать bundle из готовых Polaris joblib и metadata без нового обучения |
| P9-RSS - Контроль ресурсов | Умут / разработка | Высокий | Проверять actual worker PID/process tree и корректное завершение процессов |
| P9-SCORE - SVC/API | Умут / разработка | Высокий | Согласовать nullable confidence и score semantics |
| P9-G - Проверка качества | Умут / ML | Высокий | Отдельно согласовать nested/freeze/validation; reserve 24 сохранить |
| P10-01 - Интеграция | Умут / разработка | Высокий | Рабочий сценарий Core, ML, PostgreSQL и React |

Полный список задач и правила ведения работы: [Backlog](docs/02-initiation/backlog.md).

## Данные

Выбран открытый [Polaris Support Tickets V2](https://huggingface.co/datasets/VladislavMarinovich/polaris-support-tickets-v2) (23 994 записи по карточке источника, CC BY-SA 4.0). Это синтетические обращения на английском языке, а не реальные обращения клиентов. `routing` используется как направление обработки (`department`), включая маршрут `kb_autoresolve` без автоматического закрытия заявки. Модели получают только `subject` и `text`; целевые переменные - `department` и `priority`. Четыре уровня приоритета: низкий, стандартный, высокий, критический.

Проверено 23 994 строки: 1 841 повторный body исключён при совпадении обеих меток, осталось 22 153 пригодные записи. Train: 16 153, validation: 4 000, test: 2 000 (112 critical). Финальный test зарезервирован до № 13. Проверены ID, нормализованные тексты и группы событий: пересечений нет. Инструкция скачивания, схема полей и лицензия: [data/README.md](data/README.md).

## Критерии приёмки

- Macro F1 ≥ 0,72; recall критических заявок ≥ 0,80; Weighted F1 также рассчитывается. Предлагается проверять Macro F1 отдельно для каждой модели, до уточнения у преподавателя.
- Ответ API на одну заявку - не более 2 секунд; некорректный ввод обрабатывается.
- Оператор может исправить маршрут и приоритет; прогноз и итоговое решение сохраняются отдельно.
- Запуск воспроизводим, конфигурация отделена от кода, основной сценарий проходит проверку.

Это целевые требования, а не достигнутые показатели.

## Проверка текущего кода

Актуальная среда ML: Python 3.15.2, зависимости зафиксированы. См. [локальную проверку 9.6](docs/09-ml-prototype/verification-9.6.md). Tests, preflight, audits и training запускает Умут. Validation закрыта до отдельного разрешения после freeze, final до №13. Для development не запускать повторную подготовку полного набора или неконтролируемый полный pytest. Тест reconstruction исключён из защищённого прогона.

Историческая инструкция №1-6 (не выполнять в текущем development):

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m scripts.compare_prompts
```

На этом историческом этапе тесты проверяли упражнения №1 и обработку данных №5-6. Сейчас validation ML измерена, HTTP runtime не проверен.

Исторически для воспроизведения №5-6 требовалось поместить исходный CSV в `data/polaris_tickets_v2.csv` (см. [инструкцию](data/README.md)), затем:

```powershell
python -m pip install -r requirements-data.txt -r requirements-dev.txt
python -m scripts.prepare_data
python -m pytest -q
```

[Notebook №5](notebooks/05_data_quality.ipynb) и [Notebook №6](notebooks/06_eda.ipynb) содержат исполненные результаты. Проверено на Python 3.15 в изолированном окружении .venv. Версии зависимостей зафиксированы в requirements-data.txt и requirements-lock.txt. Файлы данных не добавляются в Git.

## Дополнительные материалы

- [Соответствие заданий слайдам](docs/traceability.md)
- [Проверка текущих артефактов](docs/verification.md)

Исходные данные, секреты, локальное окружение и файлы моделей не публикуются в репозитории.

<!-- POLARIS-08-10-1:BEGIN -->
## Уточнение 8.10.1

[Итоговый data contract](docs/08-api-storage-ui/review/closure-8.10.1.md): subject 128, text 2048 Unicode code points, body 32768 bytes; пример из train TCK-000054, прогноз имитирован. Локальный результат до патча: 75 tests + 17 subtests; последующие проверки - в итоговом отчёте 8.10.2.
<!-- POLARIS-08-10-1:END -->

<!-- POLARIS-08-10-2-links:BEGIN -->
## Дополнительная проверка практикума №8

Итог: исторические SHA-256 train/validation совпали с метаданными commit `83ed27e0e541dc9db507c82d517fffcbba3ca981`; PostgreSQL 17.9 DDL + smoke прошли (exit code 0). Holdout не читался. Независимый peer review и недоступные оригиналы ADR остаются открытыми.

[Итоговый контроль](docs/08-api-storage-ui/review/final-review-8.10.2.md) · [Локальные доказательства](docs/08-api-storage-ui/review/local-evidence-8.10.2.json) · [Обоснования ADR](docs/08-api-storage-ui/review/adr-rationale-8.10.2.md) · [Форма независимого рецензента](docs/08-api-storage-ui/review/peer-review-form.md).
<!-- POLARIS-08-10-2-links:END -->

<!-- 96-closure-start -->

## Статус этапа 9.6.IMP

Базовые эксперименты и локальная проверка завершены: 15 методов для пяти задач, 5 conditional chains, 14 joint evaluations. Далее выполнены train-only исследования 9.7 и два full-train fit Polaris.

[Результаты и ограничения](docs/09-ml-prototype/verification-9.6.md). Две выбранные Polaris модели сохранены; итоговые bundles, formal validation reload, runtime и финальная оценка остаются открытыми.

<!-- 96-closure-end -->
