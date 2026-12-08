# №10. Интеграция в приложение Polaris

Используется собственная архитектура №8: Core FastAPI, отдельный ML-процесс,
PostgreSQL и React/TypeScript с XState и TanStack Query. Архив занятия служит примером;
отдельный SQLite starter не используется.

Подготовлен сквозной срез V2: заявка, сохранённый прогноз, отдельное решение оператора,
повтор команды с тем же ключом, контроль ревизии и восстановление после отказа модели.
Endava доступна только для ручной обработки. Прежние модели, labels/splits и цели не меняются.

## 1. Зависимости и проверки кода

Из корня repository, в существующей среде №9:

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $polarisPython = (Resolve-Path .\.venv\Scripts\python.exe).Path
    & $polarisPython -B -m pip install -r requirements-integration.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
    & $polarisPython -B -m unittest discover -s tests -p test_praktikum10.py -v
    if ($LASTEXITCODE -ne 0) { throw 'Tests failed; stopped.' }
    Push-Location frontend
    try {
        npm.cmd ci
        if ($LASTEXITCODE -ne 0) { throw 'Frontend installation failed.' }
        npm.cmd run build
        if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed.' }
    } finally { Pop-Location }
}
```

При ненулевом exit code остановитесь. ML-версии ограничены requirements-lock.txt.
Frontend lock сохранён; для повторной установки используйте npm.cmd ci.
Пользователь выполнил 32 synthetic tests: OK за 2.172s. Web-версии закреплены
по рабочей среде 01.12; новая UI-сборка прошла, 77 modules / 612ms.

## 2. Отдельная БД и готовые модели

Нужна пустая PostgreSQL-БД, например polaris_praktikum10. Не используйте рабочую БД.
Настройте POLARIS_DATABASE_URL либо PGUSER, PGPASSWORD, PGDATABASE, PGHOST и PGPORT.
Пароль вводится локально; settings.json остаётся вне Git.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $polarisPython = (Resolve-Path .\.venv\Scripts\python.exe).Path
    foreach ($action in @('configure', 'init-db', 'accounts-init', 'models-prepare', 'check')) {
        & $polarisPython -B scripts/project.py integration $action
        if ($LASTEXITCODE -ne 0) { throw "Integration $action failed; stopped." }
    }
}
```

Init-db применяет существующую schema-v2.sql только к пустой БД и добавляет технические
таблицы сессий и версии схемы. Непустая чужая БД не меняется; автоматической миграции нет.
Configure сохраняет локальные настройки. Accounts-init добавляет парольный вход и три
аккаунта: operator, manager и customer. У каждого свой случайный пароль и UUID. Данные входа
записываются только в artifacts/praktikum10/access/accounts.json; не включайте этот
файл в Git или комплект доказательств. Повтор команды не сбрасывает пароли.
При обновлении установки с двумя аккаунтами customer добавляется отдельно,
прежние operator/manager UUID и пароли сохраняются.
Перед первой миграцией остановите Core через Ctrl+C. Исходные заявки, прогнозы,
решения и авторы не меняются; прежние автоматические сессии отзываются.

Models-prepare копирует собственный frozen Polaris bundle в artifacts/praktikum10/models,
проверяет F0/model/source fingerprints, классы и environment до joblib.load.
Обучения, calibration и доступа к исходным CSV нет. Исходный bundle не меняется.
При недоступности модели Core сохраняет заявки и ручные решения.

<a id="clean-runtime"></a>
### База и модели для чистой копии

