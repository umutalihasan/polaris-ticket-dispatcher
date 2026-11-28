# Практикум №8 - API, хранилище и интерфейс


**28.11.2026:** две Polaris модели сохранены; runtime integration и final acceptance открыты. [Текущий статус](../backlog.md#current-status). Требования и исходные ADR сохраняются.

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** 8R.8: два одновременно доступных профиля, один Core, ML Service, PostgreSQL и React. V1 сохраняется для Polaris; v2 обслуживает оба профиля. Runtime ещё не реализован; интеграция №10, конкурентные и fault tests №12, финальная оценка №13. [Актуальные контракты и схема](dual-profile/README.md), [проверки](dual-profile/closure-8R8.md), [новый прототип](dual-profile/prototype/index.html). Ниже исторические ссылки v1.

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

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
Технический baseline №8 сохранён в commit 044dc1a; локальные проверки уточнены в 8.10.2. 68 кратких ADR восстановлены из одобренных названий; 13 существующих ADR не заменяются. Исходные полные ADR, альтернативы и матрицы не доступны. Пример train, лимиты и provenance №6 подтверждены; peer review открыт. SQL smoke пройден; runtime API не проверялся.

[8.10.1 - Final Data Contract Integration](review/closure-8.10.1.md).

<!-- POLARIS-08-10-2-links:BEGIN -->
## Дополнительная проверка

Итог: исторические SHA-256 train/validation совпали с метаданными commit `83ed27e0e541dc9db507c82d517fffcbba3ca981`; PostgreSQL 17.9 DDL + smoke прошли (exit code 0). Holdout не читался. Независимый peer review и недоступные оригиналы ADR остаются открытыми.

[Итоговый контроль](review/final-review-8.10.2.md) · [Локальные доказательства](review/local-evidence-8.10.2.json) · [Обоснования ADR](review/adr-rationale-8.10.2.md) · [Форма рецензента](review/peer-review-form.md).
<!-- POLARIS-08-10-2-links:END -->
