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

[Открыть SVG](../assets/architecture/ml-graph.svg)

### Training / Serving Separation

![Training / Serving Separation](../assets/workflows/ml-training.svg)

[Открыть SVG](../assets/workflows/ml-training.svg)

### Restart-Based Deployment + Rollback

![Restart-Based Deployment + Rollback](../assets/workflows/ml-lifecycle.svg)

[Открыть SVG](../assets/workflows/ml-lifecycle.svg)

### Bounded Compute / Admission

![Bounded Compute / Admission](../assets/workflows/ml-compute.svg)

[Открыть SVG](../assets/workflows/ml-compute.svg)

### Варианты inference architecture

![Варианты inference architecture](../assets/swot/ml-options.svg)

[Открыть SVG](../assets/swot/ml-options.svg)

### Варианты model registry / deployment

![Варианты model registry / deployment](../assets/swot/ml-lifecycle-options.svg)

[Открыть SVG](../assets/swot/ml-lifecycle-options.svg)

### Матрица ML architecture

![Матрица ML architecture](../assets/decision-matrices/ml-matrix.svg)

[Открыть SVG](../assets/decision-matrices/ml-matrix.svg)

### Sequential vs Parallel / snapshot

![Sequential vs Parallel / snapshot](../assets/quality-review/execution-example.svg)

[Открыть SVG](../assets/quality-review/execution-example.svg)

### All-or-Nothing / snapshot

![All-or-Nothing / snapshot](../assets/quality-review/all-or-nothing.svg)

[Открыть SVG](../assets/quality-review/all-or-nothing.svg)

### Execution Strategy Pattern

![Execution Strategy Pattern](../assets/workflows/execution-strategies.svg)

[Открыть SVG](../assets/workflows/execution-strategies.svg)

### Model Confidence / snapshot

![Model Confidence / snapshot](../assets/quality-review/confidence-example.svg)

[Открыть SVG](../assets/quality-review/confidence-example.svg)

### ML / Weighted Decision

![ML / Weighted Decision](../assets/decision-matrices/ml-weighted.svg)

[Открыть SVG](../assets/decision-matrices/ml-weighted.svg)
