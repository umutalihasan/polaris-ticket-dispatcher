# 9.7.R6.6.A+: Quantitative Feature & Learnability Audit

**Статус execution:** пользователь завершил audit и verify, 26 targeted tests прошли. [Количественные результаты и B recommendation](r66-a-plus-results-20261128.md). Ниже сохранён исходный design; statements об отсутствии execution относятся к его первоначальной фазе. Завершённые run/source/config не переписаны.

**Обновление реализации 28.11.2026:** пользователь разрешил подготовить пакет по этому дизайну. Реализация и synthetic tests добавлены, см. [manual](r66-a-plus-manual-20261128.md). Assistant не запускал tests/preflight/audit/verify. Ниже сохраняется исходный design; формулировка о ещё не реализованном CLI описывает его прежнюю фазу. Draft config не переписан; executable runtime contract находится в отдельном `configs/praktikum09-r66-audit.json`.

Дата: 28.11.2026. Статус: **подробный дизайн zero-fit/train-only audit, численные результаты ещё не получены**. Пользователь принял AI-assisted review с сохранением AI provenance, без human verification и без ручного CSV как обязательного шага. Теперь требуется количественный audit до выбора R6.6.B. Настоящий документ не утверждает sampler/loss configuration и не разрешает training B.

Assistant подготовил дизайн и draft config. Tests, preflight, audit execution, sampling simulation, embedding calculations и training не запускались. Пользователь сохраняет самостоятельное исполнение команд. Implementation audit следует после review данного контракта. Команды для ещё не реализованного CLI не приводятся.

## 1. Неизменные границы и входы

Учёт: 361 completed 9.7 fits, 131 approved numbered ML decisions, 81 ADR. Classical reserve = 0; 24 nested inner fits не использованы. AI descriptions не являются native codebook, pseudo-labels, gold standard, training features или основанием исправлять исходные labels.

| Scope | Число строк | Использование |
|---|---:|---|
| Закреплённый train | 33995 | Text structure и exact views |
| Category benchmark | 33986 | Те же 10 поддерживаемых native classes |
| Исключённые ранее Category codes | 9 | Сохраняются в train; не добавляются в benchmark и не удаляются |
| Urgency oracle | 9713 | Native U0/U1/U2 = 1171/4744/3798 |
| Predicted Type gate | 9663 | Существующий fixed-gate serving scope |
| Urgency oracle/serving union | 9811 | Coverage анализа имеющихся scores |
| Conditional urgency | 33995 | Включает N/A от gate, не новый обучаемый класс |

Разрешён только точный `data/external/endava-real/prepared/train.csv`, SHA-256 `4f493b1f2d95b5420fc14d72b463a2ff3bef3c780adfe812fba89248991357d9`. Frozen fold file: `runs/p097-20261126T130859Z-31a840f3/endava-native-v1-folds.csv`, SHA-256 `ca716dfb75823ce1884ffd4d799cd0e744110c8bf307a629aeff4aef497b4715`.

| Источник | Manifest SHA-256 | Роль |
|---|---|---|
| R3 cache `p097r3cache-20261127T071944Z-680a154c` | `90619210c015e4695ca66f384799dae681d19992c3693f0220020964548add40` | Pretrained S02/J02, IDs и metadata |
| H `p097r6hybrid-20261127T153849Z-517c522f` | `635e03eee52d33d5d659a6522f4574350862bdd7d6e62d9ebb0efb06c385d2ea` | Fold-specific H01/H02 caches и predictions |
| Neural `p097r6neural-20261127T143259Z-c788347c` | `ad982647284f6bdf3d2fec7e46e6a0d4f3d802678a1a61cbba67eb490335f309` | FT02/FT04 splits, step/seed/checkpoint lineage |
| R4 `p097r4-20261127T082851Z-71d5ebd9` | `644102a7c682579842c47022c56bcd0a1d30e00ac136e84175578bc7ad2bfc62` | EC04/EU04 OOF references |
| R6.3 `p097r6asym-20261127T140238Z-2f5743fb` | `81fbb0697e71a762bc63b72b9535c073583c9df66d305c6dc6966443b3806cc4` | A02/A06 OOF references |
| R6.5 `p097r65hier-20261127T165039Z-93f4a33b` | `0e826be93078724a655673f722c8fa2390bc322c303c0c7f000b7d46023b9841` | HARD/SOFT decisions, raw node scores |
| AI review `p097r66aireview-20261127T172747Z-9f8398c1` | `adacfd5fbb18861104febb36aee725511f72cad55b64b01d84f5f118e59b1262` | Только qualitative evidence, не truth |

