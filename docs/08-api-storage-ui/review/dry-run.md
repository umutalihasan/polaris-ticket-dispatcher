# Сквозная проверка контракта

Заявка из train TCK-000054; прогноз и решение имитированы; реальные HTTP/DB вызовы не выполнялись. Идентификаторы полных примеров в JSON согласованы.

| Шаг | Client | API | Storage |
|---|---|---|---|
| 1 | Ввод subject/text | POST tickets → 201 | ticket T, version 0 |
| 2 | Запрос прогноза | POST predict → 200 | operation O, prediction P medium |
| 3 | High selected | no request | no change |
| 4 | Save | PUT decision → 201, expected_version "0" | D v1 high, basis P |
| 5 | Reload | GET detail → 200 | T + O + P medium + D high + basis P |
| 6 | New inference timeout | 503 MODEL_TIMEOUT (confirmed terminal) | T, old P and D preserved; failed operation |
| 7 | Reload | GET detail | T and latest timeout visible |
| 8 | Explicit manual | PUT decision expected_version "1", prediction_id null → 200 | D2 v2, old D1/P retained |

Проверка пробела: POST subject=valid, text=" " → 422, errors[0].field="text". Unknown ID → 404. Response loss → same-key lookup, no automatic replacement. Concurrent save → 409, preserve draft. Operator can change department and priority; system stores original prediction and final decision independently.

**Где искать исходный прогноз после правки оператора?** В `predictions`; `decisions.prediction_id` ссылается на конкретный прогноз, `decision_basis_prediction` отображает его отдельно от последнего прогноза. При ручном решении ссылка null.

Это tabletop dry-run, не результат интеграционного теста.


![Диаграмма](../assets/42-timeout-sequence.svg)

## Три записи из слайда 6 (один train-сценарий с имитацией прогноза)

Полные UUID находятся в JSON-примерах; сокращения T/O/P/D ниже используются только для читаемости.

| Запись | Поля | Когда и кто записывает |
|---|---|---|
| tickets | T=…0001; subject=Scheduled report didn't send; text=My daily report for our GA4 account is missing again. This is the second time this week it hasn't come through. Can you guys fix this?; version=1 после save | Core после validation, до 201 |
| predictions | P=…0003; ticket=T; operation=…0002; engineering/medium; demo-v1; null/null (имитация) | Core после двух успешных результатов ML; atomic terminalization |
| decisions | D=…0004; ticket=T; basis=P; engineering/high; operator=…0005; revision="1"; 2026-11-26T10:24:00Z | Core после явного Save, CAS и commit |

`manual-decision-request.json` относится к шагу 8 (expected_version="1"); при первой ручной записи без прежнего решения нужен "0". Пример выбран по предоставленному отчёту автора; [provenance](../examples/train-example.md).

Сверх 128/2048 code points → 422 с именем поля; body > 32768 байт → 413 до admission (не доказывает исход предыдущей команды).
