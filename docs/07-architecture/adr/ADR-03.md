# ADR-03. Workflow-Oriented Resilient Pipeline

Дата: 25.11.2026. Статус: принято автором на уровне проектирования; реализация не подтверждена.

Владелец: Ягджиоглу Умут (UMUT YAĞCIOĞLU).

## Контекст и решение

Синхронная логика request-response через REST/JSON, async I/O. Прогноз сохраняется между двумя короткими UoW; ML вызов вне транзакции.

## Рассмотренные альтернативы

Прямой вызов без coordinator; queue/event-driven.

## Причина и последствия

Прозрачный workflow и контролируемые ошибки, без broker. Уточнить контракт.

## Проверка

QA-01, QA-05, FF-10.

См. [техническую архитектуру](../design.md), [надёжность](../resilience.md) и [план качества](../quality-review.md).

## Визуальные материалы

### Workflow-Oriented Resilient Pipeline

![Workflow-Oriented Resilient Pipeline](../assets/architecture/workflow-pipeline.svg)

### Варианты координации запросов

![F · Resilient Pipeline](../assets/swot/workflow-options/06.svg)

[Все варианты и SWOT](../assets/swot/workflow-options.svg)