Точные существующие artifacts проверяются по закреплённым manifest entries. Не перечислять data directories, не читать raw unsplit, validation или final test, включая hashing. Не создавать split заново. Если inner identities восстанавливаются в памяти, они обязаны совпасть с прежним FT02/FT04 plan. Никаких fit, model loading, encoder forward или новой extraction.

## 2. Два корректных embedding пространства

**E0, основной:** существующий pretrained BGE S02/J02, 768 float32, один общий label-independent space. Проверяются ID order, finite/L2 contract, zero vectors и manifest. Используется cache, не новый encoder inference.

**E1, вторичный:** H01 для Category и H02 для Urgency, отдельный encoder/task/checkpoint на каждый outer fold. Сравнивать query и references только внутри соответствующего fold cache. Векторы разных checkpoint или task нельзя складывать в одну общую геометрию. Между folds агрегируются только statistics с denominators.

Прежние H audit результаты сохраняются как historical evidence. Завершённые trainings, checkpoint restoration и extraction не повторяются. A+ добавляет E0/E1 сопоставление, EC12 и новые geometry/text/sampling measurements. Старые metrics берутся из pinned reports; новая статистика явно отделена от уже известной.

## 3. Блок Q1: intra-class similarity и inter-class overlap

Для каждой задачи и fold references принадлежат только outer-train, queries только соответствующему outer-evaluation внутри train. ID и frozen group query исключаются из reference pool. Для Urgency references только true-applicable outer-train U0/U1/U2; serving N/A ошибки описываются отдельно.

Метрики:

- Cosine distributions same-label и different-label: count, median, p10/p90, mean, per-fold значения.
- Матрица class-to-class similarity с class-balanced reference diagnostic view, чтобы огромный EC4 не задавал весь результат.
- `s_same`: максимум cosine среди same-label references; `s_other`: максимум среди остальных; margin `s_same-s_other`.
- Доля queries с margin ≤0, distribution margin и missing-reference support.
- Row-weighted и group-aware descriptions с явными denominators. Descriptive means не превращаются в prototype classifier.

NN search использует полный подходящий outer-train. Для balanced distribution view выбирается до 256 разных training groups на класс/fold и одна hash-selected строка на группу. Это отдельный descriptive reference sample, не замена полного NN pool. Zero-norm строки исключаются только из cosine denominators и учитываются как missing, не удаляются из benchmark.

Queries Category: все EC1/3/12, до 256 queries остальных классов, по возможности из разных групп. Queries Urgency: все 1171 U0, до 512 U1 и 512 U2. Hash selection фиксируется до расчётов на весь train, затем queries распределяются по исходным folds; лимит не умножается на три. Для полного error audit никаких таких query caps нет.

Cosine является нормированным dot product; score не считается calibrated probability. [Определение cosine similarity](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.pairwise.cosine_similarity.html).

## 4. Блок Q2: EC1/3/12, templates и fold-aware neighbours

Одинаковый список rare queries применяется к E0 и соответствующему E1. Фиксированные k = 1, 5, 10. Отчёт: top-1 same-label, top-k any same, top-k label purity, nearest positive rank до исследованного k, positive/negative cosine и margin. Шкала class prevalence показывается рядом: редкий класс имеет меньше возможных neighbours.

Nearest neighbours не являются новым KNN classifier, новые accuracy/F1 такого classifier не публикуются. Эти показатели не служат performance ceiling или доказательством неверной разметки. Сходство старых ошибок нескольких моделей не становится исполнимым oracle ensemble.

Для EC1/3/12 отдельно показываются:

- Native support и число unique frozen groups.
- Same-group/template repetition в training references.
- Common historical errors R4-EC04/A02/H01 и correct-by-reference, по всем eligible ID.
- Геометрия common errors и correct cases, без подбора новой decision policy.
- Fixed lexical template view и её различие с semantic cosine. Одинаковый шаблон не равен одинаковой бизнес-категории.

AI observations, включая reporting cluster EC12, могут мотивировать вопрос, но не определяют query labels или template truth. Quantitative template counts вычисляются независимо от AI descriptive topic.

## 5. Блок Q3: exact, near-duplicate и template conflicts

Эти отношения нельзя объединять в один noise count:

| View | Определение | Что проверяется |
|---|---|---|
| Raw exact pair | Полное совпадение пары subject/body | Exhaustive train hash buckets |
| Normalized exact pair | NFC + casefold + whitespace отдельно по полям | Exhaustive, граница полей сохраняется |
| Joined exact | Отдельный joined view | Не путать с совпадением двух полей |
| Lexical near-duplicate | Character 5-gram Jaccard ≥0.90 | Только явный candidate pool |
| Template similarity | Фиксированная audit-only маска временных/forward-prefix токенов, Jaccard ≥0.80 | Не новый preprocessing для model |
| High semantic similarity | Cosine bins ≥0.95 и ≥0.99 | Не объявлять автоматически near-duplicate |

