# Risk register & heatmap

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** Исходные риски остаются. [Дополнительные dual-profile риски](../dual-profile/consistency.md): cross-profile access, bundle mismatch, conditional gate, cache scope.

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

Оценки субъективные, target не измерен.

| ID | Риск | Initial P×I | Target P×I | Mitigation |
| --- | --- | --- | --- | --- |
| R01 | Unknown outcome | 4×5=20 | 2×5=10 | CR-13,19–22 |
| R02 | Duplicate effect | 4×5=20 | 2×5=10 | CR-12,21 |
| R03 | Deadline race | 4×5=20 | 2×4=8 | CR-09–11 |
| R04 | Lost update | 3×5=15 | 1×5=5 | CR-07,12 |
| R05 | Session leak | 3×5=15 | 1×5=5 | CR-15,16,22 |
| R06 | Restore replay | 3×5=15 | 1×5=5 | CR-14 |
| R07 | Contract drift | 4×4=16 | 2×3=6 | CR-01–06 |
| R08 | Overengineering | 5×4=20 | 3×4=12 | P0 scope |
| R09 | Model incompatibility | 3×4=12 | 1×4=4 | CR-06 |
| R10 | Compute saturation | 4×4=16 | 2×4=8 | CR-23 |
| R11 | Journal loss | 3×4=12 | 3×3=9 | CR-21,22 |
| R12 | Wrong basis | 3×4=12 | 1×4=4 | CR-17,18 |

| Impact / Probability | 1 | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| 5 | - | - | R04, R05, R06 | R01, R02, R03 | - |
| 4 | - | - | R09, R11, R12 | R07, R10 | R08 |
| 3 | - | - | - | - | - |
| 2 | - | - | - | - | - |
| 1 | - | - | - | - | - |


![Диаграмма](../assets/40-risk-heatmap.svg)
