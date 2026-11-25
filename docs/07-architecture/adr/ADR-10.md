# ADR-10. Durable State + Startup/Periodic Reconciliation

Дата: 25.11.2026. Статус: принято автором на уровне проектирования; реализация не подтверждена.

Владелец: Ягджиоглу Умут (UMUT YAĞCIOĞLU).

## Контекст и решение

Persistent operation state, условные terminal updates, Supervisor в Core.

## Рассмотренные альтернативы

Manual recovery, durable execution engine.

## Причина и последствия

Короткий recovery без повторного inference; риск гонки.

## Проверка

QA-02, FF-15.

См. [техническую архитектуру](../design.md), [надёжность](../resilience.md) и [план качества](../quality-review.md).
