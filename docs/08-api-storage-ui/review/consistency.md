# Cross-layer consistency

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** Исходная матрица относится к Polaris v1. [Актуальная dual-profile consistency](../dual-profile/consistency.md).

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

| Правило | Authority | Enforcement / presentation |
| --- | --- | --- |
| Taxonomy & input | Domain | API, ML, DB checks / UI |
| CAS / contextual FK | PostgreSQL | Core use case / UI guard |
| Command outcome | PostgreSQL | Core mapping / registry lookup |
| Auth / epoch | Core + DB | Private network / UI scope |
| Draft | XState | UI only; never mutated by prediction |
| Projection | PostgreSQL | API single statement / Query cache |
| Deadline | Core + DB | ML admission / UI wait |
| Model scores | ML bundle | Core validation / UI provenance |
