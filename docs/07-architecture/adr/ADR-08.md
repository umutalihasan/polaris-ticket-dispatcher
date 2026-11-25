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

## Визуальные материалы

### Versioned Hexagonal Inference Graph

![Versioned Hexagonal Inference Graph](../assets/architecture/ml-graph.svg)

### Training / Serving Separation

![Training / Serving Separation](../assets/workflows/ml-training.svg)

### Restart-Based Deployment + Rollback

![Restart-Based Deployment + Rollback](../assets/workflows/ml-lifecycle.svg)

### Bounded Compute / Admission

![Bounded Compute / Admission](../assets/workflows/ml-compute.svg)

### Варианты inference architecture

![G · Versioned Hexagonal Graph](../assets/swot/ml-options/07.svg)

[Все варианты и SWOT](../assets/swot/ml-options.svg)

### Варианты model registry / deployment

![File-Based Registry](../assets/swot/ml-lifecycle-options/01.svg)

![Restart + Rollback](../assets/swot/ml-lifecycle-options/04.svg)

[Все варианты и SWOT](../assets/swot/ml-lifecycle-options.svg)

### Матрица ML architecture

![Матрица ML architecture](../assets/decision-matrices/ml-matrix.svg)

### Sequential vs Parallel / snapshot

![Sequential vs Parallel / snapshot](../assets/quality-review/execution-example.svg)

### All-or-Nothing / snapshot

![All-or-Nothing / snapshot](../assets/quality-review/all-or-nothing.svg)

### Execution Strategy Pattern

![Execution Strategy Pattern](../assets/workflows/execution-strategies.svg)

### Model Confidence / snapshot

![Model Confidence / snapshot](../assets/quality-review/confidence-example.svg)

### ML / Weighted Decision

![ML / Weighted Decision](../assets/decision-matrices/ml-weighted.svg)

