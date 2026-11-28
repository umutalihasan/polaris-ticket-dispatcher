# 9.7.R6.4. Supervised Neural Adaptation

## Решения и границы

- OPT-80: сохранить все 18 завершённых запусков R6.3 и A02 как классический ориентир EC.
- OPT-81: не расходовать резерв из 6 outer-fit на дополнительное изменение весов U0.
- OPT-82: 24 inner-fit остаются зарезервированными для отдельной вложенной проверки выбора модели/политики. Выбор checkpoint в R6.4 выполняется только внутри outer-train.
- OPT-83: четыре конфигурации, 12 независимых обучений. R6.4 не разрешает дополнительный refit, подбор порога, новые encoder checkpoints из сети, изменение split или открытие отложенных наборов.

Цели не меняются: EC Macro F1 >= 0.72; EU oracle Macro F1 >= 0.72 и recall native U0 >= 0.80 одновременно в oracle и end-to-end. Precision U0 >= 0.40 и oracle FPR <= 0.15 остаются рабочими ориентирами, не новыми обязательными порогами. Семантика U0 подкреплена вторичными источниками, исходный codebook не верифицирован. Gate неизменен.

## Конфигурации

| ID | Task | Encoder | Адаптация |
|---|---|---|---|
| R6-FT01 | EC | S01 MiniLM | Full |
| R6-FT02 | EC | S02 BGE | Full |
| R6-FT03 | EU | S01 MiniLM | Full |
| R6-FT04 | EU | S02 BGE | Full |

Оба encoder загружаются только из локальных R3 snapshot с pinned revision, SHA-256 snapshot.json и проверкой всех файлов snapshot. BF16 autocast, FP32 параметры, full unfreezing, нативный mean/CLS pooling, новый dropout 0.1 + linear head. Без L2-normalization pooled output в классификационной голове; без sparse fusion и без R3 embedding cache как входа в обучение. Это новый supervised text classifier, а не изолированное сравнение единственного параметра с R4. Предобработка: historical combine_text, первые 254 токена плюс CLS/SEP, dynamic padding до 256. Учитывается число усечённых записей. Только subject/text являются входами модели.

Одинаковый W03 (alpha=0.75) для всех 4 моделей, веса рассчитаны только по inner-fit labels и нормированы к среднему 1. Weighted cross entropy с делением суммы weighted losses на фактический размер effective batch (включая последний неполный batch). AdamW: encoder LR 2e-5, new head LR 2e-4, weight decay 0.01, gradient clipping 1.0, warmup около 10% шагов и linear decay. Фиксированы 3 эпохи; checkpoint выбирается по inner holdout после каждой эпохи. Ранней остановки по outer-оценке нет. Seed общий для двух encoder одного task/fold. CUDA не гарантирует bitwise reproducibility.

## Изоляция и бюджет

Outer folds: 3 ранее зафиксированных group-aware fold. В каждом outer-train один детерминированный group-aware holdout около 20%, общий для обоих encoder; из 32 заранее определённых hash-разбиений выбирается вариант по близости class proportions и общей доли, только по outer-train labels; все классы в обеих частях обязательны. Outer labels не используются при выборе checkpoint. Для EC максимум inner macro, затем weighted F1, затем earliest epoch. Для EU сначала совместное достижение inner macro и recall, затем достижение inner oracle recall, затем macro, recall, weighted F1, earliest epoch. Inner gate не используется: исторический gate OOF для inner записей мог обучаться на outer eval. После выбора checkpoint выполняется однократный outer inference; outer records передаются без label, outer tokenization начинается только после выбора checkpoint. Никакого refit на всём outer-train. Следовательно, объём обучения меньше чем в R4/R6.3; это ограничение сравнения.

12 тренировочных сессий, 36 inner checkpoint evaluations, 0 дополнительных inner model fits. Это НЕ полная nested model-selection CV: адаптивный выбор архитектуры по historical outer OOF сохраняет selection bias. 24 inner-fit и 6 классических резервных fit не расходуются. Никакого доступа к validation/final test, даже для повторного hashing; финальный тест только в практикуме №13.

## GPU и артефакты

До запуска обучения обязательны evidence preflight и отдельный synthetic smoke на реальных pretrained весах каждого encoder. Два optimizer step, проверка обновления encoder и head. G01=8×4, G02=4×8, G03=2×16, G04=2×16 с gradient checkpointing. Только memory failure разрешает следующую попытку smoke в свежем процессе. Реальные fit используют выбранный smoke configuration, без автоматического retry/fallback. Cap=min(5 GiB, free−512 MiB); sampled reserve проверяется между micro-batch/step и inference. Это sampled, не абсолютная гарантия CUDA memory. Требуется BF16 и зафиксированная semantic environment. Перед запуском 4 GiB свободного диска. Отдельный процесс на fold; exclusive claim на весь эксперимент и start receipt на fold; при ошибке сохранить файлы/claim и остановиться, не удалять claim для повтора. Нет wall-clock timeout для длительного GPU обучения.

Run manifest хеширует plan, attempts, fold reports, predictions и выбранные checkpoint.safetensors. Веса checkpoint research-only, non-deployable. Сырые тексты не экспортируются; ID и probability остаются локально в prediction CSV. Отчёт: oracle macro/weighted/accuracy, class confusion, EU AP и fixed-gate conditional/e2e metrics с FP/FN; joint matrix (исторический R4 EC/EU, A02 и новые модели). EU inference охватывает oracle∪serving, включая 98 gate FP; EC сохраняет все 10 допустимых классов. Никаких threshold adjustments. Архив для анализа содержит JSON; оставшиеся хеши проверяются на компьютере.
