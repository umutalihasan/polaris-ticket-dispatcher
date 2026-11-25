# ADR-47 · Contract-Aware Problem Details + Typed Recovery Extensions

**Статус:** принято на уровне проектирования. Восстановленная карточка, не оригинальный ADR.

**Решение:** Contract-Aware Problem Details + Typed Recovery Extensions.

**Ревизия 8.8:**

- CR-03: Revision: decimal string JSON / BIGINT DB.
- CR-13: Request rejection отдельно от original command outcome.

**Проверка:** см. [baseline](../baseline.md), [реестр поправок](../review/corrections.md) и [fitness functions](../review/fitness-functions.md). Исходные альтернативы, оценки и точные последствия следует перенести из первоначального ADR при слиянии.

**Уточнение 8.10.1:** приняты пределы 128/2048 Unicode code points, 32768 bytes; 422 для поля, 413 до admission без подтверждения исхода прежней команды. Пример TCK-000054, прогноз имитирован, scores null. См. [решение и проверку](../review/closure-8.10.1.md). Номер ADR и исходный CR не изменены.
