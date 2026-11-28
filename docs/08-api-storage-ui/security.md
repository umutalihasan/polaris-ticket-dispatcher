# Security & Trust Boundary

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** Общие session/CSRF и principal/epoch/key сохраняются. Backend проверяет workspace и ticket profile; bundle approval отдельно от manifest, trusted digest до deserialize. Endava artifacts только в контролируемом storage. [8R.8](dual-profile/README.md).

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

Same-origin session cookie HttpOnly/Secure (HTTPS; isolated local exception), SameSite, CSRF token + Origin validation on writes including logout. Protected responses no-store. Session bootstrap returns principal, epoch, CSRF, capabilities. One organization/workspace P0, all authorized operators can process its tickets; command lookup restricted to originating principal and current epoch. Never trust UI capabilities. Login adapter details open; no anonymous protected endpoints. DB/ML private, ML no DB credentials, runtime/migration roles separated. No ticket payload in logs, journal or persisted query cache. Escape text, request-size limit before deploy. Restore: close admission, stop all old writers, restore isolated, rotate random epoch, invalidate old sessions, verify then reopen. Normal restart/model deploy no epoch rotation. Fenced ≠ historical rollback.

![Security](assets/26-trust-boundary.svg)

## 8.10.1
Body limit 32 KiB до parsing/admission для JSON endpoints; потоковый подсчёт байтов; identity Content-Encoding. Не логировать raw body. Ошибка 413 не завершает предыдущую команду.
