# 9.7.R2. Целевая sparse-оптимизация Endava

Статус: OPT-17–22 согласованы; реализация и синтетическая проверка завершены. Проверка на локальном наборе train и результаты экспериментов ожидаются. Всего 70 согласованных ML-решений.

| ADR | Решение |
|---|---|
| OPT-17 | Сохраняются исходные метки, split и fold plan; без автоматической разметки и удаления записей. |
| OPT-18 | Семь целевых конфигураций: три EC и четыре EU. |
| OPT-19 | Не более 21 попытки CV fit, CPU, один worker, один поток, 180 с, наблюдаемый RSS до 2 GiB. |
| OPT-20 | Pooled Macro/Weighted F1, native recall, fold stability, paired errors, quality-resource Pareto. |
| OPT-21 | Истинная Category не является входным признаком; stacking отложен до R4 и требует nested cross-fitting. |
| OPT-22 | Raw probability не является калиброванной уверенностью; пороги review и calibration отложены. |

## Матрица

Общий контракт: LR (M00), W03 (alpha=0.75, нормализованный sample_weight по обучающей части fold), N00. EC: R02 (3 C0), EU: R00 (C0). Исторические параметры LR без изменений. Word TF-IDF (1,2), char_wb TF-IDF (3,5), Count (1,2) с L2; min_df=2. TF-IDF L2 по каждой ветви, без финальной нормализации union. Вес ветви умножает её признаки; это также меняет эффективную регуляризацию.

| ID | Ветви (лимит; вес) |
|---|---|
| R2-EC01 | subject word (30k; 0.5), body word (60k; 1) |
| R2-EC02 | subject word (30k; 2), body word (60k; 1) |
| R2-EC03 | subject word (30k; 1), body word (60k; 1), joined char (70k; 0.5) |
| R2-EU01 | subject word (30k; 1), body word (60k; 1) |
| R2-EU02 | joined char (100k; 1) |
| R2-EU03 | subject word (30k; 2), body word (60k; 1) |
| R2-EU04 | joined count (60k; 1), joined char (100k; 1) |

EC03: 70k для char выбран как остаток от общего лимита 160k, без изменения лимитов subject/body. EU02 и EU01 используют прежние feature-семантики с новой комбинацией весов. Не меняются labels, scopes, feature seed, split seed или preprocessing.

## Источники и изоляция

- Историческая цепочка p097 проверяется OPT-10 (81 кандидат, 243 CV fit). R1 manifest, hash исходного скрипта, fold hash, train pin и 43 prediction hashes сверяются. Старые исходники и manifests не изменяются.
- EC: 33986 eligible записей (9 вне benchmark); EU: 9713 Type 0 записей. OOF inference выполняется на всех 33995 строках, для EU это нужно для predicted gate. Вход модели только subject/text. Category не используется как признак EU.
- Validation и final test не открываются и не хешируются. Legacy audit читает также Polaris train исключительно для проверки. R2 не обучает PD, PP, ET.
- Отдельный namespace runs/p097r2-*. Exclusive claim по legacy manifest запрещает автоматический повтор, в том числе после сбоя. Не удалять claim без согласования. Preflight без fit и без записи run.
- Worker timeout включает работу процесса, RSS sampled + OS peak, не жёсткая системная квота. Профилирование аналогично 9.7; размер сжатого serialized pipeline и p95 одиночной локальной обработки, не HTTP latency. Запись model.joblib не выполняется.

## Выходы

registry.json содержит только семь новых записей, ranking.csv и pareto_frontier.csv сравнивают их с историческими EC/EU, исключая две подтверждённые N01 эквивалентности. paired_metrics.json сравнивает с EC-F04-W03-R02-M00-N00 и EU-F05-W03-R00-M00-N00. conditional_metrics.json и joint_metrics.json содержат базовую комбинацию и по одной замене задачи (gate ET-F03-W04-R00-M01-N00); полный Cartesian product новых кандидатов отложен. При сбое отдельного worker запись остаётся failed; stage complete не означает семь успешных конфигураций. Manifest публикуется последним. Prediction CSV содержит локальные ID и raw scores; не отправлять вне локального проекта.

Результаты адаптивных экспериментов на тех же folds не являются независимой оценкой. Предлагаемый практический ориентир +0.005 Macro F1 не статистический тест и не формальный критерий допуска. Final shortlist, validation runner для расширенных кандидатов, semantic encoder и calibration пока не реализованы.
