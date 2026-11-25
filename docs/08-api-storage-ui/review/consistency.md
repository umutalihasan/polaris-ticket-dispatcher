# Cross-layer consistency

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
