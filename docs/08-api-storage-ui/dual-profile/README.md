# Контракт двух профилей: Polaris и Endava

Целевая система содержит один Core, ML-сервис, PostgreSQL и React, два рабочих
пространства и отдельный набор моделей для каждого профиля. Контракты приняты;
локальные проверки описаны в [закрытии 8R.8](closure-8R8.md). Реальный HTTP runtime
ещё не проверен, интеграция относится к №10.

V1 сохраняется для Polaris, V2 обслуживает оба профиля. schema-v2.sql предназначена
для пустой БД; миграция существующей базы требует отдельного анализа в №10.

## Принятые решения DP-CT

| ID | Решение |
|---|---|
| 01 | Два одновременных workspace в одном развёртывании |
| 02 | Неизменяемая привязка ticket к major-версии профиля |
| 03 | Исходные таксономии без смыслового переназначения |
| 04 | Общий runtime input; исторические тексты не обрезаются |
| 05 | V1 только для Polaris, V2 с workspace URI |
| 06 | Типизированный Internal V2 и отдельные графы |
| 07 | Urgency вызывается только при предсказанном Type 0 |
| 08 | При изменении Type очищается черновик Urgency |
| 09 | Общие реляционные таблицы с проверкой вариантов |
| 10 | Составные FK одного ticket и профиля |
| 11 | Общая идемпотентность principal/epoch/key, V2 HMAC scope |
| 12 | Доверенный bundle в границах профиля |
| 13 | Готовность профилей отдельно, общие отказы учитываются |
| 14 | Общая авторизация и CSRF, scope проверяет backend |
| 15 | Общая дизайн-система и типизированный UI |
| 16 | Защита route/query/draft/registry от устаревшего состояния |
| 17 | Раздельная оценка Oracle и полного каскада |
| 18 | CPU-first; datasets вне production |
| 19 | Проверки совместимости, конкурентности и отказов |
| 20 | Дополнения к ADR связаны с исходными решениями и требованиями |

## Правила прогнозирования

В P0 используется hard argmax без порога abstention. При Type 1 Urgency получает
not_applicable, label/confidence=null; исходная метка 3 остаётся только в offline-данных.
Ошибка обязательного шага не создаёт prediction. Category 0/2/10 допустимы для ручного
решения, но не поддержаны текущей моделью; распознавание неизвестных классов не предполагается.
Gate score и Urgency score не объединяются, шкала важности native codes не подтверждена.

Профиль задаётся маршрутом API, не повторяется вторым profile_id в decision DTO
и проверяется до побочных эффектов. V1 сохраняет старый формат и не принимает V2-команды.
Общие session/bootstrap/logout используются обоими workspace; login adapter относится к №10.
Capability показывает только разрешённые профили и labels активного проверенного bundle;
в manual-only режиме bundle_id=null и trained_labels пусты. Cursor привязан к principal,
профилю, сортировке и фильтрам. Правила 403/404 заданы контрактом ошибок.

БД проверяет domain, Core - обученный словарь и версии profile/task/bundle.
Перед загрузкой bundle проверяются trusted digest, пути и защита от подмены; затем smoke.
P0 использует controlled restart и один bundle целиком на профиль. Отказ одного bundle
не блокирует другой; общий сбой процесса влияет на оба.

## Контракты и материалы

| Область | Файлы |
|---|---|
| API V1 | [Public](../../../contracts/public-api.openapi.yaml), [Internal ML](../../../contracts/internal-ml.openapi.yaml) |
| API V2 | [Public](../../../contracts/public-api-v2.openapi.yaml), [Internal ML](../../../contracts/internal-ml-v2.openapi.yaml), [ошибки](../../../contracts/errors-v2.json) |
| Профили и БД | [Native labels](../../../contracts/domain-profiles.json), [DDL](database/schema-v2.sql), [транзакции](transactions.md) |
| Решения и интерфейс | [ADR impact](adr-impact.md), [statechart](statechart.md), [SVG](assets/README.md), [макет](prototype/index.html) |
| Проверки | [План проверок](verification.md), [согласованность и риски](consistency.md) |

Исторические hashes не переписываются; старый run воспроизводится на своей Git-ревизии.
Final test закрыт до №13. Подготовка контрактов не означает приёмку моделей Endava.
[Текущее состояние проекта](../../backlog.md#current-status).
