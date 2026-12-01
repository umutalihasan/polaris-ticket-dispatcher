<a id="current-status"></a>
# Работа и открытые вопросы (01.12.2026)

Последние выполненные этапы: **9.7.H, локальный пакет Polaris** и **9.7.R7.FINAL run/verify**.
Endava research закрыт с targets_not_met; F3 остаётся technical review с ограничениями.
Окончательные references: Category R6-A02, Type ET-F03-W04-R00-M01-N00, Urgency R6-A06;
R4-EU04 сохранён отдельно как Urgency F1 reference. [Обоснование и trade-off](ml.md#endava-final-selection).
429 completed classifier fits, включая3 retrieval banks;3+12+18 feature fits учтены отдельно.
24 nested inner fit не использованы. Реестры 131 номерных
ML-решений и 81 ADR сохраняются; новые номера этим обновлением не назначены.
Category Phase A: выполнены9/9 разрешённых fits, оставшийся budget0. Screening gate не пройден; B не открывается.
Urgency: выполнены6/6 classifier +3/3 feature fits, unresolved0, оставшийся budget0.
Context candidate не прошёл screening gate; нового outer/gate бюджета нет.
Retrieval:3/3 banks завершены, verify44 files, unresolved0. Inner promotions0 во всех
folds, mean Macro0.593103 совпал с A02 control. Gate failed, budget исчерпан.
C03:322 tests OK за47.471s, evaluation/verify завершены без fit. Macro0.639829
против A02 0.652255; minimum/gate failed, условный U02/nested путь остановлен.
Позже Умут запросил продолжение research к тем же minima: U02 scope preparation
возобновлена отдельно, без автоматического открытия training/nested budgets.
340 tests OK за57.484s; scope/control preparation и sealed verify завершены без fit.
U02:368 tests OK за103.887s; runtime preflight/verify и3 zero-fit control reload probes завершены.
По отдельному grant завершены15 classifier +12 feature fits,27/27 returned, unresolved0;
verify314 files успешен. Mean Macro0.555598 против0.552785, gate failed из-за U0 FP.
U02 saved-score review/verify завершены без fit; повторять U02 не требуется.
После408 tests OK preparation последнего cycle остановилась на status schema до fit.
Ошибка исправлена отдельным zero-fit repair с сохранением failure/attempt и completed review.
Пользователь выполнил38 focused tests: OK за27.660s, затем выдал exact console grant.
Завершены9 classifiers +18 feature fits; unresolved0, sealed run/verify и research ZIP готовы.
Новый chi2/HGB не улучшил результат. Сохранён historical профиль Category A02 / Type ET / Urgency A06;
это metadata references, не новый full-train bundle. Три условных refit не потребовались,
их budget истёк; remaining budget0, новый cycle не разрешён. Current429/reserve24/not_run.
Endava/overall acceptance_not_met; цели и закрытые Endava validation/final прежние.
Пользователь выполнил221 tests, OK за12.434s; zero-fit matched review/verify завершён.
Context меняет80 fold occurrences:32 rescue,30 harm; U0 net+2 TP и+6 FP.
Polaris: сдача №9 без нового Polaris fit. Metadata-only notebook выполнен
пользователем: 5/5 code cells, ошибок нет, HTML создан. Затем по отдельной console
approval выполнены F4 и G1/G2; 18 новых tests OK за2.008s. Экспорт H завершён:
исполнены все 6 ячеек, созданы HTML и локальный ZIP с 68 файлами; нового inference/fit нет.

| Готово | Граница результата |
|---|---|
| Baseline 9.6, пять обязательных Polaris строк | Historical development evidence, не final test |
| Controlled research до R6.6.D02D | Train-only; не независимая приёмка |
| Department LR + Priority SVC, metadata, model SHA | Две pipelines сохранены; F4 зафиксировал bundle, G1/G2 выполнены; это не independent final evaluation |
| F0 reload и F2 fresh save/load parity | Synthetic evidence обеих моделей; не formal validation reload слайда19 |

## Что дальше

| Задача | Статус |
|---|---|
| Delivery bundle без обучения | F1 prepared/verified: 36 files, `polaris-p09-0.1.0-prep.2`; F4 receipt создан отдельно, payload не менялся |
| 9.7.F1-F3 | F2 passed, F3 reviewed_with_limitations в `technical-01`. [Evidence и границы](ml.md#delivery-f1-f3) |
| 9.7.F4 | 9 tests OK за1.002s; console approval, freeze/verify выполнены. Frozen_with_recorded_limitations, nested defer/not_run, reserve24. Сам F4 не разрешал validation; последующий grant G1/G2 учтён отдельно. [Receipt и scope](ml.md#delivery-freeze-readiness) |
| SVC/API | Четыре OpenAPI schemas прошли offline check; `priority_confidence=null`. Live adapter/UI/API ещё открыты |
| Worker RSS monitor | Job synthetic tree/rejection/cleanup checks прошли. Historical F0 enforcement unverified; старые fit не повторяются |
| Nested selection и validation 9.7.G | Nested deferred/not_run, reserve24. Polaris G1/G2 выполнены по отдельному grant; новой оценки и final permission нет |
| №9: reload/error case | Original-artifact reload2/2 и fresh save/load2/2, настоящий priority mismatch сохранён; human cause verification и независимый peer check не подтверждены |
| G1/G2 execution | 18 tests OK, run/verify завершены. Macro0.997230/0.998943, critical214/214, FN0/FP0. Fits0/current402. [Результат](ml.md#p09-validation) |
| №9: сборка материалов | [Исходный notebook H](../notebooks/09_7_optimization.ipynb), исполненная копия с 6 ячейками, HTML и ZIP с 68 файлами готовы. Исходник без outputs; private case/models остаются локально. [Сверка и SHA](ml.md#p09-submission) |
| Оставшийся delivery/research код | Commit294433d; личные пути исключены, bundle/ZIP не менялись. Пользователь сообщил OK для трёх focused test modules (подготовлены 44 + 13 + 248 tests) |
| Endava Category/Urgency | Цели 0.72/0.80 не достигнуты; Category A9 завершён без прохождения gate, нового budget нет |
| 9.7.R7.0-R7.1 | Evidence/diagnostics prepared и sealed verify выполнен; receipt/ancestry/native semantics gaps открыты. [Результаты](ml.md#endava-r7) |
| 9.7.R7.1.E1 | 50 tests OK, 307 fit records mapped, 20 binary hashes, E0/D01 lineage и matched confusers проверены с ограничениями; parent v1/F1-F3 сохранены |
| 9.7.R7.2 design | A9 проверен: Class1 rescue не добавил TP, Class3 gain только в одном fold. B6 и outer feature fits не запускаются. [Результаты](ml.md#r7-phase-a-results) |
| R7.2 C02 compatibility | 84 tests OK; три feature objects загружены, шесть historical matrices совпали побайтово, sealed verify пройден. Сам compatibility stage добавил0 fits |
| R7.2.A / R7.3 preparation | 108 tests OK; исходный measurement package и sealed verify выполнены без fit. Последующее исполнение Category/Urgency учтено отдельно |
| R7.2.A runtime | 127 tests OK, 9 fits и verify83 artifacts завершены пользователем, unresolved0. Claim сохраняется; повторного обучения нет |
| R7.2.A score audit | 147 tests OK, audit/verify завершены. S1 AP ниже general во всех folds; S3 routed AP лучше только в1/3. P3/gate не меняются |
| R7.3 scopes/fields | 164 tests OK; train-only prepare/verify выполнены. Inner U0 support175/142/164, group overlap0; длины текстов близки между классами, gain не измерен. Native semantics/text chronology не проверены. [Результаты](ml.md#r7-urgency-readiness) |
| R7.3 measurement specification | FIX1: 183 tests OK, prepare/verify завершены. Recipe и metadata закреплены; all-type scopes сохраняют Oracle membership. Последующий inner run завершён, upstream gate3+3 не разрешён. [План](ml.md#r7-urgency-measurement) |
| R7.3 runtime preparation | 204 tests OK, preflight/verify выполнены. Runtime использован для разрешённого6+3 run. Historical preflight policy не переписывается; grant и claim сохраняются. [Scope](ml.md#r7-urgency-runtime) |
| R7.3 Oracle inner results | 6 classifier +3 feature operations завершены, verify92 files, warnings0/unresolved0. Macro mean0.552785 ->0.553544, AP0.421386 ->0.421098, gate failed. Не повторять; grant исчерпан. [Результаты](ml.md#r7-urgency-results) |
| R7.3 matched review | 221 tests OK, review/verify завершён. Saved metrics и failed gate воспроизведены;80 изменённых occurrences/79 distinct rows, U0 rescue5/loss3, новые FP17/устранённые11. Без models/cache или fit. [Результаты](ml.md#r7-urgency-review) |
| Документальный Endava review | Прочитаны первичные source docs/code: label encoding и cleaning описаны, upstream/fork schemas различаются. Привязанного к локальному SHA codebook и field chronology нет в просмотренных источниках. [Результат](data.md#endava-source-review) |
| Следующее решение Endava | Новый кандидат требует отличающейся проверяемой гипотезы и отдельного budget. Source-level cleaning не доказывает irreducible error; неподтверждённые workflow inputs не добавляются |
| R7.2/R7.3 follow-up design | Category pilot3 завершён без gain. Отдельный Urgency Oracle pilot: предложение15 classifier +12 feature fits, allocated0. До budget нужны cross-fit group/class coverage checks; reserve24 сохранён. [План](ml.md#r7-followup-design) |
| R7-C02 retrieval core | Пользователь выполнил278 tests: OK за17.127s, prepare/verify завершены, manifest744946ed…deb1b0. Allocated0/current402, actual banks0. [Scope](ml.md#r7-retrieval-core) |
| R7-C02 input binding | Пользователь выполнил287 tests: OK за21.068s, inputs/verify завершены, manifest146044ef…3d358. Hash/scope/saved-score checks без model loading/fit. [Scope](ml.md#r7-retrieval-inputs) |
| R7-C02 runtime | 301 tests OK за49.715s, preflight/verify завершены. Historical preparation manifest9a698b6e…12b98 сохраняет allocated0/current402; последующее разрешённое исполнение учтено отдельно |
| R7-C02 результаты | 3 banks и verify44 files завершены, current405/reserve24, warnings0/unresolved0. Mean inner Macro0.593103, delta0, inner promotions0/0/0. Control reload и new-bank probe parity прошли; gate failed. Claim сохраняется, повтор запрещён. [Результаты и следующий шаг](ml.md#r7-retrieval-results) |
| Endava: единый finalization proposal | Остановлен на Category minimum/gate. U02 Oracle15+12, matched Type3+3 и nested не открываются. Targets прежние, Endava/overall acceptance_not_met; новый cycle требует отдельного основания/решения. Reserve24 сохранён. [План и stop conditions](ml.md#endava-finalization-plan) |
| R7-C03 fixed mix | 322 tests OK за47.471s, evaluation/verify завершены, manifest47e0c8ec…4361f. Fits0/current405, Macro0.639829<0.652255, minimum/gate failed; Class1 TP7 ->4, Class3 TP28 ->19. Не повторять/не retune. [Результаты](ml.md#r7-category-mix-results) |
| U02, новое продолжение | 368 tests OK за103.887s; по отдельному grant завершены15+12 fits и verify314 files, manifest24ef1209…fe4b5. Тогда current420/reserve24/not_run, budget0; mean Macro gain+0.002813, gate failed по FP. Последующий saved-score review/verify завершён без fit. [Результаты и scope](ml.md#r7-category-context-preparation) |
| №10 | [Core/ML V2, PostgreSQL и React](10-integration/README.md): 22 tests/build и 27 API/DB smoke checks OK, new fits0. В UI показаны прогноз и первое решение; reload и полный browser review открыты. Endava manual-only |
| Последний Endava cycle | 38 focused tests OK за27.660s, explicit repair и console grant выполнены. 9 classifier +18 feature fits, current429, warnings0/unresolved0. Run/verify и research ZIP готовы, manifest4e115190…12ce2; historical fallback, targets_not_met, budget0/reserve24/not_run. [Итог](ml.md#endava-final-results) |
| №12-16 | Runtime/fault/concurrency/WCAG, final evaluation, deployment, docs и защита |

Недоступные оригиналы части ADR - архивное ограничение. Независимая рецензия
не проведена; Умут не планирует её, освобождение преподавателем не подтверждено.
Это не закрытые задачи приёмки. Все роли выполняет Умут, кроме внешнего рецензента.


## Что осталось с первых практикумов

- Самостоятельно разобрать и защитить упражнения №1; AI examples не заменяют работу студента.
- Уточнить у преподавателя трактовку routing/kb_autoresolve и применение Macro F1 к каждой модели. До ответа сохраняется строгий порог для обеих.
- Реальные сроки SLA и целевая среда API не предоставлены. Модель срока реакции не входит в MVP.
- Пустая историческая тема уже допускается при непустом body; рабочая форма остаётся строже.

## Последние результаты

| Polaris | Train Macro F1 | Historical train OOF Macro F1 |
|---|---:|---:|
| Department LR |0.999882|0.993259|
| Priority SVC |1.000000|0.998410|

OOF critical TP/FN/FP=557/3/0, recall 0.994643. Это adaptive train OOF, не independent
test. Small apparent gap не доказывает отсутствие overfit. При закрытии Endava
по заданному shortfall rule сохранены Category A02 Macro0.652255, Type0.991122 и
Urgency A06 Macro0.525148, Oracle/E2E recall0.789923/0.779675. R4-EU04 с более высоким
Urgency Macro0.559321, но E2E recall0.555935 остаётся отдельным historical reference.
Эти числа не объединяются в результат одной успешно принятой системы.

Два fit завершены без convergence warnings. Worker self-reported OS peak около
521/519 MiB. Parent monitor ошибочно записал около 4 MiB launcher memory: live RSS
enforcement для этого run не подтверждён. Старые measurements не исправляются
задним числом; завершённые fit не повторяем.

[Model evidence и ограничения](ml.md#research) ·
[D02D выводы](ml.md#research) ·
[Backlog](backlog.md#current-status) · [Verification](verification.md).

При текущем обновлении выполнен только source/document/static review.
Tests, ML runners, inference, SQL и notebooks ассистентом не запускались.
Endava validation/final не открывались. Commit и push в это обновление не входят.
