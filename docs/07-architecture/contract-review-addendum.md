# Дополнение к ADR-01–13 после review 8.8

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** Исторические CR01..23 сохраняются. Актуальные расширения: [7R](dual-profile-addendum.md), [DP-CT01..20](../08-api-storage-ui/dual-profile/README.md).

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

Согласованные уточнения вступают в силу для реализации, не заменяя исходные тексты ADR. Оригиналы №7 сохраняются; названия ADR-03 (Workflow-Oriented Resilient Pipeline) и ADR-09 (Policy-Based Recovery-Oriented Resilience) восстановлены из прежнего списка решений; оригинальные тексты и история альтернатив требуют сверки. При расхождении в деталях действует [baseline 8.8](../08-api-storage-ui/baseline.md) и [полный реестр поправок](../08-api-storage-ui/review/corrections.md).

| ADR №7 | Уточнение |
|---|---|
| 01–04 | Сохранить hybrid, hexagonal/vertical slice, use-case ports; P0 ограничен основным workflow. Не вводить универсальный workflow engine. |
| 05 | Core - единственная business/auth граница; terminal outcome фиксируется транзакционно, ML отказ не блокирует ручное решение. |
| 06 | XState управляет workflow/draft, Query - server projection; один bridge, scoped registry, fencing (CR-18–22). |
| 07 | CR-03,05,07–12: decimal string revision в API, composite FK, CAS, snapshot detail, единый lock order и atomic terminalization. |
| 08 | CR-06,23: trusted immutable bundle, независимые raw scores, sequential default, all-or-nothing, capacity до фактического завершения. |
| 09 | CR-13,23: outcome неизвестен при потере ответа; единый deadline/retry budget, минимальные breaker/bulkhead. |
| 10 | CR-10,11,14,22: durable terminalization, bounded reconciliation, restore fencing. |
| 11 | CR-12,13,23: retry только после доказанного rollback в пределах бюджета; никакого blind retry при unknown commit или conflict. |
| 12 | CR-23: privacy-aware structured logs и базовые метрики P0; полный telemetry stack отложен. |
| 13 | CR-14: maintenance restore, stop writers, новый случайный epoch, invalidation sessions; PITR отложен до потребности. |

Все 23 поправки применяются к связанным контрактам; карта выше поясняет влияние на №7 и не меняет нумерацию. Это дополнение, а не заявление о сверке каждого оригинального ADR.
