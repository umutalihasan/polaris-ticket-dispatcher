# Public API Contract

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** Ниже frozen Polaris v1. Для двух workspace актуален [Public API v2](../../contracts/public-api-v2.openapi.yaml); route-owned profile, shared use cases, typed DTO, global principal/epoch/key. V1 не возвращает Endava. [8R.8](dual-profile/README.md).

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

[OpenAPI 3.1](../../contracts/public-api.openapi.yaml), [примеры](examples/). API prefix `/api/v1`. POST tickets → 201 ticket_id; POST predict без body → 200 operation_id + prediction; PUT decision → 201 first / 200 update/no-op; GET detail → 200 consistent projection. `prediction_id:null` означает ручную обработку. GET inbox - cursor-keyset по created_at/id; cursor opaque, параметры связываются с cursor. Точный формат cursor не фиксируется клиентом. История P1. Idempotency-Key, X-Recovery-Epoch и X-CSRF-Token обязательны для business writes; replay только после текущей авторизации. X-Recovery-Epoch проверяется и при command lookup. Не обещать global exactly-once. Пример из train, прогноз и решение имитированы.

![API](assets/05-public-api.svg)

## Уточнение 8.10
GET command: running → null status/result; succeeded → receipt соответствующего kind и исходного 200/201; failed → terminal Problem, 4xx/5xx, effect not_applied. `original_http_status` должен совпадать с `result.status` у failed. Для detail текущая revision и basis ID сверяются с объектами в Core (JSON Schema не сравнивает значения разных полей). Protected responses включают Cache-Control: no-store. Случай исчерпания revision остаётся открытым. Лимит body согласован в 8.10.1.

## 8.10.1
POST tickets / PUT decision: body ≤ 32768 фактических байт UTF-8 (identity Content-Encoding). Проверить до parsing/admission, включая streaming; Content-Length не единственный источник. 413 REQUEST_BODY_TOO_LARGE с effect_status=unknown, без command_status: текущая попытка не принята, прежний outcome не изменяется. 422 для длины/пустоты поля. Не повторять неизвестную команду с новым key. Для JSON с произвольными пробелами действует независимый byte cap. [Пример 413](examples/request-body-too-large.json).
