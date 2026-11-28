# Соответствие материалам курса и журнал решений

<!-- POLARIS-9.7-IMP:BEGIN -->

**28.11.2026.** Завершено 387 fit; две full-train модели Polaris сохранены, synthetic reload2/2. Nested reserve24 нетронут. Bundle, formal validation reload и API integration открыты; Endava targets не достигнуты. [Текущий статус](backlog.md#current-status). Validation/final закрыты.

<!-- POLARIS-9.7-IMP:END -->

<!-- POLARIS-9.6-IMP:BEGIN -->

**9.6.IMP (актуальный статус).** 9.6.IMP: MA01-MA09, PP01-PP08, FE01-FE09, FB01-FB06, RC01-RC07, PU01-PU09. [Реестр](ml.md#research), [verification V01-V18](verification.md#history). [Локальная проверка](verification.md#history).

<!-- POLARIS-9.6-IMP:END -->

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**История 8R.8 (26.11.2026, до 9.6.IMP).** Актуальная трассировка: [AR01..12](architecture.md#architecture), [DP-CT01..20](architecture.md#architecture), [68 ADR impact](architecture.md#adr-registry), [AF/CF/EF/DP verification](verification.md#history), [локальные доказательства](verification.md#history). CR01..23 и CF01..25 сохраняются; новые проверки не заменяют прежние. Старые строки относятся к v1.

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

Учебные презентации предоставлены преподавателем; в публичный репозиторий не включаются. Нумерация в материалах не полностью совпадает с последовательностью: 27.10 обозначено №2 и посвящено «Вектору», 28.10 обозначено №3, но по содержанию это переход на официальный кейс и результат инициации №2 по плану РПД. 03.11 также обозначено №3 и посвящено требованиям. Не считаем их отдельными номерами в плане курса.

| Источник | Слайды | Проверяемый артефакт |
|---|---|---|
| Первый практикум | 7-11 | `01-ai-tools/README.md` - инструменты, риски, этика, RTCFE |
| Первый практикум | 12-15 | Детектор, два промпта и email-тесты |
| Первый практикум | 16-17 | Спецификация скидки, ревью и исправленная реализация |
| Первый практикум | 19-20 | Рефлексия и `01-ai-tools/homework.md` |
| 27.10.26 (№2) | 4-15 | `02-initiation/vector.md` - отдельный тренировочный кейс |
| 28.10 (обложка №3) | 6-10 | `02-initiation/passport.md`, карта сторон, вопросы и MVP |
| 28.10 | 11-15 | Паспорт, `backlog.md`, `risks.md`, README и правила |
| Шаблон Vector Project Passport | 1-10 поля | Десять разделов паспорта для официального кейса; учебный паспорт «Вектора» сохранён отдельно |
| 03.11 (№3) | 5-11 | `03-requirements/requirements.md`, `scenarios.md` |
| 10.11 (№4) | 4-10 | `04-ml-task/README.md` - постановка, baseline, метрики и независимый test |
| 11.11, 17.11, 18.11, №8-9 | Следующие этапы | Используются только для совместимости имён и планирования, не выданы за выполненные практикумы |

## Решения версии 0.1

| ID | Решение | Основание и статус |
|---|---|---|
| D01 | Сквозной проект - диспетчер, «Вектор» - учебная история | 28.10, слайды 6-8 |
| D02 | Индивидуальное выполнение всех ролей | Выбранный формат работы |
| D03 | Polaris v2 как источник | Выбор студента и разрешение преподавателя на открытый набор нужного объёма; фактическая пригодность ещё проверяется |
| D04 | `routing` → `department`, хранить исходные значения | Схема источника; трактовка направления обработки требует согласования |
| D05 | В модели только тема и текст; две независимые цели | №4, слайды 6-8; №9, условия эксперимента |
| D06 | Ровно 2 000 финальных test, Macro F1 ≥0,72 и recall critical ≥0,80 | №4, слайд 9 и №9; порог Macro F1 для обеих целей - строгое проектное уточнение |
| D07 | Не обучать модель и не публиковать данные в версии 0.1 | Разделение практикумов; этапы №5-6 и №9 впереди |
| D08 | Пустую историческую тему оценить отдельно от обязательных полей UI | В просмотре источника пустые темы существуют; №8 требует обе строки в форме |
| D09 | Markdown вместо Word для паспорта и отчёта №1 | Десять полей шаблона сохранены; удобство Git. Если преподавателю нужен отдельный PDF/Word, потребуется экспорт |

## Что проверить перед сдачей

- Студент повторяет упражнения №1 самостоятельно, проверяет код и может объяснить границы решения.
- Преподаватель подтверждает трактовку маршрутов и порог для двух моделей; вопросы не выдаются за ответы.
- После загрузки в GitHub проверяется доступ преподавателя. Ссылка и коммит появятся только после действий владельца.
- Следующий результат - паспорт данных №5, а не утверждение о готовой модели.

## Дополнение версии 0.2

| Источник | Слайды | Артефакт |
|---|---|---|
| 11.11 (№5) | 5-7 | `05-data-quality/quality-report.md`, `../notebooks/05_data_quality.ipynb` |
| 11.11 (№5) | 8-10 | `05-data-quality/data-card.md`, `05-data-quality/defects.md`, `05-data-quality/cleaning-plan.md`, `../src/data_pipeline.py` |
| 17.11 (№6) | 5-7 | `06-eda/README.md`, `06-eda/findings.md`, `../notebooks/06_eda.ipynb` |
| 17.11 (№6) | 8-10 | `06-eda/split-plan.md`, `../reports/split_metadata.json`, 5 графиков |

D10: повторный body удаляем при совпадении обеих меток; исходный CSV не меняем. D11: резервируем 2 000 test, сохраняем события целиком, стратифицируем оставшиеся одиночные строки. EDA только по train + validation. Следующий этап №7.

<!-- POLARIS-08-9:BEGIN -->
## Изменения трассировки - практикум №8

Ссылки дополняют исходный реестр требований; новые идентификаторы не заменяют ранее принятые требования. Источник: слайды 4-11 практикума №8.

| Область | Артефакт | Связанные проверки |
|---|---|---|
| Domain / validation | [Domain](architecture.md#architecture), [policy](../contracts/validation-policy.json) | CF-01-04 |
| REST / internal ML | [Public](../contracts/public-api.openapi.yaml), [Internal](../contracts/internal-ml.openapi.yaml) | CF-01-04, 11-13, 22 |
| Хранилище и транзакции | [DDL](architecture.md#architecture), [transactions](architecture.md#architecture) | CF-05-14 |
| Reliability / security | [Errors](architecture.md#architecture), [Security](architecture.md#architecture) | CF-08-15, 20-24 |
| Human-in-the-loop | [UI](architecture.md#architecture), [statechart](architecture.md#architecture) | CF-15-20, 25 |
| Сквозной сценарий | [Dry-run](architecture.md#architecture) | Проектный walkthrough, не E2E runtime |

Полные таблицы: [слайды → артефакты](architecture.md#architecture), [ADR-01-81](architecture.md#adr-registry), [CR-01-23 → ADR](architecture.md#architecture), [CF-01-25](architecture.md#architecture). Статусы проектных и runtime-проверок различаются. Открытые требования не считаются выполненными.
<!-- POLARIS-08-9:END -->

<!-- POLARIS-08-10:BEGIN -->
## Closure 8.10

[Реестр V-01-16](verification.md#history) связывает обнаруженные нарушения с contracts, DDL, UI и проверками. 81 ADR, CR-01-23 и CF-01-25 сохранены; [12 матриц 8.7](architecture.md#architecture) восстановлены. Не считать статические проверки runtime acceptance.
<!-- POLARIS-08-10:END -->

<!-- POLARIS-08-10-1:BEGIN -->
## Уточнение 8.10.1

CR-01/02/06/13/17/18: [data evidence](architecture.md#architecture), [train](architecture.md#architecture), [closure](verification.md#history); CF-02/03/06/17 - статические assertions, runtime остаётся открытым.
<!-- POLARIS-08-10-1:END -->

<!-- POLARIS-08-10-2-adr:BEGIN -->
## Дополнение 8.10.2

[Обоснования ADR-01..81](architecture.md#adr-registry) являются новым пояснением, не архивом оригиналов. CR-01/02 и CF-02/03: [исторические хеши](architecture.md#architecture); проверка ограничений SQL: [smoke](architecture.md#architecture), [результат](architecture.md#architecture). Полное выполнение CF-01-25 не заявлено.
<!-- POLARIS-08-10-2-adr:END -->

## №9, состояние 28.11.2026

| Слайды | Evidence | Статус |
|---|---|---|
|5-14|[Baseline](verification.md#history)|Пять строк и historical notebook review готовы|
|16|[D02D](ml.md#research)|Train-only diagnostic complete; не independent acceptance|
|17-18|[Polaris F0](ml.md#research)|Approved pair, два saved full-train models/metadata|
|19|Тот же разрешённый validation record|Открыто; synthetic2/2 не заменяет formal check|
|20; №10|Bundle, notebook/error case, API handoff|Открыто; [задачи](backlog.md#current-status)|

NFR04: raw data/models/handoff не коммитятся. ML05: final остаётся закрытым.
FR06: SVC confidence=null, probabilities не выдумываются. Runtime NFR01 не подтверждён.
