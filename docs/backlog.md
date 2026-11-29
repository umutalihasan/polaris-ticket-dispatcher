<a id="current-status"></a>
# Работа и открытые вопросы (29.11.2026)

Последние этапы: **9.7.H, локальный пакет Polaris** и **R7.3, Endava matched review/verify**.
F3 записан как technical review с ограничениями, R7 сохраняет research gaps.
402 completed classifier fit; в последнем run также3 text feature fits учтены отдельно.
24 nested inner fit не использованы. Реестры 131 номерных
ML-решений и 81 ADR сохраняются; новые номера этим обновлением не назначены.
Category Phase A: выполнены9/9 разрешённых fits, оставшийся budget0. Screening gate не пройден; B не открывается.
Urgency: выполнены6/6 classifier +3/3 feature fits, unresolved0, оставшийся budget0.
Context candidate не прошёл screening gate; нового outer/gate бюджета нет.
Пользователь выполнил221 tests, OK за12.434s; zero-fit matched review/verify завершён.
Context меняет80 fold occurrences:32 rescue,30 harm; U0 net+2 TP и+6 FP.
Текущий приоритет: сдача №9 без нового research fit. Metadata-only notebook выполнен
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
| Подготовка оставшегося кода к commit | Личные пути заменены чтением SHA-pinned sources из Git history. Исходные snapshots сохранены, bundle/ZIP не менялись. Статическая проверка пройдена; пользователь сообщил OK для трёх focused test modules (подготовлены 44 + 13 + 248 tests) |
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
| №10 | Core/ML/DB/UI integration, identity adapter и миграции |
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
test. Small apparent gap не доказывает отсутствие overfit. Endava A02 Category
Macro 0.652255; R4-EU04 Urgency Macro 0.559321 и E2E U0 recall 0.555935. Эти числа
не объединяются в результат одной успешно принятой системы.

Два fit завершены без convergence warnings. Worker self-reported OS peak около
521/519 MiB. Parent monitor ошибочно записал около 4 MiB launcher memory: live RSS
enforcement для этого run не подтверждён. Старые measurements не исправляются
задним числом; завершённые fit не повторяем.

[Model evidence и ограничения](ml.md#research) ·
[D02D выводы](ml.md#research) ·
[Backlog](backlog.md#current-status) · [Verification](verification.md).

При текущем обновлении выполнен только source/document/static review.
Tests, ML runners, inference, SQL и notebooks ассистентом не запускались.
Validation/final не открывались. Push не входит в текущую операцию commit.
