# ADR-04. Use-Case-Specific Ports + Unit of Work

Дата: 25.11.2026. Статус: принято автором на уровне проектирования; реализация не подтверждена.

Владелец: Ягджиоглу Умут (UMUT YAĞCIOĞLU).

## Контекст и решение

Порты сценариев, единая абстракция границы транзакции; SQLAlchemy выполняет commit/rollback.

## Рассмотренные альтернативы

Generic repository, active record, прямой доступ к БД.

## Причина и последствия

Контролируемые операции, меньше связности; не дублировать ORM.

## Проверка

FF-02, FF-10–13.

См. [техническую архитектуру](../design.md), [надёжность](../resilience.md) и [план качества](../quality-review.md).

## Визуальные материалы

### Use-Case-Specific Ports + Unit of Work

![Use-Case-Specific Ports + Unit of Work](../assets/architecture/ports-uow.svg)

[Открыть SVG](../assets/architecture/ports-uow.svg)

### Варианты доступа к данным

![Варианты доступа к данным](../assets/swot/persistence-options.svg)

[Открыть SVG](../assets/swot/persistence-options.svg)
