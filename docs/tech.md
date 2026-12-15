# Как запустить и проверить диспетчер

[Веб-демо](https://umutyagcioglu.com/projeler/risk/demo/) · [Схемы](07-architecture/diagrams.md) · [Инструкция оператора](user.md) · [Протоколы](verification.md#p13)

## Путь одной заявки

React и TypeScript показывают карточку. FastAPI проверяет права и поля, PostgreSQL хранит историю. Вызов ML вынесен в отдельный процесс, чтобы при недоступности модели команда могла принимать заявки и сохранять решения. Core завершает транзакцию регистрации операции до сетевого вызова и проверяет двухсекундный срок при записи результата.

В таблице `T` обозначает `/api/v2/workspaces/polaris-support-v1/tickets`. Для записи нужны сессия, CSRF, эпоха восстановления и ключ идемпотентности. [Публичный контракт](08-api-storage-ui/dual-profile/README.md) и [реализация Core](../services/core.py).

| Запрос | Вход и результат | Что проверить |
|---|---|---|
| `POST /api/v2/customer/tickets` или `POST T` у оператора | `subject`, `text` дают 201 и `ticket_id` | В `tickets` записаны исходные поля. Пустой текст даёт 422 до вставки. |
| `POST T/{id}/predict` | Сохранённая заявка. ML возвращает `department`, `priority` и версию | В `predictions` сохранены метки и версия. При недоступности ML возможна ручная обработка. |
| `PUT T/{id}/decision` | Метки, `expected_version` и `prediction_id` либо `null` для ручного решения | В `decisions` видны автор, время и ревизия. Устаревшая версия даёт 409. |
| `GET T/{id}` | ID и профиль дают карточку | Сравните `latest_prediction` и `current_decision`. Правка сохраняет исходную рекомендацию. |

## Чистая копия Polaris

Проверенная среда №12 и №13 использует Windows 11 x64, CPython 3.15.2, PostgreSQL 17 и Node.js 24.13.0. Для воспроизведения нужен локальный комплект `artifacts/praktikum10/models` с моделями, манифестом, `freeze.json` и runtime. [Идентификаторы моделей и SHA-256](../reports/praktikum09-polaris-artifact-summary-20261128.json).

В PowerShell из родительского каталога выполните следующие команды. При ошибке остановитесь на этом шаге.

```powershell
git clone -c core.autocrlf=false https://github.com/umutalihasan/polaris-ticket-dispatcher.git Polaris-check14
Set-Location -LiteralPath .\Polaris-check14
git switch --detach 04f747ed8f3c10a88026860ba9253f48d09b1255
git rev-parse HEAD
py -3.15 -m venv .venv
.\.venv\Scripts\python.exe -B -m pip install -r requirements-integration.txt
.\.venv\Scripts\python.exe -B -m pip check
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
```

Выполните [настройку отдельной базы и установку готового пакета](10-integration/README.md#clean-runtime) до `P10_CHECK_OK_NO_FIT`. Для первого входа используйте локальную учётную запись `operator` из `artifacts/praktikum10/access/accounts.json`.

В первом терминале из корня клона запустите ML.

```powershell
.\.venv\Scripts\python.exe -B -m uvicorn services.ml:app --host 127.0.0.1 --port 8001
```

Во втором терминале из того же корня проверьте `ready = True` и запустите Core для [работы в браузере](http://127.0.0.1:8000/).

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8001/internal/v2/health/ready/polaris-support-v1'
.\.venv\Scripts\python.exe -B -m uvicorn services.core:app --host 127.0.0.1 --port 8000
```

Сборка `04f747e` принимает браузерный Origin `http://127.0.0.1:8000`. Для проверки сбоев на локальной копии выполните [ручной сценарий №10](10-integration/README.md#4-нормальный-и-ручной-маршрут) и верните ML в рабочий режим.

## Автоматическая сверка №13

1. Оставьте ML на 8001. Остановите Core на 8000 и в том же клоне запустите Core для HTTP-проверки на 8013.

   ```powershell
   .\.venv\Scripts\python.exe -B -m uvicorn services.core:app --host 127.0.0.1 --port 8013
   ```

2. В третьем терминале откройте основную копию с [командами №13](../services/management.py#L704), её собственным окружением и тем же пакетом моделей. Клон приложения находится рядом с ней. Новый идентификатор запуска сохраняет предыдущие протоколы.

   ```powershell
   $stand = (Resolve-Path -LiteralPath '..\Polaris-check14').Path
   $run = 'check14-' + [guid]::NewGuid().ToString('N')
   .\.venv\Scripts\python.exe -B scripts/project.py integration p13-control --execution $run
   if ($LASTEXITCODE -ne 0) { throw 'Control failed' }
   .\.venv\Scripts\python.exe -B scripts/project.py integration p13-before --execution $run --stand $stand
   ```

3. После `P13_BEFORE_OK_NO_FIT` перезапустите только Core той же командой на 8013. В третьем терминале с прежними переменными выполните сверку.

   ```powershell
   .\.venv\Scripts\python.exe -B scripts/project.py integration p13-after --execution $run --stand $stand
   ```

Успех обозначен `P13_AFTER_OK_NO_FIT`. В `artifacts/praktikum13/deployment-<run>/` останутся `control.json`, `before.json` и `after.json`. Сверяются новый процесс Core, прежняя эпоха БД и полная карточка с тем же номером.

## Отдельный стенд Endava

Для трёх ролей используйте [демо](10-integration/README.md#role-demo). Нужны отдельная база, [комплект профиля C и энкодер S02](10-integration/README.md#category-type-и-urgency-в-endava) в окружении Python 3.13. В обычном Core профиль Endava поддерживает ручное решение. В демо `GET /api/v2/demo/endava/tickets/{id}/suggestion` даёт подсказку. В БД сохраняется выбор сотрудника.

[Чистая копия Endava](verification.md#чистая-копия-endava) проверялась на `1fded60` и порту 8015. Для той сверки обе копии должны иметь один SHA, а в основной нужны локальные материалы №13. Результат перезапуска уже сохранён в [протоколе](verification.md#p13-endava).
