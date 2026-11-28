# R6.6.C: zero-fit feasibility и конкретный проект первого опыта

Дата: 28.11.2026, Asia/Tomsk. Пользователь согласился продолжить design review после [результатов Recovery R1](r66-recovery-results-20261128.md). Подготовлен [proposal config](../../../configs/praktikum09-r66-c-proposal.json), не execution config. **Обучение C не разрешено и не начато; implementation runner ещё не подготовлен.** Assistant не выполнял tests, imports/preflight, feature transforms, classifier fits, model forwards, extraction или pipeline verification.

## 1. Какой вопрос проверять

Предлагается один `R66-C01-MLP64`: **поможет ли nonlinear classifier на тех же sparse+dense входах, на которых уже измерен R4-EC04?** R1 S5a+IC-W03 не улучшил H01/A02, поэтому очередной encoder training или повтор sampler не входит в первый C.

Matched-feature reference — исторический R4-EC04, Macro F1=0.639394040. A02=0.652254827 остаётся historical quality reference; H01=0.641756345 и R1 hybrid=0.630269937 — дополнительные references. Успех относительно одной reference не заменяет минимальную Category Macro F1>=0.72. Уверенность, что предложенный MLP достигнет0.72, отсутствует.

C меняет весь classifier contract: nonlinear hidden layer, optimizer, regularization и minibatch normalization. Это не чистый causal ablation только количества layers. Отрицательный результат одного фиксированного MLP не исключит все nonlinear методы.

## 2. Что установлено read-only

Изучены текущие R4/R2/optimization sources, локальный исходник scikit-learn и package metadata. В CPU `.venv` найдены metadata: scikit-learn1.9.1, NumPy2.5.5, SciPy1.18.1, pandas3.1.1. Для XGBoost, LightGBM, CatBoost и Torch CPU dist-info не обнаружены. Это статическое evidence; imports/ABI, реальное время и peak RSS ещё не проверены. Semantic Torch environment не меняется и для предлагаемого CPU опыта не нужен.

По точным allowlisted paths сверены hashes cache manifest/metadata, R4 manifest/resources/weights, R1 manifest/plan. Числа ниже взяты из sealed aggregates или рассчитаны арифметически по dimensions. Большие NPY arrays и исходный train CSV для этого review не загружались. Нет новых predictions, cosine searches, fits, split search или повторения A+ audit. Все checked pins и source hashes сохранены в proposal.

В inspected current research sources не найден реализованный MLP classifier candidate. Ранее выполненный FT02 использует supervised encoder и linear head; это другой training path. R65 linear U0-vs-REST также не является этим опытом и не предлагается повторно.

## 3. Сравнение вариантов

| Вариант | Совместимость и стоимость подготовки | Ограничение / решение |
|---|---|---|
| **Compact scikit-learn MLP** | Уже установлен; floating CSR input и sample weights поддерживаются API и подтверждаются local source | Предлагается первым; веса/gradients/Adam state остаются dense, нужны memory guards |
| XGBoost | Отдельный native package отсутствует в текущем CPU environment | Допустимая альтернатива после отдельных pins, Windows/Python compatibility и sparse-input/resource review; сейчас не устанавливать |
| LightGBM | Отдельный package отсутствует; dataset/histogram buffers имеют собственную стоимость | Не считать размер CSR верхней границей memory; сейчас не устанавливать |
| CatBoost | Отдельный package отсутствует; Pool поддерживает sparse numeric input | Built-in embedding transforms не приравнивать обычной подаче768 числовых columns; сейчас не устанавливать |
| Sparse/dense multi-branch MLP | Возможна более сложная fusion architecture | Иная архитектура/implementation и новый отдельный budget; не включать скрыто в C01 |
| Learned late fusion / ensemble | Нужны learned weights или meta learner | Нужны fitting scope, inner/OOF provenance и отдельные fits; не собирать ensemble по outer errors как готовый результат |

