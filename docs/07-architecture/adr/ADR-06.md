# ADR-06. Resilient Workflow FSD

Дата: 25.11.2026. Статус: принято автором на уровне проектирования; реализация не подтверждена.

Владелец: Ягджиоглу Умут (UMUT YAĞCIOĞLU).

## Контекст и решение

React + TypeScript strict, CSR, XState parallel hierarchical statechart, TanStack Query, typed API.

## Рассмотренные альтернативы

Workflow FSD без расширенной recovery, другие state stores.

## Причина и последствия

Раздельное владение server state и черновиком; сложность координации.

## Проверка

QA-12, FF-06; UI tests.

См. [техническую архитектуру](../design.md), [надёжность](../resilience.md) и [план качества](../quality-review.md).

## Визуальные материалы

### Resilient Workflow-Oriented FSD

![Resilient Workflow-Oriented FSD](../assets/architecture/frontend-fsd.svg)

[Открыть SVG](../assets/architecture/frontend-fsd.svg)

### Parallel Hierarchical Statechart

![Parallel Hierarchical Statechart](../assets/architecture/frontend-statechart.svg)

[Открыть SVG](../assets/architecture/frontend-statechart.svg)

### Варианты frontend architecture

![Варианты frontend architecture](../assets/swot/frontend-options.svg)

[Открыть SVG](../assets/swot/frontend-options.svg)
