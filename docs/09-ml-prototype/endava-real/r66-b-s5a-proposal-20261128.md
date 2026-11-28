# R6.6.B: S5a + importance-corrected W03, proposal

**Последующее решение 28.11.2026:** пользователь ответил «Devam edelim» после предъявления этой exact family и бюджета6. Подготовлен [отдельный implementation/manual](r66-b-manual-20261128.md) с runtime config, закрепляющим исходный proposal JSON. Ниже сохранён текст первоначального proposal; его прежний статус не отменяет последующего согласия. Assistant ничего не исполнял, training evidence ещё нет.

Дата: 28.11.2026. Local ID `DRAFT-R66B-S5A-ICW03`, не OPT assignment. **Не утверждён, training не разрешён, implementation и run command отсутствуют.** Пользователь завершил A+ и предоставил успешный verify. [Критический разбор](r66-a-plus-results-20261128.md) обосновывает этот единственный рекомендуемый начальный вариант; другие samplers не объявлены неработоспособными.

Reviewable config: `configs/praktikum09-r66-b-s5a-proposal.json`. Это самостоятельный draft, не изменение завершённого audit или его pinned source/config. Никаких полей для ручного заполнения пользователем нет. Все inner hashes будут автоматически получены из закреплённых parent plans при implementation.

## 1. Гипотеза и предел интерпретации

Увеличить частоту появления rare native classes умеренно, сохранив ожидаемую историческую W03 loss objective через importance correction. Проверяем, даёт ли другая последовательность/частота предъявлений и соответствующее изменение per-example gradients лучшее representation при том же количестве optimizer steps.

Это не обещание устранить EC1/3 overlap и не claim достижения 0.72. S5a не выравнивает группы внутри класса. Replacement меняет coverage относительно natural shuffle. Gradient clipping, dropout и AdamW не сохраняют identical optimization trajectory даже при равной expected loss objective. Отдельный S0R/matched control позволил бы лучше разделить replacement и sampling effects, но не включён в шесть fits и не запускается автоматически.

## 2. Точный sampler и loss

Только исходный FT02 inner-fit. Для класса c с n_c rows: beta=.99, `E_c=(1-beta^n_c)/(1-beta)`, `q_i=(1/E_c)/sum_d(n_d/E_d)`. Sampling с replacement, N draws за epoch, 3 epochs. q_i вычисляется до training, не зависит от predictions, AI topics, inner/outer evaluation labels. Не выбирать training seed по удачному simulated coverage; использовать 90400+fold как исходный NumPy training seed FT02.

W03 weights определяются один раз по исходным inner-fit native supports, как в FT02. Per-example coefficient `a_i=w_i/(N*q_i)`. Effective-batch loss `sum_i(a_i*CE_i)/actual_batch_rows`. Сумма weights не является denominator, дополнительной batch normalization нет. В неполном последнем effective batch используется фактическое число rows, как раньше.

Измеренные ожидаемые exposure multipliers: EC1 3.986-4.112, EC3 2.402-2.437, EC12 5.908-6.580. В девяти A+ simulations все rare records/groups присутствовали. Это не новая независимая информация и не требование подгонять training draws под эти realised counts. Имплементация должна сверить q_i, normalization и analytic exposure с sealed A+ S5a до первого optimizer step.

## 3. Что совпадает с FT02

| Fold | Recorded inner seed index | Inner-fit / holdout | Initialization seed | Epochs | Optimizer steps |
|---|---:|---:|---:|---:|---:|
| 0 | 19 | 18086 / 4572 | 90400 | 3 | 1698 |
| 1 | 26 | 18139 / 4519 | 90401 | 3 | 1701 |
| 2 | 23 | 18179 / 4477 | 90402 | 3 | 1707 |

Все ordered fit/inner ID hashes сверяются с pinned FT02 plan и completed A+ plan. Не искать новые splits. Поддерживаемые classes, frozen groups, исходные text fields и exclusions не меняются.

