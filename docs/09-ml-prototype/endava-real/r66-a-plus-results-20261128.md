# R6.6.A+: результаты и критический разбор

Дата: 28.11.2026, Asia/Tomsk. Пользователь самостоятельно выполнил 26 targeted tests (OK), preflight, audit и verify. Источник подтверждения execution: предоставленный console transcript. Assistant прочитал указанные aggregate JSON, но не запускал tests, preflight, audit или pipeline verify.

Run: `runs/p097r66audit-20261127T182328Z-d8e1a98e`.
Manifest SHA-256: `697b9757dd6c4e83ee205ecb3a95c06c445e47eaf31023d9df577224e5add2df`.
User verify: 16 outputs, sealed outputs/current sources, без повторного чтения data или пересчёта metrics. Preflight: 67 input files, inner-fit sizes 18086/18139/18179. Audit: 82.39 s, observed peak RSS 572571648 bytes, около 546 MiB. Это не model latency benchmark.

Новых fits, encoder forwards/extractions или model predictions нет. Учёт остаётся 361 completed fits, 131 approved numbered ML decisions, 81 ADR, 24 unused nested inner fits. AI review принят только как qualitative evidence; human verification не появилась. Native labels, folds, splits, old sources и run artifacts не изменены.

## 1. Category: три редких класса ведут себя по-разному

E0 = pretrained S02/J02; E1 = matching fold-specific H01 encoder. Full eligible outer-train references, same group исключён. Все записи EC1/3/12 включены. Цифры NN ниже являются diagnostic neighbour counts, не quality нового KNN classifier.

| Native class | Rows / groups | Top-1 same E0 -> E1 | Top-5 any same E0 -> E1 | Median margin E0 -> E1 | Common errors трёх references |
|---|---|---|---|---|---|
| 1 | 51 / 48 | 8/51 -> 8/51 | 11/51 -> 9/51 | -0.1147 -> -0.1336 | 44/51 |
| 3 | 97 / 97 | 11/97 -> 11/97 | 20/97 -> 24/97 | -0.0920 -> -0.0853 | 65/97 |
| 12 | 32 / 27 | 23/32 -> 23/32 | 23/32 -> 23/32 | +0.0703 -> +0.2074 | 9/32 |

Margin = nearest same-class cosine минус nearest other-class cosine в соответствующем space/fold. Не усреднять сами vectors между checkpoints; сравнения E0/E1 descriptive, не causal attribution.

EC1 имеет отрицательный margin у 43/51 запросов и в E0, и в E1. У EC3 таких 86/97. У EC12 9/32, остальные 23 имеют гораздо более выраженное разделение после FT02. Это не одна общая проблема «маленького класса».

Common-error cohort ещё труднее: для EC1 top-5 same есть только у 4/44 в обоих spaces; для EC3 8/65 -> 6/65; для EC12 0/9 -> 0/9. У EC12 все три historical references правильно классифицируют одни и те же 23 записи и ошибаются на тех же девяти. Из этого не следует невозможность исправления, неправильность labels или ceiling F1.

Class-balanced reference view также показывает overlap. Например, EC1 в E1 fold0 имеет mean same-class cosine 0.4072 против 0.4476 к EC4; fold1 0.4021 против 0.4497; fold2 0.4853 против 0.5266. Эти means не являются calibrated probabilities. У EC3 same-class mean близок к EC5: fold0 0.4327/0.4261, fold1 0.4281/0.4378, fold2 0.4678/0.4738. Множественность references и низкий prevalence остаются частью интерпретации.

**Вывод:** осторожная sampling гипотеза допустима, но audit не подтверждает, что увеличение повторов само по себе устранит class overlap. D/E остаются обоснованными направлениями; успех B не предполагается заранее.

## 2. Exact, near, template и semantic conflicts

Во всех 33995 train rows нет повторных raw subject/body pairs, normalized field pairs или joined-normalized texts. Следовательно, exact-text label conflicts в этих views = 0. Старый вывод об отсутствии exact duplicates подтверждён в новых явно разделённых views.

