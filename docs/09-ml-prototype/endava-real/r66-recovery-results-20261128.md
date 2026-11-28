# R6.6.B Recovery R1: результаты и критический разбор

Дата: 28.11.2026, Asia/Tomsk. **Ручное исполнение завершено, минимальная цель Category не достигнута.** Пользователь самостоятельно выполнил 78 tests, preflight, 3 encoder trainings, 3 hybrid LR fits и pipeline verification. Assistant прочитал console transcript и сохранённые aggregate JSON; tests, preflight, training, extraction, модельные forwards и pipeline verification assistant не запускал.

## 1. Evidence и границы проверки

- Run: `runs/p097r66br1-20261127T194312Z-08b6fbac`.
- Manifest SHA-256: `f128763d502598c0b396e5b0f0032ad4dacf4039ebf7df2e87e509d4816fc10f`.
- Report SHA-256: `390322d35c2dd26393da532d4b84d4a413e811962dccecc81b61fc93213f9013`.
- Plan SHA-256 из R1 claim: `23c3a0ef5a53b561b4ab16785d2270033f02c90fc49681e1bfae96eb237cd0bd`.
- Пользователь: `Ran 78 tests in 0.799s`, `OK`, `R66BR1_PREFLIGHT_OK_NO_FIT`, `R66BR1_COMPLETE_TRAIN_ONLY`, `R66BR1_VERIFY_OK_NO_FIT`.
- Пользовательский `--verify`: 83 sealed outputs, 9 epoch states, 6 completed new fits, 0 new fits при verification, closed-split flags false.
- Дополнительное read-only чтение assistant: SHA-256 manifest совпал с консолью и completion receipt; hash report совпал с manifest; hash plan совпал с claim; 25 текущих source hashes совпали с report/manifest. Это не повторная полная verification всех 83 outputs и не повторный пересчёт метрик из predictions.

Report status: `completed_exploratory_not_nested_verified`. Все результаты ниже — exploratory train OOF по сохранённым group-aware outer folds; это не независимая validation/final оценка и не completed nested verification. Ни исходные datasets/labels/folds, ни pinned sources, claim, manifests, checkpoints, sampler payloads и failed parent artifacts не менялись при документировании.

## 2. Учёт

| Показатель | После R1 |
|---|---:|
| Новые completed encoder fits | 3 |
| Новые completed hybrid LR fits | 3 |
| Новые completed fits всего | 6 |
| Старый failed B1 encoder attempt | 1 |
| B attempts вместе с failed parent | 7 |
| Cumulative completed 9.7 fits | **367** |
| Неиспользованный nested inner reserve | **24** |
| Утверждённые numbered ML decisions / ADR | 131 / 81 |
| Classical reserve remaining | 0 |
| Новые urgency fits / optimizer smoke steps | 0 / 0 |

Failed parent `p097r66b-20261127T185843Z-d7271bd9` остаётся отдельным evidence. Его последний logged optimizer step1600 — нижняя граница наблюдавшегося progress; точное число updates до timeout неизвестно. Он не превращается в completed fit и не включается в число5106 новых R1 updates. Разрешённый R1 fit budget исчерпан; автоматических retries/resume нет.

## 3. Category: aggregate и сравнение

Все строки относятся к одному eligible scope из33986 train OOF rows и10 native classes. Aggregate Macro F1 рассчитан существующим pipeline по pooled predictions, не как среднее трёх fold Macro F1.

| Кандидат | Macro F1 | Weighted F1 | Accuracy | Macro >=0.72 |
|---|---:|---:|---:|---|
| R6-A02, исторический лидер | 0.652254827 | 0.873434408 | 0.870946860 | Нет |
| R6-H01 | 0.641756345 | 0.870799858 | 0.867798505 | Нет |
| R4-EC04 | 0.639394040 | 0.872995036 | 0.871505914 | Нет |
| **R66-BR1-S5A-HYBRID** | **0.630269937** | **0.868533424** | **0.865444595** | **Нет** |
| R66-BR1-S5A-DIRECT | 0.581661594 | 0.847541538 | 0.837109398 | Нет |
| R6-FT02 | 0.576151686 | 0.854662376 | 0.847643147 | Нет |

