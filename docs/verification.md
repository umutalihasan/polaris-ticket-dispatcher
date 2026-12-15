<a id="history"></a>
# Проверка артефактов проекта

<a id="p11-01"></a>
## №11. P11-01. Общая проверка темы и текста

**Исполнитель:** Ягджиоглу Умут, группа 932301. **Рецензент:** пока не назначен.
Исходный `HEAD` в `main`: `c0691374e5fd0389e6aa650cc75289539285b3dd`. При постановке задачи
рабочая копия содержала изменения. [Проверенная версия и итог](#p11-handoff).

Правила заданы [контрактом №8](../contracts/public-api-v2.openapi.yaml),
[политикой ввода](../contracts/validation-policy.json) и [FR01, FR02, FR11](requirements.md#requirements).
Существующая функция [`ticket_text`](../services/protocol.py) проверяет оба поля до записи.
В учебном примере пробелы по краям удаляются. По контракту Polaris исходные `subject` и `text`,
включая пробелы по краям, сохраняются и возвращаются без изменений.

| Сценарий | Ожидаемый ответ | Изменение числа заявок | Результат прогона пяти тестов |
|---|---|---:|---|
| Заполненные тема и текст | `POST` возвращает `201` и UUID, `GET` возвращает те же строки | +1 | `201`, 2 → 3, обе строки совпали |
| Непустые строки с пробелами по краям | `201`, `GET` сохраняет пробелы в обоих полях | +1 | `201`, 1 → 2, пробелы сохранены |
| Тема только из пробелов | `422 VALIDATION_ERROR`, в `errors` указано поле `subject` | 0 | `422`, 0 → 0, поле `subject` |
| Текст только из пробелов | `422 VALIDATION_ERROR`, в `errors` указано поле `text` | 0 | `422`, 0 → 0, поле `text` |

Регрессия для слайда 13: после прогноза оператор сохраняет другой допустимый приоритет.
Повторный `GET` той же заявки должен вернуть прежний `latest_prediction` и новое
`current_decision.priority`. Этот сценарий проверялся в [№10](10-integration/README.md#4-нормальный-и-ручной-маршрут).
Для №11 добавлен пятый тест. Предсказание фиксировано (`high`), оператор сохраняет `low`.
Core проводит `POST .../predict` и `PUT .../decision` через обычный API и PostgreSQL.
Новый `GET` сверяет весь исходный прогноз, ссылку решения на него и сохранённый приоритет.
Локальный прогон подтвердил `POST .../predict` → `200`, `PUT .../decision` → `201` и
повторный `GET` → `200`. В карточке сохранены `prediction=high` и `decision=low`.

### Локальный прогон, слайды 7–10 и 13

Из корня проекта используйте существующий `.venv` и локальный PostgreSQL на `127.0.0.1`.
По умолчанию проверка подключается к порту `5432` от имени `postgres`. Настроить другой
локальный порт или пользователя можно через `PGPORT` и `PGUSER`. Нужна роль с правом
`CREATEDB`. Пароль вводится без отображения, если `PGPASSWORD` не задан.

```powershell
& {
    if (Test-Path -LiteralPath '.git') {
        git rev-parse HEAD
        git status --short
    }
    $env:POLARIS_P11_DB_TEST = '1'
    try {
        & .\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_praktikum11.py -v
        if ($LASTEXITCODE -ne 0) { throw 'Praktikum 11 contract checks failed.' }
    } finally {
        Remove-Item Env:POLARIS_P11_DB_TEST -ErrorAction SilentlyContinue
    }
}
```

Модуль [`test_praktikum11.py`](../tests/test_praktikum11.py) создаёт отдельную БД
`polaris_p11_<uuid>` со штатной схемой, входит через API под временным аккаунтом и
измеряет `COUNT(*)` до и после каждого `POST`. При завершении тестов БД удаляется.
Приложение работает внутри `TestClient`. Тест получает фиксированный ответ модели.
Отдельные серверы Core и ML для этого прогона не нужны. Ожидается `Ran 5 tests` и `OK`.

Первый локальный прогон завершился с `Ran 4 tests in 12.610s` и `OK`. При импорте
`TestClient` Starlette выдала предупреждение об устаревшем использовании `httpx`.
После добавления регрессии пользователь получил `Ran 5 tests in 12.757s` и `OK`.
Эти результаты получены в рабочей копии до запуска CI.

### Проверка инструкции, слайд 14

Пользователь проверил зависимости в существующем `.venv`: `pip check` сообщил
`No broken requirements found`. `npm ci` установил 30 пакетов. TypeScript и Vite
собрали интерфейс: 79 модулей, 507 мс. Vite вывел предупреждения `MODULE_LEVEL_DIRECTIVE`
для TanStack Query, Starlette повторила предупреждение об использовании `httpx`.
На PostgreSQL повторно прошли все пять тестов за 48.669 с.

Затем пользователь выполнил прогон в отдельной копии `polaris-p11-clean`. Её `.venv`
использует Python 3.15.2 без пакетов системного окружения. Файлы зависимостей и теста
совпадают с рабочей копией `main`, а `frontend/dist/index.html` присутствует.
На PostgreSQL прошло пять тестов за 8.031 с. Команды `configure`, `init-db`,
`accounts-init`, `models-prepare` и `check` завершились с маркерами `OK_NO_FIT`.
В интерфейсе пользователь получил рекомендацию `Первая линия / база знаний`, приоритет
`Низкий`, версия модели `p097polarisart-20261128T130614Z-6f748ae1`. Оператор сохранил
приоритет `Высокий` с тем же подразделением. После F5 в той же карточке видны
исходная рекомендация `Низкий`, сохранённое решение `Высокий` и ревизия 1.
Чистая установка и ручной маршрут подтверждены для копии текущих исходников.

<a id="p11-working-copy"></a>
### Чистая установка текущей рабочей копии

Этот вариант запускается из корня текущего проекта. В новый каталог TEMP копируются
исходники, контракты и тесты, видимые Git. Затем выполните блок установки из
[README](../README.md#чистая-установка-polaris-на-windows), начиная с создания окружения.
Прогон относится к рабочей копии с правками. Для проверки версии после commit используйте
`git clone` и запишите SHA из клона.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $polarisSource = (Get-Location).Path
    git rev-parse HEAD
    if ($LASTEXITCODE -ne 0) { throw 'Open the root of the source repository.' }
    git status --short
    $polarisFiles = git -c core.quotepath=false ls-files --cached --others --exclude-standard -- README.md requirements-integration.txt requirements-lock.txt configs contracts docs scripts services src tests frontend/index.html frontend/package.json frontend/package-lock.json frontend/tsconfig.json frontend/src
    if ($LASTEXITCODE -ne 0) { throw 'Source inventory failed.' }
    $polarisClean = Join-Path $env:TEMP ('Polaris-clean-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
    New-Item -ItemType Directory -Path $polarisClean | Out-Null
    foreach ($relative in $polarisFiles) {
        $sourceFile = Join-Path $polarisSource $relative
        if (-not (Test-Path -LiteralPath $sourceFile -PathType Leaf)) { throw "Missing source: $relative" }
        $targetFile = Join-Path $polarisClean $relative
        New-Item -ItemType Directory -Path (Split-Path -Parent $targetFile) -Force | Out-Null
        Copy-Item -LiteralPath $sourceFile -Destination $targetFile
    }
    Set-Location -LiteralPath $polarisClean
    Get-Location
}
```

<a id="p11-ci"></a>
### Автоматическая проверка, слайд 15

[Workflow](../.github/workflows/check.yml) запускается при отправке коммита в
`main` или вручную из вкладки Actions. [Windows Server 2025 runner](https://github.com/actions/runner-images/blob/main/images/windows/Windows2025-Readme.md#postgresql)
предоставляет PostgreSQL 17. Действия GitHub выбирают CPython 3.15.2 x64 и Node.js 24.13.0,
как в локальной инструкции.

Workflow печатает SHA проверяемого коммита, устанавливает закреплённые зависимости,
проверяет их через `pip check`, компилирует Python и собирает frontend через
`npm ci` и `npm run build`. Пять тестов работают с отдельным экземпляром PostgreSQL на
loopback. Тестовая база создаётся и удаляется в ходе проверки, ответ модели фиксирован.

[Первый запуск GitHub Actions](https://github.com/umutalihasan/polaris-ticket-dispatcher/actions/runs/48055434712)
на `04f747e` завершился успешно. Сборка интерфейса и все пять тестов PostgreSQL прошли.

<a id="p11-handoff"></a>
### Передача в №12, 08.12.2026

Коммит `04f747ed8f3c10a88026860ba9253f48d09b1255` опубликован напрямую в `main`.
Из чистого Git-клона по [инструкции](../README.md#чистая-установка-polaris-на-windows)
запущено приложение на Windows с Python 3.15.2 и пакетом моделей `polaris-p09-0.1.0-prep.2`.

- `python -B scripts/project.py integration smoke` прошёл 38 проверок. После сохранения
  решения `GET` вернул прогноз `medium` и решение `low`. При отказе ML получен `503`,
  ручное решение сохранилось после восстановления. ID учебной заявки есть в локальном отчёте.
- В дополнительном примере API вернул исходный прогноз `medium` и решение `critical`
  с ревизией `1` и ссылкой на прогноз. Исполнитель подтвердил оба значения в карточке после F5.
- Независимое ревью открыто. В отзыве нужны имя рецензента, SHA, итог пяти тестов и
  результат повторного открытия карточки после изменения приоритета.

В №12 проверим, как два оператора одновременно сохраняют разные решения для одной заявки
с одной исходной ревизией. Ожидаем `201` для одного запроса и `409 VERSION_CONFLICT` для другого.

<a id="p12"></a>
## №12. Тестирование диспетчера заявок

Стенд использует чистый клон версии `04f747ed8f3c10a88026860ba9253f48d09b1255`, отдельную PostgreSQL
и готовый пакет Polaris `polaris-p09-0.1.0-prep.2`. Core работает на `127.0.0.1:8000`, ML на `127.0.0.1:8001`.
Входы вымышленные. Исполнитель Ягджиоглу Умут, группа 932301.
Порядок TC-01, TC-02, TC-03, TC-04, TC-05. Перед замером модель должна быть доступна после восстановления.

| ID | Вид и требование | Действие и ожидаемый результат | Факт и доказательство |
|---|---|---|---|
| TC-01 | Модульный, [FR11](requirements.md#requirements) | `ticket_text` сохраняет исходные непустые строки с краевыми пробелами. Для пробельных `subject` и `text` ожидается `422` с именем поля | Пройден. `Ran 2 tests in 0.003s`, `OK` |
| TC-02 | API и БД, [FR01, FR02, FR11](requirements.md#requirements) | Заполненный `POST` даёт `201`, число строк растёт на одну, `GET` возвращает исходный ввод. При неверном вводе `422`, число строк прежнее | Пройден. `Ran 5 tests in 13.350s`, `OK`. Для каждого пробельного поля `422`, 0 → 0. Для валидного ввода `201`, 2 → 3. Для ввода с краевыми пробелами `201`, 1 → 2. `GET` сохранил оба поля |
| TC-03 | Браузер, [FR08, FR09, FR10, FR15](requirements.md#requirements) | Изменить приоритет и открыть ту же карточку в новой вкладке. Видны исходная рекомендация, сохранённое решение, автор и время | Пройден. После повторного открытия видны прогноз `medium` и сохранённое решение `critical`. Снимок `TC-03.png` хранится локально |
| TC-04 | Устойчивость, [FR10, FR13](requirements.md#requirements) | Отключить ML. Прогноз новой заявки даёт `503`. Текст хранится, прогноз пуст. Сохранить решение вручную. После восстановления новый прогноз оставляет решение и его реквизиты прежними | Пройден по smoke-отчёту №11 на том же SHA. Сверены `503`, сохранённый текст, пустой прогноз после отказа и полное совпадение решения до и после восстановления |
| TC-05 | Время ответа, [NFR01](requirements.md#requirements) | 10 последовательных `POST .../predict` для 10 новых ID. Каждый ответ `200` за ≤2 с. Создание заявки вне замера | Пройден 09.12.2026. 10 разных ID, 10 ответов `200`, 0 нарушений. Первый и максимальный результат 0,525 с |

### Команды и протокол

Используйте [чистый клон №11](../README.md#чистая-установка-polaris-на-windows) с отдельной учебной БД.
Сценарии №12 лежат в соседней рабочей копии проекта. В командах ниже терминал открыт в корне чистого клона.

```powershell
$polarisP12Tests = (Resolve-Path -LiteralPath '../polaris-ticket-dispatcher/tests').Path
.\.venv\Scripts\python.exe -B -m unittest discover -s $polarisP12Tests -p test_praktikum12.py -k TicketTextTests -v
$env:POLARIS_P11_DB_TEST = '1'
try {
    .\.venv\Scripts\python.exe -B -m unittest discover -s tests -p test_praktikum11.py -v
} finally {
    Remove-Item Env:POLARIS_P11_DB_TEST -ErrorAction SilentlyContinue
}
```

Для TC-03 используйте тему `Sign-in issue` и текст `The team cannot sign in.`. Войдите как `operator`,
запросите прогноз, выберите другой приоритет и сохраните. Повторно откройте URL карточки с её ID,
сверьте две секции и раскройте сведения о записи. Для TC-04 возьмите снимки `after_503`, `before_recovery`
и `after_recovery` из локального smoke-отчёта того же SHA. При отдельном повторе команда
`python -B scripts/project.py integration smoke` сама включает и снимает учебный отказ.

Для TC-05 оставьте Core и ML работающими в чистом клоне. Измеритель использует одинаковый вход TC-03 для всех
новых заявок и записывает CSV и сводку в `artifacts/praktikum12/`. Сводка содержит SHA, модель, среду,
первое и максимальное время и число нарушений. Вывод относится к последовательным запросам на этом стенде.

```powershell
$env:POLARIS_P12_LATENCY_TEST = '1'
try {
    .\.venv\Scripts\python.exe -B -m unittest discover -s $polarisP12Tests -p test_praktikum12.py -k PredictionLatencyTests -v
} finally {
    Remove-Item Env:POLARIS_P12_LATENCY_TEST -ErrorAction SilentlyContinue
}
```

### Дефекты и передача результата

Для TC-05 сверены `latency.csv` и `summary.json` из локального каталога `latency-20261209T075904Z-1b4d740e`.
На `04f747e` с моделью `p097polarisart-20261128T130614Z-6f748ae1` время ответа составило от 0,369 до 0,525 с.
Стенд Windows 11, Python 3.15.2, последовательные запросы после проверки готовности. Core и ML должны
быть доступны до запуска измерителя. Ранние попытки завершились до первого замера.

Итог индивидуального прогона. Пройдено 5, не пройдено 0, заблокировано 0.
Для расхождения запишите ID дефекта и теста, SHA, среду, вход, шаги, ожидаемое и полученное,
доказательство, последствие, приоритет, владельца и статус повторной проверки.
В выполненных проверках подтверждено 0 дефектов приложения.

<a id="p12-review"></a>
### Снимок карточки TC-03 и статус проверки

В `artifacts/praktikum12/TC-03.png` чистого клона видны «Рекомендация модели» и «Сохранено на сервере»,
версия модели, ревизия 1 и время сохранения. Для публикации подойдёт копия с закрытыми
идентификаторами заявки, аккаунта и прогноза.

Работа выполнена индивидуально. Статус независимого повтора по слайду 19 `not_run`.

Для №13 передаются версия модели `p097polarisart-20261128T130614Z-6f748ae1` и
[метаданные зафиксированного разбиения](../reports/split_metadata.json).

<a id="p13"></a>
## №13. Качество модели и воспроизводимое развёртывание

Анализ проводится по [ноутбуку №13](../notebooks/quality13.ipynb). По умолчанию он
разбирает восемь учебных примеров из слайдов 12–20. Исполнитель Ягджиоглу Умут,
группа 932301. Независимый повтор другим участником пока не выполнен.

Пользователь выполнил учебный режим. Выходной ноутбук находится в
`artifacts/praktikum13/quality13-exercise.executed.ipynb`. Priority Macro F1 = 0.8125,
Weighted F1 = 0.75. Critical TP = 3, FN = 1, FP = 1, recall = 0.75. Одна ошибка
подразделения. Эти числа относятся к восьми учебным заявкам.

| Слайды | Подготовлено и проверено | Для завершения |
|---|---|---|
| 5–11 | Пользователь проверил [разбиение №6](../reports/split_metadata.json) и получил прогнозы на 2 000 заявок замороженными моделями №9. Состав test подтверждён историческим SHA-256. Train и validation использовались для проверки пересечений | Построчные прогнозы и IDs остаются локально |
| 13–22 | Final Macro F1 обеих задач и critical recall достигли порогов. Одна ошибка маршрута разобрана. В трёх проверках с пробелами метки сохранились | Выполнено |
| 23–33 | Стенд на SHA №12 из [чистой установки](10-integration/README.md#clean-runtime). Проверены SHA пакета, обе метки API и сохранность карточки после перезапуска Core. Собран локальный `report.md` | Работа выполнена индивидуально. Независимый повтор не проводился |

Пакет и версия модели `p097polarisart-20261128T130614Z-6f748ae1` совпадают
с №12. На стенде №13 Core работает на `127.0.0.1:8013`, ML на `127.0.0.1:8001`.
Для сравнения в PostgreSQL используются только учебные заявки.

Проверка стенда выполняется из основного репозитория через существующий CLI.
Для примера используется `--execution quality13-v1`. Сначала `integration p13-control`
создаёт `control.json` с ожидаемыми метками и SHA-256. Пользователь подготовил
контроль для `quality13-v1`. Ожидание на учебном запросе: `engineering` и `low`.
После запуска обоих сервисов
`integration p13-before --stand <чистый клон>` сверяет артефакты и команды процессов,
создаёт одну заявку и сохраняет `before.json`. Перезапустите Core в том же каталоге,
затем `integration p13-after --stand <чистый клон>` проверит смену процесса, прежний
recovery epoch и полное совпадение карточки по тому же UUID. Эта команда не создаёт
новых заявок и не вызывает прогноз. Результаты остаются локально в
`artifacts/praktikum13/deployment-quality13-v1/`. Сверка API пройдена. Обе метки совпали с `control.json`.
После перезапуска Core `p13-after` вернул `P13_AFTER_OK_NO_FIT` и сохранил `after.json`.
Процесс Core сменился, recovery epoch и полная карточка совпали. Прогноз `low`,
решение оператора `high`, ревизия 1 и время записи сохранились. Повторный запрос
прочитал ту же заявку.

### Независимая оценка Polaris, 15.12.2026

Пользователь оценил замороженную версию `p097polarisart-20261128T130614Z-6f748ae1`
на 2 000 синтетических final обращениях. Train и validation читались для проверки
разбиения. В модели передавались только тема и текст final обращений. Новых fit нет.

| Цель | Macro F1 | Weighted F1 | Порог Macro F1 | Статус |
|---|---:|---:|---:|---|
| Department LR | 0.994468 | 0.997996 | 0.72 | Выполнен |
| Priority LinearSVC | 0.999181 | 0.999500 | 0.72 | Выполнен |

Матрица приоритета. Строки показывают эталон, столбцы прогноз.

| Эталон / прогноз | critical | high | low | medium |
|---|---:|---:|---:|---:|
| critical | 112 | 0 | 0 | 0 |
| high | 0 | 234 | 0 | 1 |
| low | 0 | 0 | 1 217 | 0 |
| medium | 0 | 0 | 0 | 436 |

Critical TP = 112, FN = 0, FP = 0. Recall 112/112 = 1.00 при пороге 0.80.
Четыре заявки направлены в неверное подразделение, что может потребовать
перенаправления. Единственная ошибка приоритета переводит high в medium.
Такое понижение может задержать обработку в очереди.

Статус качества Polaris `thresholds_met`. Результаты №9 относятся к validation.
Для слайда 20 разобран один из четырёх случаев. Оповещение в рекламном сервисе
срабатывало слишком часто. Эталон `kb_autoresolve` (первая линия / база знаний),
прогноз `engineering` (технический отдел). Оператор может направить заявку
на первую линию для проверки настроек. Обезличенный разбор и гипотеза для
проверки на данных разработки сохранены в локальном `errors.md` рядом с `quality.json`.

Для слайда 21 пользователь выполнил `integration p13-stability`. Во всех трёх
validation примерах вход изменился после замены каждого пробела на три. Изменений
метки подразделения 0 из 3, приоритета 0 из 3. Вывод относится к трём примерам.
`stability.csv` сохранён рядом с `quality.json`. Во время проверки final test
не читался, новых fit нет.
Endava и общая приёмка двух профилей сохраняют `acceptance_not_met`. Из 24 nested
inner fits ничего не израсходовано.

Сводный отчёт для сдачи сохранён в `artifacts/praktikum13/report.md`. В нём собраны ссылки на метрики, ноутбук и материалы стенда.
Построчные прогнозы и исходные тексты заявок остаются в локальных материалах.

<a id="p13-endava"></a>
### Endava. Независимая оценка профиля C

Для №13 выбран [демонстрационный профиль C](10-integration/README.md#category-type-и-urgency-в-endava).
В него входят `R4-EC04` (Category), `ET-F03-W04-R00-M01-N00` (Type) и
`R4-EU04` (Urgency). Для Category и Urgency используется энкодер S02/J02.
По метаданным №6 сохранены 33 995 записей train, 9 704 validation и
**4 850 final test**. В оценку входят все 4 850 записей Endava. Разбиение сохраняется.

- `integration p13-endava-prepare` сверяет версии и метаданные пакета.
  Сохранённые прогнозы двух синтетических запросов проверяют Type 0 и Type 1.
  Результат сохраняется в `artifacts/praktikum13/endava-profile-c/preparation.json`.
- `integration p13-endava-final` запрашивает подтверждение
  `EVALUATE_ENDAVA_PROFILE_C_FINAL_4850_ONLY`. После него команда сверяет SHA-256,
  ID и пересечения текстов. Train и validation используются только при сверке.
  Замороженные модели получают тему и текст из final test. Прогнозы и матрицы
  сохраняются локально в подкаталоге `final/`.

Сравниваются Macro и Weighted F1 по всем трём целям. Для порога 0.72 Urgency
считается на обращениях с фактическим Type 0. Для U0 проверяется recall ≥ 0.80
в этом же срезе и отдельно по полному маршруту с прогнозируемым Type.
U0 обозначает уровень исходной шкалы срочности. Классы, split и модели сохранены.
Оба синтетических контроля пройдены. Проверка пересечений завершилась успешно.
Пользователь оценил все 4 850 final обращений. Нового обучения не было.

| Цель | Число обращений | Macro F1 | Weighted F1 | Порог Macro F1 |
|---|---:|---:|---:|---|
| Category | 4 850 | 0.661476 | 0.872642 | 0.72, не достигнут |
| Type | 4 850 | 0.992374 | 0.993605 | 0.72, достигнут |
| Urgency при фактическом Type 0 | 1 452 | 0.561556 | 0.587477 | 0.72, не достигнут |
| Urgency в полном маршруте | 4 850 | 0.666907 | 0.871728 | Справочная метрика с классом «не применяется» |

На обоих срезах U0 recall составил 106/165 = 0.642424 при пороге 0.80.
В полном маршруте 59 пропусков и 167 ложных тревог. Из 59 пропусков 38
получили срочность 1 и 21 получили срочность 2. Все 59 прошли фильтр Type.
Фильтр добавил одну ложную тревогу U0 для запроса на обслуживание.

В Category 639 ошибок. Самая частая пара 4 → 6 встречается 132 раза.
На класс 4 приходится 3 406 из 4 850 обращений, что влияет на Weighted F1.
Для редкого класса 1 правильно классифицировано 1 из 7 обращений.
В Type 18 инцидентов получили метку запроса на обслуживание, а 13
запросов на обслуживание получили метку инцидента.

Статус профиля C `thresholds_not_met`. Локальный отчёт находится в
`artifacts/praktikum13/endava-profile-c/report.md`.

Для слайда 20 команда `integration p13-endava-error-review` подготовила
пять пропусков U0, две ложные тревоги U0 и один случай ошибки Category 4 → 6.
В локальном `errors.md` сохранены обезличенные примеры, действия оператора
и гипотеза для проверки на данных разработки. Нового прогноза не было.

Для слайда 21 пользователь выполнил `integration p13-endava-stability`.
Изменены три validation текста. Изменений Category, Type и Urgency 0 по
каждой цели. Результат сохранён в `stability.csv`. Новый доступ к final test
для проверки пробелов не потребовался.

Для слайдов 29–31 пользователь проверил локальное изолированное демо на
`127.0.0.1:8014` (`services.demo:create_demo_app --factory`). Команда
`integration p13-endava-demo-before` сверила ответ API на синтетическую
заявку с прямым контролем. Совпали модели, Category 4, Type 0 и Urgency 0.
Оператор сохранил Urgency 1. После перезапуска
`integration p13-endava-demo-after` подтвердила новый процесс, прежнюю БД
и ту же карточку с автором, временем и ревизией 1. Рекомендация демо
сохранена в протоколе, решение оператора в БД.

`deployment/before.json` и `deployment/after.json` находятся в
`artifacts/praktikum13/endava-profile-c/`. Этот прогон выполнен из рабочей копии.

#### Чистая копия Endava

Пользователь завершил проверку на коммите `1fded60a943db8f4708a02dd91d563e37b4d838a`.
Приложение собрано в отдельном клоне с пустым `.venv` и отдельной БД демо.
На `127.0.0.1:8015` ответ API совпал с прямым прогнозом профиля C.
После перезапуска карточка и реквизиты решения остались прежними.
Рекомендация Urgency 0 зафиксирована в протоколе, решение Urgency 1
и ревизия 1 сохранены в БД. Доказательства находятся в
`artifacts/praktikum13/endava-profile-c/deployment-clean/`.

Для повтора по слайдам 24–31 используйте чистый клон с отключённым
`core.autocrlf`, пустым `.venv` и отдельной БД демо. Рабочая копия,
из которой запускаются команды сверки, и чистый клон должны быть на одном SHA. Установите
`requirements-integration.txt`, выполните `npm ci` и `npm run build` в
`frontend/`. Перенесите локально утверждённый benchmark C и snapshot
энкодера по путям из [инструкции интеграции](10-integration/README.md#category-type-и-urgency-в-endava).
Для инициализации демо используйте локальное подключение к PostgreSQL.
Команда `integration demo-init` создаёт отдельную БД и синтетические заявки.

В каталоге клона запустите из PowerShell:

```powershell
$env:POLARIS_DEMO_PORT = '8015'
.\.venv\Scripts\python.exe -B -m uvicorn services.demo:create_demo_app --factory --host 127.0.0.1 --port 8015
```

Из основного репозитория выполните `integration p13-endava-demo-before --stand <клон>`.
Перезапустите демо в том же клоне и выполните
`integration p13-endava-demo-after --stand <клон>`. Проверки сверяют SHA
приложения, исходники модели, рекомендацию API и сохранённую карточку.
Протокол сохраняется в подкаталоге `deployment-clean/`. Построчные данные
и локальные учётные записи в клон не переносятся.

## История проверок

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
