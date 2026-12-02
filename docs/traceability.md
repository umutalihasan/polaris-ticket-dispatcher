# Соответствие материалам курса и журнал решений

<!-- POLARIS-9.7-IMP:BEGIN -->

**29.11.2026.** Завершено429 classifier fits, включая3 retrieval banks; последние feature fits3+12+18 учтены отдельно. Последний Endava chi2/HGB cycle и sealed verify завершены; historical fallback сохранён, research_closed_targets_not_met. Пользователь выполнил38 focused tests: OK за27.660s после прежних408 tests. Polaris F4/G1/G2/H сохранены, API integration открыта. Budget0, nested reserve24 нетронут, nested not_run; Endava/overall acceptance_not_met. [Результаты](ml.md#endava-final-results), [текущий статус](backlog.md#current-status). Endava validation и independent final закрыты.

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
| №10, слайды 1–38 | Обычный и ручной маршруты, сверка ID, recovery, передача результата | [Интеграция](10-integration/README.md): 32 tests/build/compare и 38 checks OK; ZIP создан. Обычный и ручной UI-маршруты подтверждены пользователем; independent review открыт |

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

## №9, состояние 29.11.2026

| Слайды | Evidence | Статус |
|---|---|---|
|5-14|[Baseline](verification.md#history)|Пять обязательных Polaris строк и historical notebook review готовы; Endava acceptance не достигнут|
|16|[F3 matrix](ml.md#delivery-f1-f3)|Восемь direct synthetic controls для двух selected models; historical D02D отдельно|
|17-18|[Polaris F0/F1](ml.md#delivery-f1-f3)|Department LR и Priority LinearSVC сохранены, versioned bundle подготовлен; formal freeze открыт|
|19|Тот же разрешённый validation record|Открыто; F0/F2 synthetic save/load не заменяет formal check|
|20; №10|Bundle, notebook/error case, API handoff|Bundle preparation выполнен; notebook/error case/API открыты; [задачи](backlog.md#current-status)|

Точка остановки №9: Polaris 9.7.F3, Endava research 9.7.R7.3. Номер исследования
не является номером слайда. F4 formal freeze, G1 validation, G2 formal reload/error
analysis и H final notebook/submission не выполнены. Endava targets остаются
Macro F1>=0.72 и Oracle/E2E U0 recall>=0.80; dual-profile scope не сокращён.

9.7.F1-F3: [execution evidence](ml.md#delivery-f1-f3) записаны, F3 reviewed_with_limitations.
Bundle preparation, Polaris artifact freeze и overall dual-profile
acceptance разделены. Nested=not_run; Endava/overall=acceptance_not_met. Формальный
freeze, validation, final test и deployment не разрешены.

NFR04: raw data/models/handoff не коммитятся. ML05: final остаётся закрытым.
FR06: SVC confidence=null, probabilities не выдумываются. Runtime NFR01 не подтверждён.

9.7.R7.0-R7.1: [отдельный Endava audit](ml.md#endava-r7) выполнен с открытыми вопросами.
Metadata reconciliation и train diagnostics не закрывают ML acceptance. Новые model
fits не разрешены, reserve24 и закрытые validation/final сохранены. Polaris F2
подтвердил fresh save/load parity на authored synthetic inputs; formal слайд19 открыт.

29.11.2026: R7.1.E1 metadata/cache-lineage и matched-confuser audit выполнен;
50 focused tests OK, 307 Endava fit records mapped, 20 binary payload hashes
проверены пользователем. Status=lineage_reviewed_with_limitations; это zero-fit
continuation, не новый ML experiment или acceptance. F1-F3 и parent R7 v1 сохранены.
Legacy receipts, native semantics/chronology и historical enforcement ограничения
не закрыты. R7.2 design предложен, новый model budget не утверждён.

29.11.2026: R7.2 design подготовлен и sealed verify пройден, 66 focused tests OK.
Scope: proposal и parent links; model/cache bytes не читались, качество experts и
совместимость C02 features ещё не проверены. Classifier budget9+6 не разрешён,
allocated=0; completed fits387 и reserve24 сохранены. General A02 и targets не
меняются; true Category отсутствует в runtime router. Следующий шаг: zero-fit
compatibility preflight, не training или acceptance.

29.11.2026: R7.2 compatibility выполнен пользователем, 84 synthetic tests OK и
sealed verify пройден. Три feature objects загружены; шесть полных train/inner
matrices совпали с historical byte hashes. Classifier loads/fits=0, reserve24 и
completed fits387 сохранены. Проверены cohort support и новые Job monitor/cleanup;
это не specialist quality, training resource evidence или разрешение Phase A9.
Polaris F1-F3 не менялись; следующий шаг: подготовка Phase A без fit execution.

R7.2.A.PREP: пользователь выполнил108 tests OK и sealed measurement package verify;
R7.3 Urgency proposal включён отдельно, budget не выделен.
Natural/weighted CE и task/cohort gap не являются независимой проверкой overfit.
Full-inner fusion учитывает FP вне true expert cohort. Kernels закрепляются source SHA.
R7.2.A runtime: dispatcher/fit ledger подключены, source/kernel contracts сохранены.
127 tests OK за 2.813s, technical preflight и sealed runtime verify выполнены пользователем.
Пять source pins проверены по metadata; authorization и execution claim не созданы.
29.11.2026: Умут отдельно разрешил Category A9.
Создан отдельный authorization для `p097r7a-20261129-category-a-v1`: 9 classifier fits,
остальные fits0; выполнение только пользователем, assistant execution запрещён.
На момент разрешения было0 новых fits; execution result приведён ниже.
Urgency/B, freeze, validation/final, deployment и acceptance этим grant не открываются.

R7.2.A выполнен пользователем: 9 returned fits, verify83 artifacts, unresolved0.
Текущий completed count396, reserve24. P0 mean inner Macro0.593103, P3=0.594572;
gate failed (Macro gain1/3 folds, Class1 TP gain0, Class3 gain1/3, controls harmed).
Budget9 исчерпан; claim и failed screening evidence сохраняются. Phase B не открывается,
P2 не выбирается posthoc. Weighted train/inner CE и rare recall показывают сильный
generalization gap; final epoch curves и независимая приёмка не выполнены.
Polaris F1-F3 сохранены. Следующий допустимый этап: отдельный zero-fit score/error review;
Urgency6+3 и новые fit бюджеты не разрешены, Endava/dual-profile acceptance_not_met.

R7.2.A.AUDIT выполнен пользователем:147 tests OK за6.256s, audit и sealed verify пройдены.
No model/raw CSV/embedding IO,
stored-score replay и AP без threshold selection. Historical snapshot verification
не разрешает live fit при source drift. Новая policy396 не меняет старую policy387.
Completed run, claim, P3 и thresholds сохраняются; новый budget не открыт.
Replay исходных policy совпал;396 fits/reserve24 без изменений. S1 AP уступает
general в3/3 folds; S3 full-inner AP лучше, routed AP лучше только в1/3.
Редкий positive class даёт98.28-99.46% local weighted loss. Это descriptive inner
evidence, не новый threshold/acceptance или разрешение B. Следующий приоритет:
R7.3 zero-fit scope/field readiness; Polaris F1-F3 сохранены.

R7.3.PREP выполнен пользователем: 164 tests OK за 6.883s, real prepare/verify пройдены.
Собственные label-blind group-disjoint inner scopes, только subject/text diagnostics,
train-derived W03; native labels и frozen outer plan не меняются. IDs/text не экспортируются.
Schema computability не считается historical chronology verification. Category C02 reuse
запрещён; S02 lineage, scaling и all-type E2E gate/scope ещё открыты.
Metadata-only sealed verify не повторяет dataset/membership calculation.
396 fits/reserve24, proposal6+3 без budget; Polaris F1-F3 и все закрытые stages сохранены.
Result manifest91e1544e5b1bb8405a2f68aeec701cf6203a553efbc5ec5ffbd6b7c87ebdce69.
Inner U0 support175/142/164, group overlap0. Marginal text statistics не являются
измеренным model gain; measurement package и training по-прежнему не готовы.

R7.3.MEASURE.PREP: 180 tests OK за 7.222s. Prepare остановлен до train IO
из-за history-11/history-12 source mismatch; FIX1 выбирает точный pinned run.
3 regression contracts добавлены; пользователь выполнил 183 tests: OK за 7.008s,
FIX1 prepare/verify пройдены. Manifest6c7a0c3e488729b510d4c7f70014fd272a9012c0505d335cf952f8e0c122bbe4.
R4 sparse/S02 control, fixed
context scaling, train/inner CE и Oracle U0 metrics описаны. All-type scope
расширяет прежнюю Oracle hash boundary без смены Oracle membership.
Global historical type OOF не используется как own-inner gate. Предложение6+3
остаётся Oracle research; дополнительный matched gate3+3 является отдельным
неодобренным upstream proposal. Ни budget, ни E2E acceptance не открыты.
All-type inner rows4689/4499/4528; Oracle membership сохранён, group overlap0.
Это не новые model scores/cache compatibility или работающий training runtime.
Следующий допустимый шаг: zero-fit runtime/preflight preparation;396 fits/reserve24,
Polaris F1-F3 и закрытые validation/final сохраняются.

R7.3.RUNTIME: пользователь выполнил204 tests, OK за10.498s; zero-fit preflight/verify
завершены. Есть отдельные CountVectorizer/LR
guards, nine-unit durable ledger, source/membership/CSR fingerprints и Job monitor.
Synthetic worker roundtrip использует fabricated vectors/coefficients и callbacks,
реальные CountVectorizer/LR fit methods заблокированы; это не новый model fit.
Classifier и feature counts раздельны: текущий396, возможный402 +3 feature fits
только после отдельного grant. Grant не создан; inner E2E, outer refit и все
закрытые lifecycle stages не разрешены. Polaris F1-F3 и reserve24 сохранены.
Manifest67325b741e9778ee1752354e907d6d74a91d44ffe7b0826135880fc8a328b300.
Cache bytes/header/ID order и recorded environment проверены; свежего numeric
cache analysis или реальных model fits нет. Следующий шаг: отдельное решение
о6 classifier +3 feature fits, без grant по умолчанию и без расхода nested reserve.

Budget decision29.11.2026: пользователь одобрил6 classifier +3 feature fits ответом
«devam edelim» на конкретный запрос scope. Run `p097r7u-20261129-oracle-v1` планируется
на runtime `endava-r7-urgency-runtime-v1`, запуск только пользователем. Отдельный
private grant не меняет historical preflight policy; source/runtime SHA сохраняются.
Пока grant/run/claim не созданы, выполненных новых fits нет. Gate/E2E, outer,
calibration, nested, freeze, validation/final и deployment по-прежнему закрыты.

R7.3.INNER выполнен пользователем: run `p097r7u-20261129-oracle-v1`, manifest
05a84c6b62c564e0422fa93a8db655cf8c38d084efc6a4b147e4a504e160c3cb, verify92 files.
6 classifiers +3 feature fits завершены, warnings0/unresolved0, current402/reserve24.
Context screening failed: mean Macro+0.000759, positive folds1/3, mean AP-0.000288,
U0 FP delta0/+1/+5. Inner outputs не являются independent OOF или Endava acceptance.
Все9 workers cleanup прошли; новые measurements не исправляют historical F0 evidence.
Grant budget исчерпан, claim и отрицательный результат сохраняются; нового fit,
outer/gate/E2E/nested бюджета нет. Последующий matched review выполнен ниже;
native semantics/creation-time information gaps открыты, Polaris F1-F3 сохранены.

R7.3.REVIEW выполнен пользователем:221 tests OK за12.434s; matched review/verify
завершён. Manifest af294e3a63fe82039426feed62c1ebf5999617dd7d7b851c1d38dc214cce0095.
JSON-only linkage71/skip21, replay шести saved score documents и fixed failed gate.
80 changed occurrences/79 distinct rows:32 rescue,30 harm,18 changed both wrong;
U0 rescue5/loss3, новые FP17/устранённые11. Own-inner-train exact/template references
не найдены в выбранных views; это не semantic near-duplicate или no-leakage proof.
Нового model/feature fit, model/cache loading или threshold search нет.
Это не native/human verification и не independent acceptance. Current402 и reserve24
не меняются; historical387/396 receipts, Polaris F1-F3 и closed splits сохранены.

29.11.2026: отдельно выполнен документальный source review R7.1 без dataset/model
access. Подтверждены опубликованные cleaning/encoding operations, различия
upstream/fork; native codebook/local upstream lineage и chronology не подтверждены.
[Источники и field policy](data.md#endava-source-review). Polaris F4 decision scope
подготовлен после статического JSON/source review, не formal freeze или новый F2.
[Границы будущего решения](ml.md#delivery-freeze-readiness). Current402/reserve24,
closed splits и overall acceptance_not_met сохранены; код и experiment grants не менялись.

Закрытие №9: оригинал презентации проверен по содержимому 21 слайда, SHA
d1f8528ff2b72af4f3b7ca88f30b3cedf3bed9379220f56ffc57b00bf162d15f.
Слайд15 требует error case,16 class weighting,18 сохранение моделей,19 same-ID
validation reload,20 notebook и handoff. F3 robustness matrix является дополнением.
[Сверка и статусы](ml.md#p09-submission). Существующий notebook09_7 обновлён без
исполнения; исходный неисполненный шаблон сохранён в markdown. Grant/freeze,
validation/final, targets и reserve24 не изменялись; новый research fit не открывается.

Позднее пользователь исполнил metadata notebook: `metadata-20261129-135706`,
5/5 code cells, errors0, marker P09_SUBMISSION_DRAFT_METADATA_OK_NO_FIT, HTML создан.
Source cells совпадают с подготовленным notebook. Это отдельный zero-fit metadata
execution без model loading, не G1/G2 и не formal freeze. [SHA и scope](ml.md#p09-submission).

F4 source подготовлен без execution в существующем research dispatcher, без
изменения pinned F1-F3 implementation. Девять synthetic tests ожидают user run.
Separate console approval привязывает bundle/F2/F3/source SHA и nested defer;
receipt остаётся вне bundle. Grant/freeze сейчас не созданы; G1/G2/final закрыты.

Позднее пользователь выполнил9 F4 tests, OK за1.002s, ввёл FREEZE_POLARIS_ONLY.
F4 execution p09-f4-20261129T141005-e6d54267: frozen_with_recorded_limitations,
freeze SHA ec33f2eb33e51da6457fc788a293a273bb57ce65d14a87c7487856691e890bbb,
verify пройден. Payload36 files unchanged, new fits0, model objects0, current402.
Nested deferred_for_P09_closure/not_run, reserve24 сохранён. G1/G2, final и
deployment закрыты; Endava/overall acceptance_not_met. Историческая policy387 сохранена.

G1/G2 source подготовлен без execution:18 synthetic contracts, validation grant
не создан. Frozen Polaris4000, monitored worker, saved-prediction replay и
same-ID original reload/fresh save-load; raw case остаётся локально. F4 scope
не расширяется автоматически. [Контракт исполнения](ml.md#p09-validation).

Позднее пользователь выполнил18 G1/G2 tests, OK за2.008s, ввёл
VALIDATE_FROZEN_POLARIS_ONLY. Run p09-g12-20261129T143120-9e7792ad и verify завершены,
manifest77bd72be45c76d2e4c1f8d29801c5c7e333eaf55b71b006120b7ee67ab6b967e.
Polaris4000: Department Macro0.997229898, Priority0.998943387, critical214/214,
FN0/FP0. Original reload2/2, fresh save/load2/2, реальный error case есть.
Source H обновлён без execution; новый inference/export ассистентом не выполнялся.
Current402/reserve24, Endava/overall acceptance_not_met, final/deploy закрыты.

H выполнен пользователем: h-20261129T150354-352382dc. Исполнены все 6 ячеек,
созданы HTML и ZIP с 68 файлами.
P09_H_SUBMISSION_ZIP_READY_NO_NEW_INFERENCE; SHA ZIP из консоли пользователя:
c59d159eb81b810dd9226ba002c334908b1cd8acc8f37a050ae1c833b29ce3c9.
Список файлов ZIP совпал с submission.json; проверены только структура и metadata,
без чтения моделей/private outputs или ML execution. Локальная сборка материалов №9
завершена с ограничениями; приёмка преподавателем/peer и overall acceptance не заявлены.

Source housekeeping после H: личные пути исключены из live code/config;
архивные inputs разрешаются по Git index/SHA. Прежние source bytes сохранены
отдельными immutable snapshots; bundle, F4/G1/G2 и H ZIP не изменялись.
Статически проверены Python/JSON и неизменность measurement/F4/G1/G2 function bodies.
Пользователь сообщил OK для трёх focused regression modules; новых ML operations нет.

R7 follow-up: согласовано направление проектирования, не новый fit budget.
В [плане](ml.md#r7-followup-design) закреплены Category group-distinct kNN5 и
Urgency с собственными cross-fitted Category probabilities. Предложенные pilot
caps:3 reference-bank fits и отдельно15 classifier +12 feature fits; allocated0.
Inner E2E, outer research, nested verification и R7.6 считаются отдельно.
Runtime не реализован, source/model/data execution этого плана не выполнялся;
current402, reserve24, labels/groups/folds/splits и acceptance scopes сохранены.

R7-C02 core подготовлен в существующем module: distinct-group search, фиксированная
promotion policy, group-excluded diagnostics и SHA-verified NPZ без pickle/refit.
Добавлены30 synthetic contracts (всего278 recovery tests) и metadata-only CLI
prepare/verify. Пользователь выполнил278 tests: OK за17.127s, prepare/verify
endava-r7-retrieval-core-v1 завершены, manifest744946ed5fad7cefb0f240871973591f2abbff2c6c61f9af5940a99ebddeb1b0.
Core остаётся allocated fits0; исходные data/models/scores этим execution не читались.
Новых Endava metrics и ML execution нет; прежние scopes/targets не менялись.

Пользователь выполнил287 recovery tests: OK за21.068s, inputs и sealed verify
endava-r7-retrieval-inputs-v1 завершены, manifest146044efb10a73e090d7b32e2de4a7887755ec8b7f914350d676a21817c3d358.
Frozen train/folds, E0 и C02/D01/A02 pins проверены без model loading/fit.
Verify не перечитывает исходные CSV/cache/models/scores. Current402/reserve24.

В существующем CLI подготовлен [retrieval runtime](ml.md#r7-retrieval-runtime):
отдельный exact3 grant, общий input claim, durable bank ledger, source-isolated
worker и new-bank parity. Пользователь выполнил301 tests: OK за49.715s и metadata-only
runtime preflight/verify. Manifest9a698b6ef60f3d15bef2fdd2a3af5c6d0d8c3f980693dc6bb3ac9ccab2312b98.
Budget0; реальные restoration/inference и resource feasibility не подтверждены.
Ассистент сверил только sealed metadata и5 source hashes, без project execution.
После preparation пользователь отдельно разрешил3 bank fits и выполнил run/verify44
files. Manifest50f8ce3e1eeeb8f383a036a444117e95bf738643c7a53b0d13ded137f38eff11.
Current405, warnings0/unresolved0, remaining budget0/reserve24. Inner promotions0/0/0,
Macro mean0.593103 без gain; gate failed. Control reload/new-bank probe parity и
Job cleanup прошли. [Границы gap и следующий шаг](ml.md#r7-retrieval-results).
Polaris delivery, targets и закрытые scopes сохранены; completed fit не повторяются.

По запросу о завершении Endava подготовлен [единый finalization proposal](ml.md#endava-finalization-plan):
Category и Urgency оцениваются вместе; один U02 не закрывает Category minimum.
Category fixed-score mix остаётся новым0-fit proposal, U02/Type budgets не выделены.
Historical R6 config подтверждает24 только inner fits и separate approval outer refits.
Nested protocol фиксируется до исполнения, выполняется после shortlist и до Endava
freeze/validation; global historical OOF не заменяет upstream cross-fitting.
Это source/document review, не execution:405 fits, reserve24/not_run, acceptance_not_met.

C03 fixed-score mix реализован в существующем research CLI: один evaluation action
и sealed verify. Проверяются exact ID/class/fold order, metadata/weight/source
ancestry и historical pooled/fold metric parity; labels/unsupported rows сохраняются.
Пользователь выполнил322 tests: OK за47.471s, включая21 новый synthetic contract;
C03 evaluation/verify завершены. Manifest47e0c8ec108594720c596b9fb4c93a5b1262d88d6b7a41b011f51f04cec4361f.
Macro0.639829 против A02 0.652255, все5 screening checks=false, Category minimum
не выполнен. Rescued356/harmed305 не компенсируют потерю TP Class1:7 ->4 и Class3:28 ->19.
Условный finalization proposal остановлен; U02/Type/nested budgets не открыты.
Ассистент сверил sealed aggregate/source hashes без чтения CSV/models/cache и
project execution. Current405/reserve24/nested not_run; acceptance_not_met.

После этого пользователь явно запросил продолжать research к тем же0.72/0.80.
Failed C03 и старый stop condition сохранены; U02 рассматривается как отдельное
продолжение, не автоматически разрешённый этап прежнего delivery package.
В существующем CLI подготовлены Category group cross-fit scopes, probability block,
own-fit weights и27 planned operations:15 classifier/12 feature, allocated0.
Проверяются прежние Oracle/control rows и binary/cache SHA без model loading.
Пользователь выполнил340 tests: OK за57.484s; preparation/verify завершены,
manifest20e1fcdb35fa03c0ebe7ae0716f7dd4b3786159b254c4d700ca552557b24fab1.
Runtime/27-operation ledger/Job monitoring и28 новых synthetic contracts добавлены
в существующие source/test modules, без нового runner. Пользователь выполнил368 tests:
OK за103.887s,3 actual control reload probes и sealed runtime verify завершены.
Runtime manifestd3cf40dd45d633d6c1501e51a0473f91ae26a0ca9d08584d4906ff29f4c3a9b6;
семь текущих execution sources совпали. Это не разрешает15+12 fits автоматически.
Новые pre-save/reload checks отделены от historical evidence; loss gaps и scope
проверяются для каждого classifier.405 fits, reserve24/not_run и acceptance прежние.

Позже по отдельному exact15+12 console grant завершён U02 run/verify:
manifest24ef1209be8b7ae17af4771384e030d3d25439c6f7f989123426db99059fe4b5.
27 returned operations, unresolved0, verify314 files; current420/reserve24/not_run.
Mean Oracle inner Macro+0.002813 и AP+0.002364, U0 FP+8/+3/-4 по folds;
screening failed, automatic promotion=false, E2E отсутствует. Gate/targets прежние.
В existing CLI подготовлен saved-score review:18 score JSON +27 worker metadata,
без original train/models/cache, fit, threshold search или causal claims.
14 новых contracts,382 tests ещё ожидают user run. Закрытые splits и Polaris H сохранены.

Затем Умут выбрал один последний отличающийся подход и закрытие ближайшим результатом.
В existing CLI подготовлен fixed binary-count/chi2/HGB cycle для трёх heads без
encoder/stacking/threshold search:9 outer classifiers +0-3 selected new full-train,
18+0-6 feature fits. Criterion = five-target normalized squared shortfall, без
смешивания Macro/recall разных Urgency candidates. Historical fallback сохраняется.
Prepare включает прежний zero-fit review; run формирует loss evidence, independent
reload checks и research HTML/ZIP. Historical heads не выдаются за новые full models;
accepted serving bundle не обещан.26 новых tests, всего408, ещё ожидают user run.
Current420, reserve24/not_run и Endava/overall acceptance_not_met прежние. Конкретный
fit budget подтверждается отдельно в console; ассистент не выполняет ML/tests.

Пользователь сообщил408 tests OK за192.237s. U02 saved-score review завершён
(manifest5cc2b1c8…720b9), final preparation затем остановилась на missing status.
Новые training grant/claim/run отсутствуют. Reader исправлен для completed/recorded
outer и statusless inner schemas;12 новых regressions,38 focused tests ожидают user run.
Explicit repair сохраняет исходные attempt/failure SHA и review, не повторяет audit,
не меняет recipe/budgets/targets и не запускает fit. Старые evidence не переписаны.

Последующий user execution:38 focused tests OK за27.660s, zero-fit repair и exact
console grant завершены. Final run/verify:9 classifiers +18 feature fits, total429,
warnings0/unresolved0, manifest4e115190…12ce2. Выбран historical metadata composite
Category A02 / Type ET-F03-W04-R00-M01-N00 / Urgency A06; Macro Category0.652255,
Urgency0.525148, Oracle/E2E U0 recall0.789923/0.779675. Targets не достигнуты.
Research закрыт,3 условных full refit не запускались, budget истёк. ZIP12 metadata/source
files содержит0 моделей и не является Endava serving bundle; independent reload
выбранных новых heads не выполнялся. [Полный scope](ml.md#endava-final-results).
Reserve24/not_run, labels/splits, acceptance_not_met и Polaris H сохранены.

По запросу Умута оформлен окончательный document-level выбор A02 / Type SVC / A06
и отдельный F1 reference EU04. Из pinned R6.3 report дополнены реальные Oracle AP
и same-gate E2E counts; A06 AP0.430931, EU04 AP0.437002. Final decision/ZIP не
переписаны, это metadata review, не новый evaluation execution. Cost/gap rationale
и закрытие без Endava acceptance отражены в [ML документе](ml.md#endava-final-selection).
Новых fit, formal freeze, nested, model/data replay и numbered decisions нет.
