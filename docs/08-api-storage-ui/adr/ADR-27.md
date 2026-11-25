# ADR-27 · Transactional Idempotency + Recovery-Aware Reconciliation

**Статус:** принято на уровне проектирования. Восстановленная карточка, не оригинальный ADR.

**Решение:** Transactional Idempotency + Recovery-Aware Reconciliation.

**Ревизия 8.8:**

- CR-12: Replay-first CAS; no-op только под lock.
- CR-13: Request rejection отдельно от original command outcome.
- CR-21: Scope principal/epoch/key; нет global exactly-once.

**Проверка:** см. [baseline](../baseline.md), [реестр поправок](../review/corrections.md) и [fitness functions](../review/fitness-functions.md). Исходные альтернативы, оценки и точные последствия следует перенести из первоначального ADR при слиянии.
