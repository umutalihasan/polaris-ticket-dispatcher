# ADR-79 · Scoped Recovery Coordinator

**Статус:** принято на уровне проектирования. Восстановленная карточка, не оригинальный ADR.

**Решение:** Scoped Recovery Coordinator.

**Ревизия 8.8:**

- CR-19: Registry владеет envelope; actor хранит ref.
- CR-21: Scope principal/epoch/key; нет global exactly-once.
- CR-22: Session expiry/logout/epoch - разные события.

**Проверка:** см. [baseline](../baseline.md), [реестр поправок](../review/corrections.md) и [fitness functions](../review/fitness-functions.md). Исходные альтернативы, оценки и точные последствия следует перенести из первоначального ADR при слиянии.
