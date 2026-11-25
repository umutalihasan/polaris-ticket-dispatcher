# ADR-01. Hybrid Architecture

Дата: 25.11.2026. Статус: принято автором на уровне проектирования; реализация не подтверждена.

Владелец: Ягджиоглу Умут (UMUT YAĞCIOĞLU).

## Контекст и решение

Модульный монолит Core + отдельный ML service. БД только у Core.

## Рассмотренные альтернативы

Один монолит; микросервисы по функциям.

## Причина и последствия

Независимый lifecycle модели и ручная обработка при отказе ML. Дополнительный HTTP и второй процесс.

## Проверка

QA-01, FF-03, FF-04; согласование гибрида с преподавателем открыто.

См. [техническую архитектуру](../design.md), [надёжность](../resilience.md) и [план качества](../quality-review.md).

## Визуальные материалы

### Hybrid Architecture

![Hybrid Architecture](../assets/architecture/system-overview.svg)

[Открыть SVG](../assets/architecture/system-overview.svg)

### Варианты системной архитектуры

![Варианты системной архитектуры](../assets/swot/system-options.svg)

[Открыть SVG](../assets/swot/system-options.svg)
