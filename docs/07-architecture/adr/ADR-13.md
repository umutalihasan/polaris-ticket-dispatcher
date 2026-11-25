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
