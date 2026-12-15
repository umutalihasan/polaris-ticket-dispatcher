# Интеллектуальный диспетчер заявок

Учебный проект НИ ТГУ: рекомендации по маршруту и приоритету обращения в поддержку.
Проект выполняется индивидуально в рамках IT-практикума «Разработка интеллектуального программного продукта».

| Сведения | |
|---|---|
| Ответственный | Ягджиоглу Умут (UMUT YAĞCIOĞLU), группа 932301 |
| Преподаватель | Понятова Анастасия Романовна |
| Предметная область | Поддержка SaaS-платформы: технические проблемы, платежи, подписки, безопасность |
| Версия | 0.4; состояние на 02.12.2026 |

## Текущий статус

**№9: локальный комплект Polaris к сдаче готов.** Сохранены Department Logistic Regression
и Priority LinearSVC, проверены загрузка и повторное сохранение, собраны notebook, HTML и ZIP.
На 4 000 синтетических validation обращений Macro F1 равны 0.997230 и 0.998943;
критические обращения: TP214, FN0, FP0.

**№13: Polaris выполнил пороги качества.** На 2 000 синтетических final обращениях
Macro F1 составил 0.994468 для Department и 0.999181 для Priority. Recall critical
составил 112/112. Сверка API и повторное чтение карточки после перезапуска пройдены.
[Протокол №13](docs/verification.md#p13).

Исследование Endava завершено. Выбраны Category A02, Type LinearSVC и Urgency A06:
Macro F1 0.652255 / 0.991122 / 0.525148; Oracle/E2E U0 recall 0.789923 / 0.779675.
Цели 0.72/0.80 не достигнуты, Endava и общая приёмка двух профилей остаются
`acceptance_not_met`. В проекте накоплено 429 fit, включая контрольные и fold-обучения;
это не число разных финальных моделей. Nested не выполнена, резерв 24 сохранён.

**№10: локальная интеграция проверена.** [Приложение](docs/10-integration/README.md):
Добавлены парольный вход, роли оператора/руководителя, dashboard и кабинет клиента;
проверки новой версии и создание аккаунтов выполняются по инструкции №10.
Core, отдельный ML-сервис, PostgreSQL и React. Используются готовые модели №9;
Пройдены 32 tests, UI build, сверка по ID и 38 API/DB checks; ZIP доказательств создан.
Пользователь подтвердил обычный и ручной UI-маршруты. Независимый повтор открыт.
У старого Polaris F0 run не подтверждено ограничение памяти
из-за ошибки мониторинга; завершённые обучения не повторяются.

[Результаты и выбор моделей](docs/ml.md#endava-final-selection) · [Notebook №9](notebooks/09_7_optimization.ipynb)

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
| 7 | Архитектура | Dual-profile target принят: [7R](docs/07-architecture/README.md) |
| 8 | API, хранилище и интерфейс | [Материалы №8](docs/08-api-storage-ui/README.md); 8R.8 локально проверен: [итог](docs/verification.md#history) |
| 9 | Первый ML-прототип | Polaris: модели, проверки и материалы к сдаче готовы. Endava research завершён, цели не достигнуты. [Результаты](docs/ml.md#endava-final-results) |
| 10 | Интеграция | [Приложение и доказательства](docs/10-integration/README.md): 32 tests и 38 checks OK; login/dashboard подготовлены, их runtime review ожидается |
| 11 | Git, ревью и сборка | [CI прошёл, в чистом клоне пройдены 38 проверок](docs/verification.md#p11-handoff). Независимое ревью ожидается |
| 12 | Тестирование | [Пять проверок пройдены](docs/verification.md#p12). Максимальное время ответа 0,525 с. Работа выполнена индивидуально |
| 13 | Проверка качества модели и развёртывание | [Polaris](docs/verification.md#p13) выполнил пороги. У [Endava](docs/verification.md#p13-endava) порог прошёл Type. Развёртывание и перезапуск проверены для обоих профилей |
| 14 | Развёртывание | Запланировано: демонстрационная версия |
| 15 | Документация | Запланировано: техническая и пользовательская документация |
| 16 | Генеральная репетиция | Запланировано: проверка готовности к защите |

Статусы показывают готовность материалов и локальных проверок, а не приёмку преподавателем.
Локальный прототип проверен; независимая рецензия и полный пользовательский прогон ещё открыты.

## Архитектура и контракты

Core хранит заявки, прогнозы и решения оператора. Отдельный ML-сервис обслуживает
два профиля: Polaris и Endava. При отказе ML возможна ручная обработка, если Core и БД доступны.

![Архитектура двух профилей](docs/08-api-storage-ui/dual-profile/assets/01-system.svg)

| Компонент | Решение |
|---|---|
| Core | FastAPI, Hexagonal Architecture + Vertical Slice, Unit of Work |
| Интерфейс | React, TypeScript, Feature-Sliced Design, XState, TanStack Query |
| Хранилище | PostgreSQL, Transactional CQRS, история изменений и контроль ревизий |
| ML | Отдельные графы и versioned bundles для Polaris и Endava |
| Надёжность | Идемпотентные команды, ограниченные ожидания и восстановление состояния |
| Дизайн | Navy & Gold, Muted Amethyst, светлая и тёмная темы |

[Архитектура и 81 ADR](docs/architecture.md#adr-registry) ·
[API, хранение и UI](docs/08-api-storage-ui/README.md) ·
[Контракты v1/v2](docs/08-api-storage-ui/dual-profile/README.md)

Department LR возвращает некалиброванную probability. Priority SVC возвращает margin;
его API confidence остаётся null. Интерфейс не должен показывать это как 0% или ошибку прогноза.
Оператор может сохранить решение без прогноза; прогноз и итоговое решение хранятся отдельно.

## Данные

Polaris Support Tickets V2 содержит синтетические англоязычные обращения.
Из 23 994 строк после удаления 1 841 согласованного дубликата осталось 22 153:
train 16 153, validation 4 000, final test 2 000. Разбиение зафиксировано.
Вход моделей: только subject и text; routing отображается в department.
Маршрут kb_autoresolve не означает автоматическое закрытие заявки.

Endava исследуется отдельно с исходными native labels. Результаты Polaris
не подтверждают качество на Endava или реальных обращениях.
[Источники, лицензия и правила работы с данными](data/README.md).

## Критерии приёмки

- Macro F1 не ниже 0.72 для каждой задачи; recall критических не ниже 0.80. Weighted F1 также включается в отчёт.
- API отвечает на одну заявку не более чем за 2 секунды и корректно обрабатывает неверный ввод.
- Оператор может исправить рекомендации; исходный прогноз и решение сохраняются раздельно.
- Запуск воспроизводим, версии зафиксированы, основной сценарий проверен.

Это требования к результату. Их выполнение всем продуктом пока не подтверждено.

## Работа с проектом

[Демо для клиента, оператора и руководителя](docs/10-integration/README.md#role-demo)

### Чистая установка Polaris на Windows

Нужны Git, 64-битный CPython **3.15.2**, PostgreSQL 17 и Node.js **24.13.0**.
Готовый ML-пакет проверяет версию Python и платформу при запуске.
Для проверки опубликованного `main` клонируйте репозиторий в новую папку.

```powershell
git clone --branch main https://github.com/umutalihasan/polaris-ticket-dispatcher.git Polaris-clean
if ($LASTEXITCODE -ne 0) { throw 'Clone failed.' }
Set-Location -LiteralPath Polaris-clean
git rev-parse HEAD
git status --short
```

Чтобы повторить прогон №11, возьмите SHA из [протокола](docs/verification.md#p11-handoff)
и выполните `git switch --detach <SHA>` в новом клоне.
Для текущих незакоммиченных правок используйте
[отдельную копию исходников](docs/verification.md#p11-working-copy).

Из корня копии установите зависимости и соберите интерфейс.

```powershell
if (-not (Test-Path -LiteralPath 'tests/test_praktikum11.py' -PathType Leaf)) { throw 'Use the source version containing the P11 tests.' }
if (Test-Path -LiteralPath '.git/info/exclude' -PathType Leaf) {
    Add-Content -LiteralPath '.git/info/exclude' -Value @('/.venv/', '/frontend/node_modules/', '/frontend/dist/', '/artifacts/', '__pycache__/')
}
py -3.15 -c "import platform,struct; assert (platform.system(), platform.machine(), platform.python_implementation(), platform.python_version(), struct.calcsize('P') * 8) == ('Windows','AMD64','CPython','3.15.2',64); print(platform.python_version())"
if ($LASTEXITCODE -ne 0) { throw 'Expected CPython 3.15.2 x64.' }
py -3.15 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Venv creation failed.' }
$polarisPython = (Resolve-Path -LiteralPath '.\.venv\Scripts\python.exe').Path
& $polarisPython -B -m pip install -r requirements-integration.txt
if ($LASTEXITCODE -ne 0) { throw 'Python installation failed.' }
& $polarisPython -B -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Python dependency check failed.' }
npm.cmd --prefix frontend ci
if ($LASTEXITCODE -ne 0) { throw 'Frontend installation failed.' }
npm.cmd --prefix frontend run build
if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
```

1. [Пять тестов №11](docs/verification.md#p11-01) выполняются на временной БД PostgreSQL. Ожидается `Ran 5 tests` и `OK`.
2. [Подготовьте отдельную БД и пакет Polaris](docs/10-integration/README.md#clean-runtime).
   Используется готовый пакет `polaris-p09-0.1.0-prep.2`, передаваемый локально вместе с его метаданными.
3. В двух терминалах из корня копии запустите ML и Core.

```powershell
# Терминал 1
.\.venv\Scripts\python.exe -B -m uvicorn services.ml:app --host 127.0.0.1 --port 8001
# Терминал 2
.\.venv\Scripts\python.exe -B -m uvicorn services.core:app --host 127.0.0.1 --port 8000
```

Для входа под `operator` возьмите пароль из локального `artifacts/praktikum10/access/accounts.json`.
Откройте [интерфейс на 127.0.0.1](http://127.0.0.1:8000/), чтобы адрес совпал с разрешённым в Core. В
[проверке готовности модели](http://127.0.0.1:8001/internal/v2/health/ready/polaris-support-v1)
ожидается `ready: true`. Тема и текст обязательны.
Например, для текста из одних пробелов API возвращает HTTP `422`,
`code: VALIDATION_ERROR` и `errors[0].field: text`. У допустимых строк пробелы по краям сохраняются.

### Другие команды

Текущий интерфейс команд:

```powershell
python -B scripts/project.py --help
```

ML-среда: Python 3.15.2, версии в requirements-lock.txt. Подготовка данных и завершённые
обучения повторно не запускаются. Тесты и ML-проверки выполняются отдельно;
доступ к Endava validation и final test этой инструкцией не разрешается.
Исторические исходники доступны через archive list/check/restore; восстановление не запускает эксперимент.

[Открытые задачи](docs/backlog.md#current-status) ·
[Результаты проверок](docs/verification.md#history) ·
[Соответствие заданиям](docs/traceability.md)

Данные, секреты, модели и локальное окружение в Git не публикуются.
