# Требования Практикума №8

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** Обязательный учебный кейс Polaris сохраняется; Endava является расширением, не заменой требований преподавателя. [8R.8](../dual-profile/README.md).

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

Источник: «Практикум № 8. API, хранилище и интерфейс диспетчера.pptx», слайды 4–11.

| Слайд | Требование | Артефакт | Статус |
| --- | --- | --- | --- |
| 04 | Совместимость с №7 | baseline.md / 01-system | Проект |
| 04 | Обезличенная заявка из train | examples/train-example.md | Выбран TCK-000054 по локальному отчёту; provenance №6 требует сверки |
| 04 | CSV/form fields | domain.md / 02-domain-mapping | Проект |
| 05 | POST tickets 201/422 и пробелы | public-api.md / validation-error.json | Проект |
| 06 | Три записи, связи ticket_id | database/schema.sql / 16-erd | Проект |
| 07 | Timeout → reload → manual | review/dry-run.md / prototype | Сценарий, не runtime |
| 08 | Predict / PUT decision / GET detail | OpenAPI + examples | Проект |
| 08 | 404/503 examples | not-found.json / model-timeout.json | Проект |
| 09 | Три состояния, источники полей | 32–37 UI SVG + prototype | Макеты |
| 09–10 | Независимый peer review | review/peer-review.md | Не проведён |
| 10 | Сверка ID и полей | review/dry-run.md | Desk review |
| 11 | Repository + owners | review/open-items.md | Нужно слияние |
| 11 | Где исходный прогноз? | README.md / dry-run | Ответ готов |
