# 9.7.R3.3–R3.5: контракт семантических признаков

Решения OPT-23–30 сохраняются. Область: только EC и EU на исходном train Endava. Исторические 88 кандидатов и 264 CV fit не изменяются. Валидация и финальный test запрещены. Модели не дообучаются. Внешние API инференса не используются.

| ID | Модель | Revision | Pooling | Лимит |
|---|---|---|---|---:|
| S01 | sentence-transformers/all-MiniLM-L6-v2 | 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 | masked mean | 256 |
| S02 | BAAI/bge-small-en-v1.5 | 5c38ec7c405ec4b44b94cc5a9bb96e735b38267a | CLS | 512 |

Среда энкодера Python 3.13, torch 2.14.0+cu130, NumPy 2.5.5, Transformers 5.24.1, Safetensors 0.8.0, HF Hub 2.5.0. Полный список пакетов сохраняется. Legacy среда не меняется. Скачивание ограничено safetensors и конфигурацией/tokenizer; локальная загрузка с trust_remote_code=False. Источник моделей: фиксированные публичные ревизии на Hugging Face, лицензии Apache-2.0 и MIT соответственно. Совпадение данных внешнего предобучения с benchmark неизвестно.

J01: исторический combine_text, 384 признака. J02: независимые subject/body, 768 признаков. Нормализация L2 каждого chunk, агрегация взвешенной суммой по числу токенов с последующей L2; для J02 конкатенация двух нормированных полей и L2. Пустое поле: нулевой вектор. Максимум 4 chunk для body/join, 1 для subject; без overlap. Если chunk больше четырёх, первые два и последние два. Специальные токены учитываются в лимите. Для J02 счётчик truncation означает число полей, не уникальных тикетов. Все представления FP32; TF32 выключен. Никаких обучаемых преобразований до CV.

GPU: максимум 5120 MiB allocator budget, фактический начальный лимит min(5120 MiB, free VRAM минус 512 MiB); минимальный наблюдаемый резерв 512 MiB. Кандидаты batch 8/16/32/64/128, синтетический полный sequence, один прогрев и три измерения, выбор по медианной скорости. Пакеты упорядочены по длине в пределах 256 записей. OOM/budget retry уменьшает batch вдвое, без CPU fallback. Последовательная загрузка одного encoder. Контроль памяти выборочный, WDDM и внешние приложения могут менять доступную память. RSS процесса и доступная RAM измеряются в Windows, не являются жёсткой системной квотой.

Четыре immutable cache массива .npy с локальным порядком ID, SHA-256 manifest, проверкой формы, dtype, конечности и L2. Cache не публикуется и не включается в git. Доступ к train строго через pinned preflight. Smoke не читает исходные ticket тексты; extract требует проверенный smoke manifest. Snapshot/Smoke/Cache/CV отделены. При завершении manifest публикуется последним.

R3-EC01–04, R3-EU01–04: S01/J01, S01/J02, S02/J01, S02/J02 соответственно. W03 (alpha 0.75, нормирование sample weights в train-fold), R00 (C0), LR, N00. Три фиксированных group-aware fold, максимум 24 fit. EU fit на Type 0, OOF на всех 33995 записях. EC metric scope 33986, EU oracle 9713. Никакой настройки порогов или калибровки. Эксклюзивный claim запрещает повторный CV на этой ветке без отдельного решения.

Оценка: Macro/Weighted F1, confusion, class recall, fold stability, paired overlap с R2-EC01 и EU-F05-W03-R00-M00-N00; фиксированный ET gate, 5 conditional и 9 joint сравнений при успехе всех кандидатов. Raw probabilities не калиброваны. CPU classifier использует прежний supervised worker (180s, sampled 2 GiB, 1 thread). GPU encoder измеряется отдельно: throughput, peak allocated/reserved, p95 single text-to-vector, cache/model bytes. CPU p95 относится только к готовым embedding; сумма отдельных p95 не является end-to-end p95. Semantic-only Pareto учитывает обе группы затрат; смешанная sparse/dense Pareto и полный serving benchmark отложены до R5. Это адаптивная train-only исследовательская оценка, не независимая generalization оценка.
