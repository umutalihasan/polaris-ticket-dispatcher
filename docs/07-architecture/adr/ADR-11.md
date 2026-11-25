# ADR-11. Transaction-Aware Adaptive Retry

Дата: 25.11.2026. Статус: принято автором на уровне проектирования; реализация не подтверждена.

Владелец: Ягджиоглу Умут (UMUT YAĞCIOĞLU).

## Контекст и решение

Один владелец retry на границу, ограниченные попытки, key/fingerprint, сверка unknown.

## Рассмотренные альтернативы

Manual only, backoff only, deferred retries.

## Причина и последствия

Нет неконтролируемого повторения записи; нужна строгая область key.

## Проверка

QA-03, FF-11.

См. [техническую архитектуру](../design.md), [надёжность](../resilience.md) и [план качества](../quality-review.md).

## Визуальные материалы

### Transaction-Aware Adaptive Retry

![Transaction-Aware Adaptive Retry](../assets/workflows/retry-policy.svg)

[Открыть SVG](../assets/workflows/retry-policy.svg)

### Варианты retry architecture

![Варианты retry architecture](../assets/swot/retry-options.svg)

[Открыть SVG](../assets/swot/retry-options.svg)

### Unknown Outcome Reconciliation

![Unknown Outcome Reconciliation](../assets/workflows/unknown-outcome.svg)

[Открыть SVG](../assets/workflows/unknown-outcome.svg)

### Retry amplification / snapshot

![Retry amplification / snapshot](../assets/quality-review/retry-amplification.svg)

[Открыть SVG](../assets/quality-review/retry-amplification.svg)
