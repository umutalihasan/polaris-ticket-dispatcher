# Реестр согласованных решений 9.1R-9.6

48 решений утверждены пользователем. Это проектные решения, не свидетельство выполнения экспериментов. Исторические результаты 9.4/9.5/5R/6R сохраняются. В 9.6.IMP реализуется только обязательный baseline; остальные кандидаты остаются в плане исследований.

| ID | Выбор | Решение | Реализация 9.6.IMP |
|---|---|---|---|
| MA01 | D | Shared Engine + Scoped Runners + Optional Suite | Общий fit, два CLI, отдельная агрегация |
| MA02 | C | Independent Thin Notebooks | Два notebook читают проверенные результаты |
| MA03 | C | Typed TaskSpec + Shared Functional Core | Существующие Task, factory, metrics |
| MA04 | C | Fixed Allowlists + Independently Pinned Fingerprints | Четыре фиксированных файла |
| MA05 | A | Independent Task-local Fitted Pipelines | Шесть отдельных fit |
| MA06 | C | Versioned Typed JSON + Resolved Config + Provenance | Строгая конфигурация и параметры factory |
| MA07 | A | CPU-first Sequential + Measured Resource Budget | Один поток, измерения времени |
| MA08 | C | Immutable Scoped Runs + Verified Completion | Новый ID, manifest последним |
| MA09 | C | Selective Retention + Verified Profile Bundles | Локальные кандидаты; bundle после выбора |
| PP01 | D | Baseline-preserving Versioned Policies | text-join-v1 |
| PP02 | A | Simple Join Baseline | combine_text |
| PP03 | A | Preserve Historical Missingness + Diagnostics | Пустая тема сохраняется |
| PP04 | D | Baseline + Controlled Normalization Candidates | Изменения отложены |
| PP05 | A | Full Historical Text + Runtime Admission | Без обрезки; admission отдельно |
| PP06 | D | Native Taxonomy + Task-specific Eligibility | Task scope и eligible labels |
| PP07 | C | Frozen Records + Collision/Group Diagnostics | Frozen split, прежние аудиты |
| PP08 | D | Native Processing + Coverage + Serving Parity + Privacy | Только subject/text; данные локально |
| FE01 | B | Mandatory TF-IDF + Controlled Count/Binary Comparisons | TF-IDF; сравнения после baseline |
| FE02 | B | Unigram Reference + Word (1,2) Candidate | Unigram сейчас |
| FE03 | B | Bounded char_wb (3,5) Candidate | Отложено |
| FE04 | B | Joined Reference + Separate Subject/Body Channels | Отложено |
| FE05 | B | Equal-weight Word + Character FeatureUnion | Отложено |
| FE06 | B | Default L2 + Controlled Weighting Ablation | Default L2; ablation отложена |
| FE07 | A | Sparse-first + Deferred Embeddings | Без embeddings |
| FE08 | B | Bounded Sparse CPU-first + Resource Diagnostics | Sparse, время, размер |
| FE09 | B | Staged Ablation + Task-specific Bounded Plan | Только шесть fit |
| FB01 | C | Task-specific Imbalance + Multi-metric Evaluation | Macro/weighted/accuracy и support |
| FB02 | C | Fixed Eligible Labels + Support + Coverage | Явный список классов |
| FB03 | B | Majority + Analytical Uniform/Stratified Controls | Старые freq; аналитические контроли новых задач |
| FB04 | C | Macro/Weighted F1 + Critical Diagnostics + Extreme Controls | Critical diagnostics; крайние правила аналитические |
| FB05 | C | Oracle + Predicted Gate + Applicability Diagnostics | Oracle и G00-G04 |
| FB06 | C | Independent + Conditional Outcome + Joint Exact Match | 14 joint сравнений |
| RC01 | B | Support + Recall Intervals + Paired Analysis | Wilson и paired P/T/U; расширенный анализ №9.8 |
| RC02 | C | Standard/Balanced + Partial Weighting Candidates | Partial отложен |
| RC03 | C | Frozen Benchmark + Train-only Group/Template Diagnostics | Frozen; прежние аудиты, новые diagnostics позже |
| RC04 | C | Native Labels + Data-aware Error Stratification | Native labels; расширенный анализ позже |
| RC05 | C | LR + Bounded Sparse Challengers | LR сейчас |
| RC06 | C | Explicit Raw/Null Scores + Conditional Train-only Calibration | Raw/local; calibration отложена |
| RC07 | C | Quality-resource Pareto Screening + Runtime Benchmark | Offline profiling; runtime №10/12 |
| PU01 | B | Standard + Balanced LR Baselines | P01/P02/T01/T02/U01/U02 |
| PU02 | B | Task-local Standard/Balanced + Partial Weighting in 9.7 | Только class_weight |
| PU03 | A | Nominal Multiclass + Critical/Ordered-error Diagnostics | Четыре priority класса |
| PU04 | B | Hierarchical Hard Gate + Deferred Alternative Research | Type 0 запускает urgency |
| PU05 | A | Native Argmax + Applicability Diagnostics | Без отдельного threshold |
| PU06 | C | Four Learned Chains + Oracle + Full-ticket Joint | G00-G04, 14 joint |
| PU07 | A | Independent Raw/Null Scores + Local Probability Evidence | Полные probability vectors локально |
| PU08 | C | Sequential Profiling + Conditional Graph Diagnostics | Sequential, simulated invocation count |
| PU09 | B | Six Missing Fits + Verified Evidence Reuse | Проверка исторических CSV и metadata |

## Границы

Ни один кандидат не выбран для deployment. Порог Macro F1 >= 0.72 и critical recall >= 0.80 относится к финальной оценке Polaris №13, не к обязательному завершению baseline. Нельзя читать или хешировать закрытые выборки, повторно готовить данные или менять API/DDL. Код urgency 3 остаётся в исходных данных; N/A является принятой структурной интерпретацией, не подтверждённым бизнес-значением кода. Для Endava нет порога critical. Новые эксперименты 9.7 требуют отдельного плана после измерений.
