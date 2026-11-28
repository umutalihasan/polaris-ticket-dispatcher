# 25 функций пригодности

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** CF01..25 сохраняются. [DP/AF/EF verification](../dual-profile/verification.md) дополняет их. SQL smoke и schema validation не равны прохождению всех runtime fitness functions.

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

| ID | Инвариант | Метод | Статус |
| --- | --- | --- | --- |
| CF-01 | Public/internal taxonomy match | Contract | Не выполнено на реальной системе |
| CF-02 | Runtime input policy parity | Boundary | Не выполнено на реальной системе |
| CF-03 | Blank subject/text → 422 with field | API | Не выполнено на реальной системе |
| CF-04 | Revision JSON string and BIGINT range | Schema | Не выполнено на реальной системе |
| CF-05 | Reject cross-ticket prediction FK | PostgreSQL | Не выполнено на реальной системе |
| CF-06 | Current pointer and revision consistent | PostgreSQL | Не выполнено на реальной системе |
| CF-07 | One running operation per ticket | Concurrent DB | Не выполнено на реальной системе |
| CF-08 | Terminal operation cannot finalize twice | Race | Не выполнено на реальной системе |
| CF-09 | No late prediction acceptance | Race | Не выполнено на реальной системе |
| CF-10 | Atomic prediction/operation/command commit | Fault injection | Не выполнено на реальной системе |
| CF-11 | Same-key replay no new effect | API+DB | Не выполнено на реальной системе |
| CF-12 | Mismatch leaves original command intact | API+DB | Не выполнено на реальной системе |
| CF-13 | Lost commit response reconciles | Network fault | Не выполнено на реальной системе |
| CF-14 | CAS prevents lost update | Concurrent DB | Не выполнено на реальной системе |
| CF-15 | ML failure permits manual decision | E2E | Не выполнено на реальной системе |
| CF-16 | Late prediction preserves draft | Statechart | Не выполнено на реальной системе |
| CF-17 | Historical basis stays visible | API+UI | Не выполнено на реальной системе |
| CF-18 | Old receipt cannot downgrade projection | Query | Не выполнено на реальной системе |
| CF-19 | Refresh failure not mutation failure | Frontend integration | Не выполнено на реальной системе |
| CF-20 | Cross-session isolation | Browser E2E | Не выполнено на реальной системе |
| CF-21 | Old epoch writes fenced | Restore rehearsal | Не выполнено на реальной системе |
| CF-22 | Incompatible model bundle rejects inference | Startup | Не выполнено на реальной системе |
| CF-23 | Unauthorized resource access denied | Security | Не выполнено на реальной системе |
| CF-24 | Privacy-aware request/log policies | Privacy | Не выполнено на реальной системе |
| CF-25 | Keyboard workflow usable | Browser E2E | Не выполнено на реальной системе |

8.10.1 добавляет статические boundary assertions CF-02/03/06 и соответствие примеров CF-17; runtime статусы не меняются.