Результат хранит отдельные view flags, native-label conflict и primary relation с приоритетом raw exact -> normalized exact -> lexical near -> template-only -> semantic-only. Subject-only совпадение, особенно пустое, не объявляется полным duplicate. Full-train native-code counts и десятиклассовый benchmark показываются отдельно.

**Важно:** для Q1/Q2 same frozen group исключается, а для поиска duplicate conflicts те же группы обязательно включаются. Candidate pool Q3 = within-frozen-group pairs + exact normalized subject blocks + fixed top-10 cross-group semantic pairs. Последний источник повторно использует только уже рассчитанные Q1/Q2 neighbours и их выбранные query cohorts, отдельно по E0/E1 и task/fold. Он не запускает full-train all-pairs NN search. Пулы объединяются без повторения пары; coverage по query labels/folds и источнику pairs публикуется явно.

Exhaustive exact buckets покрывают весь train. Near/template проверка bounded: до 8192 детерминированно выбранных pair indices на крупный group/subject block, общий максимум 150000 candidate pairs. Для больших blocks pair indices выбираются без материализации полного Cartesian product, seed привязан к fixed hash блока. В пределах блока при меньшем числе pairs обработка полная. При превышении лимита counts/caps/truncation обязательно отражаются. Доля near conflicts относится только к examined candidates, не ко всем возможным train pairs.

Используются фиксированные lexical sets, без fitted TF-IDF/IDF, clustering, learned threshold, PCA/SVD или нового embedding. Новые audit buckets не заменяют frozen groups и не записываются в split. Ни конфликт, ни similarity не вызывают relabel, merge, удаления или автоматического mining training pairs.

## 6. Блок Q4: subject/body redundancy и forwarded threads

По всем train records и по каждому native class:

- Пустые/короткие поля, whitespace-word lengths, subject-as-substring, word-set Jaccard и доля subject tokens в body.
- Cosine между subject и body из двух половин J02: **каждую 384-мерную половину заново нормировать отдельно**. Нельзя принять dot двух ненормированных половин за cosine. Empty/zero field vectors дают missing, а не искусственный ноль similarity.
- Фиксированные forwarded/reply markers, повторяемые header/date fragments, legal footer и automatic notification markers, их число/длина/расположение.
- Сопоставление с existing OOF error strata, с полным support и без заявления причинности.

Предобработка источника могла убрать переносы строк, числа и часть слов. Поэтому regex markers являются surface heuristics, а отсутствие marker не доказывает отсутствие thread. Потеря отрицания не восстанавливается по предположению; возможные subject/body polarity contradictions считаются отдельными подозрениями. Current/latest-message extraction, footer removal и learned field weighting здесь не применяются к model inputs.

## 7. Блок Q5: workflow availability и потенциальная leakage

Нужны два раздельных результата: **что видно в тексте** и **доказано ли, что это доступно в момент прогноза**.

Marker dictionary фиксируется заранее: category, priority, assigned/assignee, owner, resolution/resolved/closed, task/reference, approval и survey/result notifications. Для каждого pattern: версия regex, field, counts, co-occurrence с native classes, примеры только в private local evidence.

Availability ledger:

| Состояние | Необходимое основание |
|---|---|
| verified_at_prediction | Первичный contract/lineage/timestamp подтверждает присутствие до прогнозирования |
| verified_post_prediction | Первичный источник подтверждает появление после решения/outcome |
| unknown | Текст содержит признак, но временная доступность не установлена |

Запрос пользователя, quoted prior resolution, system-generated workflow fields и outcome notification получают разные semantic evidence tags. Само слово priority или наличие resolved не доказывает target leakage. Корреляция с native code тоже не устанавливает доступность/причинность. При отсутствии первичного evidence итог availability остаётся unknown.

Audit не обучает marker-only classifier и не маскирует поля для повторной оценки модели. Новые текстовые преобразования относятся к отдельному R6.6.E. Источник сомнений не устраняется чтением validation/final test или raw unsplit archive.

## 8. Блок Q6: отдельный Urgency error & learnability audit

References: R4-EU04, A06, H02, FT04, R65-HARD и R65-SOFT. Используются сохранённые OOF predictions/raw scores и pinned reports, без повторного вызова моделей. Старые metric results сохраняются, новые error strata и geometry добавляются отдельно.

