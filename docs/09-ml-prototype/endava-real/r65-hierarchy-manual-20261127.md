# 9.7.R6.5: ручной запуск P-HIER-LR

Дата подготовки: 27.11.2026. Обновление: **пользователь завершил 9 synthetic tests, preflight, шесть trainings и verification**. Минимальные цели не достигнуты. [Результаты, run и manifest SHA-256](r65-hierarchy-results-20261127.md). По указанию пользователя assistant не выполняет tests, preflight, training или verification. Команды ниже сохраняются как контракт выполненного ручного запуска, повторное обучение не требуется.

Основание: [предложение P-HIER-LR](r6-next-proposals-20261127.md) и последующее согласие продолжить работу. Из пакета предлагается только hierarchy Logistic Regression, максимум шесть classifier fits. OPT-88-93 не объявляются утверждёнными, их номера не присваиваются новой реализации. R6.6, XGBoost, contrastive learning и hard-negative training не входят в этот запуск.

## Фиксированный контракт

Два узла в каждом из трёх прежних outer folds: A отличает native U0 от U1+U2, B обучается только на U1/U2. Для evaluation оба узла вычисляют scores на одном oracle/serving union. Истинная метка не маршрутизирует evaluation. Native labels исходного train сохраняются, `rest` существует только как производная бинарная training target узла A.

Признаки: прежний EU-F05 joined L2 Count word(1,2), min_df=2, максимум 60 000 sparse признаков, плюс исходный unsupervised BGE S02/J02 cache, 768 L2, dense multiplier 1. У каждого узла собственный vocabulary, обученный только на его допустимом outer-train. Supervised cache H02 не используется. Новая extraction и GPU не нужны.

M00/R00: Logistic Regression C=1, max_iter=500, random_state=42, solver=lbfgs, class_weight=None. Веса W03 с alpha=0.75 вычисляются по бинарным labels соответствующего training scope, средний sample weight равен 1. Зависимости не устанавливаются и не обновляются.

Soft: `[p0, (1-p0)*q1, (1-p0)*q2]`, затем argmax в порядке U0/U1/U2. Hard: U0 при `p0 >= 0.5`, иначе argmax q1/q2, tie выбирает U1. Порог не подбирается. Raw weighted probabilities не считаются калиброванными. AP для обеих политик считается по raw p0. One-hot hard decisions используются внутри расчёта confusion metrics и не выдаются за вероятностные оценки.

Сохраняется фиксированный OOF Type gate. N/A возникает из решения gate и не становится обучаемым urgency-классом. Публикуются обе политики без выбора «независимо лучшей» по outer OOF.

## Бюджет и изоляция

- Только шесть classifier attempts: 2 узла × 3 folds. Запись attempt создаётся до старта worker. Ошибка не разрешает повторную попытку.
- 0 encoder fits, 0 benchmark fits, 0 nested inner fits, 0 full refits. Classical reserve не восстанавливается.
- Учёт до запуска: 355 completed 9.7 fits. После шести успешных ручных fits: **361**. Исторические реестры 131 approved numbered ML decisions и 81 ADR не перенумеровываются; 24 reserved inner fits не использованы.
- На один worker: 180 секунд, sampled RSS ≤2 GiB, один CPU thread. RSS enforcement не является hard OS cap.
- Controller может открыть только закреплённый train внутри `data`; worker не может открыть ни один dataset. Запись разрешена только в новый run и его новые claim/completion receipt. Старые runs не переписываются.
- Frozen group-aware folds сохраняются. Исторические SHA-256, ID order, group isolation, source hashes и cache проверяются перед обучением. Несовпадение означает остановку, без исправления historical artifacts.
- Validation закрыт до отдельно разрешённого freeze. Final test закрыт до практикума №13 и явного разрешения. Никакого сканирования, хеширования или переоткрытия этих данных.

## Ручные действия в PowerShell

Работать из настоящего repository, используя исходный CPU venv:

```powershell
Set-Location -LiteralPath 'C:\Users\umut0\Documents\Projects\polaris-ticket-dispatcher'
```

