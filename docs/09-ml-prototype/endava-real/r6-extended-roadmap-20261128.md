# 9.7.R6: расширенная исследовательская roadmap

Дата: 28.11.2026. Основание: новый запрос пользователя и приложенная Extended Research Roadmap. AI-assisted R6.6.A принят пользователем как качественное evidence с AI provenance. Это не human verification и не утверждение правильности native labels. Ручной CSV не возвращается в обязательный workflow.

Исходный учёт до B:361 completed fits. **После completed Recovery R1:367 completed fits, 131 approved numbered ML decisions, 81 ADR, 24 unused nested inner fits**; отдельно сохранён1 failed B1 encoder attempt. Этот документ не создаёт новых numbered decisions, ADR или training approvals. Старые runs, labels, folds, splits, manifests, failures и AI/human provenance сохраняются.

## 1. Статусы и зависимости

| Этап | Текущий статус | Решение и зависимость |
|---|---|---|
| R6.6.A AI review | Принят пользователем | Qualitative evidence, не ground truth |
| **R6.6.A+ Quantitative Audit** | **Завершён пользователем, 26 tests/preflight/audit/verify успешны** | [Critical results review](r66-a-plus-results-20261128.md), completed run не повторять |
| R6.6.B Balanced Representation | Recovery R1 завершён:6 fits,7 B attempts с failed parent; цель не достигнута | [Critical results review](r66-recovery-results-20261128.md), hybrid Macro0.630269937; budget исчерпан, completed367, reserve24 |
| R6.6.C Nonlinear Hybrid | Zero-fit design завершён; один C01 MLP64 предложен, implementation/training pending | [Feasibility и конкретный proposal](r66-c-nonlinear-design-20261128.md),3 classifier attempts ещё не утверждены; без encoder/LR repeats/nested reserve |
| R6.6.D Contrastive/Discriminative | Условное исследование | Отдельные pair/mining/loss contracts и budgets |
| R6.5.B Advanced Urgency | Открытый отдельный вопрос | Использует самостоятельный urgency audit A+, targets не исключаются |
| R6.6.E Text/Data Interventions | Условное исследование | Только versioned train-only pipelines, original dataset immutable |
| R6.2 Nested Verification | Обязательный evaluation protocol, reserve не расходуется сейчас | Изоляция selection нужна на каждом этапе, final nested budget отдельно |
| R6.7 Constrained Comparison | Общая evidence registry | Совместные targets и resource trade-offs, не один оптимизированный score |
| 9.7.F Freeze | Закрыт до отдельного решения | Immutable полный inference/evaluation contract |
| 9.7.G Validation | Закрыт до authorized freeze и разрешения | Нет uncontrolled tuning по validation |
| Практикум №13 Final test | Закрыт | Независимая однократная приёмка только с явным разрешением |

Не требуется выполнять все перечисленные методы. Если evidence опровергает гипотезу или ресурсный контракт, этап обоснованно упрощается, откладывается или закрывается. Закрытие конкретного метода не снижает acceptance targets.

## 2. R6.6.A+ как общий источник evidence

Шесть обязательных блоков: intra/inter-class geometry; EC1/3/12 templates/NN; exact/near/template conflicts; subject/body/thread structure; prediction-time workflow availability; отдельный quantitative urgency audit. Дополнительно zero-fit sampling panel на точном FT02 inner-fit.

Данные: pinned train, frozen embeddings, existing OOF/raw scores. Без обучения classifier/encoder, extraction, new tokenizer/model forward, learned dimensionality reduction или fitted text transforms. Aggregate audit завершён и разобран в [results](r66-a-plus-results-20261128.md); AI counts не подставлены вместо количественных measurements.

Связь с будущим выбором:

- Если геометрия разделяет classes, но historical linear decisions часто ошибаются, рассмотреть C или корректно изолированную decision/calibration гипотезу.
- Если rare-class neighbourhood смешан, но текст различим и group diversity достаточна, рассмотреть B или D.
- Если overlap связан с повторяемыми шаблонами/неполными полями, рассмотреть E и первичную семантику источника.
- Если availability неизвестна, не объявлять ни отсутствие, ни наличие target leakage доказанным.
- Любой такой вывод является research hypothesis. Numeric F1 ceiling и label correctness из audit не выводятся.

## 3. B: варианты sampling и сопоставимость

