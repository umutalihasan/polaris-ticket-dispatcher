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

## Визуальные материалы

### Transactional CQRS + Versioned History

![Transactional CQRS + Versioned History](../assets/architecture/database-cqrs.svg)

[Открыть SVG](../assets/architecture/database-cqrs.svg)

### Логическая ER-модель

![Логическая ER-модель](../assets/architecture/database-er.svg)

[Открыть SVG](../assets/architecture/database-er.svg)

### Optimistic Locking + Append-Only

![Optimistic Locking + Append-Only](../assets/workflows/optimistic-locking.svg)

[Открыть SVG](../assets/workflows/optimistic-locking.svg)

### Варианты архитектуры хранения

![Варианты архитектуры хранения](../assets/swot/database-options.svg)

[Открыть SVG](../assets/swot/database-options.svg)

### Database engine / persistence

![Database engine / persistence](../assets/swot/database-engine-options.svg)

[Открыть SVG](../assets/swot/database-engine-options.svg)

### Матрица архитектуры хранения

![Матрица архитектуры хранения](../assets/decision-matrices/database-matrix.svg)

[Открыть SVG](../assets/decision-matrices/database-matrix.svg)

### Database / Weighted Decision

![Database / Weighted Decision](../assets/decision-matrices/database-weighted.svg)

[Открыть SVG](../assets/decision-matrices/database-weighted.svg)