Near/template поиск ограничен 150000 retained candidate pairs; Category benchmark pairs = 149977, urgency-applicable pairs = 39041. Два крупных frozen-group blocks и четыре subject blocks обрезаны по 8192 pairs. Global cap достигнут. 100811 dropped/evicted proposals не равны числу уникальных пропущенных pairs. Semantic queries покрывают selected Q1/Q2 cohorts, а не все train rows.

| Flag / primary relation | Category benchmark | Urgency oracle |
|---|---:|---:|
| Lexical near (Jaccard >=0.90) | 1176 pairs, 95 conflicts | 57 pairs, 9 conflicts |
| Template flag (>=0.80, может пересекаться с lexical) | 7447, 713 conflicts | 380, 110 conflicts |
| Template-only primary relation | 6271, 618 conflicts | 323, 101 conflicts |
| Semantic >=0.95 flag | 1712, 195 conflicts | 853, 240 conflicts |
| Semantic-only primary relation | 1693, 191 conflicts | 849, 239 conflicts |

Флаги пересекаются; складывать строки таблицы нельзя. Native-label conflict означает различие двух исходных codes в examined pair, не ошибку одной из меток. Доли относятся только к candidate-conditioned pool, не к corpus noise rate.

Fixed full-text template normalization дала уникальный view для каждого текста, в том числе 51/97/32 для EC1/3/12. Это показывает ограниченную выразительность такой exact маски, а не отсутствие реальных шаблонов. Nonempty subject repetition встречается у 22/51, 28/97 и 14/32 соответственно. AI descriptive themes не подставляются вместо этих измерений.

## 3. Subject/body и workflow availability

Медиана body length: EC1 22 whitespace words, EC3 9, EC12 51.5. Subject/body cosine medians: 0.7064 / 0.7968 / 0.7459. У EC3 p90 = 0.9807; короткий body и похожие поля требуют внимания, но semantic cosine не доказывает буквальную избыточность. Body пустых строк нет, пустых subjects всего 636.

Forwarded markers найдены у 296 train rows; legal-footer markers у 727. Они не исчерпывают все quoted threads и footers. У H01 forwarded marker есть в 37/4493 errors и 259/29493 correct rows: здесь нет очевидного обогащения ошибок этим конкретным marker. Для H02 oracle 104/4002 и 146/5711, также близкие доли. Нет оснований объявлять thread parsing единственной основной причиной неуспеха.

Workflow presence: approval 1900, resolution 1153, task/reference 530, survey/result 186 rows. Availability у всех остаётся **unknown**, первичных chronology/contract evidence нет. Автоматически verified fields = 0.

Colon-dependent category/priority/assignee regex и reply-header regex дали ноль. При preprocessing, удаляющем punctuation, это слабый детектор: ноль не доказывает отсутствие этих полей или отсутствие leakage. Audit не восстановил исходный timestamp contract. Признаки не маскировались и не добавлялись в новую модель; original input сохранён. Никакого вывода о verified prediction-time safety нет.

## 4. Urgency: ranking и решения остаются отдельными проблемами

| Reference | Oracle Macro F1 | U0 AP | E2E U0 recall | E2E precision | TP / FP / FN |
|---|---:|---:|---:|---:|---|
| R4-EU04 | 0.559321 | 0.437002 | 0.555935 | 0.384071 | 651 / 1044 / 520 |
| R6-A06 | 0.525148 | 0.430931 | 0.779675 | 0.294897 | 913 / 2183 / 258 |
| R6-FT04 | 0.539390 | 0.396795 | 0.606319 | 0.344828 | 710 / 1349 / 461 |
| R6-H02 | 0.558076 | 0.428408 | 0.549103 | 0.383881 | 643 / 1032 / 528 |
| R65-HARD | 0.555210 | 0.432551 | 0.544833 | 0.382494 | 638 / 1030 / 533 |
| R65-SOFT | 0.545065 | 0.432551 | 0.703672 | 0.331190 | 824 / 1664 / 347 |

Historical metrics переиспользованы и проверены audit на parity. HARD/SOFT имеют один root p0 и одинаковый AP. Повышение recall не сопровождается улучшением ranking над R4. Threshold grid не повторялся.

H02 FN: 311 предсказаны U1, 202 U2, 15 потеряны fixed gate. FP: 590 true U1, 424 U2 и 18 N/A. Следовательно, основная наблюдаемая ошибка не сосредоточена в Type gate.