Сравниваются natural shuffle и replacement control, group-balanced, class-balanced, class-aware group-balanced, partial mixture и effective-number sampling. Нельзя называть uniform frozen groups class-balanced распределением: class masses различаются.

По каждой политике: exposure, unique ID/group coverage, repetition и concentration diversity по классу/fold, при одинаковом числе draws и будущих optimizer steps. S3 и partial policies могут уменьшить domination крупных групп, но при support EC1=51 всё равно повторяют малое число независимых групп. Oversampling не создаёт новую информацию.

Изменение sampling и encoder loss фиксируется совместно. Natural+W03, balanced+CE и importance-corrected W03 имеют разные контракты. Для оценки одного causal effect может потребоваться дополнительный control, его fits не скрываются в исходных шести.

Три encoder trainings и три hybrid LR fits относятся к **одной** выбранной family, не к каждому из девяти diagnostic sampler вариантов. R1 завершил эти6 fits; completed total теперь367, вместе с failed parent учтено7 B attempts. Inner IDs, optimizer/scheduler steps, LR, initialization и checkpoint selection максимально совпадают с FT02; каждое отклонение перечисляется. [Результат](r66-recovery-results-20261128.md) не улучшил A02/H01; повторять завершённые fits не требуется.

## 4. C: нелинейные hybrid alternatives

Сохраняются для отдельного review: XGBoost, LightGBM, CatBoost, compact MLP, sparse/dense multi-branch classifier, fold-local ensemble/late fusion. На этом этапе не утверждается, что какой-либо из них установлен, подходит под resource budget или превосходит references.

При входе в C нужны отдельные primary documentation/dependency checks и матрица: sparse input/negative dense features, CPU/GPU memory, duration, inference latency, model size, редкие classes, сложность. Не выполнять dense conversion высокоразмерной sparse матрицы ради совместимости без расчёта памяти. Любые fitted feature selection, projection, ensemble weights и calibration обучаются только внутри соответствующего training scope и учитываются как learned components.

В [zero-fit feasibility review](r66-c-nonlinear-design-20261128.md) предложен один MLP64 на неизменных R4-EC04 features и pretrained S02/J02:20 fixed epochs,3 classifier attempts, timeout900s/2GiB/one thread. [Proposal config](../../../configs/praktikum09-r66-c-proposal.json) не executable и не разрешает обучение. Local installed source подтверждает CSR/sample weights; actual runtime/backend readiness и fit resources ещё не проверены. Изменение minibatch loss denominator зафиксировано; inner/outer checkpoint selection не предлагается. Новый fit budget C ещё не утверждён. Заимствовать исчерпанный classical reserve или24 nested inner fits нельзя.

## 5. D: discriminative representation

Варианты: supervised contrastive, triplet loss, CE+SCL, class-aware contrastive sampling, prototypes, focal и class-balanced loss. Они не включаются одновременно в один первый опыт без ablation budget.

Нужны явные positive/negative definitions, native-label reliability assumptions, microbatch geometry и loss weights. Gradient accumulation не создаёт автоматически большой contrastive batch. Hard negatives добываются только внутри соответствующего training scope; outer evaluation и inner holdout не становятся mining pool. AI descriptive topics не заменяют labels.

Прототип как descriptive mean в A+ не является обученным prototype classifier. Если prototype prediction станет методом D, это отдельная модель/decision policy и отдельный protocol.

## 6. R6.5.B: advanced urgency

В A+ quality/ranking анализируются отдельно от движения decision boundary. Сохраняются fixed Type gate, oracle/serving union и gate-lost U0; AP и PR curve берутся из existing raw scores, без новой threshold optimisation.

**Dedicated linear U0-vs-REST на прежних R4 features/W03 уже выполнен как узел A в R6.5.** Его не нужно снова выдавать за новый эксперимент. Отдельная dedicated модель оправдана только конкретным изменением learner, features или objective и новым budget.

Условные варианты: nonlinear root/branch nodes, specialized U1/U2, binary focal/cost-sensitive objective, urgency contrastive representation, calibrated soft hierarchy, nested threshold selection, fold-local ensemble. Все learned calibration/threshold/ensemble choices изолируются во внутреннем цикле. Рост recall за счёт большего числа alarms не объявляется representation improvement.

## 7. E: текстовые вмешательства

