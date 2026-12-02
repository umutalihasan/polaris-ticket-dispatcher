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
        npm.cmd install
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
    foreach ($action in @('configure', 'init-db', 'models-prepare', 'check')) {
        & $polarisPython -B scripts/project.py integration $action
        if ($LASTEXITCODE -ne 0) { throw "Integration $action failed; stopped." }
    }
}
```

Init-db применяет существующую schema-v2.sql только к пустой БД и добавляет технические
таблицы сессий и версии схемы. Непустая чужая БД не меняется; автоматической миграции нет.
Configure включает явно локальный development identity adapter одного оператора,
без нового login API. Это не production-аутентификация.

Models-prepare копирует собственный frozen Polaris bundle в artifacts/praktikum10/models,
проверяет F0/model/source fingerprints, классы и environment до joblib.load.
Обучения, calibration и доступа к исходным CSV нет. Исходный bundle не меняется.
При недоступности модели Core сохраняет заявки и ручные решения.

## 3. Два терминала

В первом терминале из корня проекта:

```powershell
.\.venv\Scripts\python.exe -B -m uvicorn services.ml:app --host 127.0.0.1 --port 8001
```

Во втором:

```powershell
.\.venv\Scripts\python.exe -B -m uvicorn services.core:app --host 127.0.0.1 --port 8000
```

Откройте http://127.0.0.1:8000/; API: http://127.0.0.1:8000/docs.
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
Сам compare не вызывает POST/PUT и не запрашивает отсутствующий прогноз автоматически.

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
Production identity adapter, deployment и legacy V1 business routes остаются открытыми.
V1 session/bootstrap/logout и V2 реализуются без изменения исходных API/DDL контрактов.

429 completed fits; nested not_run, reserve 24; Endava/overall acceptance_not_met.
Validation и final не открываются. Итоговые 2 000 Polaris записей остаются для №13.

Технические ссылки: [FastAPI lifespan](https://fastapi.tiangolo.com/advanced/events/),
[Psycopg transactions](https://www.psycopg.org/psycopg3/docs/basic/transactions.html),
[XState v5](https://stately.ai/docs/xstate/v5/quick-start), [TanStack Query](https://tanstack.com/query/latest/docs/framework/react/quick-start).
