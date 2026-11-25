# Architecture SWOT & scope review

**S:** явные границы, атомарность, immutable provenance, human-in-loop. **W:** стоимость command registry, recovery и тестов для одного разработчика. **O:** воспроизводимые контракты и поэтапное расширение. **T:** overengineering, stale cache, гонки, ошибки авторизации.

P0/P1/P2: [baseline](../baseline.md). Первоначальные численные weighted decision matrices отсутствуют: не восстанавливать оценки произвольно. Сохранить оригинальные матрицы при merge.

| Решение | P0 | Причина |
|---|---|---|
| Data integrity | Полностью | Нельзя жертвовать корректностью |
| Full history | P1 | Basis view достаточно для №8 |
| Parallel ML | P1 | Нужен benchmark |
| Telemetry stack/PITR | P2 | Прогрессивное внедрение |


![Диаграмма](../assets/41-swot.svg)
