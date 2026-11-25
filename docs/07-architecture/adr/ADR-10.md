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

## Визуальные материалы

### Durable Operation State

![Durable Operation State](../assets/workflows/operation-state.svg)

### Startup / Periodic Reconciliation

![Startup / Periodic Reconciliation](../assets/workflows/recovery-supervisor.svg)

### Варианты recovery architecture

![Startup + Periodic](../assets/swot/recovery-options/03.svg)

[Все варианты и SWOT](../assets/swot/recovery-options.svg)

### Recovery / Finalization Race

![Recovery / Finalization Race](../assets/workflows/recovery-race.svg)

