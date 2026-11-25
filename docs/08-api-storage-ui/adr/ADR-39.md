# ADR-39 · Append-Only History + Versioned Current Pointer

**Статус:** принято на уровне проектирования. Восстановленная карточка, не оригинальный ADR.

**Решение:** Append-Only History + Versioned Current Pointer.

**Ревизия 8.8:**

- CR-07: Current pointer: ticket/id/revision composite FK.
- CR-12: Replay-first CAS; no-op только под lock.

**Проверка:** см. [baseline](../baseline.md), [реестр поправок](../review/corrections.md) и [fitness functions](../review/fitness-functions.md). Исходные альтернативы, оценки и точные последствия следует перенести из первоначального ADR при слиянии.
