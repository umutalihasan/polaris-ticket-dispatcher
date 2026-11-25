# 23 утверждённые поправки

Все три группы A/B/C приняты. Связи с ADR — рабочая карта интеграции.

| ID | Поправка | ADR |
| --- | --- | --- |
| CR-01 | Единая runtime validation policy | 16, 22, 29 |
| CR-02 | Разделение training preprocessing и runtime admission | 15, 16, 29, 33 |
| CR-03 | Revision: decimal string JSON / BIGINT DB | 21, 22, 24, 40, 47, 70, 78 |
| CR-04 | Один detail; дополнительные history endpoints P1 | 20, 24, 25, 66 |
| CR-05 | Единый SQL snapshot для detail | 24, 40, 43 |
| CR-06 | Score/model provenance, trusted artifact source | 08, 17, 29, 32, 33, 64 |
| CR-07 | Current pointer: ticket/id/revision composite FK | 36, 37, 39, 40 |
| CR-08 | Constraint-first indexing | 42 |
| CR-09 | Проверка clock_timestamp после lock | 30, 41, 50 |
| CR-10 | Атомарная terminalization prediction/operation/command | 23, 38, 41 |
| CR-11 | Единый lock order | 40, 41, 43, 52 |
| CR-12 | Replay-first CAS; no-op только под lock | 21, 27, 38, 39, 40 |
| CR-13 | Request rejection отдельно от original command outcome | 22, 27, 46, 47, 52, 73 |
| CR-14 | Restore: stop writers, rotate epoch, invalidate sessions | 10, 13, 45, 53, 80 |
| CR-15 | Session bootstrap, CSRF, no-store | 54, 80 |
| CR-16 | Single-workspace authorization; command lookup owner-only | 35, 45, 54 |
| CR-17 | Basis видим P0; полный timeline P1 | 24, 64, 65, 66 |
| CR-18 | Failure не меняет draft/basis | 55, 65, 67, 72 |
| CR-19 | Registry владеет envelope; actor хранит ref | 70, 73, 75, 79 |
| CR-20 | Один bridge: admission до await; settle до refresh | 74, 75 |
| CR-21 | Scope principal/epoch/key; нет global exactly-once | 27, 51, 73, 77, 79 |
| CR-22 | Session expiry/logout/epoch — разные события | 53, 54, 79, 80 |
| CR-23 | Единый deadline/retry budget; capacity until actual completion | 11, 30, 31, 48, 49, 50, 56 |

8.10.1 конкретизирует CR-01/02/06/13/17/18; новые CR не создаются. [Отчёт](closure-8.10.1.md).
