# После 9.7.R6.4.H: предложения R6.5 и R6.6

**Детализация R6.6 после R6.5:** [анализ альтернатив и draft R66-P01-P06](r66-data-centric-decision-proposal-20261127.md). Рекомендуется zero-fit review A, затем отдельно рассмотреть B. Новый проект B уточняет совместную sampling/loss policy: balanced encoder sampling + обычная CE, hybrid LR W03 сохраняется. Прежний вариант balanced sampler + encoder W03 не утверждён и не считается автоматически выбранным.

Дата: 27.11.2026. Исходный план после [zero-fit аудита](r6-4-h-audit-20261127.md) и OPT-87. Обновление: **пользователь завершил P-HIER-LR/R6.5, шесть fits и verification, цели не достигнуты**. [Результаты](r65-hierarchy-results-20261127.md). Остальные эксперименты ниже остаются отдельными условными предложениями. OPT-88-93 не считаются утверждёнными. Полное соответствие этих шести номеров конкретным формулировкам в переданной истории отсутствует, поэтому используются локальные proposal IDs без подмены исторической нумерации.

На входе этого плана было 355 завершённых 9.7 fits. После ручного R6.5 их **361**. Исторические реестры 131 approved numbered ML decisions и 81 ADR сохраняются. Classical reserve исчерпан. Reserved 24 nested inner fits не использованы. Бюджеты последующих этапов не являются продолжением уже израсходованных шести H fits или шести R6.5 fits.

## Выполненный первый эксперимент: P-HIER-LR / R6.5

Цель: проверить, улучшает ли разделение U0 и U1/U2 качество решения при неизменных данных, признаках и Type gate. У H02 513 из 528 U0 FN возникают внутри urgency, а не из-за gate. Простое повышение U0 weights ранее дало A06 с низкой precision и Macro F1, поэтому та сетка не повторяется.

| Элемент | Фиксированное предложение |
|---|---|
| Данные | Только train, те же group-aware outer folds, native U0/U1/U2 |
| Type gate | Существующий закреплённый OOF gate, без нового обучения |
| Представление | Исходный unsupervised S02/BGE J02 из R3, как у R4-EU04, 768 L2 признаков, dense multiplier 1 |
| Sparse | EU-F05 по закреплённому R4-EU04 контракту, fit только на outer-train |
| Классификатор | Logistic Regression, параметры M00/R00 исходного anchor; W03 вычисляется заново по labels каждого узла, только outer-train |
| Узел A | U0 против U1+U2, все истинно применимые urgency-записи outer-train |
| Узел B | U1 против U2, только U1/U2 outer-train |
| Внешний scope | Oracle и predicted-gate union, те же coverage и N/A правила |
| Обучения | 2 узла × 3 folds = **6 новых classifier fits**, 0 encoder fits |
| Правила решения | Hard и soft из одной пары обученных узлов, без дополнительного fit |
| Порог | Hard U0 при p0 ≥0.5, иначе argmax U1/U2; настройка по outer OOF запрещена |
| Ресурсы | CPU один поток, 180 секунд и sampled RSS 2 GiB на каждый classifier fit; без автоматического retry |

Для soft состава: `P(U0)=p0`, `P(U1)=(1-p0)*q1`, `P(U2)=(1-p0)*q2`, где `q1+q2=1`. Это raw probabilities взвешенных моделей, калибровка не предполагается. В evaluation оба узла вычисляются для всего union. Истинные urgency labels не используются для маршрутизации. После composition применяется исходный predicted Type gate. Для hard/soft одинаково публикуются oracle и E2E метрики.

Веса W03 зависят от новой бинарной задачи, поэтому не объявляются тождественными числам multiclass anchor. Исходные R4/H pipeline files и их allowlists не меняются. Отдельные контракт, config, source pins, fit ledger, claim и manifest реализованы для выполненного ручного запуска. Повторные fits не разрешаются самим фактом завершения этого этапа.

Проверки до запуска: нормировка и coverage вероятностей; порядок labels; раздельное обучение узлов без outer-eval; обе метки в каждом узле/fold; равенство hard/soft состава при предельных вероятностях; false Type positives и потерянные gate U0; детерминированные tie rules и учёт всех шести попыток. На старте проверяются точные R3/R4 manifests и выбранный unsupervised cache, без повторной extraction и без доступа к held-out данным.

Выход: результаты обоих правил, confusion matrices, AP узла U0, raw probabilities, TP/FP/FN, conditional/joint metrics, paired comparisons с R4-EU04 и A06. Нельзя выбрать лучший hard/soft по outer OOF и назвать его независимо проверенной политикой. Такой выбор требует отдельно определённого nested этапа.

## Отдельные условные бюджеты

Это варианты последующих проверок, не единый разрешённый пакет. Шесть fits P-HIER-LR уже завершены. Каждая следующая строка требует отдельного решения после review результата. Текущий приоритет: train-only review R6.6 перед выбором следующего training budget.