По всем шести references common oracle errors: U0 210/1171, U1 1206/4744, U2 1181/3798. Ни объединение верных ответов, ни common-error count не являются доступным ensemble или ceiling. U1/U2 нельзя исключить из исследования ради U0 recall.

Geometry U0: top1 same 407/1171 -> 462/1171, top5 any 900/1171 -> 909/1171; median margin -0.01290 -> -0.01279. В common-error U0 cohort top5 any ухудшается 86/210 -> 78/210. U1 control top1 314/512 -> 311/512; U2 252/512 -> 268/512. Controls sampled, U0 exhaustive.

**Вывод:** R6.5.B сохраняется как отдельное направление с representation/nonlinear hypotheses и собственным budget. Повтор linear U0-vs-REST на тех же features уже покрыт root A R6.5. Бюджет Category B не разрешает urgency fits. Ни один current urgency reference не удовлетворяет совместным targets.

## 5. Sampling: интенсивность и diversity

Multiplier = expected class draws относительно natural при том же количестве draws. Это не multiplier независимой информации. Ranges ниже относятся к трём прежним FT02 inner-fit scopes.

| Policy | EC1 multiplier | EC3 multiplier | EC12 multiplier | Expected unique groups за три epochs, весь inner-fit |
|---|---|---|---|---|
| S0 natural shuffle | 1 | 1 | 1 | 17107-17326, все |
| S0R natural replacement | 1 | 1 | 1 | 16266-16475 |
| S1 group-balanced | 0.948-0.969 | 1.017-1.044 | 0.718-0.943 | 16396-16570 |
| S2 class-balanced | 64.78-66.99 | 34.88-35.46 | 100.77-113.04 | 8451-8617 |
| S3 class-aware group-balanced | 64.78-66.99 | 34.88-35.46 | 100.77-113.04 | 8666-8765 |
| S4a partial alpha=.25 | 16.95-17.50 | 9.47-9.62 | 25.94-29.01 | 15726-15921 |
| S4b partial alpha=.50 | 32.89-33.99 | 17.94-18.23 | 50.89-57.02 | 14630-14804 |
| S5a effective-number beta=.99 | 3.986-4.112 | 2.402-2.437 | 5.908-6.580 | 16223-16429 |
| S5b effective-number beta=.999 | 25.84-26.74 | 14.08-14.33 | 39.99-44.88 | 15306-15495 |

S1 не решает rare exposure. S3 лучше выравнивает группы внутри класса, но full class balancing сохраняет очень высокую rare repetition и уменьшает total coverage. У EC12 fold0 group concentration diversity S2 = 7.53, S3 = 11; при этом expected maximum per-row exposure за три epochs S3 = 493.25, S4a = 125.56, S5a = 19.74. Эти concentration числа не являются statistical ESS.

S5a expected per-row exposure за три epochs: EC1 11.96-12.34, EC3 7.21-7.31, EC12 17.72-19.74, вместо 3 у S0. Девять simulations S5a (3 folds x 3 seeds) реально покрыли все rare records и rare groups; максимальная EC12 multiplicity в них 31. Ожидаемый maximum per-row count и реализованный maximum из simulation имеют разные смыслы.

S5a сохраняет примерно 94.8% всех исходных groups в expectation за три epochs. Внутри rare class относительные group masses остаются как при uniform row sampling: group equality не обеспечена, новые группы не появляются. Это существенная слабость S5a. Общая per-epoch replacement repetition около 37.2%; S0R около 36.8%, S4a около 42.2%, S3 около 74.0%. Natural shuffle внутри epoch repetition = 0.

## 6. Совместное действие sampling и loss

FT02 objective до gradient clipping: `J=(1/N)*sum_i(w_i*CE_i)`, W03 weights определены на исходном inner-fit и нормированы по natural rows. Новая sampling probability q_i сама меняет expected gradient coefficient.

Пример fold0, доля/масса loss для EC1/3/12:

