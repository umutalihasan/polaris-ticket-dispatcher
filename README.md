# Интеллектуальный диспетчер заявок

Учебный проект НИ ТГУ: рекомендации по маршруту и приоритету обращения в поддержку.
Проект выполняется индивидуально в рамках IT-практикума «Разработка интеллектуального программного продукта».

| Сведения | |
|---|---|
| Ответственный | Ягджиоглу Умут (UMUT YAĞCIOĞLU), группа 932301 |
| Преподаватель | Понятова Анастасия Романовна |
| Предметная область | Поддержка SaaS-платформы: технические проблемы, платежи, подписки, безопасность |
| Материалы защиты | 15.12.2026 |

## Защита

[Открыть демо](https://umutyagcioglu.com/projeler/risk/demo/) · [Сценарий и протокол репетиции](docs/demo.md)

В демо используйте выданные данные доступа. Клиент отправляет заявку, оператор исправляет приоритет, руководитель проверяет решение. [Инструкция с примером карточки](docs/user.md).

| Материал | Что проверить |
|---|---|
| [Техническая инструкция](docs/tech.md) | Запуск, локальный пакет `polaris-p09-0.1.0-prep.2`, версии и контроль после перезапуска |
| [Испытания №12](docs/verification.md#p12) | [Сборка `04f747e`](https://github.com/umutalihasan/polaris-ticket-dispatcher/tree/04f747ed8f3c10a88026860ba9253f48d09b1255), пять сценариев, [дефекты](docs/verification.md#дефекты-и-передача-результата) и [10 замеров](reports/praktikum14/latency.csv) |
| [Итоговый отчёт и личный вклад](docs/report.md) | [Метрики](reports/praktikum14/metrics.csv) на 2 000 заявок Polaris и 4 850 Endava, [матрица приоритетов](reports/praktikum14/priority_matrix.csv) и [стенд Endava `1fded60`](https://github.com/umutalihasan/polaris-ticket-dispatcher/tree/1fded60a943db8f4708a02dd91d563e37b4d838a) |

## Текущий статус

**Polaris выполнил пороги на синтетической выборке.** Macro F1 для подразделения составил 0,994468, для приоритета 0,999181. Найдены все 112 критических заявок. [Проверка №13](docs/verification.md#p13).

**Endava C прошёл порог только по Type.** На реальных обращениях Macro F1 категории составил 0,661476, типа 0,992374, срочности инцидентов 0,561556. Полнота U0 составила 106/165. Общие критерии двух профилей пока не выполнены. [Проверка Endava](docs/verification.md#p13-endava).

[Исследование №9](docs/ml.md#endava-final-selection) · [Ноутбук](notebooks/09_7_optimization.ipynb) · [Артефакты Polaris](reports/praktikum09-polaris-artifact-summary-20261128.json)

<details>
<summary>Как связаны исследования №9 и итоговая проверка №13</summary>

В №9 на 4 000 заявках разработки Polaris получил Macro F1 0,997230 для отдела и 0,998943 для приоритета. Все 214 критических заявок найдены без ложных тревог. Для №13 использованы те же модели на отдельной выборке.

В исследовании Endava для категории и срочности выбраны R6-A02 и R6-A06. Для демонстрации и проверки №13 использован готовый профиль C с R4-EC04 и R4-EU04. [Состав пакетов и результаты](docs/report.md).

В №9 учтено 429 обучений, включая контрольные запуски и фолды. Вложенная проверка не проводилась, резерв 24 сохранён. Для раннего запуска F0 из-за ошибки мониторинга расход памяти не подтверждён.

</details>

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
| 10 | Интеграция | [Приложение](docs/10-integration/README.md), 32 теста и 38 проверок API и БД. Поддержаны три роли |
| 11 | Git, ревью и сборка | [CI прошёл, в чистом клоне пройдены 38 проверок](docs/verification.md#p11-handoff). Независимое ревью ожидается |
| 12 | Тестирование | [Пять проверок пройдены](docs/verification.md#p12). Максимальное время ответа 0,525 с. Работа выполнена индивидуально |
| 13 | Проверка качества модели и развёртывание | [Polaris](docs/verification.md#p13) выполнил пороги. У [Endava](docs/verification.md#p13-endava) порог прошёл Type. Развёртывание и перезапуск проверены для обоих профилей |
| 14 | Развёртывание | [Демо трёх ролей](docs/10-integration/README.md#role-demo) и [проверка перезапуска](docs/tech.md) |
| 15 | Документация | [Инструкция оператора](docs/user.md), [техническая инструкция](docs/tech.md) и [отчёт](docs/report.md) |
| 16 | Генеральная репетиция | [Сценарий и протокол](docs/demo.md) подготовлены. Ожидается показ заказчику |

Статусы показывают готовность материалов и локальных проверок, а не приёмку преподавателем.
Локальный прототип проверен; независимая рецензия и полный пользовательский прогон ещё открыты.

## Архитектура и контракты

Core хранит заявки, прогнозы Polaris и решения оператора. Отдельный ML-сервис вычисляет прогноз Polaris. В демо доступна [подсказка Endava C](docs/10-integration/README.md#category-type-и-urgency-в-endava). При отказе ML возможна ручная обработка, если Core и БД доступны.

![Архитектура двух профилей](docs/08-api-storage-ui/dual-profile/assets/01-system.svg)

| Компонент | Решение |
|---|---|
| Core | FastAPI, Hexagonal Architecture + Vertical Slice, Unit of Work |
| Интерфейс | React, TypeScript, Feature-Sliced Design, XState, TanStack Query |
| Хранилище | PostgreSQL, Transactional CQRS, история изменений и контроль ревизий |
| ML | Пакет Polaris с версией и отдельный маршрут Endava C в демо |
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