Hybrid уступает A02 на0.021984890, или2.198489 процентного пункта, H01 на0.011486408, или1.148641 п.п. До неизменного порога0.72 самому R1 hybrid не хватает0.089730063, или8.973006 п.п. Для исторического лидера A02 разрыв до0.72 остаётся0.067745173.

Direct выше FT02 по Macro на0.005509908, но ниже по Weighted F1 и Accuracy. Это небольшой разнонаправленный результат одного опыта, не доказательство общего преимущества sampler. Высокие Weighted F1/Accuracy не заменяют Macro target при таком дисбалансе.

| Fold | Direct Macro | Hybrid Macro | Selected inner epoch | Encoder steps | Encoder elapsed, s |
|---|---:|---:|---:|---:|---:|
| 0 | 0.571729746 | 0.607204355 | 3 | 1698 | 1163.49 |
| 1 | 0.574501497 | 0.631936560 | 3 | 1701 | 709.95 |
| 2 | 0.600582319 | 0.645712979 | **2** | 1707 | 721.90 |

Во всех folds выполнены3 epochs; fold2 корректно использует checkpoint epoch2, выбранный по inner criteria, а не последний epoch3. Все encoder workers завершились в установленном лимите1800s. Указанное elapsed включает training и сопровождающие действия данного encoder worker, не является длительностью всего run или API latency.

## 4. Редкие классы: правильных ответов недостаточно, FP выросли

| Class / support | Reference | TP | FP | Recall | F1 |
|---|---|---:|---:|---:|---:|
| 1 / 51 | A02 | 7 | 32 | 0.137255 | 0.155556 |
| 1 / 51 | H01 | 4 | 12 | 0.078431 | 0.119403 |
| 1 / 51 | **R1 hybrid** | **4** | **25** | **0.078431** | **0.100000** |
| 3 / 97 | A02 | 28 | 49 | 0.288660 | 0.321839 |
| 3 / 97 | H01 | 28 | 42 | 0.288660 | 0.335329 |
| 3 / 97 | **R1 hybrid** | **28** | **65** | **0.288660** | **0.294737** |
| 12 / 32 | A02 / H01 | 23 | 2 | 0.718750 | 0.807018 |
| 12 / 32 | **R1 hybrid** | **23** | **4** | **0.718750** | **0.779661** |

TP counts H01 и R1 hybrid совпали, но это не означает идентичные predictions: в class1 одна запись corrected и одна regressed; в class3 четыре corrected и четыре regressed. Class12 prediction labels для всех32 target rows совпадают; рост FP с2 до4 приходит из других истинных классов. Те же девять class12 rows остаются ошибками; это не устанавливает label noise или непреодолимый потолок качества.

R1 direct находит class1 TP5 при158 FP, class3 TP36 при208 FP. Поэтому рост recall direct не следует объявлять решением редких классов: precision составляет0.030675 и0.147541 соответственно.

## 5. Парные ошибки

Ниже суммы уже сохранённых per-class corrected/regressed counts. Corrected означает reference wrong -> R1 right; regressed — reference right -> R1 wrong. Macro F1 не определяется одной этой разностью.

| Кандидат / reference | Corrected | Regressed | Net correct |
|---|---:|---:|---:|
| R1 hybrid / H01 | 366 | 446 | -80 |
| R1 hybrid / A02 | 633 | 820 | -187 |
| R1 hybrid / FT02 | 1472 | 867 | +605 |
| R1 direct / FT02 | 607 | 965 | -358 |

У hybrid против H01 class4 даёт212 corrected/223 regressed, class5 —87/115, class6 —35/79. В class8 есть4 corrected/0 regressed, но локального выигрыша недостаточно для overall improvement. Не выбирать удачные отдельные classes разных моделей как будто это один уже проверенный classifier. Ensemble/routing по OOF findings потребует отдельного внутреннего selection/evaluation contract и бюджета.

## 6. Геометрия новых representations

Из сохранённых fold geometry summaries, без новых searches или encoder forwards:

| Class | Valid queries | Top-5 any same-class, pooled counts | Margin median fold0 / fold1 / fold2 |
|---|---:|---:|---|
| 1 | 51 | 10/51 | -0.272617 / -0.195853 / -0.160530 |
| 3 | 97 | 36/97 | -0.053088 / -0.093105 / -0.075874 |
| 12 | 32 | 23/32 | -0.421761 / +0.231002 / +0.245992 |

