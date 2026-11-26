# Error & Reliability

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** Ниже legacy error semantics. [V2 error catalog](../../contracts/errors-v2.json) добавляет workspace scope; NOT_APPLICABLE является допустимым semantic outcome, не ошибкой. [Транзакции](dual-profile/transactions.md).

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

[Каталог](../../contracts/errors.json). RFC 9457 `application/problem+json`, code/action machine-readable, русские сообщения. 422 содержит errors с field/code/message. Request failure не обязательно завершает original command. Durable status running/succeeded/failed; unknown - знание клиента. `COMMAND_NOT_FOUND` не доказывает rollback. `MODEL_TIMEOUT` с not_applied только если terminalization подтверждена. 503 OUTCOME_UNKNOWN при неопределённом commit. Replay сохраняет immutable result и исходный HTTP status, не подменяет current projection.

HMAC: version, key_id, API major, kind, canonical target, canonical validated payload (expected_version + basis included). Transport metadata excluded. Old key material retained for existing entries. P0 без автоматического TTL purge, retention revisited. Browser/core ML retry=0; read ≤1; safe rolled-back DB retry≤1 within budget; unknown commit=0. Core budget design 2000ms, ML≤1300ms, reserve finalization 400ms, browser wait 3000ms; no hard RT guarantee. Circuit breaker separate from compute bulkhead. Startup/periodic reconciliation. ML outage does not disable manual save if DB/session healthy.

![Recovery](assets/23-command-recovery.svg)

## Уточнение 8.10
`ACCESS_DENIED` (403, review_resource, unknown) отличен от CSRF; не доказывает исход ранее отправленной команды. Внутренний ML возвращает только VALIDATION_ERROR, MODEL_TIMEOUT, MODEL_UNAVAILABLE, INTERNAL_ERROR; не сообщает durable command_status. Core преобразует internal Problem в public Problem после проверки транзакционного outcome. HTTP-код и recovery_action связаны с code в OpenAPI. Failed command lookup возвращает исторический terminal Problem, а не transport error. Равенство original_http_status и result.status проверяется Core и контрактными тестами.

## 8.10.1
REQUEST_BODY_TOO_LARGE (413, correct_input, effect_status=unknown, без command_status): отказ текущей HTTP попытки до admission, не доказательство rollback предыдущей команды. Internal 413 при допустимом public payload - integration fault. 422 VALIDATION_ERROR содержит имя поля при превышении длины. См. [каталог](../../contracts/errors.json).