Только если audit даёт основания: thread parsing, latest-message view, field-specific weighting, signature/footer isolation, template-aware views и negation handling. Исходные CSV не переписываются, каждая pipeline version имеет provenance и отдельную input-availability гипотезу.

Нельзя восстановить утраченный текст из предположения. Удаление footer или masking workflow поля может уничтожить полезный context; оно не выполняется автоматически. Наличие resolution fields не доказывает temporal leakage без source evidence. Augmentation требует отдельного native-label preservation контракта и согласования.

## 8. Nested, сравнение и приёмка

Изоляция hyperparameter, checkpoint, threshold, fitted preprocessing, calibration и ensemble weights обязательна уже во время исследований. Final nested review не исправляет использование outer labels задним числом.

24 inner fits сохраняются. Budget рассчитывается по всем обучаемым узлам/encoders/heads, а не только по отображаемым policy names. Новые outer refits и neural inner trainings считаются отдельно. Historical pooled OOF не используется вместо новых inner predictions, если соответствующие модели видели external rows.

R6.7 registry содержит Macro/Weighted F1, per-class metrics и supports, oracle U0 AP, oracle/E2E recall и FP/FN/FPR, joint, fold stability, paired errors, training/inference resources, encoder-inclusive latency, artifact size, reproducibility и operational complexity. Cached latency не подтверждает API ≤2s. Неуспех одного обязательного target нельзя компенсировать хорошим weighted score ресурсов.

Freeze должен включать candidate, preprocessing, input/label mapping, feature schema, decision policy, calibration/thresholds, versions/hashes и evaluation contract. Никакой validation до отдельно authorized freeze. Неуспех validation требует раскрытия и заранее определённого reopening policy, не uncontrolled tuning. Final test закрыт до №13 и явного разрешения.

## 9. SWOT и взвешенная матрица решений

| SWOT A+ | Содержание |
|---|---|
| Strengths | Использует неизменные train/cache/OOF evidence, не тратит fit budget, связывает Category и Urgency |
| Weaknesses | Нет verified codebook/chronology, limited near-pair coverage, exploratory selection history |
| Opportunities | Найти подходящий sampler по diversity, отделить boundary/representation/data hypotheses |
| Threats | Принять cosine за label correctness, template overlap за noise rate, probability diversity за independent sample count |

Для сравнения следующих методов предлагается матрица с весами: research information 30%, isolation/validity 25%, reproducibility 20%, resource feasibility 15%, usefulness for next decision 10%. Scoring 1-5 и justification заполняются после получения подходящих evidence, не по вымышленному прогнозу F1.

Hard gates до weighted comparison: разрешённый scope/budget, нулевой доступ к closed splits, сохранение labels/evidence, отсутствие запрещённого повторного эксперимента. Weighted score не отменяет этих gates и не является model acceptance. Для sampler выбора используются измеренные exposure/diversity/repetition и сравнительные assumptions, пока scores не присваиваются.

## 10. Сохранённый порядок работы

Evidence review -> hypotheses -> alternatives -> SWOT/weighted matrix -> controlled design -> fit/resource budget -> decision review -> implementation -> targeted unit/regression checks -> read-only preflight -> manual authorized execution -> manifest verification -> critical results review -> Russian documentation/Git history.

Assistant готовит artifacts и анализирует результаты, но не запускает tests, preflight, audit/training или pipeline verify вместо пользователя. Git commit/push отдельно не разрешены.

Текущий deliverable: completed A+ review, сохранённый failed B1 evidence, [completed Recovery R1 critical review](r66-recovery-results-20261128.md) и [zero-fit C feasibility/design](r66-c-nonlinear-design-20261128.md). Пользователь завершил78 tests, preflight,6 R1 fits и verify83 outputs/9 epoch states. Hybrid Category Macro0.630269937 ниже A02/H01 и target0.72. Completed fits367, B attempts7 включая1 failed parent, reserve24. C01 предлагает3 fixed-budget classifier attempts, но implementation/training budget ещё не утверждён; urgency описан отдельно без назначенного training budget. Old/new pinned sources, claims, manifests и runs сохраняются; assistant ничего не исполняет вместо пользователя. Manual CSV не требуется. Minimum Category/Type/Urgency Macro F1 ≥0.72, oracle/E2E U0 recall ≥0.80 у одного urgency-кандидата, Polaris acceptance и operational contracts сохраняются.
