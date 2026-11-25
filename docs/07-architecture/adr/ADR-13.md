# ADR-13. Multi-Layered Backup & Recovery

Дата: 25.11.2026. Статус: принято автором на уровне проектирования; реализация не подтверждена.

Владелец: Ягджиоглу Умут (UMUT YAĞCIOĞLU).

## Контекст и решение

Persistent volume, logical backup, physical backup + WAL/PITR, независимые artifact copies; поэтапно.

## Рассмотренные альтернативы

Volume only, logical only, warm standby / automatic HA.

## Причина и последствия

Низкий потенциальный RPO, сложность restore; Recovery Epoch после restore.

## Проверка

QA-14, FF-22.

См. [техническую архитектуру](../design.md), [надёжность](../resilience.md) и [план качества](../quality-review.md).

## Визуальные материалы

### Multi-Layered Backup & Recovery

![Multi-Layered Backup & Recovery](../assets/architecture/backup-recovery.svg)

[Открыть SVG](../assets/architecture/backup-recovery.svg)

### Варианты disaster recovery

![Варианты disaster recovery](../assets/swot/disaster-options.svg)

[Открыть SVG](../assets/swot/disaster-options.svg)

### Recovery Point / Recovery Time

![Recovery Point / Recovery Time](../assets/quality-review/rpo-rto.svg)

[Открыть SVG](../assets/quality-review/rpo-rto.svg)

### Recovery Epoch / после PITR

![Recovery Epoch / после PITR](../assets/workflows/recovery-epoch.svg)

[Открыть SVG](../assets/workflows/recovery-epoch.svg)

### Logical Backup Interval / snapshot

![Logical Backup Interval / snapshot](../assets/quality-review/backup-interval.svg)

[Открыть SVG](../assets/quality-review/backup-interval.svg)