| Proposal | Проверяемое изменение | Дополнительный бюджет | Предусловия |
|---|---|---|---|
| P-HIER-NL | Два нелинейных узла на тех же sparse+dense признаках | 2 узла × 3 folds = 6 classifier fits | Отдельно закрепить learner, параметры и resource budget |
| P-EC-BAL | EC group-aware class-balanced sampler при BGE adaptation, совместная sampling/loss policy уточняется в R6.6 | 3 encoder trainings + 3 hybrid classifier fits = 6 | FT02/H01 служат контролем; новый рекомендуемый draft использует encoder CE без W03, hybrid W03 сохраняется |
| P-EC-SCL | Дополнительный supervised contrastive objective при sampler P-EC-BAL | 3 encoder trainings + 3 hybrid classifier fits = 6 | Сначала оценить P-EC-BAL, отдельно закрепить loss weight, temperature, batch contract |
| P-EC-HNM | Добавить hard-negative mining к зафиксированному P-EC-SCL | 3 encoder trainings + 3 hybrid classifier fits = 6 | Mining и refresh исключительно внутри соответствующего training scope, без outer/inner-eval labels |

Оценка наличия зависимости CPU-env: `xgboost` отсутствует. Он не устанавливался. Вариант XGBoost из предыдущего roadmap остаётся условным: до запуска нужны отдельные dependency pins, offline/runtime-проверки и утверждённая конфигурация. Замена learner ради обхода этой проверки не согласована. Sparse матрица не должна без оценки памяти превращаться в плотный массив. Новые SVD/feature selection/calibration также считаются обучаемыми этапами с отдельной изоляцией и учётом.

Для P-EC-BAL сохраняются существующие inner train/holdout и checkpoint policy FT02. Сначала равномерно выбирается один из десяти классов, затем frozen группа этого класса, затем строка с выбранным label. Длина эпохи равна прежнему числу inner-train записей, sampling с возвращением. Group-aware sampling не перемещает группы между folds и не меняет labels. Первоначальное предложение оставить encoder W03 не было утверждено. В [новом draft R6.6](r66-data-centric-decision-proposal-20261127.md) рекомендуется encoder CE без W03 для исключения неявной двойной компенсации; hybrid LR по-прежнему использует W03 на natural outer-train. Это изменение совместной policy, не изолированный sampler effect. Oversampling не создаёт новые независимые примеры. Новая сетка class weights не предлагается.

Все supervised представления остаются fold-specific. При контрастивном обучении positives и hard negatives берутся только из разрешённого training scope, а не из диагностических outer-evaluation запросов этого аудита. Глобальный mining по всему train перед outer CV запрещён. Внутренний holdout для выбора checkpoint не участвует в обучении encoder или mining. Hybrid head может использовать весь outer-train после выбора checkpoint, как в H, при неизменной изоляции outer-evaluation. Дополнительные encoder sessions при nested проверке нужно считать отдельно.

GPU: прежний semantic env, allocator ≤5 GiB, reserve ≥512 MiB, один training process. Разрешение на прежний bounded fallback не означает разрешение менять loss, batch semantics или автоматически повторять неудавшийся эксперимент. Каждая начатая training session и каждый classifier fit учитываются, failures сохраняются. Дополнительный full refit и runtime benchmark не входят в указанные бюджеты.

## Data-centric review без изменения исходных labels

Начальная очередь: EC1/3, их общие ошибки трёх references, 70 EC frozen групп с разными labels, 23 EU группы с разными labels и U0 false alarms из U1/U2. Приоритеты основаны только на train и уже сохранённых OOF. Детальные тексты/ID не публикуются в GitHub.

Нужен анализ: является ли различие классов наблюдаемым по subject/body, не требуется ли отсутствующий бизнес-контекст, совпадает ли назначение native labels в источнике, какую часть ошибок объясняют краткие формулировки и похожие шаблоны. При отсутствии первичного codebook фиксируется «не установлено». Ручная интерпретация не становится автоматически ground truth.

Релабелинг, исключение спорных строк, объединение классов, внешняя или synthetic augmentation не входят в эти предложения. Если review обоснует такую необходимость, потребуется отдельный версионированный dataset proposal с lineage и новым согласованием. Исторические train, folds, labels и manifests сохраняются.

## Nested verification и критерии решения

Текущие 24 inner fits остаются reserved. Перед выбором итоговой политики нужен явный план с числом обучаемых узлов. Для одной двухузловой hierarchy и двух inner folds в каждом из трёх outer folds только classifier-часть потребует `2 × 2 × 3 = 12` inner fits. Это не включает новые outer refits, encoder training, learned calibration или отдельную альтернативную family. Делить 24 на число отображаемых hard/soft политик без учёта общего обучения нельзя.

Если политика выбирается во внутреннем цикле, её признаки, веса, sampler, checkpoint и threshold не должны зависеть от соответствующего outer evaluation. Прежние pooled OOF scores не становятся inner predictions: их модели могли видеть строки будущей внешней оценки. Число inner configurations, правила выбора и все дополнительные refits нужно согласовать до запуска. Inner checkpoint holdout сам по себе не выполняет этот протокол.

Успех сохраняет прежние цели: EC/ET/EU Macro F1 ≥0.72, для urgency также oracle и E2E U0 recall ≥0.80 одновременно у одного кандидата. Polaris targets и API contract не меняются. Precision ≥0.40 и oracle FPR ≤0.15 сохраняются как рабочие ориентиры. Публикуются ухудшения, supports и coverage, даже если один показатель улучшился.

После каждой отдельно утверждённой группы сравниваются заранее заданные метрики и ресурсы. При недостижении фиксируется failure и выполняется review следующего отдельного бюджета. Достижение одной цели, лучший historical rank или окончание бюджета не разрешают freeze, validation или final test. Validation остаётся закрытым до отдельно разрешённого freeze; independent final test только на практикуме №13 с явным разрешением.
