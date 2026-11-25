# ADR-05. Resilient Hybrid ASGI

Дата: 25.11.2026. Статус: принято автором на уровне проектирования; реализация не подтверждена.

Владелец: Ягджиоглу Умут (UMUT YAĞCIOĞLU).

## Контекст и решение

FastAPI, async I/O, blocking compute вне event loop, явная capacity.

## Рассмотренные альтернативы

Полностью sync backend, unbounded async execution.

## Причина и последствия

Отзывчивость под нагрузкой требует измерения и ограничений ресурсов.

## Проверка

QA-05–06, FF-16.

См. [техническую архитектуру](../design.md), [надёжность](../resilience.md) и [план качества](../quality-review.md).

## Визуальные материалы

### Resilient Hybrid ASGI

![Resilient Hybrid ASGI](../assets/architecture/backend-asgi.svg)

[Открыть SVG](../assets/architecture/backend-asgi.svg)

### Варианты ASGI backend

![Варианты ASGI backend](../assets/swot/backend-options.svg)

[Открыть SVG](../assets/swot/backend-options.svg)