1. Запустить только новые synthetic unit tests. Они используют маленькие словари в памяти, не читают project datasets и не вызывают estimator.fit:

```powershell
& .\.venv\Scripts\python.exe -B -m unittest discover -s tests -p 'test_ml_research_r65_hierarchy.py' -v
```

Ожидаемый успешный итог unittest: `OK`. Это ожидаемый маркер, не утверждение, что тесты уже прошли. При ошибке не переходить к обучению, сохранить вывод.

2. Выполнить read-only preflight, который проверяет реальные train/cache/history, но не обучает модели:

```powershell
& .\.venv\Scripts\python.exe -B -m scripts.run_praktikum09_r65_hierarchy --preflight
```

Ожидаемый маркер: `R65_PREFLIGHT_OK_NO_FIT`. Проверить JSON: planned_classifier_fits=6, planned_encoder_fits=0, planned_nested_inner_fits=0, все access/freeze/deployable flags=false. Если обнаружен завершённый claim, вместо повторения будет выполнена проверка существующего run с маркером `R65_VERIFY_OK_NO_FIT`.

3. Только после успешных tests и preflight вручную запустить шесть fits:

```powershell
& .\.venv\Scripts\python.exe -B -m scripts.run_praktikum09_r65_hierarchy --run
```

Ожидаемая последовательность: `FIT`, `NODE_COMPLETE`, `FOLD_COMPLETE`. Финальный маркер: `R65_COMPLETE_TRAIN_ONLY`. Сохранить напечатанные run ID и manifest SHA-256. Успех запуска не означает достижения целевых метрик.

Не запускать две копии одновременно. Claim создаётся эксклюзивно. При ошибке не удалять claim и run, не повторять `--run` для обхода ошибки. Сохранить консольный вывод и сообщить attempted/completed счётчики из failure.json. Незавершённый claim блокирует автоматическое повторное обучение.

4. После завершения отдельно проверить manifest и воспроизвести метрики из сохранённых predictions, без обучения:

```powershell
& .\.venv\Scripts\python.exe -B -m scripts.run_praktikum09_r65_hierarchy --verify
```

Ожидаемый маркер: `R65_VERIFY_OK_NO_FIT`. При необходимости можно явно передать сохранённый SHA-256 через `--manifest-sha256`, не меняя source или historical manifests. Не запускать полный test suite или notebooks в рамках этих действий.

## Выход и оценка результата

Новый `runs/p097r65hier-<UTC>-<id>` содержит plan.json, шесть attempt/result пар, три fold predictions.csv, fold metrics, report.json и manifest.json. Отдельные `p097r65hier-claim-v1.json` и `p097r65hier-completion-v1.json` сохраняют связь с run. В predictions есть ID и оценки, поэтому эти файлы не публикуются в GitHub. Subject/body не экспортируются.

Report содержит oracle Macro/Weighted F1 и per-class, raw U0 AP, oracle и E2E recall/precision/FP/FN/FPR, gate loss, conditional metrics, paired corrected/regressed против R4-EU04, A06 и H02, joint с Category A02. Для hard и soft сравниваются одинаковые ID и исходные labels.

В `hard_vs_soft` corrected означает «hard верно, soft неверно», regressed означает «soft верно, hard неверно». Этот анализ не выбирает политику автоматически. Synthetic tests запускаются отдельной командой; training controller не открывает test fixtures и не запускает tests сам.

Минимумы неизменны: Macro F1 ≥0.72, oracle и E2E U0 recall ≥0.80 одновременно у одного urgency-кандидата. Рабочие ориентиры oracle U0 precision ≥0.40 и FPR ≤0.15 сохраняются как диагностические. Polaris targets также не меняются. Измеренное время cached classifier не подтверждает API ≤2 секунды.

Пользователь передал успешные preflight/training/verification markers, run ID, manifest SHA-256 и итоговые метрики обеих политик, а также сообщил о девяти успешных tests. Они зафиксированы в [результатах R6.5](r65-hierarchy-results-20261127.md). Полный nested model selection, freeze, validation, R6.6 и дополнительное обучение требуют отдельного плана; резерв 24 inner fits не использован.
