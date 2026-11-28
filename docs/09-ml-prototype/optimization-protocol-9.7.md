# 9.7. Протокол контролируемой оптимизации

## Границы данных

Только зафиксированные train Polaris (16 153) и Endava (33 995) до freeze. Функция `load_split` отдельно проверяет разрешение validation, фиксированные SHA-256 и схему. Исходные файлы, cleaned.csv, holdout и final test не читаются и не хешируются. Metadata Endava используется только для проверки выбранного development split. Гарантия относится к штатным runner, а не к OS sandbox.

| Task | Train | Validation | Labels |
|---|---:|---:|---:|
| PD | 16153 | 4000 | 5 |
| PP | 16153 | 4000 | 4 |
| EC | 33986 | 9704 | 10 |
| ET | 33995 | 9704 | 2 |
| EU | 9713 | 2763 | 3 |

EC исключает девять train-only записей категории 0/2/10. EU обучается только на true Type 0, но прогнозирует все записи evaluation fold для симуляции hard gate. Native codes не переименовываются; N/A является политикой домена, а не подтверждённой расшифровкой source codebook.

![Fold plan](assets/97-01-folds.svg)

## Fixed fold plan

Один план на профиль, StratifiedGroupKFold(3, shuffle=True, random_state=907), joint strata department/priority либо category/type/urgency. Группы: объединение совпадающих canonical body и joined text; дополнительно для Endava переиспользуется train-only lexical grouping 6R (hashed word (1,2), cosine >= 0.90, transitive components). Polaris не имеет надёжных template IDs; exact grouping не гарантирует устранение похожих шаблонов. Каждый fold проверяется на отсутствие group overlap и наличие всех eligible labels в train и evaluation. Редкие joint strata допускают предупреждение, но не отсутствие marginal class. При невыполнимости preflight останавливается без fallback. Лексическая группировка может быть затратной; она не обучает vocabulary/IDF.

## Исследование

![Stages](assets/97-02-stages.svg)

Каждый stage использует только train, предыдущий завершённый manifest и тот же fold plan. Feature fit и веса вычисляются внутри fold. Кандидат идентифицируется конфигурацией, provenance и hash fold plan. Повторная конфигурация внутри цепочки не обучается повторно, в том числе при задокументированном failure. F00 использует исторический `make_text_classifier`; C извлекается из фабрики. Stage manifests публикуются последними. Source hashes и версии окружения должны совпадать между стадиями. Все результаты локальны, не deployable.

OOF predictions содержат ID, fold, label, raw scores в порядке классов и raw confidence либо null для margin. Нет исходных текстов. Все подходящие записи оцениваются один раз. EC OOF метрики и joint ограничены 33 986; ET и conditional 33 995; EU oracle 9713. Validation scope соответствует таблице. Wilson intervals номинальные, не доказательство независимости. Pooled OOF и mean/std/min fold метрик различаются.

## Ranking / freeze

PP: critical recall >= 0.80 для продвижения, иначе результат только исследовательский. Для всех задач сортировка pooled Macro F1, операционные tie-breakers (PD security/retention recall; PP critical recall и under-prioritization; ET applicability recall/precision), Weighted F1, размер и ID. EC/EU второй feature slot выбирается по Weighted F1 среди других Pareto вариантов, иначе среди оставшихся. Pareto: Macro/Weighted F1, указанные операционные метрики, максимальный peak RSS, максимальный fold p95, максимальный размер. При неизвестном RSS кандидат может участвовать в quality ranking, но не в Pareto. Shortlist: primary и до одного недоминируемого варианта с преимуществом по измеренной оси. При отсутствии кандидата для задачи freeze запрещён.

![Joint evaluation](assets/97-03-joint.svg)

OOF комбинации shortlist вычисляются без дополнительных fit: до 4 Polaris joint, 4 Endava conditional и 8 Endava joint. Все сопоставления по ID. Freeze фиксирует список до доступа к validation. Validation runner делает до 10 full-train fit, не меняет shortlist. Эксклюзивный локальный claim запрещает повторное использование того же shortlist; сбой после claim требует отдельного решения, не автоматического retry. Новые независимо созданные цепочки не блокируются глобально: дисциплина протокола обязательна. Validation не является final test.

## Ресурсы

![Worker](assets/97-04-worker.svg)

Sequential spawn worker, один BLAS/OpenMP thread, 180 s wall timeout на worker с fit и profiling, 2 GiB RSS. RSS проверяется polling и OS peak (Windows peak working set, Unix ru_maxrss); это sampled enforcement, не жёсткая OS quota. Сверхлимитный результат отклоняется. Измерение не включает родительский процесс; 180 s не строгая гарантия для самого запуска/IPC. Feature caps ограничивают итоговый vocabulary, не промежуточную память. Fit включает features + classifier; 3 batch predict, до 10 warmup, до 200 single-record samples с p50/p95/p99, размер joblib compress=3, density и zero vectors evaluation matrix. Convergence warning делает fit неуспешным. Не измеряется HTTP/DB latency. Реальное Windows/Python 3.15 окружение проверяется локально.

## Запуск

1. `python -m scripts.run_praktikum09_optimization --preflight`
2. `python -m scripts.run_praktikum09_optimization --stage features --previous-run <RUN>`
3. Аналогично `weights`, `regularization`, `classifiers`, `normalization`, `freeze`, каждый раз точный RUN предыдущей стадии.
4. Только после анализа freeze: `python -m scripts.evaluate_praktikum09_shortlist --shortlist-run <RUN>`.

Не запускать validation до проверки fold и freeze. При ошибках не менять seed, scope, веса или лимиты автоматически. [Матрица](optimization-matrix-9.7.md), [проверка](verification-9.7.md).