Из корня новой копии после [установки зависимостей](../../README.md#чистая-установка-polaris-на-windows)
выполните команды в новом PowerShell. Укажите путь к уже подготовленной папке
`artifacts/praktikum10/models` из исходного проекта. Копируйте её целиком, с манифестом,
freeze receipt и runtime. Пользователь PostgreSQL должен иметь право `CREATEDB`.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $polarisPython = (Resolve-Path -LiteralPath '.\.venv\Scripts\python.exe').Path
    $polarisArtifactDir = Join-Path (Get-Location).Path 'artifacts/praktikum10'
    if (Test-Path -LiteralPath $polarisArtifactDir) { throw 'Use a fresh copy without artifacts/praktikum10.' }
    $polarisModelSource = Read-Host 'Full path to the prepared artifacts/praktikum10/models folder'
    $polarisModelSource = (Resolve-Path -LiteralPath $polarisModelSource).Path
    if (-not (Test-Path -LiteralPath (Join-Path $polarisModelSource 'freeze.json') -PathType Leaf)) {
        throw 'Select the prepared model package with freeze.json.'
    }

    $polarisCreatedb = 'C:\Program Files\PostgreSQL\17\bin\createdb.exe'
    if (-not (Test-Path -LiteralPath $polarisCreatedb)) {
        $polarisCreatedb = (Get-Command createdb.exe -ErrorAction Stop).Source
    }
    if ($env:POLARIS_DATABASE_URL) { throw 'Remove POLARIS_DATABASE_URL from this terminal before clean setup.' }
    $env:PGHOST = '127.0.0.1'
    $env:PGPORT = '5432'
    $env:PGUSER = 'postgres'
    $env:PGDATABASE = 'polaris_p11_demo_' + [guid]::NewGuid().ToString('N').Substring(0, 8)
    $polarisPgPassword = Read-Host 'Local PostgreSQL password' -AsSecureString
    $env:PGPASSWORD = [System.Net.NetworkCredential]::new('', $polarisPgPassword).Password
    try {
        & $polarisCreatedb -w -T template0 -E UTF8 $env:PGDATABASE
        if ($LASTEXITCODE -ne 0) { throw 'Creation of the demo database failed.' }
        New-Item -ItemType Directory -Path $polarisArtifactDir | Out-Null
        Copy-Item -LiteralPath $polarisModelSource -Destination (Join-Path $polarisArtifactDir 'models') -Recurse
        foreach ($action in @('configure', 'init-db', 'accounts-init', 'models-prepare', 'check')) {
            & $polarisPython -B scripts/project.py integration $action
            if ($LASTEXITCODE -ne 0) { throw "Integration $action failed." }
        }
    } finally {
        Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
    }
}
```

После `P10_CHECK_OK_NO_FIT` запустите сервисы по командам ниже. Для входа используйте
учётные данные из нового локального `artifacts/praktikum10/access/accounts.json`.

## 3. Два терминала

В первом терминале из корня проекта:

```powershell
.\.venv\Scripts\python.exe -B -m uvicorn services.ml:app --host 127.0.0.1 --port 8001
```

Во втором:

```powershell
.\.venv\Scripts\python.exe -B -m uvicorn services.core:app --host 127.0.0.1 --port 8000
```

Откройте http://127.0.0.1:8000/ и войдите как operator; API: http://127.0.0.1:8000/docs.
Создайте англоязычную заявку, запросите прогноз, явно примените или исправьте его
и сохраните решение. Повторно откройте карточку. Priority SVC confidence=null
показывается как «Оценка недоступна», а не 0% или ошибка прогнозирования.

## 4. Нормальный и ручной маршрут

В третьем терминале:

```powershell
.\.venv\Scripts\python.exe -B scripts/project.py integration smoke
```

Smoke создаёт новые runtime-заявки на уже опубликованном обезличенном примере
из контракта №8. Сверяет API с прямым predict в отдельном процессе, повторы команд,
CAS, неизменность прогноза, 503 и ручное решение, восстановление и границы профилей.
Флаг отказа ставится и снимается самим smoke; существующий флаг не перезаписывается.
Отчёт с ожидаемыми проверками и фактическими результатами сохраняется локально.
Это проверка интеграции, не accuracy или новая приёмка моделей.

Для отдельной ручной демонстрации доступны integration offline-on / offline-off.
В UI нужен просмотр вторым участником по этой инструкции; такой review ещё не подтверждён.

## 5. Сверка ID и комплект доказательств

При работающих сервисах подставьте UUID существующей Polaris-заявки с прогнозом:

```powershell
.\.venv\Scripts\python.exe -B scripts/project.py integration compare --ticket YOUR_UUID
```

Команда читает сохранённые subject/text через GET и вызывает те же frozen модели
в отдельном процессе. Ожидаются две строки «совпало» и P10_COMPARE_OK_NO_FIT.
Вход, версия, классы и LR score сверяются; SVC confidence остаётся null.
Compare выполняет POST только для входа. Бизнес-записей через POST/PUT нет;
отсутствующий прогноз автоматически не запрашивается. Smoke/compare используют
локальные учётные данные operator и не записывают пароль в отчёт.

Затем выполните расширенный маршрут и экспорт. При ошибке блок останавливается:

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $polarisPython = (Resolve-Path .\.venv\Scripts\python.exe).Path
    foreach ($action in @('offline-off', 'smoke', 'submission')) {
        & $polarisPython -B scripts/project.py integration $action
        if ($LASTEXITCODE -ne 0) { throw "Integration $action failed; stopped." }
    }
}
```

