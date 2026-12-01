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
Прямые frontend-зависимости закреплены; npm создаёт package-lock.json для повторной установки.
Пользователь выполнил 22 синтетических HTTP/contract tests: OK за 1.271s, без реальных
моделей и datasets. Они не заменяют проверку PostgreSQL и UI.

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

## Границы этапа

22 synthetic tests и UI build пройдены пользователем. CSS types исправлены;
сборка: 77 modules, 216ms, с предупреждениями MODULE_LEVEL_DIRECTIVE.
Configure, init-db, models-prepare и check выполнены пользователем: все четыре
P10 marker OK; model loading0/new fits0 на этапе подготовки. Пользователь показал UI
с прогнозом и первым сохранённым решением. Локальный API/DB smoke завершён: passed,
27 checks, new fits0. Он подтвердил повтор решения с прежним временем, API/direct parity,
отказ ML и ручную обработку. Пользователь сообщил, что исходный прогноз после повторного
открытия сохранился. Полный UI review, подтверждение выбранного приоритета и демонстрация открыты.
Отдельная CLI-сверка по существующему ticket ID ещё не реализована; smoke сравнивает свой новый пример.
Лимит 2 секунды не подтверждён; smoke записывает время запросов без заявления нагрузочной готовности.
Production identity adapter, deployment и legacy V1 business routes остаются открытыми.
V1 session/bootstrap/logout и V2 реализуются без изменения исходных API/DDL контрактов.

429 completed fits; nested not_run, reserve 24; Endava/overall acceptance_not_met.
Validation и final не открываются. Итоговые 2 000 Polaris записей остаются для №13.

Технические ссылки: [FastAPI lifespan](https://fastapi.tiangolo.com/advanced/events/),
[Psycopg transactions](https://www.psycopg.org/psycopg3/docs/basic/transactions.html),
[XState v5](https://stately.ai/docs/xstate/v5/quick-start), [TanStack Query](https://tanstack.com/query/latest/docs/framework/react/quick-start).
