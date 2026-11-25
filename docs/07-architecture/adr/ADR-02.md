# ADR-02. Hexagonal + Vertical Slice

Дата: 25.11.2026. Статус: принято автором на уровне проектирования; реализация не подтверждена.

Владелец: Ягджиоглу Умут (UMUT YAĞCIOĞLU).

## Контекст и решение

Четыре вертикальных сценария и ports/adapters; чистый domain.

## Рассмотренные альтернативы

Layered, Clean, лёгкий Hexagonal.

## Причина и последствия

Изолированные изменения и тестирование. Не создавать порт для каждой функции.

## Проверка

FF-01, FF-02, FF-05, FF-07.

См. [техническую архитектуру](../design.md), [надёжность](../resilience.md) и [план качества](../quality-review.md).

## Визуальные материалы

### Hexagonal + Vertical Slice

![Hexagonal + Vertical Slice](../assets/architecture/hexagonal-vertical-slice.svg)

### Варианты внутренней архитектуры

![Hexagonal + Vertical Slice](../assets/swot/internal-options/04.svg)

[Все варианты и SWOT](../assets/swot/internal-options.svg)

