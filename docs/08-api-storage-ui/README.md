# Практикум №8 — API, хранилище и интерфейс

POLARIS · проектная документация (8.9 + 8.10 + 8.10.1). Оператор может изменить подразделение и приоритет, а система сохраняет исходный прогноз и итоговое решение как отдельные записи. Исходный прогноз находится в `predictions`, связанном через `decisions.prediction_id`; GET detail показывает basis отдельно.

![Architecture](assets/01-system.svg)

## Навигация
- [Baseline](baseline.md)
- [81 ADR index](adr-index.md)
- [Domain](domain.md)
- [Public API](public-api.md)
- [Internal ML](internal-ml.md)
- [Database DDL](database/schema.sql)
- [Transactions](database/transactions.md)
- [Errors & reliability](error-contract.md)
- [Security](security.md)
- [Design system](design-system.md)
- [Frontend statechart](frontend-statechart.md)
- [Prototype](prototypes/operator-workspace/index.html)
- [SVG index (42)](svg-index.md)
- [Requirements](review/requirements.md)
- [Corrections (23)](review/corrections.md)
- [Fitness functions (25)](review/fitness-functions.md)
- [Consistency](review/consistency.md)
- [Closure 8.10](review/closure-8.10.md)
- [Матрицы решений 8.7](review/decision-matrices-8.7.md)
- [SQL smoke-check](database/smoke-check.sql)
- [Risk register](review/risks.md)
- [SWOT](review/swot.md)
- [Dry-run](review/dry-run.md)
- [Peer review](review/peer-review.md)
- [Open items](review/open-items.md)
- [Train example](examples/train-example.md)

## Проверка пакета
[Результаты статических и браузерных проверок](review/package-verification.md).

## Статус
Пакет для слияния, не проверенный commit. 68 кратких ADR восстановлены из одобренных названий; 13 существующих ADR не заменяются. Исходные полные ADR, альтернативы и матрицы не доступны. Пример train и лимиты утверждены; provenance №6 и peer review открыты. Runtime tests не заявлены.

[8.10.1 — Final Data Contract Integration](review/closure-8.10.1.md).