Обязательные outputs:

- Oracle U0/U1/U2 confusion, support, precision/recall/F1 и score-margin distributions, отдельно conditional N/A.
- U0 AP и descriptive PR curve из существующих raw scores, с обработкой ties. Никакого выбора threshold или повторения прежней 147178-point policy search.
- E2E U0 TP/FP/FN, FN как U1/U2/gate N/A, FP по true U1/U2/N/A, fixed gate loss 15 U0.
- Common errors и disagreements references; union правильных ответов не выдаётся за доступную модель или верхнюю границу.
- E0/E1 geometry для U0/U1/U2 с теми же fold/group ограничениями Q1, сравнение common-error и correct cohorts.
- Exact/near conflict profiles для urgency применимого scope отдельно от Category.

AP не заменяется trapezoidal PR-AUC. Для R65 HARD/SOFT ranking использует один raw root p0, поэтому одинаковая AP ожидаема; actual hard decisions берутся из сохранённого hard column, а не подменяются soft argmax. [Определение AP](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html).

Полный error audit охватывает все relevant OOF rows. Geometry query caps ограничивают только diagnostic calculations. N/A не становится четвёртой обучаемой urgency target. Native U0 не переименовывается автоматически в Polaris critical.

## 9. Панель sampling: только inner-fit, без encoder

До принятия B нужно сравнить все предложенные семейства. Пусть N = число прежних FT02 inner-fit rows, K=10, n_c = support класса, G = число frozen groups, n_g = размер группы, G_c = число групп с классом c, n_cg = число строк класса c в группе g.

| ID | Политика | Вероятность строки i класса c в группе g |
|---|---|---|
| S0 | Natural shuffle, как FT02 | Каждый epoch является permutation всех N, без replacement |
| S0R | Natural replacement, дополнительный diagnostic control | q_i=1/N, с replacement |
| S1 | Group-balanced | q_i=1/(G*n_g) |
| S2 | Class-balanced | q_i=1/(K*n_c) |
| S3 | Class-aware group-balanced | q_i=1/(K*G_c*n_cg) |
| S4a/S4b | Partial balancing, alpha=0.25/0.50 | q_i=(1-alpha)/N + alpha*q_i(S3) |
| S5a/S5b | Effective-number row sampling, beta=0.99/0.999 | w_c=1/E_beta(n_c), q_i=w_c/sum_d(n_d*w_d) |

