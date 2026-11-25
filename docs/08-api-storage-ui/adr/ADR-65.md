# ADR-65 · D. Explicit Human-in-the-Loop Comparison

**Статус:** принято на уровне проектирования. Восстановленная карточка, не оригинальный ADR.

**Решение:** D. Explicit Human-in-the-Loop Comparison.

**Ревизия 8.8:**

- CR-17: Basis видим P0; полный timeline P1.
- CR-18: Failure не меняет draft/basis.

**Проверка:** см. [baseline](../baseline.md), [реестр поправок](../review/corrections.md) и [fitness functions](../review/fitness-functions.md). Исходные альтернативы, оценки и точные последствия следует перенести из первоначального ADR при слиянии.

**Уточнение 8.10.1:** приняты пределы 128/2048 Unicode code points, 32768 bytes; 422 для поля, 413 до admission без подтверждения исхода прежней команды. Пример TCK-000054, прогноз имитирован, scores null. См. [решение и проверку](../review/closure-8.10.1.md). Номер ADR и исходный CR не изменены.
