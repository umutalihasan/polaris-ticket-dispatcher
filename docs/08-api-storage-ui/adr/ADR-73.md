# ADR-73 · Durable-Aware Command Lifecycle

**Статус:** принято на уровне проектирования. Восстановленная карточка, не оригинальный ADR.

**Решение:** Durable-Aware Command Lifecycle.

**Ревизия 8.8:**

- CR-13: Request rejection отдельно от original command outcome.
- CR-19: Registry владеет envelope; actor хранит ref.
- CR-21: Scope principal/epoch/key; нет global exactly-once.

**Проверка:** см. [baseline](../baseline.md), [реестр поправок](../review/corrections.md) и [fitness functions](../review/fitness-functions.md). Исходные альтернативы, оценки и точные последствия следует перенести из первоначального ADR при слиянии.