Суммируются counts по непересекающимся folds; medians остаются отдельными fold statistics и не усредняются в вымышленную pooled median. Margin = nearest same-class cosine минус nearest other-class cosine. Это descriptive diagnostic, не новый KNN classifier и не calibrated confidence.

Для сопоставимого H01 outer-train reference view в A+ top-5 counts были9/51,24/97,23/32. У R1 для class3 ближайшее окружение выглядит лучше по этому индикатору, однако hybrid TP остаётся28, FP растёт. Одного top-5 indicator недостаточно для вывода об улучшении decision boundary. Class1 по-прежнему имеет отрицательные median margins во всех folds. Текст, native-label semantics, geometry и learner остаются разными гипотезами; AI observations не используются как verified labels.

## 7. Ресурсы и сохранение progress

Все9 full epoch states закоммичены и вошли в user verification. Выбор финального checkpoint после inner evaluation завершился; из него выполнены fold-specific extractions. Сам факт сохранения и hash verification не доказывает уже проверенное bit-for-bit восстановление training после прерывания: resume не запускался.

Максимум из записанных allocator peak allocated около0.992GiB, peak reserved около1.141GiB. Минимум из sampled free VRAM около3.826GiB. Это process allocator peaks и sampled free memory, не глобальные непрерывно измеренные peaks всей GPU. В preflight cap4842323968 bytes находится ниже установленного потолка5GiB; sampled reserve выше512MiB. По этим данным нет оснований приписывать прошлый timeout исчерпанию GPU memory. Различия времени folds не устанавливают thermal/driver причину.

Предупреждение об unexpected `pooler.dense.*` соответствует ранее выбранной загрузке BERT без pooling layer; оно не остановило encoder или extraction и не является свидетельством повреждения результата.

## 8. Вывод и следующий шаг без нового обучения

**Завершить B S5a+IC-W03 как исполненный, но не принятый по качеству опыт.** Не повторять завершённые6 fits, не продлевать исчерпанный budget, не переводить его результат в freeze/deployable. Сохранить A02 как текущий research reference, без объявления production choice.

Результат относится к одной выбранной family: S5a beta=.99 + importance-corrected W03, конкретные seeds/steps/splits. Correction сохраняет ожидаемый исходный weighted objective до nonlinear optimizer/clipping effects; опыт не разделяет все эффекты sampling, gradient variance, loss correction и stochastic execution. Он не опровергает все balancing/representation методы и не доказывает недостижимость0.72.

Предлагаемый порядок:

1. **R6.6.C: zero-fit design/feasibility review.** Сопоставить nonlinear hybrid alternatives из roadmap с уже имеющимися pinned caches/features. До выбора family явно зафиксировать cache/checkpoint provenance, feature dimensions, sparse/dense memory estimate, установленную dependency/API compatibility, fixed LR reference и точную проверяемую гипотезу. Не делать новые extractions, projections, calibration или classifier fits под видом подготовки.
2. **Отдельный urgency design.** B не обучал urgency: joint accuracy с fixed R4-EU04 не заменяет Macro/AP/U0 acceptance. Использовать завершённый A+ urgency audit; не повторять уже выполненный linear U0-vs-REST root как новый метод. Сохранить все одновременные urgency targets для одного candidate/policy.
3. После feasibility evidence подготовить конкретную конфигурацию и **отдельный новый budget**. Classical reserve=0, nested reserve24 остаётся неприкосновенным. Выбор между C и более дорогим D/E обосновывается evidence, а не обещанием требуемого F1. Здесь новый fit budget не назначается и не утверждается.
4. D/contrastive/hard-negative остаются условными альтернативами: mining только внутри разрешённого fitting scope, без outer/inner evaluation contamination и без AI pseudolabels. Text interventions требуют versioned input-availability contract; сомнительные labels автоматически не исправляются.

Category/Type/Urgency Macro F1>=0.72, oracle и E2E U0 recall>=0.80 для одного urgency candidate/policy, отдельный Polaris contract и operational requirements сохраняются. Native U0 не переименовывается в Polaris critical. Validation закрыта до отдельного authorized freeze; final test — до практикума №13 и явного разрешения. Никаких новых OPT numbers, ADR, Git commit/push или trainings этим документом не создаётся.