Для S5 `E_beta(n)=(1-beta^n)/(1-beta)`. Это предлагаемый sampler, вдохновлённый effective-number weighting, а не утверждение, что исходная статья задаёт именно такой sampler. [Cui et al., Class-Balanced Loss](https://arxiv.org/abs/1901.05555).

S1 не равен S3: uniform groups не гарантирует uniform classes. В mixed-label группе S3 сначала выбирает c, затем группу, затем строку **этого c**. Partial alpha=0 соответствует natural replacement, а не исходному shuffle S0. Сравнение S0 и S0R позволяет видеть replacement effect.

Для всех stochastic policies три epochs по N draws, replacement разрешён. Для S0 каждый исходный объект встречается ровно один раз в epoch. Эти различия сохраняются в formulas и simulations, а не скрываются за общим словом balanced.

### 9.1. Что рассчитывается

- Class mass P_c, expected draws на класс, exposure per record и per unique group.
- Expected unique records `sum_i[1-(1-q_i)^T]`, unique groups `sum_g[1-(1-Q_g)^T]`, Q_g=sum_i_in_g q_i.
- Repeat fraction `1-expected_unique_records/T`, per-class count quantiles и maximum repeated exposure в simulation.
- Probability concentration diagnostics `1/sum_i(q_i^2)` и `1/sum_g(Q_g^2)`.
- Для класса отдельно условные diversity/coverage. Mixed-group mass суммируется по всем его rows/labels, группы не считаются независимыми дважды.
- Фиксированные simulations: seeds 660101/660102/660103, ровно N draws ×3 epochs на каждый fold/policy. Никаких optimizer calls.

Для S0 iid-replacement formula не применяется: unique=N за epoch и за три epochs, каждый row имеет multiplicity=3. Probability-concentration числа для S0 описывают его marginal distribution, а не фактическую уникальность draws. Формулы replacement используют устойчивые log1p/expm1 при малых q.

Concentration diversity не является количеством независимых наблюдений, статистическим ESS обученной модели или performance bound. Effective-number formula и probability concentration имеют разные смыслы и не смешиваются.

Все n_c/G_c/q_i вычисляются только на прежнем inner-fit соответствующего fold. Inner holdout, outer evaluation labels и AI topics не участвуют. IDs восстанавливаются только по recorded seed_index прежнего plan и сверяются с прежними hashes. Не повторять поиск нового или более удобного inner split. Missing class вызывает остановку. Численные sampler outputs ещё отсутствуют, поэтому выбор S3 или partial policy сейчас не объявляется окончательным.

## 10. Sampling/loss и сопоставимость будущего B

Предыдущий draft group-balanced encoder + unweighted CE остаётся одним из вариантов. После sampling audit отдельно фиксируются q_i и loss, без автоматического выбора полного balancing. Минимум рассматриваются:

- Selected sampler + unweighted CE: изменяется совместная sampling/loss objective относительно FT02 natural+W03.
- Selected sampler + исходная W03 без поправки: дополнительно усиливает rare class mass, не считать нейтральным контролем.
- Selected sampler + importance-corrected W03, weight_i=w_i/(N*q_i): сохраняет ожидаемую прежнюю weighted objective, но меняет экспозицию/дисперсию.

В исходном `src/ml/research_r6_neural_gpu.py` weighted loss имеет вид `sum_i(w_i*CE_i)/n_effective_batch`, а не division на сумму batch weights. Поэтому importance correction выше означает оценку `J=(1/N)*sum_i(w_i*CE_i)` через обычное среднее corrected per-example losses. Batch self-normalization на `sum(weights)` меняет этот контракт и не допускает прежнего утверждения о равенстве ожидаемой objective. W03 weights определяются один раз на исходном inner-fit, не по oversampled draws; incomplete final effective batch сохраняет прежний denominator по его фактическому размеру.

Ни один вариант не утверждён. Чтобы причинно отделить sampling от loss, может понадобиться дополнительный matched training control; он не включён скрыто в шесть fits. A+ рассчитывает probability/loss mass аналитически, но encoder performance не предсказывает.

Будущий единственный выбранный B family сохраняет FT02: те же inner IDs, initialization seed 90400+fold, BGE snapshot, input 256, effective batch 32, 3 epochs, optimizer steps `3*ceil(N/32)`, encoder/head LR 2e-5/2e-4, прежний scheduler и checkpoint ranking. Deviations перечисляются явно. Hybrid head сохраняет H01/R4-EC04 natural outer-train W03 и исходную fusion; direct/hybrid readouts не дают права на дополнительные refits.

## 11. Ресурсы, artifacts и manual execution

Предлагаемый audit compute budget: CPU один поток, 2 GiB sampled RSS, block size 16 queries, не создавать N×N dense matrix. Read-only memmap, последовательная обработка E1 folds; no GPU/model loading. Планируемый общий wall budget 1200 секунд с progress на module/fold, без автоматических повторов после failure. Эти resource параметры являются draft до implementation review, не измеренным benchmark.

Новый audit run должен содержать plan/source/input hashes, module reports Q1-Q6, sampling exposure report, bounded local pair evidence и manifest. Shared text statistics не сканируются шесть раз без необходимости. Public JSON содержит агрегаты; raw IDs/text/pairs остаются локально. AI report имеет отдельную ссылку/provenance, а не merged truth column.

Preflight проверяет allowlist, source versions, IDs, scopes, cache receipt/order, доступный ресурс и закрытые split flags. Unit/regression checks используют synthetic dictionaries/arrays, без real model fit. Audit и verify выполняет пользователь. Partial modules/failures сохраняются, historical reports не переписываются. Source-integrity mismatch означает остановку, а не исправление старого artifact.

Draft config: `configs/praktikum09-r66-audit-draft.json`. Это **не executable authorization и не готовый CLI**. В этой фазе нет новой training implementation и нет численных audit результатов. После review протокола готовится самостоятельный zero-fit пакет для ручного запуска.

## 12. Решения после получения чисел

Audit должен ответить, где одновременно есть содержательное разделение, независимые группы и безопасная exposure. При сильном overlap или unknown availability это фиксируется без оценки «метка неверна» и без численного потолка F1. Возможен переход к одному B candidate, отдельному C/D/E или обоснованная остановка конкретной гипотезы; roadmap не является списком обязательных trainings.

Единственный сохраняемый B proposal: **3 encoder + 3 hybrid LR fits**, без дополнительных seeds/epochs/controls по умолчанию. Exact sampler/loss и budget утверждаются после audit. 24 nested inner fits остаются reserved; inner checkpoint selection не заменяет full nested model/decision selection. Все minimum acceptance targets, API contract и validation/final test isolation сохраняются. Independent final test только на практикуме №13 и с явным разрешением.