API основания: [MLPClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.neural_network.MLPClassifier.html) допускает sparse inputs и sample weights; [XGBoost Python API](https://xgboost.readthedocs.io/en/stable/python/python_api.html), [LightGBM API](https://lightgbm.readthedocs.io/en/stable/Python-API.html) и [CatBoost Pool](https://catboost.ai/docs/en/concepts/python-reference_pool) подтверждают существование соответствующих механизмов, но не локальную совместимость, скорость или преимущество на этой задаче. Ни одна из этих библиотек не устанавливалась.

SWOT предлагаемого MLP: strengths — установленный backend, existing features/cache, один контролируемый опыт; weaknesses — чувствительность к масштабу и dense parameter state, неизвестная сходимость за фиксированный budget; opportunities — проверить другой decision surface без encoder adaptation; threats — memorization редких groups, regression FP, превышение ресурсов и adaptive overinterpretation train OOF. Предсказанные quality scores и вымышленные benchmark времена вариантам не присваиваются.

## 4. Cache и feature provenance

Выбран **pretrained S02/J02**, а не task-supervised H01 или R1 embeddings:

- Run `runs/p097r3cache-20261127T071944Z-680a154c`, manifest `90619210c015e4695ca66f384799dae681d19992c3693f0220020964548add40`.
- `S02-J02.npy`, shape33995x768, float32, metadata file size104432768 bytes, array SHA-256 `e1d138cd8008f316e5186f2dbb4022bf403ee2f707351c026d847bebd77fc4c0`.
- Ordered `ids.json` SHA-256 `77720f6dc46607b543690f1d4119fe90d89621b3b668e910ca08dce49a480fda`.
- Train/fold pins прежние; массив содержит train rows. Model snapshot не fine-tuned на native labels. Row alignment и full array hash проверит будущий user preflight, до fit.

Глобальный unsupervised cache допустим как исходное immutable представление. Task-supervised fold caches нельзя смешивать между folds или использовать как независимый inner evidence без проверки encoder selection lineage. В C01 такой дополнительной зависимости нет. Данные не переизвлекаются, encoder не загружается.

Sparse contract точно сохраняет R4-EC04/R2-EC01: subject word TF-IDF(1,2), cap30000, multiplier0.5; body word TF-IDF(1,2), cap60000, multiplier1.0; min_df2, N00;768 signed semantic columns с multiplier1.0. Каждый vocabulary/IDF fit — только соответствующий outer-train. Final union normalization, scaler, SVD, feature selection, text cleaning и new fields не добавляются. Fusion CSR float64 сохраняет исторический dtype; новый max dimension90768.

MLP чувствителен к scale согласно [официальному руководству](https://scikit-learn.org/stable/modules/neural_networks_supervised.html). Здесь branch scales фиксируются ради matched-feature comparison. Это ограничение первого опыта, а не доказательство оптимальности масштаба. Новый fitted scaler потребовал бы другого feature contract; centering sparse matrix нельзя вводить как техническую мелочь.

## 5. Конкретный classifier и loss

Предлагаемые параметры одного MLP:

| Параметр | Значение |
|---|---|
| Hidden layer | 64 ReLU units |
| Output | 10-class softmax |
| Solver / learning rate | Adam /0.001 |
| Adam betas / epsilon | 0.9,0.999 /1e-8 |
| L2 alpha | 0.0001 |
| Batch size | 256 |
| Epochs | ровно20 |
| Shuffle | natural permutation, без replacement/oversampling |
| Seeds fold0/1/2 | 966000 /966001 /966002 |
| Early stopping / warm start | false /false |
| tol / n_iter_no_change | 0 /21 |
| Checkpoint policy | использовать epoch20; не выбирать по inner/outer score |

W03 берётся из прежнего `class_weights(y,0.75)` на natural outer-train и сверяется с pinned R4 fold weights. Formula: `raw_c=(N/(K*n_c))**0.75`, затем нормирование weighted mean по исходным counts к1. Oversampling и importance correction отсутствуют.

Важное отличие, найденное в установленном source `_multilayer_perceptron.py`: minibatch loss/gradient делится на `sum(sample_weight_batch)`, L2 — на ту же сумму. Это **не** denominator `actual batch rows` из FT02/R1 IC-W03. При varying class composition random denominator меняет stochastic updates. Нельзя обещать прежнюю expected row-mean objective parity или причинно приписывать результат только нелинейности. Параметр MLP `alpha` — L2 strength, не W03 exponent.

API [MLPClassifier](https://scikit-learn.org/stable/modules/generated/sklearn.neural_network.MLPClassifier.html) описывает stochastic `max_iter` как epochs и built-in early stopping с внутренним holdout/accuracy. В C01 early stopping отключён; `n_iter_no_change=21` больше20, поэтому loss plateau не выбирает раннюю эпоху. Expected maximum-iteration `ConvergenceWarning` сохраняется как fixed-budget nonconvergence evidence, а не подавляется или называется convergence. Требуются ровно20 completed epochs, finite parameters/loss/probabilities и точный update count. Другие warnings сохраняются и разбираются. Встроенный catch KeyboardInterrupt не должен превращать partial training в успешный fit: epoch/update counters обязательны.

## 6. Folds, selection и честный учёт

| Fold | EC outer-train | EC outer-eval | Updates при20 epochs/batch256 | Исторический R4 feature count |
|---|---:|---:|---:|---:|
| 0 | 22658 | 11328 | 1780 | 69581 |
| 1 | 22658 | 11328 | 1780 | 69548 |
| 2 | 22656 | 11330 | 1780 | 69627 |

Во всех folds89 minibatches/epoch, всего5340 proposed optimizer updates. Ordered scope fingerprints перенесены в config из completed R1 plan и должны совпасть после будущего восстановления по frozen train/folds. Поля `train_ids`/`eval_ids` historical plan — hashes, не списки ID; размеры взяты из sealed `fit_rows+inner_rows` и `outer_prediction_rows`.

**Budget proposal:3 classifier attempts total, не6.** По одному fixed-budget MLP на полный EC outer-train каждого fold. Исторический LR не переобучается. Дополнительно явно учитываются3 feature factory fits для vocabulary/IDF, которые не выдаются за отсутствие learned preprocessing. Нет новых encoder, extraction, projection, calibration, ensemble, inner classifier fits или synthetic optimizer smoke. Если все3 завершатся, completed total367->370; пока остаётся367. При неуспехе попытка сохраняется, без автоматического повторения или замены learner.

Старые inner splits не перемещаются, не регенерируются и не удаляются. Для **этого fixed-budget опыта** они не используются для epoch/parameter selection. Поэтому нет hidden inner-refit budget. Если понадобится inner checkpoint search с последующим full outer refit, это другой protocol: минимум3 inner +3 refit, то есть6 classifier trainings, с отдельным решением; не маскировать refits внутри предложенных3. И это не расходует автоматически зарезервированные24 nested fits.

Outer labels не используются в fit/IDF/scaling, промежуточном monitoring, seed/epoch selection или threshold tuning. Score только после полного завершения epoch20. OOF остаётся exploratory из-за всей adaptive research history; отсутствие inner tuning не заменяет независимую nested/validation/final verification.

## 7. Memory и duration: расчёт вместо обещанного benchmark

По persisted R4 dimensions плотный **один outer-train input** float64 занял бы11.7408–11.7531GiB. При cap90768 —15.3230GiB, ещё без classifier/optimizer/workspace. Даже float32 уменьшит это только вдвое и не уложит full dense input в2GiB. Поэтому `toarray/todense` полного hybrid input запрещены; sparse matrix передаётся непосредственно MLP. Dense hidden activations и parameters при этом остаются.

Для сети `D->64->10` число parameters `64*D+64+640+10`. При исторических D это около34MiB float64 coefficients+biases; при максимальном D90768 —5809866 parameters,44.3258MiB. Пять parameter-sized buffers —221.6288MiB при cap. Это иллюстрация Adam parameters/moments/gradients/workspace, **не верхняя граница всех allocations**. Features, raw text/Python objects, CSR copies, scratch buffers и serialization дают дополнительные расходы. Historical R4 LR peak RSS около949–951 million bytes не доказывает peak нового MLP.

Предлагается **один CPU worker/один thread, sampled RSS limit2GiB, timeout900s/fold** на features+training+predictions+serialization.900s — новый предложенный limit по сравнению с прежним180s LR, требует принятия вместе с C budget. Это ceiling, не измеренная или предсказанная длительность. Не более2700s worker budget для трёх folds плюс controller/preflight overhead; фактический успех не установлен. GPU, installs и downloads не требуются. Sampled monitoring не называется hard OS memory cap.

Нельзя одновременно строить несколько folds или держать дубликаты всех fold matrices. Будущий preflight должен оценить actual nnz/data/index bytes и backend readiness без classifier fit; сам fit должен иметь внешний process guard. Ни benchmark, ни optimizer smoke assistant не запускал. Новый synthetic training smoke не разрешён внутри zero-fit подготовки.

## 8. Deliverables будущего execution package

Перед пользовательским запуском нужны отдельные additive runtime sources/config; старые R4/R2/R1/A+ файлы остаются pinned. Прежний B/R1 runner для C не переиспользуется с подменённой policy. Новый claim/manifest namespace должен исключать duplicate attempts, resume/retry и перезапись completed evidence.

Meaningful unit tests — synthetic metadata/matrices и mocks: fold scopes/hashes, CSR preservation, dimensions, sample-weight formula/R4 parity, class-order alignment, finite probability contract, fixed epoch/step count, warn/interruption handling, budget exhaustion и closed-path guards. Tests, preflight и training выполняет пользователь. Реальные estimator optimizer steps, даже на synthetic data, не являются zero-fit metadata checks и не должны скрываться в tests/preflight.

После исполнения: aggregate/fold Macro/Weighted/Accuracy, all-class confusion/per-class TP/FP/FN, полный rare1/3/12 readout, paired corrected/regressed с R4/A02/H01/R1, raw scores в объявленном native-label order, loss/epoch/step histories, resources и feature/model provenance. `MLP.classes_` может иметь другой строковый порядок; scores явно переставляются перед canonical argmax. Ties разрешаются первым объявленным label. Raw softmax не является calibrated confidence.

Operational timing должен различать cached classifier/feature transform и полный API с encoder; маленькая cached latency не подтверждает <=2s API. Возможный diagnostic joint с fixed R4-EU04 не создаёт нового urgency candidate или новых urgency metrics. Acceptance не заменяется качеством отдельных classes либо совместным подбором показателей разных моделей.

## 9. Urgency: отдельный следующий дизайн

Completed A+ уже даёт достаточные основания сохранить urgency как самостоятельную проблему: у H02 среди FN311 true U0 ушли в U1,202 в U2,15 потерял gate; FP590 true U1,424 U2 и18 N/A. У R4-EU04 AP0.437002112; R65 HARD/SOFT используют один root ranking с AP0.432551458. Простая смена hard/soft decision не улучшила ranking. Повторять тот же linear U0-vs-REST и threshold grid не предлагается.

Первый обсуждаемый nonlinear urgency вариант — fixed three-class learner на прежних oracle U0/U1/U2 и соответствующих EU features/cache, с отдельным protocol. Это проверяет все три classes и ranking одновременно, а не только увеличение числа U0 alarms. В execution design нужно зафиксировать oracle/serving union, N/A false-Type positives, gate-lost U0, score/AP conventions, sample weights, group folds и отсутствие threshold fitting по outer predictions. Альтернатива nonlinear hierarchy означает два node fits/fold и другой budget; её не добавлять автоматически к Category C01.

Здесь urgency training budget **не назначается**; C01 содержит0 urgency fits. Все обязательные targets остаются одновременно у одного urgency candidate/policy: Macro>=0.72, oracle U0 recall>=0.80 и E2E U0 recall>=0.80; precision/FPR diagnostic ориентиры сохраняются. Native U0 не переименовывается в Polaris critical.

## 10. Статус и следующий переход

**Подготовлен concrete design, не результат нового эксперимента.** Рекомендация — рассмотреть один C01 на pretrained S02/R4 features с3 classifier attempts. Следующий переход после review: подготовить additive implementation, targeted tests/manual и zero-fit preflight; затем пользовательское исполнение только в пределах отдельно принятого C budget. Не запускать этот proposal через старые training scripts.

Completed fits367, failed B1 attempt1, approved ML decisions131, ADR81, nested reserve24 и classical reserve0 не изменились. OPT numbers не присваивались, Git commit/push не выполнялись. Human verification не появилась; AI observations не становятся labels. Validation закрыта до authorized freeze; final test — до практикума №13 и явного разрешения. Исходные label/fold/split/history/manifest evidence сохранены, manual CSV не требуется.
