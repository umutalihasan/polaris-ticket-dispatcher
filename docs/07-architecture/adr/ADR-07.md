# ADR-07. Transactional CQRS + Versioned History

Дата: 25.11.2026. Статус: принято автором на уровне проектирования; реализация не подтверждена.

Владелец: Ягджиоглу Умут (UMUT YAĞCIOĞLU).

## Контекст и решение

PostgreSQL, ORM для команд, Core для запросов, append-only + optimistic locking. Одна БД.

## Рассмотренные альтернативы

SQLite, traditional relational, physical CQRS, event sourcing.

## Причина и последствия

История и целостность, конкуренция; нужен тест реальной БД.

## Проверка

QA-03–04, FF-11–13.

См. [техническую архитектуру](../design.md), [надёжность](../resilience.md) и [план качества](../quality-review.md).
