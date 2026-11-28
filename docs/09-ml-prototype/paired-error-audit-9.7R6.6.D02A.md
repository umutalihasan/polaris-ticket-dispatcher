# 9.7.R6.6.D02A — парное исследование ошибок, zero-fit

28.11.2026. D01 FIX1 завершён: 6 fits, общий счётчик 385, резерв 24.
Manifest: 19284e390a9cd9e93ffdd2b112ac51634f8aa0e0eb773e3ae2ccdac25f4556c9.
Results ZIP: 39 members, 38 JSON fingerprints совпали с export manifest.
Ни один raw prediction, ID, checkpoint или embedding в переданный ZIP не включён.

## Основание

Mean inner Macro F1: D01 direct .5856190616, hybrid .6023269029,
C03 .6237583596, LR .5996124459. D01 проигрывает C03 в трёх fold.
Hybrid Class1: training recall 1.0 во всех fold; inner TP 0/7, 0/7, 0/5.
Это наблюдение совместимо с плохим переносом на другие группы, а не доказательство
ошибочности native labels или общего бессилия supervised contrastive learning.
Sampling и auxiliary loss в D01 менялись совместно; causal effect не изолирован.

## Новый вопрос, без повторения прошлых audits

Для тех же frozen inner IDs сопоставить D01 hybrid/direct, C03 MLP и C02 LR:
кто исправляет ошибки другого, какие ошибки общие, каковы true-label rank/margin
и confidence в каждом cohort. Особое внимание Class1/3, Class12 как сравнение.
Сначала требуется точное record-level сравнение; повторять общий D00 mining,
предыдущий полный E0 similarity audit или encoder extraction здесь не нужно.

Читаются только явно pinned train.csv (id/category), frozen folds, JSON scope,
feature metadata, saved inner predictions и aggregate results. Метрики повторно
вычисляются из сохранённых probabilities; модель не загружается и не предсказывает.
Это audit существующих research predictions, не доступ к validation/final test.
Ни fitted transforms, ни embeddings, ни checkpoints не читаются/не создаются.
Audit hook запрещает ML imports, дочерние процессы, сеть, dataset/run enumeration
и доступ вне точного allowlist. CPU Python 3.15.2; новых dependencies нет.

## Выходы и ограничения

По fold: восстановленные confusion matrices/F1/weighted CE сверяются с sealed
results. Проверяются оба fold identity, group disjointness, ID order, feature fit
scope и W03 identity. Cohorts: оба верны / только D01 верен / только reference
верен / оба ошиблись. Aggregate diagnostics не калибруют scores и не выбирают
порог, checkpoint, ensemble или routing. Top2 — только описательная статистика.

В каждом fold создаётся private cases.csv без subject/body. Он остаётся локально;
export включает только plan/report и три aggregate fold reports. Cross-fold
повторения ID/group сообщаются явно. Pooled independent OOF score не вычисляется:
inner выборки разных outer fold могут пересекаться; checkpoint уже выбран по ним.

Нативные labels, группы, folds, splits и вся история immutable. AI observations
не считаются verified labels; human verification не приписывается. Ручное
заполнение CSV не требуется. Class1/3/12 не исключаются ради роста Macro F1.
Minimum acceptance targets неизменны. Reserve 24 не используется. Validation
закрыт до freeze/авторизации, final test до №13 и явной авторизации.

D02A не выдаёт разрешение на новое обучение. Следующий research proposal зависит
от парных ошибок; nearest-neighbor изучение при необходимости — отдельный zero-fit
этап с точным scope, без повторного общего анализа и без автоматической relabeling.

Автор пакета выполнил только чтение evidence/source metadata, проверку архива,
компиляцию исходных строк и ZIP byte checks. Unit tests, preflight и audit author
не запускал; все эти команды выполняет пользователь. Repository не изменён.
