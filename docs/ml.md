# ML-прототип

<a id="research"></a>
## Сейчас

Завершено 387 fit, nested reserve 24 не использован. Сохранены два full-train
Polaris pipeline: Department PD-F03-W04-R02-M00-N00 (LR) и
Priority PP-F03-W03-R00-M01-N00 (LinearSVC). Synthetic reload совпал 2/2.
Bundle, formal validation reload и работающий API ещё не готовы.

| Модель | Train Macro F1 | Historical train OOF Macro F1 |
|---|---:|---:|
|Department LR|0.999882|0.993259|
|Priority SVC|1.000000|0.998410|

Historical OOF critical TP/FN/FP=557/3/0, recall 0.994643. Train Priority=1.0
не заменяет этот результат. Adaptive OOF и apparent train gap не доказывают
independent качество или отсутствие overfit. CE LR и hinge SVC имеют разные определения.
Confidence LR является raw probability без калибровки; SVC confidence=null.

Последний run: `runs/p097polarisart-20261128T130614Z-6f748ae1`.
Manifest SHA256: `72e91740c75bd47220b5ac4a8d25e5fed3311dfa4d94e729f5a8ee4a3ec7724b`.
Файлы остаются локально, [безопасный summary](../reports/praktikum09-polaris-artifact-summary-20261128.json).

## Обязательный baseline №9 (историческая development validation)

| Target/method | Macro F1 | Weighted F1 | Critical TP/FN/FP | Recall |
|---|---:|---:|---|---:|
|Department freq|0.142600|0.395001|N/A|N/A|
|Department text|0.932873|0.995284|N/A|N/A|
|Priority freq|0.179282|0.400874|0/214/0|0|
|Priority text|0.993122|0.995750|210/4/0|0.981308|
|Priority balanced|0.996436|0.996255|214/0/0|1.000000|

Это старые измерения, validation повторно не открывалась. Шаблоны notebook
сохранены в notebooks; исполненные локальные копии сообщены ранее.

## История исследований

| Этап | Результат | Всего fit |
|---|---|---:|
|R5|312 CV и 7 benchmark fits, runtime reference A/B/C|319|
|R6.3|Asymmetric learning; Category A02 Macro 0.652255|337|
|R6.4|Supervised encoder trials|349|
|R6.4.H|Hybrid transfer не улучшил historical references|355|
|R6.5|Hierarchical urgency: ни HARD, ни SOFT не приняли targets|361|
|R6.6.B/R1|Failed B сохранён; отдельный recovery завершён|367|
|C01|Fixed-budget MLP, Category OOF Macro 0.619513|370|
|C02/C03|Inner checkpoint/regularization screening|379|
|D01 FIX1|CE+SupCon, hybrid inner mean 0.602327|385|
|D02A-D02D|Zero-fit errors/neighbors/text/field audit|385|
|Polaris F0|Два approved full-train artifact fits|387|

C02 inner mean 0.616916 и C03 0.623758 не являются outer OOF и не ранжируются
напрямую с A02. D02D: 70 query occurrences/62 unique IDs, fold overlap сохранён.
Subject-only не исправил Class 1; body-only не стал общим улучшением. У Class 12
польза subject зависит от fold. Neighbor counts не являются classifier F1.

## Endava

| Reference | Macro F1 | E2E U0 recall |
|---|---:|---:|
|Category A02|0.652255|N/A|
|Urgency R4-EU04|0.559321|0.555935|
|Urgency A06|0.525148|0.779675|

Цели Category/Type/Urgency Macro F1 ≥ 0.72 и oracle/E2E U0 recall ≥ 0.80 неизменны.
Указанные Category/Urgency references их не выполняют. Нельзя объединить лучшие
метрики разных строк в вымышленного успешного кандидата. Новый бюджет не назначен.

## Ограничения и следующий шаг

Parent monitor F0 следил за launcher вместо worker. Около4MiB не является памятью
обучения. Worker self-reported OS peaks около 521/519 MiB; live RSS enforcement
не подтверждён. Actual PID/tree monitoring и cleanup требуют исправления;
исторические записи не переписываются, завершённые fit не повторяются.

Следующий шаг: собрать bundle без fit, согласовать SVC/API, отдельно решить
nested/freeze/validation и завершить formal reload/error case №9.
131 номерных ML-решений и 81 ADR сохраняются в истории. AI review не является
human verification или ground truth. Targets, labels, folds, splits и reserve 24 не меняются.

Старые runner/config/tests убраны из обычного дерева, но восстановимы побайтово:
`python -B scripts/project.py archive restore --group experiments`.
Восстановление не разрешает повторное обучение. Snapshot и checksums:
[archive-manifest.json](archive-manifest.json).
