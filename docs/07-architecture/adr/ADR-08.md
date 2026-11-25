# ADR-08. Versioned Hexagonal Inference Graph

Дата: 25.11.2026. Статус: принято автором на уровне проектирования; реализация не подтверждена.

Владелец: Ягджиоглу Умут (UMUT YAĞCIOĞLU).

## Контекст и решение

Два fitted pipeline, sequential default + parallel strategy, versioned file registry, restart/rollback, All-or-Nothing.

## Рассмотренные альтернативы

Shared TF-IDF, cascade, отдельный сервис на модель, MLflow/hot swap.

## Причина и последствия

Модель заменяется независимо; проверка bundle и совместимости.

## Проверка

QA-07–09, FF-14, FF-16, FF-18–19.

См. [техническую архитектуру](../design.md), [надёжность](../resilience.md) и [план качества](../quality-review.md).