Каждый fold начинается с того же original pretrained S02 BGE snapshot/revision, **не с FT02 selected checkpoint**. Иначе это был бы дополнительный training stage с другой историей. Полный encoder unfreezing; joined subject/body, max_length256; BF16 autocast; head Dropout(.1)+Linear(384,10); microbatch8, accumulation4, effective32; gradient checkpointing false, как прежний approved attempt [8,4,false].

AdamW: encoder2e-5/head2e-4, weight decay.01, остальные defaults как в исходной функции. Gradient clipping norm1. Scheduler сохраняет точную FT02 step-factor формулу и `warm=max(1,int(.1*steps))`. Total1698/1701/1707 steps, всего5106. Никаких дополнительных epochs или automatic retry.

Checkpoint выбирается из epochs1/2/3 только по исходному inner holdout: Macro F1, затем weighted F1, затем earliest epoch. То, что прежний FT02 выбрал epoch3 во всех folds, не означает принудительный выбор epoch3 для B. Outer evaluation используется только после selection; full outer-train encoder refit не выполняется.

## 4. Hybrid и сравнение

После выбранного checkpoint каждый fold выполняет H01-compatible J02 extraction: separate subject/body512, 768-dimensional concat/L2, прежний precision contract, тот же full outer-train/eval cache order. Новый cache хранится отдельно. Известное различие joined256 training и separate512 extraction сохраняется для comparability, а не выдаётся за чистый input-architecture effect.

Один hybrid LR fit на fold: прежний H01/R4-EC04 sparse factory, dense multiplier1, natural full outer-train и его W03. Не oversample sparse/LR training rows. Fitted sparse transforms только внутри соответствующего outer-train. Category direct neural readout может быть сохранён из уже обученного head без дополнительного fit; не запускать новые heads, policies, threshold tuning или ensemble selection.

References: FT02 direct, H01 hybrid, R4-EC04 и historical Category leader A02 Macro F1 .6522548268850626. Отчёт содержит direct/hybrid Macro/Weighted F1, per-class support/P/R/F1, confusion, paired corrected/regressed rows по классам/folds, fold stability, new geometry/exposure, time/memory и provenance. Не выбирать лучшие folds от разных models и не объявлять exploratory OOF независимой приёмкой.

Исследовательский прирост сравнивается с strongest historical candidate, а не только с более слабым H01. Частичный прирост не заменяет обязательный Macro F1 >=.72. Если B не улучшит результаты, не увеличивать автоматически balancing, epochs или число seeds; отдельно рассмотреть C/D/E по общей evidence.

## 5. Budget, ресурсы и approval boundary

Proposal: **3 encoder training sessions +3 hybrid LR fits =6**. Approved new fits сейчас0. При полном успешном выполнении cumulative count стал бы367; пока остаётся361. Никакого заимствования 24 nested inner fits или исчерпанного classical reserve. Urgency fits0, outer encoder refits0, matched control fits0.

Предлагаемые ограничения: один GPU training process; allocator не выше5 GiB с прежним dynamic cap, свободная VRAM не ниже512 MiB. Прежний FT02 allocator cap был4842323968 bytes. Новый training timeout900s на fold (old observed FT02 428-455s), это cap proposal, не обещание новой duration. Extraction timeout1800s как в H; CPU LR один поток, observed RSS2GiB, timeout180s. Суммарный верхний wall budget этих отдельных stages не является fit budget или latency forecast.

Новые optimizer smoke steps не добавляются автоматически. Targeted tests проверяют loss/sampling algebra на synthetic arrays, without real model fit. Source-integrity mismatch, resource failure или training exception фиксируются с attempted/completed ledger; retries, claim deletion и silent extra fits запрещены.

После явного принятия exact proposal: additive implementation без изменения pinned FT02/H01/A+ source, targeted tests, read-only preflight, manual execution пользователем, manifest verification и critical review. Сейчас tests/training/B implementation assistant не запускал и не создавал. API benchmark, freeze, validation и final не разрешены.

Minimum Endava Category/Type/Urgency Macro F1 >=.72, same-candidate oracle/E2E U0 recall >=.80, Polaris targets/API contract и reserve24 сохраняются. Category B не является Urgency решением. AI provenance не меняется, manual CSV не требуется. Independent final test закрыт до №13 и явного разрешения.
