# Domain & Data Contract

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** Ниже domain Polaris v1. [Два native profile](../../contracts/domain-profiles.json): immutable ticket binding; Endava category/type/conditional urgency. Type 0 требует urgency 0/1/2, type 1 требует null. Исторический код 3 сохраняется только offline. Общие admission limits неизменны. [8R.8](dual-profile/README.md).

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

CSV: ticket_id → historical source ID only; subject → subject; body → text; routing → department; priority → priority. Runtime UUID независимо от source ID. Исторический subject может быть пустым, новая заявка не может. `subject` и `text` обязательны, строки, не только пробелы; NUL запрещён. Лимиты 8.10.1: subject 128, text 2048 Unicode code points; HTTP body 32768 байт. Исторические тексты не усекаются. ID, actor, history и label не входят в inference input. Канонические enum: [taxonomy](../../contracts/taxonomy.json). Revision - decimal string 0..9223372036854775807, без ведущего нуля, int/BIGINT внутри. Domain/HTTP validation использует ту же политику; PostgreSQL - дополнительная защита. Версии API major, taxonomy, fingerprint и model bundle независимы.

![Mapping](assets/02-domain-mapping.svg)

## Уточнение 8.10: текст и revision
Единый явный набор пробельных символов находится в validation-policy.json (включая U+FEFF и U+001C–001F). Проверка пустоты не изменяет исходный текст; NUL запрещён. PostgreSQL и прототип используют тот же набор. Сохранённая decision revision строго положительна, 0 допустим только для состояния без решения и expected_version. Значения с завершающим переводом строки не являются canonical revision.

## 8.10.1
UTF-8 scalar values, запрет непарных surrogate, без trim/нормализации/усечения. 422 для поля; 413 до JSON parsing и command admission. [Обоснование](review/data-evidence-8.10.1.json).
