# ADR-12. Progressive OpenTelemetry-Native Observability

Дата: 25.11.2026. Статус: принято автором на уровне проектирования; реализация не подтверждена.

Владелец: Ягджиоглу Умут (UMUT YAĞCIOĞLU).

## Контекст и решение

Structured logs + OTel, development/monitoring/full profiles.

## Рассмотренные альтернативы

Local logs only, обязательный full stack.

## Причина и последствия

Диагностика без обязательной зависимости от collector; overhead измерить.

## Проверка

QA-13, FF-17.

См. [техническую архитектуру](../design.md), [надёжность](../resilience.md) и [план качества](../quality-review.md).
