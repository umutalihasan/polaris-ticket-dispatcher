# Проверка поставки

- Embedded API examples/schema structural checks: 12 pass; full OpenAPI validator not installed
- Standalone JSON examples: 14 passed
- Blank/Unicode whitespace/NUL schema tests: 7 passed
- Revision bounds: 5 passed
- Public/internal taxonomy and result: pass
- Markdown relative links: 298 pass
- SVG XML parse and CairoSVG render: 42 pass
- Standalone prototype Chromium: 8 workflow/validation scenarios + mobile width + theme screenshots; pass (inlined standalone simulation; file:// blocked by environment)

Не выполнено: полный OpenAPI validator, PostgreSQL DDL/runtime, реальные HTTP/ML/XState/TanStack интеграции, независимый peer review и WCAG audit. SVG render не доказывает семантическое соответствие всем исходным диаграммам.

## Повторная поставка: интеграция с репозиторием

Проверен `apply_delivery.py` на временном Git-репозитории с тестовым README, построенным по предоставленному diff, и заглушками исходных документов. Dry-run не записывает файлы; применение сохраняет исходные разделы, UTF-8/CRLF и ADR №7; повторный dry-run показывает 0 изменений; конфликт существующего артефакта останавливает применение до записи. 353 относительные ссылки проверены на тестовой структуре. 42 SVG повторно разобраны как XML. Это не проверка фактического checkout автора. Runtime-тесты не запускались повторно.

## 8.10

Новые проверки и ограничения: [Closure 8.10](closure-8.10.md). 54 passed, 2 skipped (full OAS validator absent); 42 SVG render; 8 Chromium checks. Не результат выполнения production CF.

## 8.10.1

Автор сообщил 75 passed, 17 subtests passed, pip check OK до 8.10.1. В среде подготовки после 8.10.1: 76 passed, 2 skipped (полный OAS validator не установлен), 42 SVG parse/render, 12 UI boundary cases и сценарий train/override/reload/manual. [Отчёт](closure-8.10.1.md). Повторный локальный запуск, SQL и provenance остаются открытыми.

<!-- POLARIS-08-10-2-EVIDENCE:BEGIN -->
## Последующий результат 8.10.2

Итог: исторические SHA-256 train/validation совпали с метаданными commit `83ed27e0e541dc9db507c82d517fffcbba3ca981`; PostgreSQL 17.9 DDL + smoke прошли (exit code 0). Holdout не читался. Независимый peer review и недоступные оригиналы ADR остаются открытыми.

Локально 97 passed + 17 subtests, без пропусков, до последнего обновления. [Итоговый отчёт](final-review-8.10.2.md).
<!-- POLARIS-08-10-2-EVIDENCE:END -->