Пользователь выполнил 38 API/DB checks: passed. Проверены 201/200, пустой text ->422, неизвестный UUID ->404,
неизвестный priority ->422 с сохранением прежнего решения, 503/ручной маршрут,
полная неизменность решения после восстановления и API/direct parity.
Новые результаты сохраняются отдельно; прежний успешный отчёт 27 checks остаётся историческим.
Submission принимает только новый успешный отчёт с совпадающими SHA исходников.
Он создаёт локальный ZIP: summary.html, JSON состояний двух заявок, README.txt и manifest.json.
Код берётся из repository; модели, datasets и settings.json в ZIP доказательств не входят.

Для browser review откройте тот же ID после F5: исходный прогноз и выбранный приоритет
должны различаться, сохранённые значения видны в блоке «Сохранено на сервере».
Повторите ручной маршрут при offline-on, затем offline-off и F5; поздний прогноз
не должен менять решение, его оператора, время или ревизию. Другой участник повторяет
обычный и ручной маршруты по инструкции; пока этого не было, review остаётся not_run.

## Соответствие слайдам 1–38

| Слайды | Реализация / контроль |
|---|---|
| 1–7 | Свой стек №8, среда №9, собственные frozen модели, Core/ML и /docs |
| 8–11, 34–35 | POST/GET заявки, сохранённый прогноз, compare по существующему UUID |
| 12–13 | Оценка модели не гарантирует правильность отдельной заявки; оператор проверяет текст и выбирает назначение. Числа 0.51/0.49 на слайде иллюстративные |
| 14–17 | Отдельное решение, no-op с прежним временем, 422 без потери решения, кнопки, F5 |
| 18–19 | 503, сохранённый текст, ручное решение, прогноз после восстановления и сравнение всех полей решения |
| 20–21 | Повтор другим участником и комплект доказательств; автоматический экспорт не заменяет этот review |
| 22–33 | Справочные функции реализованы в Core/ML, PostgreSQL и React |
| 36–37 | Запасные demo-модели не нужны при наличии собственных №9; новых fit нет |
| 38 | UI показывает HTTP status, error code и поля; CLI печатает ошибку без автоматического повтора |

В V2 вместо /options используется capabilities; scores передаются отдельными confidence
полями, имя автора заменено session operator_id. Первый PUT возвращает 201, no-op 200.
Повтор того же Idempotency-Key возвращает прежний receipt; новый ключ создаёт новую
операцию прогноза. Это отличается от cache-first примера занятия. Для просмотра старого
прогноза используется GET; существующие predictions и основание решения не перезаписываются.

