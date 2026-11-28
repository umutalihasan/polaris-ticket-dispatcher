# 9.7.R6.6.D02D — fixed-cache field ablation

Дата проекта: 28.11.2026. Состояние: пакет подготовлен; результаты D02D ещё не получены.
Это ограниченный диагностический шаг перед решением о закрытии исследования №9,
а не разрешение на дополнительное обучение. 385 completed fits; reserve24 нетронут.

## Вопрос и evidence

D02B показал деградацию ряда соседств Class1 после D01; D02C подготовил 70 случаев
(62 уникальных query IDs), 233 выбранных native records. Отдельный AI review содержит
гипотезы о subject/body расхождениях, коротких полях и forwarded threads. AI review
не означает human verification, новые native labels или ground truth. Старые sealed
D02C plan/report с AI_review_performed=false остаются неизменными; provenance
нового обзора хранится отдельно. Ручного заполнения CSV нет.

## Фиксированный дизайн

Только четыре уже существующих readonly .npy: frozen E0 S02-J02 и три fold-specific
D01FIX1 J02 cache. У J02 первые384 координаты — subject, последние384 — body:
src/ml/research_r3_encoder.py, метод representation. Обе половины ранее отдельно
нормализованы до concatenation и общей L2. Для field view выполняется новая L2
нормализация выбранной половины в float64; никакой transform не обучается.

Ровно три вида: J02(768), SUBJECT(384), BODY(384), для E0 и E1. Нет alpha grid,
подбора k, порога, архитектуры, prompt, encoder forward, optimizer, fit или создания
новых embeddings. k фиксированы:1/5/10. Исходная J02 строка должна быть unit L2
или нулевой; половины не ошибочно проверяются как unit до нормализации.

Все 70 D02B query occurrences используются в прежнем порядке с исходными labels,
groups, native folds и cohorts D01_HYBRID_vs_C03_MLP. Pool только inner-train своего
fold; query/inner groups и outer-evaluation groups не входят в него. Pool является
пересечением ненулевых строк ВСЕХ шести комбинаций encoder/view. Порядок IDs
сохранён. Каждому group соответствует max-cosine row, ties по lexical ID; native
label не используется для выбора representative. Mixed-label groups сохраняются.

## Сопоставимость и ограничения

Все шесть геометрий сравниваются на одном pool. Публикуются исходный/natural-J02/
common pool size, class/group coverage, excluded rows и zero vectors по view/label.
Нулевая query не удаляется из основного знаменателя hit rate; отдельно есть valid
query rate. Zero vector не доказывает пустоту исходного текста: tokenizer способен
выдать ненулевое представление пустой строки. Исходные subject/body не анализируются
этим runner повторно; текстовая missingness здесь не измеряется.

Если intersection изменил прежний D02B pool, old cached J02 geometry сравнивается
с новым restricted J02 отдельно. Нельзя приписывать этот эффект field ablation.
Отчёты явно называют axes: encoder effect E1−E0; field effect SUBJECT/BODY−J02;
pool restriction common−historical. Band1e-4 для direction — descriptive tolerance,
не обученный threshold и не calibrated error bound.

По label1/3/12 и всем четырём cohorts выдаются top-k hits/purity, group-balanced
hit rate, nearest same/other cosine, margin, representative group rank и matched
delta. Это descriptive retrieval на post-selection inner subset. Query overlap
между folds явно считается; pooled independent OOF или classifier Macro F1 не
выдаются. Исследование не изолирует причинный эффект SupCon/CE/sampling, поскольку
между historical E0/E1 различаются несколько факторов обучения и представления.

## Исполнение и границы

Только пользователь запускает install/tests/preflight/audit/export. Ассистент
проверил синтаксис и ZIP bytes, но НЕ выполнил tests/preflight/model inference/audit.
Installer добавляет8 файлов, не заменяет существующие. Source chain pinned от D02C;
train/folds/cache/report pins взяты из sealed manifests. Никакого scanning runs/data.
Audit hook запрещает model libraries, network, subprocess, неразрешённые data/run
reads/writes. Старые runs/claims/checkpoints/predictions не меняются и не удаляются.

CPU .venv Python3.15.2, numpy2.5.5, psutil7.2.2, threadpoolctl3.8.0, threads1.
RSS1GiB; audit wall240s (без initial preflight). Нормализация блоками256, views
последовательно, только две pool matrices одновременно. Нет GPU и memory fallback.
Preflight hashes allowlisted bytes и проверяет4 readonly headers, но не анализирует
cache values и не пишет файлов. Runtime повторно проверяет input/source fingerprints.

Exclusive claim не даёт автоматически повторить начатую работу. При ошибке сохранить
claim/run и передать вывод; не удалять claim, не повышать cap и не запускать заново.
verify проверяет8 sealed outputs, plan/claim и source linkage, без model loading.
export содержит5 aggregate JSON + manifest; private query/neighbor IDs, тексты,
arrays/checkpoints и prediction records остаются локально.

Минимумы Category/Type/Urgency Macro F1≥0.72, oracle и E2E U0 recall≥0.80 неизменны.
Для Polaris critical recall≥0.80 также неизменен. Validation закрыта до отдельного
authorized freeze/9.7.G; final test до №13 и разрешения. Reserve24 не расходуется.

## Решение после получения результатов

Не объявлять лучшую модель по rare retrieval. Зафиксировать вывод по полям и границы
learnability, сопоставить с historical train-only shortlist. Следующее действие —
решение о завершении ветки9.7 и подготовке deliverables №9. Дополнительные fits,
архитектуры, full refits, nested selection, freeze и validation не разрешены пакетом.
Если гипотеза о новом обучении сохраняется, ей нужен отдельный конкретный протокол
и бюджет; этот отчёт не запускает её автоматически.
