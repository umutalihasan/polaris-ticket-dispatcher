# ADR-29 · Minimal Typed Dual-Result Contract

**Статус:** принято на уровне проектирования. Восстановленная карточка, не оригинальный ADR.

**Решение:** Minimal Typed Dual-Result Contract.

**Ревизия 8.8:**

- CR-01: Единая runtime validation policy.
- CR-02: Разделение training preprocessing и runtime admission.
- CR-06: Score/model provenance, trusted artifact source.

**Проверка:** см. [baseline](../baseline.md), [реестр поправок](../review/corrections.md) и [fitness functions](../review/fitness-functions.md). Исходные альтернативы, оценки и точные последствия следует перенести из первоначального ADR при слиянии.

**Уточнение 8.10.1:** приняты пределы 128/2048 Unicode code points, 32768 bytes; 422 для поля, 413 до admission без подтверждения исхода прежней команды. Пример TCK-000054, прогноз имитирован, scores null. См. [решение и проверку](../review/closure-8.10.1.md). Номер ADR и исходный CR не изменены.