| Если возникла ошибка (слайд 38) | Проверка |
|---|---|
| ModuleNotFoundError | Интерпретатор .venv, зависимости requirements-integration.txt |
| Bundle/metadata fingerprint mismatch | Путь artifacts/praktikum10/models и полный вывод ошибки; исходные артефакты не заменять автоматически |
| Порт 8000/8001 занят | Остановить собственный прежний сервер через Ctrl+C |
| 404 / 422 | UUID и профиль; затем error code и поля ответа. После 422 прочитать прежнее решение через GET |
| 503 | Готовность ML, offline.flag и журнал ML; ручное решение доступно при работающих Core/БД |
| Кнопки или старая разметка | npm.cmd run build, F5 и сообщение на экране; HTTP /docs проверяется отдельно |

## Границы этапа

22 synthetic tests и UI build пройдены пользователем. CSS types исправлены;
сборка: 77 modules, 216ms, с предупреждениями MODULE_LEVEL_DIRECTIVE.
Configure, init-db, models-prepare и check выполнены пользователем: все четыре
P10 marker OK; model loading0/new fits0 на этапе подготовки. Пользователь показал UI
с прогнозом и первым сохранённым решением. Локальный API/DB smoke завершён: passed,
27 checks, new fits0. Он подтвердил повтор решения с прежним временем, API/direct parity,
отказ ML и ручную обработку. Пользователь сообщил, что исходный прогноз после повторного
открытия сохранился. 02.12 пользователь выполнил 32 tests/build/compare и 38 API checks:
все успешны. ZIP доказательств из 4 файлов создан; SHA a911171e…77cce4e,
manifest и 28 source fingerprints совпали при статической сверке без повторного execution.
Ручной UI recovery подтверждён сообщением и скриншотом пользователя: поздняя рекомендация
не заменила сохранённое ручное решение, ревизию, оператора, время и основание.
Обычный UI-маршрут с отличающимся сохранённым приоритетом после F5 подтверждён
пользователем. Независимый повтор другим участником остаётся открытым.
Скриншот UI и заметка о проверке сохранены отдельно локально; прежний ZIP не переписан.
Лимит 2 секунды не подтверждён; smoke записывает время запросов без заявления нагрузочной готовности.
Вход и dashboard дополнены после этих проверок; прежний ZIP остаётся историческим.
Deployment, production hardening и legacy V1 business routes остаются открытыми.
V1 session/bootstrap/logout и V2 реализуются без изменения исходных API/DDL контрактов.

## Вход и роли, 02.12

Интерфейс приведён к Navy & Gold с Muted Amethyst для рекомендаций, светлой и тёмной
темами. После входа доступны обзор и очередь, руководителю также доступна команда.

| Возможность | operator | manager | customer |
|---|---|---|---|
| Просмотр заявок и сохранённых решений | Да | Да | Свои заявки, без внутренних решений |
| Создание заявки | Да | Нет | Только от своего имени |
| Запрос прогноза | Да | Нет | Нет |
| Сохранение и исправление решения | Да | Да, под собственным UUID | Нет |
| Список сотрудников и вклад команды | Нет | Да | Нет |

Сводка использует текущие решения выбранного профиля и поток за 7 дней UTC.
«Мои решения» считает текущие решения аккаунта; чужая последующая ревизия меняет
этот счётчик. Это не назначенные задачи, SLA, онлайн-присутствие или accuracy модели.
Старые авторы отображаются как исторические операторы, без присвоения новым аккаунтам.

Argon2id хранится в БД, cookie сессии HttpOnly/SameSite=Strict, вход защищён подписанным
CSRF challenge и ограничением попыток. Выход отзывает сессию; отключённый аккаунт или
изменённая auth_version больше не проходят проверку. Приложение не записывает пароли
в browser storage или query cache.
HTTP cookie без Secure допускается только для текущего loopback-режима. Публикация
на поддомене потребует отдельной HTTPS-конфигурации и проверки защиты.

