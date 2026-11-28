# Матрица согласованности и рисков

| ID | Граница | Обязательство | Проверка |
|---|---|---|---|
| DC01 | Route/Core/DB | profile binding на каждом запросе | DP01/03 |
| DC02 | API/ML | profile ответа равен profile ticket | DP04/10 |
| DC03 | ML/DB | required tasks, domain labels и bundle provenance | DP05/09 |
| DC04 | DB/UI | immutable prediction и basis | DP06/16 |
| DC05 | Decision/UI/SQL | type 0 urgency; type 1 null | DP07/08 |
| DC06 | Command/API | global key, profile и major в fingerprint | DP13/17 |
| DC07 | Session/Query | principal, epoch, scope и revision fences | DP15/17 |
| DC08 | Artifact/ML | trusted activation до deserialization | DP10/11 |
| DC09 | Data/ML | frozen development splits, no holdout access | DP19 |
| DC10 | Runtime/Storage | только runtime tickets и approved bundle | DP18/20 |

| Риск | P x I (экспертная оценка) | Контроль |
|---|---|---|
| Cross-profile access | 4 x 5 | backend scope + composite FK |
| Wrong bundle | 4 x 5 | trusted per-profile gate |
| Unknown semantics | 5 x 4 | native codes, academic demo |
| Gate propagation | 4 x 4 | oracle/cascade separately |
| CAS / idempotency | 3 x 5 | replay-first, lock order |
| Shared process | 2 x 4 | manual-only both |
| Privacy | 3 x 5 | private artifacts, aggregate reporting |
| Overengineering | 4 x 4 | two typed variants, no plugin platform |

Оценки не являются измеренными вероятностями. Shared runtime обязателен; research-only и startup-only не соответствуют принятому требованию. Отдельные приложения отклонены из-за дублирования. Checked single-table variants выбраны вместо JSONB payload/EAV и extension tables для двух профилей. JSONB допускается только для узкой структурированной model provenance, не для domain payload.
