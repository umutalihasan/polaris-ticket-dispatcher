# ADR-09. Policy-Based Recovery-Oriented Resilience

Дата: 25.11.2026. Статус: принято автором на уровне проектирования; реализация не подтверждена.

Владелец: Ягджиоглу Умут (UMUT YAĞCIOĞLU).

## Контекст и решение

Dependency-specific breaker/bulkhead/deadline; ML degraded, DB fail-closed.

## Рассмотренные альтернативы

Defensive only, queue self-healing, HA.

## Причина и последствия

Ограничение каскадных отказов; общий host остаётся риском.

## Проверка

QA-01, QA-06, FF-09, FF-16.

См. [техническую архитектуру](../design.md), [надёжность](../resilience.md) и [план качества](../quality-review.md).

## Визуальные материалы

### Multi-Layered Recovery-Oriented Resilience

![Multi-Layered Recovery-Oriented Resilience](../assets/architecture/resilience-system.svg)

[Открыть SVG](../assets/architecture/resilience-system.svg)

### Circuit Breaker

![Circuit Breaker](../assets/workflows/circuit-breaker.svg)

[Открыть SVG](../assets/workflows/circuit-breaker.svg)

### Варианты системной надёжности

![Варианты системной надёжности](../assets/swot/resilience-options.svg)

[Открыть SVG](../assets/swot/resilience-options.svg)

### Матрица resilience architecture

![Матрица resilience architecture](../assets/decision-matrices/resilience-matrix.svg)

[Открыть SVG](../assets/decision-matrices/resilience-matrix.svg)

### Resilience / Weighted Decision

![Resilience / Weighted Decision](../assets/decision-matrices/resilience-weighted.svg)

[Открыть SVG](../assets/decision-matrices/resilience-weighted.svg)