Для существующей установки: остановите Core, выполните accounts-init, затем запустите
Core заново. Выполните три группы synthetic tests и UI build:

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $polarisPython = (Resolve-Path .\.venv\Scripts\python.exe).Path
    foreach ($pattern in @('test_praktikum10.py', 'test_access.py', 'test_customer_portal.py')) {
        & $polarisPython -B -m unittest discover -s tests -p $pattern -v
        if ($LASTEXITCODE -ne 0) { throw 'Synthetic tests failed; stopped.' }
    }
    Push-Location frontend
    try {
        npm.cmd run build
        if ($LASTEXITCODE -ne 0) { throw 'Frontend build failed; stopped.' }
    } finally { Pop-Location }
    & $polarisPython -B scripts/project.py integration accounts-init
    if ($LASTEXITCODE -ne 0) { throw 'Account setup failed; stopped.' }
}
```

При работающем Core выполните integration access-smoke. Это проверка входа, выхода,
защиты анонимного доступа и различий ролей, без inference и новых бизнес-записей.
Для полной регрессии после входа повторите integration smoke; он создаст новые
runtime-примеры и выполнит inference готовых моделей. Прежние evidence не заменяются.
Вручную: operator сохраняет решение, manager меняет его, после F5 видны новый автор
и ревизия; operator не получает раздел команды. Статическая проверка Python/TypeScript
выполнена; запуск этих tests/build/HTTP и визуальный review новой версии ожидаются.

429 completed fits; nested not_run, reserve 24; Endava/overall acceptance_not_met.
Validation и final не открываются. Итоговые 2 000 Polaris записей остаются для №13.

Технические ссылки: [FastAPI lifespan](https://fastapi.tiangolo.com/advanced/events/),
[Psycopg transactions](https://www.psycopg.org/psycopg3/docs/basic/transactions.html),
[XState v5](https://stately.ai/docs/xstate/v5/quick-start), [TanStack Query](https://tanstack.com/query/latest/docs/framework/react/quick-start).

## Клиентский канал

Customer входит в отдельный кабинет, создаёт заявку и видит только свои обращения.
Поля subject/text сохраняются без преобразований в общей очереди Polaris. Владелец
и источник customer_portal определяются сервером и записываются в одной транзакции
с заявкой и receipt. В старых данных новые владельцы не назначаются.

| Маршрут | Назначение |
|---|---|
| POST /api/v2/customer/tickets | Создание с CSRF, epoch и Idempotency-Key |
| GET /api/v2/customer/tickets | Только собственные обращения, keyset pagination |
| GET /api/v2/customer/tickets/{id} | Чужая или внутренняя заявка возвращает 404 |
| GET /api/v2/customer/commands/{key} | Сверка только своих клиентских команд |
| GET /api/v2/workspaces/{profile}/tickets/{id}/intake | Источник и клиент, только для сотрудников |

У customer нет доступа к staff API, статистике команды, прогнозам и редактированию
решений. Поля owner/profile/priority/status во входном JSON не принимаются.
Начальный статус «Получено поддержкой», после сохранённого решения «Маршрут определён».
Закрытие проблемы этим не подтверждается. ML автоматически при отправке не вызывается.
Первая страница очереди и статус клиента обновляются каждые 15 секунд в открытой
вкладке; доступна и ручная кнопка. Поля решения оператора polling не перезаписывает.
Лимит: 15 новых отправок за 15 минут на аккаунт; повтор прежнего ключа не создаёт дубль.

После tests/build/accounts-init и запуска Core выполните:

```powershell
.\.venv\Scripts\python.exe -B scripts/project.py integration customer-smoke
```

Команда проверяет изоляцию клиента и персонала, idempotency и приём в общую очередь.
Создаёт два новых runtime-примера, без inference/fit и исходных CSV. Ожидается
P10_CUSTOMER_SMOKE_OK_NO_FIT. HTTP/DB checks и visual review выполняет пользователь;
их успешность пока не подтверждена. Для ручной проверки откройте customer в отдельном
профиле браузера: отправьте заявку, обработайте её как operator, обновите статус клиента.
Текущий запуск остаётся на 127.0.0.1; публичный HTTPS-доступ является отдельным этапом.
