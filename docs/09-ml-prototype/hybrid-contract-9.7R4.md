# Контракт гибридного эксперимента 9.7.R4

## Область

`endava-r4-early-fusion-v1`. Исторические 96 конфигураций и 288 CV fit сохраняются. Новые конфигурации только EC и EU. ET фиксирован: `ET-F03-W04-R00-M01-N00`. Polaris не переобучается; исторический train Polaris может читаться существующим аудитом OPT-10. Validation, final test, cleaned dataset и внешние inference API не входят в область. Изменений исторических файлов нет.

## Признаки и обучение

EC использует `research_pipeline(ResearchCandidate('EC','01',reg='R02'))` из R2: TF-IDF word (1,2), min_df=2, subject 30 000 x 0.5, body 60 000 x 1. EU использует F05 W03 R00 M00 N00: joined Count word (1,2), min_df=2, 60 000, L2. В обоих случаях `pipeline_factory` сохраняет LR и нормированные веса W03. EC C=3C0, EU C=C0. CSR конкатенация `[X_sparse, lambda * X_semantic]`; embedding имеет 768 признаков, FP32 при хранении, приводится к dtype sparse при конкатенации. Векторизатор fit выполняется только на scoped train соответствующего fold. Без общего L2, без стандартизации, без калибровки и порогов. Отрицательные embedding допустимы. Scope: EC eligible 10 классов (33986 записей), EU true Type 0 (9713 записей); прогноз для всех 33995 строк для gate/joint. Метки и id не передаются в качестве входных признаков. Никакого stacking.

| ID | Encoder | Lambda |
|---|---|---:|
| R4-EC01 / R4-EU01 | S01 J02 | 0.5 |
| R4-EC02 / R4-EU02 | S01 J02 | 1.0 |
| R4-EC03 / R4-EU03 | S02 J02 | 0.5 |
| R4-EC04 / R4-EU04 | S02 J02 | 1.0 |

## Доказательства и запуск

R3 run `runs/p097r3-20261127T073531Z-3eb90b32` manifest SHA-256 `74dce474ce2ff599d286dcb980c100a246afa44f0c515a8288f89a1e6e3217be`. Проверяются точный набор 47 файлов, digest каждого, статус, registry, scope, source pins, все 8 OOF, fold metrics и исходные raw probability (argmax и сумма), paired/conditional/joint агрегаты. R3 cache `runs/p097r3cache-20261127T071944Z-680a154c`, manifest SHA-256 `90619210c015e4695ca66f384799dae681d19992c3693f0220020964548add40`. Проверяются cache arrays и id, smoke/snapshot provenance, digest всех заявленных файлов. Используется существующий аудит R2/OPT-10, frozen folds и train pins. Отдельные cpu_environment (фактический процесс) и semantic_environment (историческая extraction provenance) записываются в новый manifest-covered metadata. Старый R3 metadata не меняется.

Команды: `python -m scripts.run_praktikum09_r4 --preflight`, затем `python -m scripts.run_praktikum09_r4`. Только исходная CPU .venv. Preflight без fit и без записи новых run. Для выполнения используется один эксклюзивный claim на R3 pin. Повторный запуск после claim запрещен, включая сбой; разбор причин требуется до любого повторного обучения. Не удалять claim вручную. Новый run `runs/p097r4-*`, manifest публикуется последним. До публикации результаты не считаются завершенными. При отказе worker кандидат фиксируется как failed, без автоматического повторения fit. Максимум 24 попытки fit, один worker, один поток, 180 s timeout worker, 2 GiB sampled/OS peak RSS (не жесткий системный лимит). Не менять лимиты без согласования. Нужны свободные RAM и дисковое пространство для CSR; плотная часть хранится в CSR для совместимости с LR, поэтому требует дополнительных индексов и памяти. GPU не используется.

## Отчеты

registry.json, metadata.json, paired_metrics.json, conditional_metrics.json (5 при полном успехе), joint_metrics.json (9: baseline и одиночные замены), all_joint_metrics.json (25: EC x EU, включая baseline, без новых fit), ranking.csv, hybrid_pareto.csv. Каждый кандидат сохраняет fold_metrics, predictions, weights, resources и candidate.json. Полные OOF не предназначены для отправки наружу; достаточно верхнеуровневых JSON для первого разбора. Raw probability не является калиброванной вероятностью. CPU p95 включает sparse transform, fusion и LR с готовым embedding; GPU encoder p95 взят из R3 отдельно. Нельзя складывать квантили и представлять их как end-to-end p95. Размеры CPU artifact и snapshot учитываются отдельно; память и latency GPU исторические. Pareto только внутри R4; общий serving benchmark в R5. Полный joint grid является исследовательской оценкой, не выбором модели и не дополнительным обучением. Ни один кандидат не deployable до дальнейшей проверки.
