# 8.10.1 - Final Data Contract Integration

Решения автора проекта: 128 Unicode code points для subject, 2048 для text, 32768 bytes (32 KiB) для HTTP body; TCK-000054 из train. Источник - предоставленный автором локальный отчёт (не повторное чтение CSV в среде подготовки). Train 16153, validation 4000, ID overlap 0. Holdout и исходный CSV не читались.

| Поле | P50 | P95 | P99 | Max | Пустые | Лимит |
|---|---:|---:|---:|---:|---:|---:|
| subject | 17 | 33 | 40 | 69 | 8194 | 128 |
| text | 185 | 1064 | 1272 | 1752 | 0 | 2048 |
| canonical JSON bytes | 223 | 1126 | 1336 | 1813 | 0 | 32768 |

Длина в code points, а не UTF-16 code units. Исторический пустой subject допустим для обучения, но не для создания новой заявки. Не trim/normalize/truncate. Для Unicode scalar values canonical escaped JSON вмещается в 32 KiB (2176 × 12 + 1024 = 27136 bytes; округление скрипта 27648, утверждённый предел 32768). Нестандартные пробелы в JSON учитываются независимо. Сервер должен ограничить фактические octets до parsing/admission; P0 использует UTF-8 identity Content-Encoding. 413 не доказывает outcome предыдущего command. В ML не заявляется durable outcome. Дополнительное уточнение - отказ от непарных surrogate на границе UTF-8/scalar validation; реализация декодера и byte gate в №10.

[Данные и provenance](data-evidence-8.10.1.json) · [Train пример](../examples/train-example.md) · [Dry-run](dry-run.md). Историческая метка engineering/medium; прогноз имитирован, confidence null; оператор high. Слайд 4 и три записи слайда 6 теперь имеют единый пример. 81 ADR, 23 CR, 25 CF, 42 SVG сохранены. 7 SVG изменены (03, 32–37); пример текста сокращён только визуально.

## Проверки

- Локальный отчёт автора до 8.10.1: 75 passed, 17 subtests passed, pip check OK; полный OAS validator в его среде прошёл.
- Среда подготовки 8.10.1: 76 passed, 2 skipped (full OAS validator отсутствует); 22 новых теста статических контрактов. Повторить 78 contract tests и весь pytest локально (ожидается 97 tests + 17 subtests, не результат запуска).
- Все 42 SVG XML parse + CairoSVG render; Chromium: 12 boundary cases (ASCII/emoji) и сценарий train → prediction → explicit apply → high → save → new prediction → timeout/reload → explicit manual save. Это simulation, не HTTP/DB/ML E2E.
- `database/smoke-check.sql` дополнен проверками Unicode и длины. PostgreSQL отсутствует в среде подготовки; выполнять только на новой одноразовой UTF-8 БД, не production. Не считать CF-01–25 пройденными.

## Оставшиеся gates

Локальное повторение полного OAS/pytest после патча; `scripts/verify_praktikum08_train_evidence.py` для повторной проверки отчёта (только train/validation), provenance - только при наличии прежних доверенных SHA-256/артефактов №6; PostgreSQL smoke; оригинальные ADR/матрицы не полностью доступны; независимый peer review не проводился. Runtime implementation, реальные ML scores, CAS race/fault tests и WCAG остаются будущими. Git commit/push не выполнялись. Не открывать holdout до №13.

<!-- POLARIS-08-10-2-EVIDENCE:BEGIN -->
## Последующий результат 8.10.2

Итог: исторические SHA-256 train/validation совпали с метаданными commit `83ed27e0e541dc9db507c82d517fffcbba3ca981`; PostgreSQL 17.9 DDL + smoke прошли (exit code 0). Holdout не читался. Независимый peer review и недоступные оригиналы ADR остаются открытыми.

[Актуальный итог](final-review-8.10.2.md). Исторические записи выше не являются текущим списком открытых задач.
<!-- POLARIS-08-10-2-EVIDENCE:END -->