| Objective | EC1 | EC3 | EC12 |
|---|---:|---:|---:|
| Historical natural + W03 | 0.05055 | 0.05926 | 0.04435 |
| S5a + plain CE | 0.00614 | 0.00687 | 0.00582 |
| S5a + uncorrected W03 | 0.20786 | 0.14441 | 0.29179 |
| S5a + importance-corrected W03 | 0.05055 | 0.05926 | 0.04435 |

Plain CE существенно уменьшает исходную rare loss mass; uncorrected W03 усиливает её повторно и меняет total expected loss mass до 1.55-1.59 вместо 1. Ни один вариант не является нейтральной заменой.

Correction `a_i=w_i/(N*q_i)` с обычным mean per-example loss даёт `q_i*a_i=w_i/N`. Она сохраняет **ожидаемую loss objective до clipping**, не одинаковую trajectory AdamW или final accuracy. Нельзя нормировать batch на сумму a_i, перенормировать W03 по sampled rows или утверждать, что одинаковый optimizer-step budget доказывает causal equivalence. S5a corrected per-example maximum weights 8.61-8.63 вместо historical maximum 45.82-50.13.

## 7. SWOT и предварительная weighted decision matrix

S5a strengths: умеренный rare exposure, высокое total coverage, все rare groups в fixed simulations, понятная importance correction. Weaknesses: не class-aware group-uniform; ограниченное число rare groups и overlap не устраняются. Opportunities: проверить sampling/gradient-distribution гипотезу в одном matched по objective опыте. Threats: memorization, stochastic replacement effect, clipping/AdamW nonlinearity, possible regression и ложное ожидание достижения 0.72.

Применены предложенные ранее веса: research information .30, isolation .25, reproducibility .20, resource feasibility .15, usefulness for next decision .10. Scores 1-5 ниже являются **явной предварительной экспертной оценкой**, не measured model performance или прогнозом F1. Isolation/reproducibility равны 5 для сопоставимых fold-local proposals; resources = 4 условно при прежнем FT02/H01 resource contract, новый training benchmark не выполнялся.

| Proposal | Information | Isolation | Reproducibility | Resources | Usefulness | Weighted |
|---|---:|---:|---:|---:|---:|---:|
| S1 + corrected W03 | 2 | 5 | 5 | 4 | 2 | 3.65 |
| S2 + corrected W03 | 3 | 5 | 5 | 4 | 2 | 3.95 |
| S3 + corrected W03 | 4 | 5 | 5 | 4 | 2 | 4.25 |
| S4a + corrected W03 | 4 | 5 | 5 | 4 | 3 | 4.35 |
| S4b + corrected W03 | 3 | 5 | 5 | 4 | 2 | 3.95 |
| **S5a + corrected W03** | **4** | **5** | **5** | **4** | **5** | **4.55** |
| S5b + corrected W03 | 3 | 5 | 5 | 4 | 3 | 4.05 |

Usefulness различает управляемую начальную интенсивность и coverage, а не гарантированный прирост качества. Разница S5a/S4a =0.20 зависит от этих суждений и не служит статистическим доказательством превосходства. Hard scope/budget/isolation gates имеют приоритет над scores. New natural FT02 repeat не предлагается. S0R остаётся потенциальным дополнительным training control, не включённым в шесть fits.

## 8. Следующий конкретный proposal

Рекомендуется рассмотреть **одну Category family S5a beta=.99 + importance-corrected W03**, см. [подробный B proposal](r66-b-s5a-proposal-20261128.md). Сохранены 3 encoder + 3 hybrid LR; никаких дополнительных urgency models, seeds, refits или controls по умолчанию.

Это recommendation, **не принятое training решение**. У B нет implementation/run command и approved fit budget сейчас =0. Следующий этап после review/явного принятия exact config: additive implementation, targeted tests, preflight, самостоятельный запуск пользователем, manifest verification и critical review. Completed audit и pinned v1 sources не меняются и не повторяются.

Обязательные acceptance targets не снижены: Category/Type/Urgency Macro F1 >=0.72; oracle и E2E U0 recall >=0.80 у одного urgency candidate/policy; Polaris и API contracts сохранены. Category B не решает Urgency автоматически. Full nested остаётся обязательным; reserve24 не расходуется. Validation/final закрыты; final только №13 и с явным разрешением. Git commit/push не выполнялись.
