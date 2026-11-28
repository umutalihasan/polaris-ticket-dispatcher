# 9.7.R6.6.D02B — изменение геометрии E0 → D01, 0 fits

Основание 28.11.2026: D02A завершён, manifest
fa5af8b63ec71f0669a8964610ce544ab50ff1a4ffbbd70637077b6cd6611768.
385 completed fits, nested reserve 24. D01 хуже C03 на трёх fold; Class1 hybrid
training recall 1.0 во всех fold и inner recall 0. Class1 D01 не исправляет ни
одной ошибки C03, многие истинные Class1 имеют rank 6–10 при высокой уверенности
ошибочного класса. Это exploratory evidence, не доказательство label noise.

## Фиксированный вопрос

Сравнить существующие S02-J02 E0 cache и D01 fold-specific J02 cache на тех же
rare inner queries. E0 и E1 имеют одинаковую extraction J02: отдельные subject/body,
CLS384, concatenation768, row L2, FP32/TF32 OFF. Сравнивается геометрия внутри
каждого пространства; cross-space dot product E0_query·E1_query не используется.
Это влияние всего D01 пути (sampling+loss+checkpoint), не isolated causal SupCon.
Joined256 training и J02 extraction различны; audit не доказывает качество joined view.

Все native Class1/3/12 inner rows, без subsampling и поиска параметров. Их cohorts
берутся из sealed D02A cases, сверяются по ID/order/group/native/outer folds и
числам sealed aggregate report. Полный D00/EDA audit и D02A prediction audit не
повторяются. Ни новых моделей, ни encoder forward, ни обучения или feature fits.

## Pool и метрики

Соседи только из того же inner-train, исключены outer evaluation и inner query
groups. Для E0/E1 одинаковый common nonzero pool. Cache norms проверяются;
вычислительная float64 row normalization не является fitted transform и не
меняет ни один исходный .npy. Нулевые pool rows сообщаются отдельно по native
class; нулевые query vectors остаются в основном hit denominator как non-retrievable.
Conditional-valid rates выводятся отдельно, без скрытого исключения queries.
Кроме row-level rates сообщается group-balanced hit rate: среднее внутри каждой
query group, затем равный вес групп. Групповые повторы не превращаются в новые
независимые примеры.

Группа представлена строкой с максимальным cosine, tie — lexicographic ID,
без предпочтения native label. k=1/5/10 зафиксированы, без поиска лучшего k.
Выводятся hit, purity, nearest same/other cosine margin, rank первого true-class
representative group и top10 group Jaccard E0/E1. Это retrieval diagnostics,
не fitted KNN classifier и не новая serving policy.
Направление margin delta считается в заранее фиксированной полосе ±1e-4; raw
delta также сохраняется. Это описательная численная конвенция, не калиброванная
граница ошибки и не threshold serving. Extraction batch E0/D01 исторически различен;
малые изменения и близкие neighbor ties не доказывают эффект обучения.

Смешанные native labels внутри групп сохраняются и сообщаются. Positive и negative
максимумы могут принадлежать одной такой группе; это отмечается, не relabeling.
Любой наблюдаемый рост/падение margin не объявляется доказанным learnability или
неисправимой ошибкой label. Class supports малы, inner использован для checkpoint
selection, query повторения между fold сообщаются; independent OOF не вычисляется.

## Изоляция, ресурсы, выдача

Только оригинальный CPU Python3.15.2, pinned NumPy/psutil/threadpoolctl, 1 thread,
RSS cap1GiB и audit wall180s после preflight. До64 queries/fold и25000 pool rows;
никакого автоматического сокращения scope, retry, resume или изменения лимитов.
Preflight hashes точный список train/cache/evidence и проверяет 4 readonly mmap
headers, но не анализирует embedding values и не пишет файлов. Cached checkpoint
lineage проверяется по sealed JSON/hash, сам checkpoint не открывается.

По fold private queries.jsonl содержит query/neighbor IDs, группы, native labels
и cosine. Он остаётся локально. Экспорт только plan/report и три fold aggregate
reports; без ID lists, текстов, arrays, checkpoints, RNG или private neighbors.
Guard блокирует model libraries, network, subprocess и data/run enumeration;
доступ к .npy только к четырём точным разрешённым train cache files.

Native labels/folds/splits и historical evidence immutable. AI observations не
ground truth/human verification. Ручного CSV заполнения нет. Minimum acceptance
targets неизменны, reserve24 нетронут, validation/final test закрыты как прежде.
Никакого разрешения на новое обучение D02B не выдаёт.

Автор пакета читает только evidence/source metadata, проверяет синтаксис строк
и byte integrity ZIP. Установка, unit tests, preflight и actual geometry audit
выполняются пользователем, не автором пакета. Результаты D02B не придуманы.
