# Final Verification & Closure — 8.10

Проверка проведена по архиву 8.9 и оригинальной презентации преподавателя «Практикум № 8. API, хранилище и интерфейс диспетчера», слайды 4–11. Фактический Windows checkout не доступен; патч проверяет ожидаемые файлы 8.9 перед изменениями. Не выполнялись git commit/push. Не читался исходный CSV и holdout.

| ID | Обнаруженная проблема | Исправление / артефакт |
|---|---|---|
| V-01 | Revision допускает завершающий LF | Строгий конец строки в обоих OpenAPI, policy, tests |
| V-02 | Нулевая сохранённая revision | Decision и receipt строго положительны |
| V-03 | Running command с terminal result | Command oneOf |
| V-04 | Success с неверным kind/receipt/status | Command oneOf; failed status и Problem согласованы |
| V-05 | VERSION_CONFLICT без обеих версий | Условная schema |
| V-06 | Error code/status/recovery могли расходиться | Conditional schema; HTTP response status |
| V-07 | ML мог заявить durable outcome | Internal code subset; no command_status |
| V-08 | Unicode whitespace расходился между слоями | Явный набор символов: policy, API, DDL, JS |
| V-09 | Failed command с HTTP 200 в DDL | CHECK 400–599 |
| V-10 | Detail version 0 и ненулевое решение / basis | Conditional schema; идентичность ID проверяет Core |
| V-11 | Manual request version 0 в сценарии после v1 | Пример version 1, отдельно пояснена первая запись |
| V-12 | Create и predict объединены на макете | SVG 32/35: раздельные действия, model card |
| V-13 | Диаграмма inference изображала параллельный default | SVG 10: последовательный default, failure branch |
| V-14 | Statechart показывал known result → recovery | SVG 29: отдельные ветви, global interrupt |
| V-15 | Нет явного failure/terminal branch | SVG 20/23: atomic finalization, fencing, recovery |
| V-16 | ADR-03/09 и сокращённые 58–69 | Названия восстановлены по прежним принятым решениям; 12 матриц 8.7 возвращены без новых баллов |

Уточнения автора проверки, требующие подтверждения: `ACCESS_DENIED` (403 отдельно от CSRF); объединённый явный whitespace set (включая FEFF и 001C–001F); проверка сохраняет исходный текст без trim. 81 ADR и CR-01–23 не перенумеровываются. Пределы длины, body-limit и exhaustion revision остаются открытыми.

## Evidence

- Проверены метасхемы JSON Schema 2020-12 и внутренние `$ref`, примеры, типы revision, taxonomy, условные receipt, error mapping, заголовки, ID примеров, инвентарь. `54 passed, 2 skipped`: полная OAS-валидация пропущена из-за отсутствия openapi-spec-validator. Установка в рабочей среде недоступна. Повторить локально.
- 42/42 SVG разобраны как XML и отрисованы CairoSVG. Изменены 6 SVG (10,20,23,29,32,35); семантическое сравнение с доступным обсуждением, не побайтное восстановление исходных рисунков. Полный WCAG-аудит не проводился.
- Chromium: 5 invalid input checks (blank, space, FEFF, 001C, 0085) + late prediction, lost save response, timeout/reload/manual save = 8 checks. CSS/JS встроены в тестовый HTML, file:// заблокирован средой. Не реальные React/XState/HTTP/DB.
- SQL smoke-check подготовлен, но не запущен: PostgreSQL отсутствует. Не заявлять runtime integrity. `smoke-check.sql` применим только к новой изолированной БД после schema.sql; rollback тестовых строк.
- 81 позиции ADR и 23 CR, 25 CF, 68 карточек №8, 42 SVG проверены по номерам; исходные тексты ADR №7 и полный архив альтернатив/матриц других этапов не доступны.
- 12 матриц 8.7 восстановлены из прежнего обсуждения: [decision matrices](decision-matrices-8.7.md).

## Closure gates

| Gate | Статус |
|---|---|
| Слайды 5–8, примеры и схема | Проектные артефакты уточнены, runtime не проверен |
| Слайд 6, три записи | [Dry-run](dry-run.md), синтетические UUID и scores |
| Слайд 9, три состояния | 6 макетов, prototype |
| Слайд 4, train example | Открыто, фиксированные train/validation отсутствуют в среде проверки |
| Input limits | Открыто, локальный скрипт только по утверждённым train/validation |
| Слайды 9–10, peer review | Открыто, независимый рецензент не найден |
| Полная OAS validation | Повторить локально |
| Реальный PostgreSQL DDL | Повторить в одноразовой БД; не использовать production |
| Сверка оригинальных ADR и матриц | Открыто, кроме восстановленных матриц 8.7 и известных названий |
| Git | После локальных проверок; не считать завершённым commit |

Не закрывать открытые задачи фиктивными результатами. 25 CF остаются критериями реализации; часть schema assertions теперь автоматизирована, но не заменяет E2E.

**Последующее состояние:** 8.10.1 — [актуализация](closure-8.10.1.md); локальный отчёт автора 75 passed, 17 subtests passed, pip check OK до следующего патча. Исторические результаты выше сохранены.
