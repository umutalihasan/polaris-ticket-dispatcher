# ADR-40 · Read-Committed Hybrid Transaction Control + Explicit Revision CAS

**Статус:** принято на уровне проектирования. Восстановленная карточка, не оригинальный ADR.

**Решение:** Read-Committed Hybrid Transaction Control + Explicit Revision CAS.

**Ревизия 8.8:**

- CR-03: Revision: decimal string JSON / BIGINT DB.
- CR-05: Единый SQL snapshot для detail.
- CR-07: Current pointer: ticket/id/revision composite FK.
- CR-11: Единый lock order.
- CR-12: Replay-first CAS; no-op только под lock.

**Проверка:** см. [baseline](../baseline.md), [реестр поправок](../review/corrections.md) и [fitness functions](../review/fitness-functions.md). Исходные альтернативы, оценки и точные последствия следует перенести из первоначального ADR при слиянии.
