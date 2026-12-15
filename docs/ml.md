# ML-прототип

<a id="research"></a>
## Сейчас

Завершено 429 classifier fits, включая3 nonparametric retrieval banks; последние
feature fits3+12+18 учтены отдельно. Nested reserve24 не использован. Сохранены два full-train
Polaris pipeline: Department PD-F03-W04-R02-M00-N00 (LR) и
Priority PP-F03-W03-R00-M01-N00 (LinearSVC). Synthetic reload совпал 2/2.
Bundle preparation, F2/F3 review, F4 и разрешённый Polaris G1/G2 завершены с
ограничениями. При экспорте H пользователь исполнил все 6 ячеек; HTML и локальный
ZIP готовы. В №13 замороженные модели Polaris выполнили пороги на 2 000 синтетических final обращениях. [Протокол качества и развёртывания](verification.md#p13).
Endava Category specialists, structural Urgency, retrieval и U02 screening не прошли.
Последний разрешённый fixed chi2/HGB cycle тоже не улучшил historical references:
9 classifiers +18 feature fits завершены, run/verify и research ZIP готовы.
Из5 сопоставимых профилей по заранее заданному normalized shortfall сохранён
Category R6-A02 / Type ET-F03-W04-R00-M01-N00 / Urgency R6-A06.
Macro F1 Category/Type/Urgency =0.652255/0.991122/0.525148,
Oracle/E2E U0 recall =0.789923/0.779675. Цели0.72/0.80 не достигнуты.
Это historical adaptive OOF metadata, не независимая приёмка и не materialized
Endava serving bundle. Research закрыт, remaining budget0; Endava/overall
acceptance_not_met, nested not_run, Endava validation/final закрыты.
[Измерения, loss gaps и границы пакета](#endava-final-results).

| Модель | Train Macro F1 | Historical train OOF Macro F1 |
|---|---:|---:|
|Department LR|0.999882|0.993259|
|Priority SVC|1.000000|0.998410|

Historical OOF critical TP/FN/FP=557/3/0, recall 0.994643. Train Priority=1.0
не заменяет этот результат. Adaptive OOF и apparent train gap не доказывают
independent качество или отсутствие overfit. CE LR и hinge SVC имеют разные определения.
Confidence LR является raw probability без калибровки; SVC confidence=null.

Последний Polaris full-train run: `runs/p097polarisart-20261128T130614Z-6f748ae1`.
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
|R7 Category A|3 A02 controls +6 specialists; screening failed|396|
|R7 Urgency|6 classifier fits +3 feature fits отдельно; screening failed|402|
|R7 retrieval|3 nonparametric banks; inner predictions без изменений, gate failed|405|
|R7 U02|15 classifiers +12 feature fits отдельно; predicted-Category context, screening failed|420|
|R7 FINAL|9 classifiers +18 feature fits отдельно; chi2/HGB не улучшил historical fallback, research закрыт|429|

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
метрики разных строк в вымышленного успешного кандидата. Category A9 завершён; нового разрешённого budget нет.

## Ограничения и следующий шаг

Parent monitor F0 следил за launcher вместо worker. Около4MiB не является памятью
обучения. Worker self-reported OS peaks около 521/519 MiB; live RSS enforcement
не подтверждён. Новый Job/PID monitor прошёл synthetic tree/rejection/cleanup
проверки в F2; это не исправляет старые measurements. Исторические записи
не переписываются, завершённые fit не повторяются.

H собран из готовых sealed outputs без нового inference. API handoff подготовлен, live integration
относится к №10. Endava research закрыт с targets_not_met, budget0; открытые evidence
gaps сохраняются, новый cycle автоматически не планируется.
131 номерных ML-решений и 81 ADR сохраняются в истории. AI review не является
human verification или ground truth. Targets, labels, folds, splits и reserve 24 не меняются.

Старые runner/config/tests убраны из обычного дерева, но восстановимы побайтово:
`python -B scripts/project.py archive restore --group experiments`.
Восстановление не разрешает повторное обучение. Snapshot и checksums:
[archive-manifest.json](archive-manifest.json).

<a id="delivery-f1-f3"></a>
## 9.7.F1-F3: execution завершён с ограничениями

На момент F1-F3 было 387 completed fit; текущий счёт402 после Category A9 и Urgency6, reserve24 нетронут. Умут выполнил F1 preparation/verify,
F2 technical и F3 review. Ассистент прочитал sealed JSON evidence и проверил
receipt/report SHA-связи; models, tests и probes повторно не запускал.
Отдельный focused-test log не включён в предоставленный execution transcript.

Bundle `polaris-p09-0.1.0-prep.2`: 36 files, manifest SHA256
`ff1cc57b5a183efa9f9920b3faeafdb73d70fb74c8019600b5667994fc8e64f5`.
Execution `technical-01`: F2=passed, F3=reviewed_with_limitations. Восемь direct
model-specific controls пройдены для обеих pipelines на authored synthetic inputs.
Четыре OpenAPI schemas и десять admission cases прошли offline contract check.
Job monitor проверен на normal tree и четырёх expected rejection/cleanup cases.
Это не historical training enforcement, live API/UI, independent accuracy или freeze.

| Короткое имя | Полный ID | Назначение |
|---|---|---|
|9.F0|9.7.F0|Две готовые Polaris pipelines; завершён|
|9.F1|9.7.F1|Versioned artifact preparation; не freeze|
|9.F2|9.7.F2|Output contract, synthetic monitor и selected-model smoke|
|9.F3|9.7.F3|Selection/evidence review с явными ограничениями|
|9.F4|9.7.F4|Formal freeze выполнен с ограничениями; отдельный внешний receipt|
|9.G1|9.7.G1|Frozen Polaris validation выполнена, без нового fit или tuning|
|9.G2|9.7.G2|Same-ID reload, fresh save/load и реальный error case выполнены|
|9.H|9.7.H|Локальные executed notebook/HTML/ZIP собраны пользователем с зафиксированными ограничениями|

Один CLI: `scripts/project.py bundle`. Одна конфигурация:
`configs/praktikum09-delivery.json`. Новые общие модули:
`src/artifact_bundle.py`, `src/process_monitor.py`; отдельные runners не создаются.
Команд fit/calibration/freeze/validation/final/deploy в этом CLI нет.

### F1: формат и доверие

Формат `polaris-course-bundle/1.0.0`, текущая preparation revision `0.1.0-prep.2`.
Declared supported model runtime: Windows AMD64, CPython 3.15.2, 64 bit, CPU,
один thread; F2 подтвердил technical scope этого runtime, не другие платформы.
Точные версии 17 training dependencies копируются из sealed F0 metadata,
включая joblib 1.6.0, scikit-learn 1.9.1, NumPy 2.5.5, SciPy 1.18.1,
pandas 3.1.1 и косвенный Matplotlib. Автоматической установки/обновления нет.
PyYAML 6.0.4, jsonschema 4.26.0 и их четыре transitive dependencies закреплены
отдельно по existing requirements-lock для F2 contract checks.

F1 не импортирует ML, не десериализует модели и не читает даже train CSV.
Читаются только точные F0 filenames, historical registry JSON и разрешённые
source/contract paths. SHA F0 manifest закреплён в коде независимо от config.
До любого joblib.load проверяется artifact SHA из этого доверенного manifest;
в deserializer передаётся уже проверенный byte buffer, а не повторно открытый файл.
Недоверенный pickle этим безопасным не становится: источник должен быть доверенным.

Две joblib копируются побайтово, без повторного dump. Runtime ZIP содержит только
12 явно разрешённых исходников с прежними F0 SHA и pickle import identities.
Исходники с определениями dataset loaders нужны для import closure; сами loaders
не вызываются. Datasets, .venv, secrets, локальные инструкции и research runners
в пакет не входят. Неизвестные ZIP members, traversal/reparse/hardlink paths,
изменение class ordering или metadata отвергаются. Manifest охватывает все payload
файлы, собственный digest хранится отдельно в preparation receipt.

Локальная структура: `artifacts/praktikum09/bundles/<id>/` с models, contracts,
environment, runtime, metadata, configuration и evidence/f0. Preparation receipts
находятся в `artifacts/praktikum09/receipts/`, F2/F3 execution evidence отдельно
в `artifacts/praktikum09/reviews/<bundle-id>/<execution-id>/`.
F1 bundle не дописывается результатами F2/F3. Любая новая подготовка использует
новый ID; старые/частичные каталоги и failure receipts не удаляются автоматически.
Все эти artifacts остаются локально. Historical authorization из F0 является
только evidence и не разрешает новый fit.

### F2: native scores и process containment

ADR-32 и CR-06 сверяются по сохранённым source fingerprints. В четырёх OpenAPI
проверяются реальные schema: common score_type=raw_class_probability и nullable
confidence. Adapter policy: общий тип описывает непустые confidence поля;
это не утверждение, что SVC выдаёт probability. LR возвращает uncalibrated raw
probability, SVC margin остаётся только в локальном диагностическом evidence.
Priority confidence=null отображается как «Оценка недоступна», не 0% и не ошибка
предсказания. Это unit/contract evidence, не проверка существующего production UI.
OpenAPI и ADR не изменяются, новые номера решений не назначаются.

По умолчанию Windows Job Object с KILL_ON_JOB_CLOSE и без breakaway обеспечивает
containment; PID/creation-time/nonce handshake подтверждает actual worker до GO.
Уже созданный venv child отдельно включается в Job до разрешения нагрузки.
Ошибка assignment не вызывает silent fallback. Явно выбранный `--backend pid-tree`
остаётся best effort: используется PID+creation time, наблюдённые descendants,
sampling и cleanup, без гарантии native containment.

Job Objects: [описание Microsoft](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects),
[AssignProcessToJobObject](https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-assignprocesstojobobject),
[accounting](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_extended_limit_information).
Job peak committed bytes не называются RSS. RSS суммируется для уникальных
собственных PID в одном sample; сумма может повторно учитывать shared pages.
Это sampled enforcement, не гарантия абсолютного физического peak.

F2 проверяет normal tree, wrong nonce, missing handshake, timeout и orphan
на малых synthetic Python processes. Затем два независимых процесса загружают
только два выбранных model fingerprints: один из bundle, другой из original F0.
Оба используют bundled source ZIP, ограниченный environment и cooperative file/
network/fit guard. Это не OS security sandbox. Production SLA и HTTP не проверяются.
Общий лимит model probe: 180 s и 2 GiB sampled tree RSS; синтетические negative
cases имеют отдельный короткий timeout. Никакое реальное обучение не повторяется.
Historical F0 enforcement остаётся unverified. 4 MiB launcher и 521/519 MiB
self-reported worker lifetime peaks сохраняются с исходным scope.

### F3: выбор и evidence matrix

|Priority candidate|Historical OOF Macro F1|Critical recall|Critical precision|TP|FN|FP|
|---|---:|---:|---:|---:|---:|---:|
|Выбранный LinearSVC|0.998409898|0.994642857|1.000000000|557|3|0|
|Historical LR alternative|0.997030613|0.998214286|0.994661922|559|1|3|

LR: `PP-F03-W03-R02-M00-N00`. Это adaptive train OOF, не independent acceptance.
SVC сохраняется. По одним critical errors cost_SVC=3*C_FN,
cost_LR=C_FN+3*C_FP: при C_FP>0 LR дешевле, если C_FN/C_FP>1.5.
Стоимость не назначается задним числом; сравнение не включает остальные ошибки
и не переносится автоматически на реальные tickets. Macro-first rationale
не означает доминирование SVC по всем осям. Новый LR full-train fit не разрешён.

F3 связывает каждый direct control с двумя model SHA и конкретным F2 execution:
batch/single parity, input order invariance, independent process loading,
deterministic inference, offline loading, corruption rejection и original/bundled
prediction parity и fresh in-memory save/load parity. Perturbations имеют только synthetic label-change observations,
без ground truth, accuracy или independent generalization claim. Historical OOF
и Endava D02D не становятся evidence финальных full-train Polaris objects.

F0 содержит настоящий before-dump/after-load snapshot ровно одного synthetic input
для обеих моделей. F2 сравнивает исходный и bundled artifacts; это другой вид parity.
F2 дополнительно получает новые before-save predictions, делает dump в память и
сравнивает predictions после load. Сохраняются отдельные serialized/prediction SHA;
исходные F0 artifacts не меняются. Это не historical pre-save evidence и не formal
slide19 validation check. Два workers загружают суммарно восемь objects: четыре из
trusted artifacts и четыре из свежей in-memory serialization. Исторический pre-save
output для validation не реконструируется. Точные labels/classes и abs score tolerance
1e-12 сохраняются; tolerance не расширяется по результатам проверки.

F3 результат: reviewed_with_limitations, не freeze/acceptance. Polaris artifact
freeze=not_authorized оценивается отдельно от overall dual-profile acceptance.
Endava R6 research cycle завершён, acceptance_not_met. В R7 Category A9 и Urgency6+3
завершены, оба screening gates не пройдены; все разрешённые budgets исчерпаны.
Nested verification=not_run, reserve24, waiver/defer=pending;
неиспользованный nested budget не является успешной проверкой. Цели 0.72/0.80 прежние.

<a id="delivery-freeze-readiness"></a>
### 9.7.F4: formal freeze выполнен с ограничениями

29.11.2026 статически сопоставлены bundle manifest/metadata, 12 sealed F2 JSON
files, F3 review/receipt и fingerprints трёх текущих delivery sources. Цепочка
совпадает. Model bytes не открывались; F1/F2 execution и inference не повторялись.

Зафиксирован только Polaris bundle `polaris-p09-0.1.0-prep.2`,
manifest `ff1cc57b5a183efa9f9920b3faeafdb73d70fb74c8019600b5667994fc8e64f5`,
F2 `technical-01`, F3 `reviewed_with_limitations`. Восемь direct controls обеих
моделей пройдены в synthetic scope. Историческая policy387 внутри artifacts
сохраняется; текущий project accounting402 не переписывает её.

| Вопрос перед F4 | Что фиксируется |
|---|---|
|Selected models|Department LR и Priority SVC, прежние model SHA/classes; без нового LR fit или calibration|
|Output|LR raw probability; SVC margin, priority confidence=null; live API/UI отдельно открыты|
|Nested|not_run, reserve24; run/defer/waiver требует явного решения, не обозначается completed|
|Historical resources|F0 training enforcement unverified; новые monitor tests не исправляют старый peak|
|Acceptance scope|artifact scope Polaris, project scope dual-profile; Endava/overall acceptance_not_met|
|Следующие lifecycle stages|F4 не открывает G1 validation, G2 formal reload, final или deployment|

При отдельном разрешении F4 receipt следует хранить вне подготовленного bundle,
ссылаться на точный manifest и F2/F3 hashes и записывать принятые ограничения.
Не менять state/version/model bytes уже prepared artifacts и не дописывать
ретроспективную validation evidence. Отдельный receipt/authorization создан
пользователем после явного console approval; исходный state=prepared не меняется.

F4 implementation подготовлен в существующем CLI: `research submission-freeze`
и `submission-freeze-verify`. Новых runner/config файлов нет; pinned F1-F3 sources
и подготовленный bundle не менялись. Пользователь выполнил девять synthetic
contracts: OK за1.002s. Начало freeze требует отдельного user-console grant с
точными bundle/F2/F3 и source fingerprints и фразой `FREEZE_POLARIS_ONLY`.
Пользователь ввёл эту фразу после тестов; это отдельное разрешение только F4.

Freeze проверяет все36 bundle payload bytes без deserialization, связывает sealed
F2/F3 и current402 accounting и пишет внешний receipt. Nested получает явный
defer для закрытия №9, остаётся not_run с reserve24. Validation/inference/final,
new fits/calibration и deployment закрыты. Historical policy387 не переписывается.
Повторный запуск того же execution и автоматический retry запрещены; failure/start
records сохраняются. Verify читает только freeze/grant, metadata и source snapshots,
без повторного model/dataset read. Execution `p09-f4-20261129T141005-e6d54267`
завершён и verified, status=frozen_with_recorded_limitations. Freeze SHA-256:
`ec33f2eb33e51da6457fc788a293a273bb57ce65d14a87c7487856691e890bbb`.
Grant, receipt и freeze report согласованы. New fits0, objects loaded0, current402;
validation_authorized=false, final/deployment закрыты. G1/G2 требуют другого grant.

<a id="p09-validation"></a>
### G1/G2: frozen validation и reload выполнены

В существующий CLI добавлены `research submission-validate` и
`submission-validate-verify`. Пользователь выполнил18 tests: OK за2.008s,
ввёл VALIDATE_FROZEN_POLARIS_ONLY и завершил run/verify без нового fit.
Отдельный user-console grant с фразой `VALIDATE_FROZEN_POLARIS_ONLY` связывает
F4 ec33f2eb, current source SHA и ровно прежний Polaris validation CSV, 4000 строк.
Train, Endava validation, final, новый fit/calibration, tuning и model selection закрыты.
Ассистент эти данные не читает и команды не запускает.

Execution `p09-g12-20261129T143120-9e7792ad`, manifest SHA-256:
`77bd72be45c76d2e4c1f8d29801c5c7e333eaf55b71b006120b7ee67ab6b967e`.
Grant, manifest, G1/G2 receipts и aggregate reports согласованы. Ассистент прочитал
только metadata, не original validation CSV, predictions CSV или private case text.

| Frozen selected model, n=4000 | Macro F1 | Weighted F1 | Accuracy | Ошибок |
|---|---:|---:|---:|---:|
|Department LR|0.997229898|0.998998980|0.999|4|
|Priority SVC|0.998943387|0.999000498|0.999|4|

Critical support214: TP214, FN0, FP0, recall/precision1.0. В priority две high
и две low записи названы medium; в department три kb_autoresolve и одна retention
названы engineering. Polaris development targets выполнены. Это development
validation после freeze, не independent final evaluation или Endava acceptance.

LR natural CE train0.017281 -> validation0.023398, weighted CE0.011897 ->0.035704.
SVC weighted squared-hinge0.003101 ->0.049168. Между разными loss definitions
сравнение не проводится; разрыв train/validation есть, epoch curve отсутствует,
overfitting_absence_proven=false. Original reload2/2, fresh save/load2/2;
настоящий noncritical priority error case существует и остаётся локально.

Один monitored Job worker импортирует bundled runtime sources. Перед каждым
original joblib load проверяется trusted model SHA. Fit APIs и внешние dataset
loaders блокируются. Исходный validation CSV читается один раз; только subject/text
попадают в признаки. G1 записывает все predictions по ID, два отчёта метрик и
natural/weighted CE LR либо squared-hinge SVC без L2. Training weights берутся
из frozen metadata; сопоставление с F0 train diagnostics не является epoch curve.

G2 повторно загружает оба original artifacts и сравнивает прогноз первой validation
записи с сохранённым G1 CSV, затем отдельно делает fresh in-memory save/load.
Всего6 top-level pipeline loads, fits0. Historical pre-save validation evidence
не создаётся. Отдельные G1/G2 reports/receipts сохраняют lifecycle границы.
Первый critical FN, затем false alarm/priority/department mismatch становится
локальным error case с последствием для очереди; cause остаётся unverified.
При нуле ошибок это прямо фиксируется, пример не придумывается. Peer review не подтверждён.

Parent и verify воспроизводят метрики из saved predictions, проверяют4000 ID,
native class ordering, SVC confidence=null, error-case linkage и source/output
hashes. Verify не читает original validation CSV или model bytes и не вызывает
inference. Claim и частичные outputs не удаляются, автоматического retry нет.
F4 и его historical source snapshots сохраняются. Current402/reserve24,
Endava/overall acceptance_not_met, closed final/deployment не меняются.

<a id="p09-submission"></a>
### 9.7.H: локальный пакет №9 собран с ограничениями

Новых R7 fits для текущего закрытия не планируется. Endava и overall dual-profile
acceptance остаются acceptance_not_met; цели и evidence scope не сокращаются.
Обновлён существующий [notebook](../notebooks/09_7_optimization.ipynb): пять
baseline строк, balanced hypothesis, новые selected validation results, scopes,
same-ID reload, private error-case вывод и API handoff.
Первый metadata draft: пользователь исполнил5/5 code cells, errors0, HTML создан.
В этой revision code cells читали только точные pinned JSON;
исторический неисполненный шаблон сохранён в markdown и не запускается через Run All.

Execution `metadata-20261129-135706`: marker `P09_SUBMISSION_DRAFT_METADATA_OK_NO_FIT`.
Source cells совпадали с repository notebook на момент execution, counts1-5 без пропусков.
Executed notebook SHA-256: `7be424e933c7f166521d2a3e8dd22694da47ad0087377ff6b660b1790d900b5f`.
HTML SHA-256: `7f24c5d1153e125eaf902f2e40c4bc5a93b255dbe848da67b4d6f5c64fd2ff1e`.
Оба output остаются локально; kernels/ML ассистентом не запускались. Kernel warnings
не остановили execution. Это metadata replay, не G1 evaluation или G2 reload.
После F4/G1/G2 source обновлён готовыми sealed outputs. Пользователь исполнил
финальную revision и собрал пакет; прежняя executed copy не изменялась.

Execution H `h-20261129T150354-352382dc`: исполнены все 6 ячеек, созданы HTML и ZIP.
Marker `P09_H_SUBMISSION_ZIP_READY_NO_NEW_INFERENCE`. ZIP:
`Polaris_Praktikum09_h-20261129T150354-352382dc.zip`, 68 файлов, 5 510 897 байт.
SHA-256 из консоли пользователя:
`c59d159eb81b810dd9226ba002c334908b1cd8acc8f37a050ae1c833b29ce3c9`.
Список файлов ZIP и его submission.json совпадают с локальной записью сборки.
При этой проверке model bytes, private outputs и original CSV не открывались,
повторного inference/тестов нет. Проверены структура и metadata;
независимый пересчёт всех payload hashes не выполнялся.

В пакете неизменённый bundle с 36 payload files, исходный и исполненный notebook,
HTML, пять historical baseline строк, G1/G2 reports, saved predictions и private error case.
Submission metadata явно указывает расположение models, notebook, table и case.
Копии private outputs/models остаются локальными; исходный notebook без outputs
и public docs не содержат raw record IDs/text. ZIP/source не публиковались автоматически.

Проверен оригинал «Практикум № 9. Первый ML-прототип диспетчера», 21 слайд,
SHA-256 `d1f8528ff2b72af4f3b7ca88f30b3cedf3bed9379220f56ffc57b00bf162d15f`.
Номера ниже соответствуют порядку слайдов в файле, а не внутренним подписям.

| Слайды | Требование | Состояние |
|---|---|---|
|4-14|Прежние ID/splits, freq/text и метрики|Historical baseline сохранён; selected frozen evaluation выполнена отдельно|
|15|Одна настоящая ошибка и последствие для очереди|G2 case сохранён; ID/текст выводятся только в local executed notebook, cause unverified|
|16|Гипотеза class_weight=balanced|Historical FN4 ->0, FP0 ->0, Macro0.993122 ->0.996436; пятая строка готова|
|17|Объяснение выбора двух моделей|LR/SVC rationale готов; adaptive OOF отделён от baseline validation|
|18|Две pipelines, metadata, версии и вход|F1 bundle и отдельный F4 freeze receipt готовы|
|19|Reload на том же validation ID, сохранённый прогноз|G2 original reload2/2 и fresh save/load2/2 выполнены; independent peer check не подтверждён|
|20|Исполненный notebook, пять строк, error case и API handoff|Все 6 ячеек H исполнены, HTML и ZIP собраны; live API относится к №10, peer verification не подтверждён|

Robustness matrix F3 остаётся дополнительным evidence выбранных моделей;
обязательная гипотеза слайда16 относится к class weighting.
Пользователь исполнил H notebook из сохранённых reports/outputs
и собрал локальный ZIP с неизменным bundle, metadata, saved predictions, пятью
historical baseline строками и error case. Source notebook остаётся без outputs,
private case/IDs и model bytes в Git не добавляются. Повторного original CSV read,
model inference, fit, freeze или tuning при экспорте нет. Пакет сохраняет структуру
точных metadata paths, поэтому notebook может повторно показать результаты offline.
Final test остаётся закрытым до №13; nested not_run не становится completed.

### Самостоятельный запуск

**Подготовка source к публикации, 29.11.2026.** Архивные ADR/source читаются по
каноническим repository paths и SHA из `docs/archive-manifest.json`, без привязки
к личному каталогу. При отсутствии файла используется локальный Git blob; fetch,
импорт и восстановление не выполняются. Неверный SHA или неизвестный файл останавливает чтение.
Явная команда `archive restore` по-прежнему проверяет все выбранные bytes до записи.

Сохранённые source snapshots, bundle, freeze receipts и H ZIP не менялись.
Для старой F1 configuration разрешён только известный SHA и замена пути ADR-32;
другие различия отвергаются. Measurement kernels и F4/G1/G2 functions не менялись.
Это housekeeping, не новое ML evidence. Подготовлены 44 bundle/source, 13 monitor
и 248 recovery tests. Revision проверена статически; пользователь сообщил OK
для всех трёх focused modules. Повторный запуск ассистентом не выполнялся.
Completed classifier fits 402, nested reserve 24, Endava/overall acceptance_not_met.
Для этой правки нужны только три focused test modules; повтор F1-H не требуется.

Указанный выше execution уже выполнен; повторять prepare/technical с этими ID
не нужно. Следующие команды описывают процедуру для отдельно согласованной новой
preparation revision, а не разрешают повторное обучение или formal freeze.

Сначала только focused tests: `python -B -m unittest discover -s tests -p "test_artifact_bundle.py" -v`,
затем аналогично `test_process_monitor.py`. Это synthetic fixtures/processes, без
реальных F0 model loads. Не запускать общий discovery по всему историческому suite.

После успешных tests: `python -B scripts/project.py bundle preflight`, затем
`prepare --id <id>`, `verify --id <id>`, `technical --id <id> --execution <fresh-id>`,
`review --id <id> --execution <same-id>`. Для каждого action используется prefix
`python -B scripts/project.py bundle`. Exit code проверяется после каждой команды.
При ошибке остановиться, сохранить failure и передать вывод; никаких automatic
retry, удаления claims, увеличения лимитов или нового fit.

Markers: P09_F1_PREFLIGHT_OK_NO_FIT, P09_F1_PREPARED_NO_FIT,
P09_F1_VERIFY_OK_NO_FIT, P09_F2_TECHNICAL_OK_NO_FIT,
P09_F3_REVIEWED_WITH_LIMITATIONS_NO_FIT. Они появятся только при реальном запуске.

<a id="endava-r7"></a>
## 9.7.R7: Endava Recovery Research

Отдельная линия от Polaris F1-F3. Умут выполнил preflight, reconcile, investigate
и sealed-output verify для `endava-r7-evidence-v1`. Новые fit/feature fit/calibration/encoder
forwards запрещены; 387 completed fit и nested reserve24 неизменны.

| Этап | Что подготовлено | Чего это не подтверждает |
|---|---|---|
|R7.0|215 pinned inputs, 29 manifests, registry и failed B record; 100 candidate/report views|Полная проверка всех fit receipts и row/group ancestry ещё открыта|
|R7.1|33 995 train rows, 32 443 groups; support, native contingency и text diagnostics подготовлены|Native codebook, chronology полей, accuracy и learnability ceiling не установлены|
|R7.2-R7.4|Category A9 выполнен, screening gate не пройден|Остальные specialist/stacking/Urgency бюджеты не одобрены|
|R7.5|not_run|24 inner fit не использованы; outer refits считаются отдельно|
|R7.6|Закрыто до targets и необходимых проверок|Artifact freeze и overall acceptance не разрешены|

R7.0 читает только явный JSON/source allowlist из
`configs/praktikum09-endava-recovery.json`. Models, predictions, embeddings и CSV
не загружаются. Historical registry содержит 78 Endava candidate entries, не 78 fit.
Начальная accounting reconciliation: 307 Endava и 80 Polaris fit, по registry и
sealed aggregate reports. Полный receipt reconciliation остаётся открытым.
Alias entries сохраняются; C02 partial_fit epochs не становятся отдельными fit.

R7.1 отдельно читает ровно frozen train и frozen folds после SHA256 проверки.
Исходные labels/groups/order/folds сохраняются. Девять unsupported Category rows
не исключаются из Urgency/context audit. Output содержит только aggregate counts,
без row IDs/text. Новая нормализация для text diagnostics явно отличается от
historical normalizer; её цифры не подменяют D02 results. Pattern absence не
доказывает отсутствие leakage. Category/Urgency mutual information описывает train,
но не измеряет выигрыш predicted Category и имеет rare-cell bias.

Native label meanings и workflow availability остаются not_verified. AI review
не human verification: sealed D02C имеет prepared_for_AI_review_not_yet_reviewed.
Поздние chat observations требуют отдельной provenance reconciliation. Нет ручного CSV.

Historical global OOF нельзя прямо использовать для stacking fit: upstream model
для meta-training row мог видеть текущий outer evaluation fold. Нужен cross-fit
полного upstream pipeline внутри каждого outer train, включая supervised encoder
и checkpoint selection. Настоящая Category не runtime input. Research cross-fit
budget отделён от reserve24. Прототипы, kNN serving и fusion thresholds тоже требуют
нового решения, даже без gradient optimizer.

Сначала пользователь выполняет synthetic `test_recovery_research.py`. Затем prefix
`python -B scripts/project.py research`: `preflight`, `reconcile --id <id>`,
`investigate --id <same-id>`, `verify --id <same-id>`. Два write-once stage outputs
и отдельные receipts находятся в `artifacts/praktikum09/endava-r7/<id>/`.
Verify проверяет sealed outputs, не перечитывает train и не загружает models.
Изменённые source/config между stages отклоняются. При ошибке остановиться;
completed research stage не перезаписывать. Код не назначает OPT/ADR или budget.

Markers: R7_PREFLIGHT_OK_NO_FIT, R7_0_EVIDENCE_PREPARED_WITH_GAPS_NO_FIT,
R7_1_TRAIN_DIAGNOSTICS_PREPARED_WITH_GAPS_NO_FIT, R7_EVIDENCE_VERIFY_OK_NO_FIT.
Status with_gaps не означает завершённую research verification. Endava и overall
dual-profile acceptance_not_met; targets0.72/0.80, validation/final закрыты.

### Выводы execution v1

Reconciliation manifest SHA256:
`92bdc81b5fd31791c19fc4a064865953c5d4c670dc4e1c5fe0a84026fa5eb13b`.
Investigation manifest SHA256:
`c6e90ffc969e24c8d28594379345d00149d12813fe4ffe5470691bbc5624aedc`.
Existing stage outputs/receipts не переписываются и не требуют повторного запуска.

Class1: 51 rows/48 groups; Class3: 97/97; Class12: 32/27. Одним oversampling
новые независимые примеры не появляются. Row rarity сама по себе не объясняет
разницу исторического качества Class12 и Class1/3.

На true-type0 train Category/Urgency plug-in MI=0.055690 bit при H(U)=1.402612 bit
и H(U|Category)=1.346922 bit. Это ограниченный descriptive context signal, не
измеренный выигрыш predicted Category и не оценка achievable F1. U0 распределён
в основном внутри крупных Category: 796 из 1171 в Class4 и 261 в Class6.
Гипотеза context требует анализа внутри этих классов; rare Class1/3 не содержат
U0 в текущем oracle train scope. Нули не превращаются в runtime запреты.

При casefold/whitespace normalization body/joined exact repeats не найдены.
Subject: 2405 repeated buckets/13 842 rows; 584 buckets имеют разные Category,
748 разные Urgency. Это ограничение subject-only evidence, не доказательство
ошибочных labels: body у таких записей различается. Subject входит в body у 5312
rows; 636 subjects пустые. U0/U1/U2 body length medians 201/203/198 chars:
длина сама по себе не показывает сильного разделения. Workflow regex flags
остаются эвристикой без подтверждённой prediction-time chronology.

Следующий research scope после v1: receipt/ancestry и matched confuser review.
Результат E1 записан ниже. Weighted scores остаются экспертным предложением,
не результатами экспериментов. Новый budget не назначен.

### R7.1.E1: execution завершён с ограничениями (29.11.2026)

Это продолжение R7.0/R7.1 без нового fit. Единственный CLI остаётся
`scripts/project.py research`; существующие configs, parent v1 reports/receipts,
Polaris bundle и F1-F3 implementation bytes не меняются. Новая revision только
`src/recovery_research.py` записывается отдельно от parent source fingerprint.

E1 сопоставил 307 Endava fits: 234 historical CV, 7 R5 full-train benchmark
из fit run (не runtime benchmark run) и 66 последующих fits. Для legacy CV и
asymmetric доступны 252 fold aggregates без отдельных fit receipts. Они не
превращаются в новые receipts. R65 HARD/SOFT используют шесть общих node fits;
epochs C02/C03/D01 не становятся новыми fits. Selected MLP payloads проверяются
по receipt/manifest SHA без deserialization. Runtime resume не выполняется.

E0 S02-J02: ordered IDs, SHA и FP32 NPY layout. D01 по каждому fold: scope IDs,
disjoint groups, C02/C03 sparse-feature reuse, checkpoint/cache SHA и layout.
Матрица D01 имеет порядок train_ids+inner_ids, закреплённый historical extraction
source. Чтение/hash binary bytes не создаёт model objects. Другие cache families
этим этапом полностью не переаттестуются. Ни один encoder не запускается.
Inner checkpoint selection использовал inner labels, поэтому inner screening
остаётся adaptive. Header/hash checks не являются runtime model restoration.

Confuser review использует только сохранённые predictions: outer A02, H01,
BR1 hybrid и C01; отдельно inner C03/D01 для каждого fold. Проверяются native
IDs/folds, recorded class ordering, probability semantics, persisted confusion
matrices и Macro F1. Анализируются пары Class1/4 и Class3/5, а также контрольный
Class12. Inner occurrences не объединяются в independent OOF. Oracle correctness
complementarity не становится serving fusion, learned threshold или новой accuracy.
Fold column сама по себе не доказывает всю upstream training ancestry.

Команды пользователя: focused `test_recovery_research.py`, затем `research
lineage-preflight --parent endava-r7-evidence-v1`, `research lineage --parent
endava-r7-evidence-v1 --id endava-r7-lineage-v1` и `research lineage-verify --id
endava-r7-lineage-v1`. Все команды имеют prefix `python -B scripts/project.py`.
Preflight проверяет parent seals/metadata; binary/prediction checks выполняются
отдельно в lineage. Большие cache/checkpoint bytes хешируются streaming, без
numpy/joblib/torch imports. Новых зависимостей нет.

Отдельные write-once report/manifest/receipt и attempt/failure evidence находятся
в `artifacts/praktikum09/endava-r7/<new-id>/`. При ошибке остановиться; не удалять
claims/attempt и не повторять completed stages. Verify проверяет также parent
receipt linkage, не перечитывает dataset/model/cache bytes. Markers:
R7_LINEAGE_PREFLIGHT_OK_NO_FIT, R7_LINEAGE_REVIEW_PREPARED_WITH_GAPS_NO_FIT,
R7_LINEAGE_VERIFY_OK_NO_FIT. Все три получены. Targets0.72/0.80, reserve24,
acceptance_not_met и запреты freeze/validation/final/deployment сохраняются.

Execution `endava-r7-lineage-v1`: lineage_reviewed_with_limitations, sealed verify
прошёл. Manifest SHA256:
`d8ec2bbd30f742f65ab415fb93311035b0ae6b638339351b0b22cf49e2fd2a66`.
В предоставленном transcript: 50 focused tests, OK. Пользователь проверил bytes
20 binary files без deserialization; ассистент проверил только JSON/receipt links
и source fingerprints. Parent v1, Polaris F1-F3 и historical artifacts сохранены.
Повторять completed execution не нужно. Полные индивидуальные fit receipts для
252 legacy records не появились; historical memory enforcement остаётся unverified.

| A02 native class | Support | TP | FP | FN | Главные FN destinations | Главные FP origins |
|---|---:|---:|---:|---:|---|---|
|1|51|7|32|44|Class4:37, Class6:6, Class3:1|Class4:31, Class6:1|
|3|97|28|49|69|Class5:40, Class4:23, Class6:4, Class9:2|Class5:23, Class4:18; другие:8|

Для Class1 H01 не исправляет ни одной ошибки A02; BR1 hybrid и C01 исправляют
по одной, но эти два counts нельзя складывать без проверки пересечения IDs.
Для Class3 H01 исправляет четыре ошибки A02 и теряет четыре его правильных
ответа; BR1 даёт 7/7, C01 даёт 0/8. Все четыре модели правильно определяют те же
23 из 32 Class12, а те же девять остаются ошибками. Это ограничивает поддержку
fusion, которая только выбирает один из готовых hard labels; не доказывает
невозможность нового specialist или иной score-based architecture.

В inner scope D01 Class1 TP=0/7,0/7,0/5; C03 TP=1/7,1/7,0/5. Inner Macro F1 C03
0.657552/0.606605/0.607118, D01 0.617784/0.584038/0.605158. Это 13 568 occurrences
на 12 210 distinct rows, не pooled independent OOF. Uncalibrated probability gaps
разных моделей нельзя трактовать как общую confidence scale или меру overfit.

Следующая гипотеза для отдельного R7.2 design: Class1 против Class4 и Class3
против confusers Class4+Class5 с сохранением general model и контролем FP.
Class3/5-only не покрывает большую часть оставшихся FN, которые уходят в Class4.
Это предложение, а не approved architecture/budget или measured expected gain.
Native semantics/field chronology и необходимое cross-fitting всё ещё открыты.

<a id="r7-specialists-design"></a>
### R7.2: проект local specialists, без разрешения на fit

29.11.2026 пользователь выполнил 66 focused tests: OK за 0.433s. Proposal
`endava-r7-specialists-design-v1` подготовлен, sealed verify пройден; status
`proposal_prepared_not_authorized`. Candidate `R7-S01-LOCAL-RESCUE` остаётся
предложением: allocated/approved fits=0, training_ready=false. Training runner/approve
command не добавлены. Polaris F1-F3, R7 v1/E1 outputs и исходный recovery config сохранены.
Проверка касается sealed proposal и parent links, не совместимости загруженных
features или качества experts. Следующий технический шаг: zero-fit compatibility
preflight C02 feature pipeline до отдельного решения о девяти classifier fits этапа A.

| Компонент | Обучающая задача | Runtime gate |
|---|---|---|
|General|A02, прежние десять native классов|Все subject/body inputs|
|S1_14|Native1 positive, Native4 negative|Только general predicted4|
|S3_345|Native3 positive, Native4+5 negative|Только general predicted4/5|

Binary targets создаются sidecar-вектором, без изменения native labels/CSV.
Features: прежние R4-EC04/R2-EC01 sparse и frozen E0 S02-J02, multiplier1/N00.
Inner feature pipeline переиспользуется ровно из C02 с проверенными E1 scope SHA;
при несовместимости остановка, не автоматический refit. Supervised D01 cache не
используется: его checkpoint selection уже обращался к inner labels.

LR для general control и experts: C=3, lbfgs, max_iter500, random_state42,
class_weight=None. W03 считается только на полном текущем training scope;
A02 factors1/3=4 применяются и нормализуются там же. Expert получает подмножество
этих абсолютных sample weights без local renormalization, balanced class_weight
или oversampling. Изменение cohort и binary objective не является чистым тестом
одного архитектурного параметра. Одинаковый C не гарантирует одинаковую effective
regularization: масштаб sample weights влияет на objective
([scikit-learn](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression)).

Primary policy P3 использует оба experts. У каждого фиксирован strict threshold
raw_score>0.5; threshold search отсутствует. Если оба срабатывают для general4,
сохраняется4, без сравнения некалиброванных scores разных heads. General1/3 и
остальные predictions сохраняются. Это one-way rescue: исходные FP1=32 и FP3=49
не удаляются. P0/general, P1/S1 и P2/S3 служат диагностическими ablations тех же
heads; лучший ablation автоматически не выбирается. Изменение primary policy
потребует отдельного решения до outer evaluation. Global fused confidence=null;
raw expert scores не становятся общей class probability. Live OpenAPI/ADR не меняются.

| Предлагаемый этап | Новые classifier fits | Новые feature fits | Разрешено сейчас |
|---|---:|---:|---|
|A: inner screening|3 matched A02 controls + 6 experts = 9|0; reuse трёх C02 objects|Нет|
|B: outer evaluation после A|6 experts; general outer refits=0|3 outer-train feature fits|Нет, отдельное решение|
|A+B при отдельных разрешениях|15|3|Не выделено|

C02 LR является R4/W03 control, а не A02/factors4. Поэтому три новых inner A02
controls имеют другой objective, не повторяют completed C02 fits. Старые outer
A02 scores нельзя применять к inner holdout: upstream general видел эти rows.
В B можно переиспользовать существующие A02 outer predictions только для
исследовательского сравнения, не как готовую serving pipeline или independent test.
Новые encoder/calibration fits и forwards=0. Reserve24 не используется; nested
outer refits и будущие full-train artifacts R7.6 считаются отдельно.

Предлагаемый gate A: mean Macro delta>0 и положительный delta минимум в 2/3 folds;
TP gain каждого rare класса минимум в 2/3 folds; mean rare F1 не снижается;
F1 классов4/5/12 не снижается в каждом fold. Это screening rule, не новый acceptance
target и не статистическое доказательство. Все FP/FN, precision/FPR, origins новых
FP, promotions/conflicts и unique group coverage показываются отдельно. Business
FP/FN costs не назначены, operational acceptance не оценивается.

Обязательны train/inner natural и weighted CE без L2: multiclass для A02, binary
для каждого expert на его cohort. Eval weights берутся из training frequencies;
знаменатель sum(weights) фиксируется. Loss разных задач/cohorts напрямую не
сравнивается. У fused label нет probability vector, поэтому fused CE=null.
Показываются final CE gap, n_iter и convergence warnings; per-epoch curves у этого
пакета нет. Отсутствие overfit не объявляется. Warning не разрешает автоматически
повторять fit или увеличивать max_iter.

Gate-only оптимистические bounds из E1: Class1 максимум44/51 TP, Class3 максимум91/97
при идеальных experts и отсутствии конфликтов. Это не измеренный recall новых
моделей, не ожидаемый gain и не learnability ceiling. Вредные promotions на других
native классах учитываются в полном десятиклассовом confusion matrix. Category
target0.72 сохраняется; Urgency и overall dual-profile acceptance этим не закрываются.

CLI proposal-only: `research specialists-plan --parent endava-r7-lineage-v1 --id
endava-r7-specialists-design-v1`, затем `research specialists-plan-verify --id
endava-r7-specialists-design-v1` с прежним prefix `python -B scripts/project.py`.
Читаются только sealed JSON/source metadata; train/model/cache bytes не нужны.
Write-once report/manifest/receipt находятся в новом `<id>/specialists-design/`.
Proposal SHA закрепляет конфигурацию и стоимость, но не даёт разрешение на fit.

Source snapshots хранятся локально в `artifacts/praktikum09/source-snapshots/`.
R7 v1 и E1 source bytes восстановлены по точным sealed fingerprints 29.11.2026;
это не заявляется snapshot, записанным во время старого execution. Новая design
revision/config/CLI копируются при подготовке proposal и проверяются verify.
Публичных md/runner на каждый шаг не создаётся. Freeze/validation/final/deployment
и новый experimental budget по-прежнему не разрешены.

#### Проверка совместимости C02 features

29.11.2026 пользователь выполнил 84 synthetic tests: OK за 1.427s, затем
`endava-r7-features-v1` и sealed verify. Status=features_compatible_training_not_authorized.
Все шесть train/inner matrices совпали с historical hashes; feature objects loaded3,
classifier objects loaded0, feature transforms6. New classifier/feature fits=0.
Каждый fold проверяется отдельным CPU worker с Job Object, PID handshake,
timeout180s и sampled process-tree RSS stop2GiB. Это не hard physical memory cap.
Runtime ограничен исходным Windows x64 CPython3.15.2 и записанными C02 dependencies.
Код imports берётся из явного source allowlist; optimization/text сверяются с C02
pins, остальные support sources сохраняются как текущие, без исторической атрибуции.

До joblib.load проверяются historical manifest и feature SHA. Загружаются только
три feature objects, без classifier/encoder. Fit/fit_transform/partial_fit блокируются;
cooperative I/O guard закрывает network и доступ вне allowlist, но не заменяет OS sandbox.
Сравниваются полные train/inner CSR matrices с historical shape/dtype/byte hashes,
на frozen E0 cache без encoder forwards. Отдельно проверяются W03, A02 absolute
weights и expert cohort/group support. Новые predictions и accuracy не создаются.
Policy model_objects_loaded=0 относится к classifier/encoder; feature_objects_loaded=3
показывается отдельно и не скрывается как отсутствие десериализации.

Команды: `research specialists-features --parent endava-r7-specialists-design-v1
--id endava-r7-features-v1`, затем `research specialists-features-verify --id
endava-r7-features-v1` с тем же CLI prefix. Verify читает только sealed metadata и
source snapshots, не повторяет transforms или joblib.load. Report, receipt и failure
record пишутся в новый execution; существующий ID не переиспользуется автоматически.
Во всех трёх workers Job monitor/cleanup прошли. Sampled tree RSS максимум около
870MiB относится только к этому feature probe, не к training или historical F0.
Class1 train/inner support: 27/7, 28/7, 28/5; Class3: 51/14, 52/12, 52/13.
Малый inner support требует показывать TP/FP/FN и fold variation, не только средний F1.
Совместимость features не подтверждает specialist quality или отсутствие overfit.
Training_ready=false, allocated fits=0. Phase A9,
nested reserve24, закрытые validation/final и Polaris F1-F3 остаются без изменений.

#### R7.2.A: пакет измерений, без training dispatcher

Подготовлен `specialists-phase-a-prepare`: sealed список девяти jobs, параметры,
feature/matrix SHA, cohort sizes и правила оценки. Пользователь выполнил 108 tests:
OK за 1.758s; `endava-r7-phase-a-package-v1` подготовлен и sealed verify пройден.
Его scope остаётся measurement package без разрешения на execution. Реальный
dispatcher подключён отдельным runtime шагом ниже. Новый budget не выделен.

Measurement kernels считают natural и weighted CE без L2, со знаменателями N и
sum(weights). Train/inner gap сравнивается только внутри одного task/cohort key;
evaluation weights происходят из полного inner-train W03+A02, без local
renormalization. Per-epoch curves не создаются, отсутствие overfit не утверждается.
Fusion оценивается на всех inner rows, включая native классы вне expert cohort:
иначе FP из Class6 и других классов останутся скрыты. Сохраняются original class
order для argmax ties и десять классов в Macro denominator. Fused confidence/CE=null.
Primary P3 и screening gate не меняются. Mean rare F1 означает равное среднее
по двум rare классам и трём folds; per-class deltas также показываются.

Source SHA закрепляет 12 measurement kernels. Будущий worker может быть добавлен
без подмены правил измерения; изменение kernels требует пересмотра пакета.
CLI: `research specialists-phase-a-prepare --parent endava-r7-features-v1 --id
endava-r7-phase-a-package-v1`, затем `research specialists-phase-a-verify --id
endava-r7-phase-a-package-v1`. Только sealed metadata/source; datasets и модели не читаются.

В том же пакете R7.3 Urgency остаётся отдельным proposal. Из 41 historical view
best Macro reference R4-EU04: 0.559321, U0 recall0.563621, precision0.389151.
Highest recall reference R6-A06: 0.789923 при Macro0.525148 и precision0.297619.
Missing AP/E2E не восстанавливаются вымышленными значениями. Предлагается отдельно
сравнить subject/body structural context с matched R4-EU04 inner control:
3 controls + 3 candidates, 3 own feature fits, approved/allocated=0. Это не часть A9.
Context flags являются heuristics; native semantics и field chronology не подтверждены.
Category C02 feature objects не используются для новых Urgency splits. Predicted
Category/chains требуют полного outer-local cross-fitting; global historical OOF
и true Category не допускаются как runtime context. Девять Category-excluded rows
сохраняются в Urgency. Completed R65 hierarchy не повторяется без новой гипотезы.
Цели0.72/0.80, reserve24, Polaris F1-F3 и dual-profile acceptance scope сохранены.

#### R7.2.A runtime: выполнение только после отдельного разрешения

В существующем module/CLI подключён per-job worker. Пользователь выполнил127 tests:
OK за 2.813s; `endava-r7-phase-a-runtime-v1` и sealed runtime verify пройдены.
Static metadata review подтвердил manifest/receipt и пять current source pins.
Сам technical preflight не создаёт authorization или execution claim. Команда
`research specialists-phase-a-preflight --parent endava-r7-phase-a-package-v1
--id endava-r7-phase-a-runtime-v1`, затем `specialists-phase-a-runtime-verify`
с тем же id читают metadata/source и versions, без datasets/model/cache bytes.
Technical readiness не разрешает обучение; authorization file не создаётся.

Training entry требует отдельный pinned authorization с точными runtime/run/job IDs,
budget9, base387 и reserve24. Он не открывает Urgency, B, calibration, nested,
freeze, validation, final или deployment. 29.11.2026 получено разрешение только на
Category A9, создан отдельный grant для `p097r7a-20261129-category-a-v1`.
Preparation report и его прежний policy не переписываются; grant является новым
lifecycle record. Этот run теперь завершён; claim сохраняется, повторный запуск запрещён.
До train/model IO создаётся exclusive claim всего measurement package. Каждый job
имеет ticket, fsync fit-start и fsync fit-return receipt до dump/scoring. Это не
гарантия exactly-once при crash между optimizer return и receipt: такой attempt
остаётся unresolved, claim сохраняется, автоматического retry/resume нет.

Сначала воспроизводятся historical matrices, затем разрешён ровно один LR fit.
Text feature fit/fit_transform/partial_fit заблокированы; внутренний target
LabelEncoder LR относится к classifier, без нового text feature fit. Native labels
не меняются. Model и полные inner scores сохраняются локально. Natural/weighted
train/inner CE, gaps, n_iter и warning выводятся явно; epoch curves не выдумываются.
Warning останавливает дальнейшие jobs после сохранения returned fit и model.
Все9 fits вернулись без warnings: теперь396 completed, unresolved attempts0.

Job/PID monitor использует180s/2GiB sampled tree RSS. Его generic zero-fit default
не выдаётся за training observation: adapter связывает факт fit с durable receipt;
при неизвестном результате ставит null. Historical F0 enforcement остаётся unverified.
Полный run verify хеширует явно перечисленные новые artifacts без joblib.load или
prediction replay. Реальная LR memory feasibility проверена для этих9 jobs. A-screening
не меняет acceptance и не разрешает B. Polaris F1-F3 и Urgency proposal сохранены.

<a id="r7-phase-a-results"></a>
#### R7.2.A: результат inner screening

Run `p097r7a-20261129-category-a-v1` завершён, пользователь проверил83 artifacts.
Manifest SHA-256: `dc3c4e5dfb5647fc0e4de0a9fe6d1006c2228acb18a0866f9d0a43ea3feee40a`.
9 returned fits, 0 unresolved, 396 cumulative, reserve24. Approved budget использован;
claim, модели и все negative evidence сохраняются. Нового training разрешения нет.

| Fold | Matched A02 Macro | Primary P3 Macro | Delta |
|---|---:|---:|---:|
|0|0.598882|0.598882|0.000000|
|1|0.591019|0.588934|-0.002085|
|2|0.589407|0.595900|+0.006493|
|Равное среднее folds|0.593103|0.594572|+0.001469|

Gate failed: Macro улучшился только в1/3 folds; Class1 TP delta=0/0/0,
Class3=0/0/+1; control Class4 F1 снизился в fold1, Class5 в fold2.
Mean Macro и mean rare F1 положительны, но не заменяют остальные заранее заданные
условия. В fold1 две правильные Class4 predictions стали ложными rare predictions;
в fold2 исправлена одна Class3 ошибка и добавлена одна Class5 ошибка. Fold0 без изменений.
P2/S3-only mean0.594944 остаётся diagnostic ablation, не автоматически выбранной policy.
Это overlapping adaptive inner screening, не pooled independent OOF и не новая
оценка historical outer A02=0.652255 или formal acceptance.

Оба experts имеют training recall1.0 во всех folds. S1 inner TP/support=0/7,1/7,0/5;
S3=2/14,2/12,4/13. S1 weighted CE train0.0163-0.0176 против inner1.5222-1.8346;
S3 train0.0186-0.0203 против inner0.6250-1.0177. Это сильный generalization gap,
совместимый с overfitting rare examples; малая natural CE на преобладающих negatives
не доказывает хорошую модель. Малый support и неизвестная native label semantics
не позволяют приписать разрыв только одному механизму или назвать learnability ceiling.
Warnings0; n_iter controls111-125, experts14-30 при max_iter500. Данных за простое
увеличение iteration budget нет; epoch onset overfit по этим final diagnostics не определяется.

Новые process-tree measurements: peak около891MiB, worker peak около880MiB;
Job/PID cleanup пройден во всех jobs. Это sampled RSS данного run, не hard physical cap
и не исправление historical F0 enforcement. Original F0 artifacts не менялись.

Решение: Phase B не запускать, gate не ослаблять, P2 не продвигать posthoc.
Следующий zero-fit вопрос: различить ranking rare scores и эффект fixed0.5 gate
по сохранённым scores, с per-class loss contribution и новыми FN/FP, без threshold
selection или calibration. Не повторять прежнюю общую geometry/duplicate audit.
Urgency R7.3 остаётся отдельным proposal без budget; Polaris F1-F3 сохранены.
Endava и overall dual-profile acceptance=acceptance_not_met; validation/final закрыты.

#### R7.2.A.AUDIT: saved-score ranking и loss contributions

Пользователь выполнил147 tests: OK за 6.256s. `endava-r7-score-audit-v1` и sealed
audit verify завершены без новых fits. Команды уже выполненного этапа: `research specialists-score-audit
--parent p097r7a-20261129-category-a-v1 --id endava-r7-score-audit-v1`, затем
`research specialists-score-audit-verify --id endava-r7-score-audit-v1`.

Вход: только74 sealed JSON artifacts завершённого A9 run и source/authorization
metadata. Девять model files не открываются, исходные CSV/embeddings не читаются;
predict/fit/calibration не вызываются. AP считается по группам равных scores,
без выбора threshold. No-positive support даёт AP=null. Expert AP сравнивается
с A02 rare-class score AP на тех же rows, без сравнения абсолютных шкал scores.

Отдельно проверяются full inner, local native cohort, routed-by-general и outside
local cohort. Routed head metrics вычисляются до обработки конфликтов между heads;
реальный P3 replay учитывает конфликт и должен совпасть с sealed run при tolerance1e-12.
Native-class CE contributions используют weights из сохранённых inner-train supports;
local CE/TP/FP/FN сверяются с сохранёнными diagnostics. Row IDs остаются локально,
в report выходят только aggregate counts и hashes. Overlapping folds не объединяются
в independent pooled AP; group uncertainty заново не оценивается.
Train_data_read=true относится к saved train-inner scores; raw_training_CSV_read=false
и saved_inner_scores_read=true показываются отдельно.

Historical verification отделена от live execution: завершённый run проверяется
по старым source snapshots, даже если checkout получил новый audit code. Новый
fit по-прежнему требует точного совпадения current source bytes, а старый claim
не удаляется. Обычный run-verify сохраняет83 byte checks; audit пропускает9 model
bytes и проверяет74 JSON hashes. Audit-verify читает только sealed audit report,
parent manifests и source snapshots, без повторного чтения row-level scores.

Новый audit policy отражает396 completed, 0 new fits и reserve24. Старый preparation
policy387 и immutable manifests не переписываются. P3, threshold0.5, failed gate,
оставшийся budget0 и закрытые validation/final не меняются. Urgency R7.3 и Polaris
F1-F3 сохраняют отдельный scope; этот AP не является Urgency Oracle U0 AP.

Результат audit закреплён manifest SHA-256
`c67c6ee48e9235c11cc2310f12736983e3edd9aabb91d52aed5c3e3427b90484`.
Все fixed P3/ablation replays совпали с исходным run. 13 568 inner occurrences
относятся к12 210 distinct rows; pooled independent AP и confidence interval не считаются.

| Native класс | Fold | General full-inner AP | Expert full-inner AP |
|---|---:|---:|---:|
|1|0|0.034894|0.027995|
|1|1|0.038864|0.038007|
|1|2|0.001599|0.001163|
|3|0|0.196833|0.198011|
|3|1|0.191834|0.224070|
|3|2|0.383815|0.416204|

S1 проигрывает general ranking во всех трёх folds и во всех трёх сравнимых scopes.
В fold2 positive scores0.0050-0.0136, median0.00869, negative median0.00844:
есть сильное перекрытие, не только проблема выбранного0.5 threshold.
Local native Class1 даёт99.40-99.46% weighted loss; Class3 даёт98.28-99.00%.
Высокая weighted CE отражает прежде всего ошибки редких native positives.

S3 full-inner AP лучше во всех folds, но routed AP delta=-0.000219/+0.028611/-0.025227.
Full-scope ranking gain не означает улучшение unresolved cases после general routing.
Routed operating point при0.5: TP0/0/1, FP0/1/1; это head point до conflict handling.
Класс1 routed TP0/0/0, FP0/1/0. В outside-local scope при0.5 FP0 у обоих experts;
текущие лишние rare promotions происходят из Class4/5, не из скрытых outside labels.

Вывод ограничен этой representation/LR/cohort/fusion configuration. Порог или calibration
не объявляются доказанным решением, новый threshold не выбирается. S1 в прежнем виде
не продвигается; S3 сохраняет исследовательский сигнал без автоматической смены primary.
Stage B и новый budget остаются закрытыми. Следующий приоритет: отдельный R7.3
scope/field readiness до решения о6 classifier и3 feature fits; Category C02 features
для него не переиспользуются. Native label semantics остаётся открытым вопросом,
а не основанием для автоматической замены labels или вывода о полной невыучиваемости.

<a id="r7-urgency-readiness"></a>
#### R7.3.PREP: свои inner scopes и доступность полей

Пользователь выполнил 164 tests: OK за 6.883s, включая 17 новых synthetic contracts.
Train-only preparation и sealed verify завершены. Команды выполненного этапа:
`research urgency-prepare --parent endava-r7-score-audit-v1
--id endava-r7-urgency-readiness-v1`, затем `research urgency-prepare-verify
--id endava-r7-urgency-readiness-v1`. Нового runner/config/Markdown нет.

Для каждого frozen outer fold берём только его outer train с true type=0.
Внутри него frozen groups ранжируются по SHA-256 от version/seed9073/fold/group;
первые ceil(groups/5) становятся inner holdout. Метки не участвуют в ranking.
Это новый research inner plan, а не изменение исходных groups/folds/splits.
При отсутствии любого U0/U1/U2 в одной части подготовка останавливается,
seed не перебирается. Исходный порядок строк сохраняется. Отчёт содержит только
support, group counts и membership fingerprints, без IDs, group names или текста.
Category-excluded строки остаются в Urgency, type1/urgency3 не становится четвёртым Oracle классом.

W03: `(n/(3*support))**0.75`, затем нормализация до mean weight=1 на данном
inner train. Для inner loss используется та же абсолютная карта, без пересчёта
по holdout labels. Подготовка не вызывает fit и не загружает feature/model objects.

Шесть unscaled text statistics считаются отдельно для train/inner и U0/U1/U2:
log lengths, пустая тема, тема внутри body, forwarded heuristic, доля quoted lines.
Они вычисляются только из subject/text. Перцентили интерполируются линейно;
текст и feature vectors не экспортируются. Workflow поля и true targets запрещены
как runtime features. Mapping title/body подтверждает схему, но не подтверждает,
что исторический текст сохранён в состоянии на момент создания заявки.
Native semantics, chronology и качество forwarded heuristic остаются непроверенными.

Reference R4-EU04 читается как pinned metadata. Category C02 transformations и
A02 classifier parameters не наследуются. Полная feature recipe, S02 lineage,
context scaling, paired screening и all-type E2E/type-gate scope ещё не sealed.
Будущие три text feature fits должны использовать только свои Urgency inner train
и быть общими для matched control/context. Пока measurement_package_ready=false,
training_ready=false; предложение 6 classifier +3 feature fits имеет budget0.

Verify проверяет sealed report, parent metadata и source snapshots; train/folds,
membership plan и diagnostics повторно не вычисляет. Это не prediction replay
и не nested verification. 396 completed fits, reserve24, Polaris F1-F3 и
acceptance_not_met сохранены; freeze/validation/final/deployment закрыты.

Manifest SHA-256 результата:
`91e1544e5b1bb8405a2f68aeec701cf6203a553efbc5ec5ffbd6b7c87ebdce69`.
External receipt и report соответствуют manifest. Новых fits, model loads или
encoder forwards нет. Все три inner scopes содержат U0/U1/U2; group overlap0.

| Outer fold | Inner train rows | Inner rows | Inner U0 | Inner U1 | Inner U2 |
|---|---:|---:|---:|---:|---:|
|0|5172|1303|175|608|520|
|1|5145|1332|142|648|542|
|2|5161|1313|164|643|506|

Oracle scope содержит 9713 строк, включая 3 Category-excluded записи. Остальные
24282 type1/urgency3 исключены только из Oracle задачи; это не удаление из frozen train.
Train-derived U0 weight=2.1519-2.2592, U1=0.7669-0.7731, U2=0.9103-0.9190.

Inner log-body medians между классами близки: 5.27-5.45; log-subject medians 3.09-3.18.
Forwarded marker у U0 встречается лишь в1/1/5 inner записях; устойчивый выигрыш
из этих малых counts не следует. У quoted fraction p90=0 во всех train/inner cohorts,
что не означает, что feature равен0 во всех строках. Эти описательные marginal
statistics не измеряют AP, recall, joint signal или generalization gain.

Следующий этап без fit: согласовать matched feature recipe и S02 provenance,
фиксированную context scaling, paired screening и all-type E2E/type-gate lineage.
До этого measurement_package_ready=false и training_ready=false. Предложение6+3
не получает budget автоматически. Native semantics/chronology остаются открытыми;
Polaris F1-F3 и обе acceptance_not_met сохранены.

<a id="r7-urgency-measurement"></a>
#### R7.3.MEASURE.PREP: план сравнения и граница E2E

Пользователь выполнил 180 tests: OK за 7.222s. Prepare остановлен до train IO:
код ошибочно искал type gate в history-11 (regularization run), а нужный gate
находится в history-12, run `p097-20261126T155058Z-5133410f`. Synthetic fixture
повторял ошибочную связь и не выявил проблему. Manifest measurement-v1 не создан.

FIX1 выбирает источник по точному pinned run, без зависимости от history alias.
Пропущенный/дублированный источник отвергается; ошибка missing member содержит
полный metadata path. Fixture приведён к реальной структуре, 3 regression contracts
добавлены. Пользователь выполнил 183 tests: OK за 7.008s, prepare/verify FIX1 пройдены.
Команды выполненного FIX1: `research
urgency-measurement-prepare --parent endava-r7-urgency-readiness-v1
--id endava-r7-urgency-measurement-v1-fix1`, затем `research urgency-measurement-verify
--id endava-r7-urgency-measurement-v1-fix1`. Historical artifacts и source snapshots
сохраняются, каталоги/claims не удаляются. ML runtime/authorization не создаются.

Matched control: R4-EU04, F05 word CountVectorizer (1,2), min_df2, max60000,
row L2 + frozen S02/J02 768 с multiplier1; LR C1, lbfgs, max_iter500, W03.
Три новых sparse fits только на собственных Oracle inner train, общие для двух
кандидатов. Category C02 и A02 C3/rare factors не переиспользуются. Challenger
добавляет шесть context statistics: log lengths делятся на log257/log4097,
затем весь context block получает row L2 и multiplier0.25. Это фиксированный
proposal без scale/threshold search. Sparse/semantic blocks не перенормируются;
эффект новых features и их scaling отдельно не идентифицируется.

S02 metadata связывается с frozen cache manifest, snapshot revision и pinned
R3/R4 source bytes. Модель/cache/IDs/predictions не загружаются. Старый E1 row-order
check не выдаётся за новую binary verification; pretraining corpus не исследован.
Historical source читается без import из существующего файла или проверенного
Git blob. Активные sources не восстанавливаются и не перезаписываются.

All-type research scopes используют тот же hash cutoff, что прежние Oracle scopes;
Oracle membership fingerprints должны совпасть. Native type/urgency нужны только
для eligibility/support, не runtime features. Global historical gate OOF не является
own-inner gate: upstream training может включать текущий outer fold. Поэтому6+3
остаётся первым Oracle сравнением, inner E2E metrics=null. Matched all-type gate
потребует отдельного upstream proposal3 classifier +3 feature fits; budget0.
Outer gate ancestry/refits и nested verification оцениваются отдельно.

Будущие diagnostics: train/inner natural и weighted CE без L2 с одной train-derived
картой весов, final gap, Macro/weighted F1, confusion и per-class errors, Oracle U0
AP/recall/precision/FPR. Epoch curves и отсутствие overfit не заявляются.
Предложенный screening требует mean Macro/AP gain, Macro gain в2/3 folds и
отсутствия дополнительных U0 FN/FP в каждом fold. Это research gate, не acceptance.
Proposal6 classifier +3 feature fits и отдельный upstream gate budget не одобрены.
396 completed fits/reserve24, targets0.72/0.80, Polaris F1-F3, closed validation/final
и overall dual-profile acceptance_not_met сохраняются.

FIX1 manifest SHA-256:
`6c7a0c3e488729b510d4c7f70014fd272a9012c0505d335cf952f8e0c122bbe4`.
Report/receipt соответствуют manifest, parent readiness сохранён. Все шесть jobs
имеют allocated_fits=0; два кандидата в каждом fold ссылаются на один будущий
sparse fit. Oracle membership не изменился, all-type group overlap0.

| Fold | All-type inner train | All-type inner | Inner type0 | Inner type1 |
|---|---:|---:|---:|---:|
|0|17975|4689|1303|3386|
|1|18165|4499|1332|3167|
|2|18134|4528|1313|3215|

Это подготовленные cohorts, не измеренный E2E: gate predictions не читались,
модели/cache bytes не загружались. S02 provenance подтверждён только metadata и
историческим source/ordering evidence; новая binary compatibility не выполнена.
Следующий zero-fit шаг: подготовить execution worker, fit/feature guards,
durable ledger и technical preflight до решения о budget. На момент FIX1 ML runtime
ещё не был реализован; дальнейшая подготовка описана ниже. 396 fits/reserve24 и Polaris F1-F3 сохранены.

<a id="r7-urgency-runtime"></a>
#### R7.3.RUNTIME: execution adapter без разрешения на fit

Пользователь выполнил 204 tests: OK за 10.498s, включая 21 новый synthetic test.
Zero-fit preflight/verify завершены. Команды выполненного этапа: `research urgency-runtime-preflight
--parent endava-r7-urgency-measurement-v1-fix1 --id endava-r7-urgency-runtime-v1`,
затем `research urgency-runtime-verify --id endava-r7-urgency-runtime-v1`.
Preflight проверяет pinned measurement kernels, Windows/CPU environment, frozen
train/folds, cache SHA/header и ID order. Читается train и frozen embedding cache,
но нет fit, encoder forward, model deserialization или нового authorization.
Verify читает seals/source snapshots и parent metadata, без CSV/cache replay.

План исполнения после отдельного решения: по одному feature worker и двум LR
workers на fold, всего3 feature +6 classifier operations. Один CountVectorizer
fit_transform на собственном Oracle inner train; row L2 является functional
operation без fit. Четыре CSR matrices сохраняются для matched control/context;
classifier workers проверяют bytes/membership/content hashes и не fit-ят features.
Новые classifier models и score files остаются private research artifacts.

Учёт раздельный: global completed_fits=396 +returned classifiers, при полном
исполнении402; три text feature fits отражаются отдельно, не скрываются в ledger.
Start/return receipts fsync-ятся до dump/diagnostics. Warning или ошибка сохраняет
returned operation; started без return остаётся unresolved. Package-wide claim
не удаляется, автоматического retry/resume нет. Каждый worker: CPU1 thread,
180s и2GiB sampled process-tree RSS, Job Object/PID handshake; реальная resource
feasibility новых fits ещё не проверена, historical F0 enforcement не исправляется.

Runtime требует отдельный user grant, bound к SHA/runtime/run/9 units/targets и
budget6 classifier +3 feature fits. В historical preflight grant ещё отсутствует,
training_ready=false; последующая авторизация и execution записаны отдельно ниже.
Train/inner natural и weighted CE без L2, final gap, per-class errors/AP и n_iter
печатаются после classifier fit. Нет epoch curves или вывода об отсутствии overfit.
Outer refit, type gate/inner E2E, calibration, nested, freeze, validation/final и
deployment закрыты; targets0.72/0.80, reserve24, Polaris F1-F3 и acceptance_not_met сохранены.

Runtime manifest SHA-256:
`67325b741e9778ee1752354e907d6d74a91d44ffe7b0826135880fc8a328b300`.
Report/receipt соответствуют manifest; measurement parent FIX1 сохранён.
Проверены cache bytes, float32 shape33995x768 и ID order относительно frozen train.
Numeric values заново не анализировались; реальная resource feasibility новых
fits остаётся unverified. Зафиксирован Windows AMD64 CPython3.15.2 и CPU packages.
Закреплены3 feature +6 classifier units, source snapshots и прежние measurement kernels.
Ни одной новой fit operation не начато; grant отсутствует, current count396/reserve24.

Следующий шаг требует отдельного user budget decision для Oracle inner research:
3 matched control LR +3 context LR +3 общих CountVectorizer fits. При шести
returned classifiers global count будет402, text feature count отражается отдельно.
Inner E2E/type gate3+3, outer refits, calibration и nested reserve в это предложение
не входят. После явного решения создаётся bound private grant без изменения
runtime sources; команда обучения будет выполнена только пользователем.

29.11.2026: пользователь ответил «devam edelim» на явный запрос бюджета6 classifier
+3 feature fits с выполнением только из своей console. Это approval данного Oracle
inner research scope; новые type-gate/outer/nested/calibration fits не разрешены.
Планируемый run: `p097r7u-20261129-oracle-v1`, runtime SHA67325b741e9778ee1752354e907d6d74a91d44ffe7b0826135880fc8a328b300.
Grant будет записан пользователем отдельным JSON, bound к runtime/measurement/run/9 units.
Исходные preflight manifest/policy не переписываются; source bytes сохраняются.
На момент approval grant/run/claim отсутствуют, execution не начат, счёт396/reserve24.

<a id="r7-urgency-results"></a>
#### R7.3.INNER: исполнение завершено, context candidate не прошёл screening

Пользователь выполнил `p097r7u-20261129-oracle-v1` и sealed byte-hash verify92 files.
Manifest SHA-256: `05a84c6b62c564e0422fa93a8db655cf8c38d084efc6a4b147e4a504e160c3cb`.
Report и external receipt соответствуют manifest. Завершены6 classifier и3 feature
operations, started9, unresolved0, warnings0. Global classifier count396 ->402,
text feature fits отдельно3. Весь grant budget использован; claim не удаляется.

| Метрика, среднее трёх inner folds | Control | Context |
|---|---:|---:|
|Train Macro F1|0.782188|0.783576|
|Inner Macro F1|0.552785|0.553544|
|Inner Oracle U0 AP|0.421386|0.421098|
|Train natural CE без L2|0.614195|0.613048|
|Inner natural CE без L2|0.851981|0.851996|
|Natural CE gap|0.237786|0.238948|
|Weighted CE gap|0.285104|0.286295|

Mean Macro delta=+0.000759, но gain только в1/3 folds. Mean AP delta=-0.000288.
U0 FN delta по folds=-1/0/-1, FP delta=0/+1/+5. Улучшение recall не компенсирует
провал заранее заданных Macro/AP/FP gates. Это fold-local occurrences, не pooled
independent examples: inner cohorts перекрываются. Labels, scopes и thresholds не меняются.

Train/inner generalization gap сохраняется, context его не закрывает. Это final
gap, без epoch curves, независимой оценки или вывода о моменте onset overfit.
Семантика native labels и field chronology по-прежнему не подтверждены.

В этом run все9 cleanup checks прошли. Максимальный sampled tree RSS: feature
worker455.4MiB, classifier299.3MiB; fit callbacks feature0.50-0.60s, classifier2.38-2.99s.
Это измерения новых workers, не восстановленный historical F0 peak и не serving latency.
Model serialization проверена только byte hashes, без нового save/load prediction replay.

Контекстный кандидат в этой configuration дальше не продвигается; repeated fit,
threshold/scale search и upstream gate3+3 автоматически не открываются. Последующий
zero-fit matched review завершён ниже; native label/creation-time gaps открыты.
Nested verification=not_run, reserve24, Polaris F1-F3, targets0.72/0.80,
closed validation/final и Endava/overall acceptance_not_met сохраняются.

<a id="r7-urgency-review"></a>
#### R7.3.REVIEW: matched disagreements, завершён без изменения policy

В существующий CLI добавлены `research urgency-review` и `urgency-review-verify`.
Пользователь выполнил221 tests: OK за12.434s, включая17 новых synthetic tests.
Статически проверены syntax, неизменность22 historical kernels и файлов Polaris F1-F3.
Review и sealed verify выполнены без fit; это разбор train-only research evidence.
Execution `endava-r7-urgency-review-v1`, manifest SHA-256:
`af294e3a63fe82039426feed62c1ebf5999617dd7d7b851c1d38dc214cce0095`.

Review закреплён за завершённым Oracle run выше. Сначала проверяются71 JSON
artifacts;21 model/matrix files не открываются и не stat. Обычный run verify
сохраняет полную проверку92 files. Затем используются шесть saved score documents
и frozen train/folds, без model loading, inference, embeddings или threshold search.
Порядок IDs/native folds/classes, W03, membership, natural/weighted CE и метрики
воспроизвели sealed report и исходный failed screening gate.

Пять непересекающихся групп описывают unchanged correct/wrong, rescue, harm и
changed both wrong. Ещё пять пересекающихся срезов выделяют U0 rescue/loss,
новые/устранённые false alarms и U1/U2 transitions. Экспорт содержит агрегаты,
не сырые IDs или тексты. Fold occurrences и distinct rows учитываются отдельно;
перекрывающиеся inner cohorts не становятся independent pooled evidence.

Text references берутся только из собственного inner train. Нормализованное
точное совпадение subject/body отделено от heuristic template с замаскированными
числами, URL, email и identifiers. Mixed native labels, forwarded/quoted markers,
пустые темы и redundancy являются наблюдениями, не human verification, основанием
для relabeling или доказательством irreducible error. Native codebook и field
chronology остаются открытыми; ручное заполнение CSV не требуется.

Review verify проверяет sealed отчёт, parent manifests/reports и source snapshots,
без повторного чтения train/score files. Новый receipt использует current402;
исторические387/396 receipts и run не переписываются. Fit budgets0, reserve24,
nested=not_run, targets0.72/0.80 и закрытые freeze/validation/final сохраняются.

| Matched event, fold occurrences | f0 | f1 | f2 |
|---|---:|---:|---:|
|Изменённый predicted class|31|22|27|
|Wrong -> correct|17|6|9|
|Correct -> wrong|10|9|11|
|Wrong -> another wrong|4|7|7|
|U0 rescue / loss|1 / 0|1 / 1|3 / 2|
|Новый / устранённый U0 false alarm|2 / 2|5 / 4|10 / 5|
|U1 <-> U2 prediction change|26|11|7|

Итого3948 inner occurrences,3554 distinct rows;80 changed occurrences относятся
к79 distinct rows. Context даёт32 исправления и30 новых ошибок, U0 rescue5/loss3
и false alarms17/removed11. Эти суммы описывают paired events, не pooled accuracy,
независимый эффект или достижение acceptance targets. Unchanged wrong1589 occurrences
сохраняются, но это не доказательство непригодности всех будущих моделей.

Ни в одном из проверенных cohorts не найдено normalized-exact или masked-template
reference в собственном inner train. Это узкая проверка выбранных views, не результат
semantic near-neighbor search и не доказательство отсутствия leakage/label noise.
Во всех80 changed occurrences нет empty-subject/forwarded/quoted markers; subject
в body встречается у15/32 rescue и14/30 harm. Простая redundancy не отделяет полезные
изменения от вредных в этом срезе; причинный эффект отдельных context flags не измерен.

Вывод: эту context configuration не продвигать и не повторять fit. Для нового
Endava исследования сначала нужны документальные native semantics/creation-time
evidence и отличающаяся проверяемая гипотеза с отдельным budget decision. Ни меньшие
цели, ни новые labels, ни поиск threshold из этого review не следуют. Polaris F1-F3
сохранены; formal freeze и дальнейшая validation остаются отдельными решениями.

Документальный R7.1 review источника выполнен отдельно от этого execution:
[очистка, различия upstream/fork и доступность полей](data.md#endava-source-review).
Часть source-level preprocessing подтверждена, точная lineage локального файла,
native business meanings и field chronology остаются not_verified. Это не новые
данные, score audit, fit budget или доказательство недостижимости целей.

<a id="r7-followup-design"></a>
### R7.2/R7.3: два следующих кандидата, проект от 29.11.2026

Изначальный план перед retrieval pilot:402 classifier fits, allocated0 и
training_ready=false. Позже Category pilot получил отдельное console approval и
завершился; [результат](#r7-retrieval-results) ниже. Urgency pilot15+12 не разрешён.
Current405/reserve24, nested not_run и Endava/overall acceptance_not_met сохранены.
Source review и прежние audits не повторяем. Category A9 и Urgency context6+3
остаются завершёнными failed screening; их параметры и gates не переписываются.

**Category, R7-C02-GROUP-KNN5.** Проверяем, помогает ли близость к отдельным
обучающим примерам Class1/3 при той же general routing policy. Это новый
nonparametric head; предыдущие LR experts и encoder training не повторяются.
Слабые rare-class neighbors в прежних audits ограничивают ожидания: gain не обещан.

- Используются ровно три прежних Category inner scopes и сохранённые A02 control
  predictions из `p097r7a-20261129-category-a-v1`. Membership, class ordering и
  ancestry должны совпасть; при несовпадении остановка, не refit контроля.
- Reference bank содержит только eligible Category inner train данного fold и
  frozen E0 S02-J02 embeddings. Ненулевые векторы получают row L2 без fit;
  D01/другие supervised caches, encoder forwards и новые text features исключены.
- k=5 ближайших различных frozen groups по cosine. Вклад группы даёт её ближайшая
  исходная строка; conflicting native labels не объединяются и не исправляются.
  Равные distances разрешаются по group/row fingerprints. Для train diagnostics
  исключается вся собственная группа; для inner подтверждается group overlap0.
- При general predicted4 разрешена promotion в1; при predicted4/5 в3. Promotion
  возможна только при не менее3 голосах соответствующего rare класса из5.
  В остальных случаях остаётся general label. k, gates и votes не подбираются.
- Zero-vector query оставляет general label; zero-vector reference не участвует
  в поиске, counts/coverage показываются отдельно. NaN/Inf, недостаток пяти групп
  или исчезновение training class останавливают этап. Frozen CSV не меняется.
- Не строится полная NxN matrix: query/reference blocks не более64/2048 строк,
  exact top5 distinct groups, без ANN и случайной выборки банка. Публикуются
  unique groups/class, mixed-label groups и все origins новых FP/FN.
- Три reference-bank `.fit` считаются тремя classifier fits, хотя optimizer steps=0.
  Новых feature fits=0; general LR fits=0. Fused probability/CE и confidence=null;
  cosine и vote fraction не выдаются за calibrated probability.

Screening сохраняет правила прежнего Category A: mean Macro delta>0, Macro gain
минимум в2/3 folds, TP gain для каждого Class1/3 минимум в2/3, mean rare F1 не падает,
F1 классов4/5/12 не падает в каждом fold. Нужен полный десятиклассовый confusion,
а не только routed subset. Train/group-excluded и inner errors сравниваются
отдельно; general train predictions остаются in-sample, не clean cross-fitted.
При fail эта fixed configuration закрывается без нового k или threshold search.

**Urgency, R7-U02-PREDICTED-CATEGORY.** Гипотеза: собственные cross-fitted Category
probabilities дают полезную информацию сверх subject/text. Семантические названия
native codes для этого не нужны; codebook/chronology остаются not_verified.
Используются прежние Oracle/all-type inner scopes R7.3 и control R7-U00-CONTROL
из `p097r7u-20261129-oracle-v1`; старые control fits не повторяются.

Для каждого из трёх outer folds T/I означают уже закреплённые all-type inner
train/eval, T0/I0 их Oracle type0 части. Сам outer holdout остаётся исключённым.
Upstream labels нужны только для обучения, true Category/Type/Urgency не features.

1. Группы T делятся на3 cross-fitting части: сортировка SHA256 canonical JSON
   `["r7-category-context-cf/1.0.0",9074,outer_fold,group]`, rank modulo3.
   Сначала назначаются все группы, потом применяется Category eligibility.
   Каждый upstream fit исключает целиком предсказываемую группу, включая другие
   её строки и Type. Нет label stratification, seed search или resampling.
2. На T без соответствующей части обучаются свой CountVectorizer и Category LR.
   Text recipe: прежний combine_text/N00, word(1,2), min_df2, max_features60000,
   row L2 плюс frozen E0 S02-J02 с multiplier1, без общей перенормировки.
   LR: C3/lbfgs/max_iter500/tol1e-4/seed42, class_weight=None. Веса вычисляет
   прежний `a02_weight_map` только по этим training labels: W03 exponent0.75,
   mean1, factors1/3=4, затем mean1. Это A02 weighting, не прежний A02 feature pipeline.
3. Три upstream fits дают out-of-group Category probabilities для T0. Четвёртый
   Category pipeline fit на всём eligible T даёт probabilities для I0.
   Во всех четырёх fits vocabulary и weights принадлежат только своему training
   scope. Reuse vocabulary, обученного на всём T, внутри cross-fitting запрещён.
4. Колонки приводятся из model.classes_ к прежнему каноническому списку10 Category
   классов. Вектор probabilities получает row L2 и multiplier0.25; scale search нет.
   Все Oracle строки сохраняются, включая3 записи вне Category target eligibility.
5. Новая Urgency LR получает прежние control sparse/semantic matrices плюс этот
   блок. C1/lbfgs/max_iter500/tol1e-4/seed42, W03 и T0/I0 остаются прежними.
   Матрицы и control scores переиспользуются по SHA/scope, не fit-ятся заново.
   Проверки ancestry/совместимости до fit обязательны; при fail остановка.

На один fold:3 cross-fit Category +1 Category refit +1 Urgency head =5 classifier
fits и4 CountVectorizer fits. Всего15 classifier +12 feature fits. Это новые scopes
и новый downstream input, не повтор прежних6 Urgency fits. Если полный fit identity
совпал с сохранённым результатом, проверяется reuse и уменьшается бюджет; повтор запрещён.
Global historical OOF не заменяет эти upstream pipelines. Default StratifiedKFold
или `prefit` не доказывают frozen-group isolation.

Сохраняется Oracle screening: mean Macro/AP gain, Macro gain в2/3 folds и отсутствие
добавочных U0 FN/FP в каждом fold. Natural/weighted CE без L2 используют одну W03
карту из T0; обязательны train/inner gap, n_iter, convergence warnings и per-class
precision/recall/F1/FPR. Сравниваются также entropy/coverage upstream probabilities.
Epoch curves и отсутствие overfit не заявляются. Inner cuts перекрываются и
использовались в research; это adaptive screening, не независимая оценка.
В этом бюджете E2E metrics=null: Type gate ещё не построен на собственном T.

Главные риски: sparse rare-class neighbors могут не дать promotions; малый support
может убрать класс из cross-fit training; probabilities от cross-fit и full-T
models могут различаться по распределению. Проверяются coverage, support и entropy;
при отсутствии класса остановка без переназначения групп. Вероятности не калибруются,
отсутствие gain не объясняется автоматически label noise или learnability ceiling.

**Отдельные последующие решения, не автоматическое продолжение.** Для inner E2E
нужны3 новых общих Type gates +3 vectorizers на all-type T. Фиксированный proposal:
тот же F05/E0 input, LR C1/lbfgs/max_iter500/tol1e-4/seed42, W03 по Type labels T.
Это новый matched research gate, не восстановленная historical Type SVC. Один gate
общий для control/challenger, оцениваются все I, включая Type1/urgency3. Category
refit и Urgency head переиспользуются; transform/predict на I не являются fit.
True Type и global historical gate OOF на runtime вход не допускаются.

| Отдельно разрешаемый этап | Classifier fits, максимум | Feature fits, максимум | Что разрешает |
|---|---:|---:|---|
|Category inner pilot|3 reference banks|0|Только R7-C02 screening|
|Urgency Oracle inner pilot|12 Category +3 Urgency =15|12|Только R7-U02 Oracle screening|
|Urgency inner E2E, после отдельного решения|3 Type|3|Matched E2E, не acceptance|
|Outer research follow-up, отдельный бюджет|3 banks +12 Category +3 Urgency +3 Type =21|18|Новая adaptive train OOF, не independent final|

Outer feature cap: на fold4 upstream Category +1 Urgency +1 Type. Проверенный
existing fit с теми же scope/recipe/weights переиспользуется и вычитается из cap.
Category outer control predictions можно переиспользовать только после проверки
собственной outer-fold ancestry. При отсутствии evidence автоматического refit нет.
Новые full-train artifacts/R7.6 в таблицу не включены.

Category pilot402 ->405 выполнен после отдельного grant, gate не пройден.
Urgency рассматривается отдельно: это другая гипотеза; его allocated fits=0.
Новые encoder/calibration fits/forwards=0, reserve24 не выделяется ни одному этапу.
R7.5 остаётся not_run; nested protocol и его outer refits требуют отдельной сметы,
а не переименования этих cross-fitting fits в использование старого резерва.

Перед любым fit нужны sealed job manifest, source/scopes/cache SHA, синтетические
contracts и отдельный console grant. На момент этого design U02 runner ещё не был
реализован; текущий код и ожидаемая проверка описаны в [U02 runtime](#r7-category-context-preparation).
Предлагаемые ограничения:1 CPU thread, один actual worker, Windows Job/process tree,
2GiB sampled tree RSS; Job commit accounting учитывается отдельно от RSS.
180s на LR fit и1800s на retrieval fold measurement. Это caps, не прогноз
времени. При error/warning сохраняются attempt/claim и выполненная работа; нет
automatic retry, изменения C/scale/k/лимитов или незаявленных controls/refits.
Вернувшийся fit с warning учитывается в completed fits, но не проходит gate;
незавершённая попытка отражается отдельно, её работа не обнуляется.

Category/Type/Urgency Macro0.72, Oracle/E2E U0 recall0.80 и dual-profile scope
не меняются. Screening pass не означает acceptance или разрешение на следующий этап.
Validation Endava/final, formal Endava freeze и deployment остаются закрытыми.

Методические ссылки: [stacking](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.StackingClassifier.html)
использует cross-validated upstream predictions; frozen-group isolation задаётся
нашим protocol дополнительно. [Nearest-neighbor vote](https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.KNeighborsClassifier.html)
является основой, но group-distinct routing выше является собственной policy,
а не готовым sklearn default. Ссылки не подтверждают gain этих кандидатов.

<a id="r7-retrieval-core"></a>
#### R7-C02: вычислительное ядро подготовлено, без разрешения на fit

В существующих `src/recovery_research.py` и tests добавлены group-distinct bank,
blocked exact search, whole-group-excluded train diagnostics и inner leakage guard.
Смешанные native labels сохраняются; zero-only fit groups тоже запрещены в inner.
Bank arrays после fit/load read-only. Safe NPZ проверяет SHA до загрузки, allowlist
и размеры NPY headers/payload до выделения arrays; pickle отключён. Load не делает fit.
Cosine/votes не становятся confidence или probability; screening остаётся прежним.

Добавлены только `research retrieval-prepare --id endava-r7-retrieval-core-v1` и
`research retrieval-verify --id endava-r7-retrieval-core-v1` через `scripts/project.py`.
Они читают4 pinned run/summary JSON, recovery config и source snapshots; train,
saved-score documents, model/cache bytes не нужны. Report имеет current402,
allocated0, actual_reference_banks_created0 и training_ready=false. На этом этапе
grant/runtime ещё не созданы; последующие inputs/runtime описаны ниже.
Прежние результаты, claims и Polaris bundle/ZIP не меняются.

Подготовлены30 новых synthetic contracts, всего278 в `test_recovery_research.py`:
независимый scalar reference для соседей, chunk/batch/order parity, mixed labels,
утечки/zero vectors, fixed voting, serialization без refit, corruption/header bounds,
неизменность gates и metadata-only preparation. Синтетические bank fits не являются
реальными Endava fits. Пользователь выполнил278 tests: OK за17.127s, затем
prepare/verify `endava-r7-retrieval-core-v1`: оба markers получены. Manifest SHA-256:
`744946ed5fad7cefb0f240871973591f2abbff2c6c61f9af5940a99ebddeb1b0`.
Source/summary report сверены по этому SHA; actual banks0, allocated0/current402.
Старые measurement/F4/G1/G2 function bodies не менялись.

<a id="r7-retrieval-inputs"></a>
#### R7-C02: inputs проверены без fit

В том же module добавлены `research retrieval-inputs --parent endava-r7-retrieval-core-v1
--id endava-r7-retrieval-inputs-v1` и `research retrieval-inputs-verify --id
endava-r7-retrieval-inputs-v1`. Первый action читает только frozen train/folds,
E0 ids/header/bytes и точные исторические inputs; второй проверяет sealed report,
source snapshots, core parent и historical manifests, без перечитывания исходных
CSV, cache, моделей или score documents. Live inputs после prepare не переаттестуются.

Scopes берутся из D01 scope JSON, features из C02, general control из завершённого
A02 run. D01 supervised embeddings не используются. Проверяются полный Category
membership вне outer fold, train/inner group overlap0, ID order, C02 matrix/source
fingerprints и saved A02 probabilities/classes/metrics. Original classifier class
order сохраняется при ties. Исходные CSV/labels/splits не меняются.

Семь binary inputs (E0 cache и3 pairs feature/model) хешируются без deserialization.
Hash/header parity не означает verified load/transform/inference или численную
проверку векторов. Report явно сохраняет эти ограничения, allocated0 и
training_ready=false. Возврат к old LR fit, refit features или bank.fit исключён.
Сохраняются immutable attempt/failure записи; failed ID не используется повторно.

Пользователь выполнил287 recovery tests: OK за21.068s, затем inputs и sealed verify.
Manifest SHA-256: `146044efb10a73e090d7b32e2de4a7887755ec8b7f914350d676a21817c3d358`.
Во всех3 folds group overlap0; E0 shape33995x768. Девять новых binding contracts
используют временные synthetic CSV/NPY/fake model bytes. Ассистент сверил только
sealed JSON/source; реальные inputs/ML execution повторно не запускались.

<a id="r7-retrieval-runtime"></a>
#### R7-C02: подготовка runtime до разрешённого исполнения

В существующем module/CLI реализованы preflight/verify, отдельный exact3 grant,
monitored worker и run verifier. Новый runner/Markdown файл не добавлен.
Runtime preflight читает только sealed metadata/source, оставляет allocated0,
training_ready=false и не загружает модели. Это preparation snapshot: banks0,
current402/reserve24; он не переписывается после последующего исполнения.

Будущий worker сначала сверяет historical hashes, изолированные import sources,
C02 feature matrices и fresh A02 probabilities/metrics. LR/feature fit методы
блокируются. Только после этих проверок разрешены3 nonparametric reference-bank
fits. Shared claim привязан к input execution: новый run/runtime ID не обходит запрет
повтора. Durable fit-return receipt предшествует serialization/diagnostics; ошибка
после fit не обнуляет счётчик. При partial failure claim/receipts сохраняются.

Предусмотрены new-bank pre-save probe/save-load parity, group-excluded train и inner
Macro/per-class/promotions, A02 natural/weighted CE с одинаковыми train weights.
У fused retrieval CE/probability/confidence=null; epoch curves отсутствуют. Эти
train diagnostics не доказывают отсутствие overfit или independent generalization.
Новый monitor не подтверждает старое F0 resource enforcement.

Пользователь выполнил301 recovery tests: OK за49.715s, включая14 новых runtime
contracts. Они проверяют authorization, общий claim, ledger/warnings/partial
failure, leakage guard и synthetic coordinator/serialization. На этом этапе сами
tests ещё не подтверждали настоящий model load/inference или resource feasibility.
Статически подтверждена неизменность165 прежних definitions, включая core/F4/G1/G2.
Runtime preflight/verify `endava-r7-retrieval-runtime-v1` завершены пользователем.
Manifest SHA-256: `9a698b6ef60f3d15bef2fdd2a3af5c6d0d8c3f980693dc6bb3ac9ccab2312b98`.
Ассистент сверил sealed manifest/report и5 live source hashes без project execution.
На момент preparation authorization/claim отсутствовали. Последующее отдельное
console confirmation и исполнение записаны ниже; старый report не меняется.

<a id="r7-retrieval-results"></a>
#### R7-C02: 3 banks завершены, улучшения нет

Пользователь разрешил только3 Category reference-bank fits и выполнил
`p097r7k-20261129-category-v1`. Manifest SHA-256:
`50f8ce3e1eeeb8f383a036a444117e95bf738643c7a53b0d13ded137f38eff11`.
Run и sealed verify44 files завершены;402 ->405 classifier fits, warnings0,
unresolved0; новые feature/LR/encoder/calibration fits0, encoder forwards0,
optimizer steps0, reserve24 сохранён.
Grant исчерпан, claim и artifacts сохраняются; повтор/outer follow-up не разрешены.

| Fold | A02 inner Macro F1 | Retrieval inner Macro F1 | Delta | Inner promotions |
|---|---:|---:|---:|---:|
|0|0.598882|0.598882|0|0|
|1|0.591019|0.591019|0|0|
|2|0.589407|0.589407|0|0|
|Mean по folds|0.593103|0.593103|0|0|

Class1/3 TP gain0 во всех folds; screening gate failed. Fixed routed kNN5/3-vote
policy не сработала ни на одной inner строке. Это не доказательство отсутствия
rare neighbors, плохих native labels или недостижимости targets. Менять k/votes
по этим результатам нельзя. Inner mean не сравнивается напрямую с A02 outer OOF0.652255.

Train promotions0/3/0; в fold1 train Macro снизился0.927165 ->0.924703.
Средние train/inner Macro0.919773/0.593103, gap0.326670. General A02 остаётся
in-sample на train, только retrieval исключает собственную frozen group. Поэтому
gap не является изолированным overfit effect retrieval. A02 natural CE gaps
0.186953/0.203829/0.211857, weighted gaps1.483098/1.736607/1.553011 показывают
существенное расхождение train/inner; epoch curves и independent validation нет.
Fused CE/confidence/probability остаются null.

Fresh A02/C02 load/matrix/inner prediction parity прошли до bank fits. Для каждого
нового bank сохранён настоящий pre-save probe и save/load parity того же probe;
это не полный all-record reload replay или ретроспективное pre-save evidence A02.
Job monitoring/cleanup прошли для3 workers: sampled tree peak RSS около835-852MiB,
elapsed180-194s/fold. Job committed bytes и launcher RSS учитываются отдельно;
historical F0 enforcement остаётся unverified. Ассистент проверил только sealed
aggregate/technical JSON hashes, не открывал CSV/cache/models и не запускал ML.

Следующий допустимый шаг: zero-fit preparation R7-U02 predicted-Category context.
До решения о15 classifier +12 feature fits нужны fixed group cross-fit membership,
class coverage и ancestry preflight. True Category и global historical OOF не
используются как готовый runtime input. Дополнительные fit не разрешены; Category
gate не смягчается. Endava/overall acceptance_not_met, nested not_run и закрытые
Endava validation/final сохраняются; Polaris bundle/ZIP не меняются.

<a id="endava-finalization-plan"></a>
### Единый план завершения Endava и момент nested verification

R7-U02 сам по себе проверяет только Urgency и не закрывает Category0.72.
Подтверждённого способа гарантировать цели за один run нет. Ни текущие scores,
ни решение о последнем research cycle не дают статуса acceptance_met.
Предлагается один пакет с последовательными условиями остановки; новых grants нет.

| Шаг | Конкретная проверка | Fit budget/status |
|---|---|---|
|Category C03, completed failed screen|Проверена одна равная смесь raw probabilities R6-A02, R4-EC02 и R2-EC01. ID/fold/class/ancestry и historical metric checks пройдены; weights1/3 без поиска|0 fit; Macro0.639829 против A02 0.652255, minimum/gate failed. Условие продолжения не выполнено|
|Urgency U02|Собственные group-cross-fitted Category probabilities, затем Urgency head; полное preparation/test/preflight в одном implementation пакете|Предложено15 classifier +12 feature fits; отдельный grant, запуск только при перспективном Category результате|
|Oracle/E2E|После Oracle screening добавить общий matched predicted-Type gate для control/challenger; оценить U0 FN/FP, precision/FPR и полный scope|Отдельное предложение3 Type +3 feature fits; истинные Type/Category не runtime inputs|
|R7.5 nested|Заранее закрепить shortlist и весь алгоритм выбора; воспроизвести необходимые upstream/features строго внутри inner train|Reserve24 inner fits сохранён; точный dependency/job ledger и outer refits требуют отдельного решения|
|R7.6 delivery|Только после выполнения minima и необходимых проверок: full-train artifacts, parity, formal freeze; затем отдельное validation permission|Новые budgets и lifecycle grants ещё не выделены; final закрыт до №13|

C03 является новым research candidate, не принятой моделью. Проверяются прежний
registry и общий recipe claim; полная историческая эквивалентность всех методов
не утверждается. R6.1 уже исследовал class multipliers
и urgency thresholds; эти grids не повторяются. Equal raw-probability mix не
считается calibration. Global OOF допустим здесь только для adaptive comparison
фиксированной смеси, не для обучения stacking и не как independent acceptance.
При несовместимости scores не пересчитываются модели и не исключаются строки.
При отсутствии результата, поддерживающего Category minimum, U02/nested автоматически
не запускаются. Неуспех этого пути не доказывает недостижимость целей для других методов.

Nested protocol проектируется сейчас, исполняется после фиксации кандидатов/правил
и до нового Endava full-train/freeze/validation. Он оценивает весь алгоритм выбора,
а не только заново обученный победитель. Его результаты не используются для нового
поиска вариантов без открытия следующего research cycle. Historical outer folds
уже многократно использовались: последующий nested report не становится untouched
independent test и не устраняет задним числом всю adaptive selection историю.

Проверен historical config R6: `R6.2_inner_max=24`, extra outer refits и neural inner
fits требуют separate approval. Это не общий бюджет всего финального пакета.
Для stacking отдельно считаются Category, Urgency, Type и feature fits на каждом
уровне; вместимость в24 не предполагается. Старые receipts/claims и Polaris F4/H
не меняются; Polaris nested остаётся deferred/not_run. Текущий счёт405/reserve24.

Методическая основа: [nested CV](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html)
разделяет inner selection и outer evaluation; [stacking](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.StackingClassifier.html)
требует подходящих upstream predictions. Это основания protocol, не прогноз gain.

<a id="r7-category-mix-implementation"></a>
#### C03: один zero-fit action и sealed verify подготовлены

В существующем CLI добавлены `research category-mix --id endava-r7-category-mix-v1`
и `research category-mix-verify --id endava-r7-category-mix-v1`, без нового runner.
Первый action сразу проверяет inputs и считает единственную fixed mixture; отдельной
цепочки preparation stages нет. Shared claim/attempt/failure запрещают незаявленный
повтор. Original runs/labels/groups/folds не меняются; policy405/reserve24.

Проверяются3 pinned manifests, candidate/registry identity, frozen train/fold hashes,
training-derived W03/A02 weights, archived source bytes и original pooled/fold
confusions. Это metadata/weight/source ancestry, не полный replay fit receipts.
Скоры приводятся по native class names, exact full-train ID order сохраняется;
9 unsupported Category rows остаются в локальном output с evaluation flag=false.
New fits/feature fits/encoder forwards/model loads0; models/cache не читаются.

Выход содержит pooled и fold Macro/per-class metrics, paired rescue/harm,
descriptive complementarity и natural/weighted OOF CE. Для всех моделей CE
использует одну и ту же A02 weight map из соответствующего outer train.
Training CE/gap=null, epoch curves отсутствуют. Raw mixture не калибрована.
Прежний Category screening применяется без смягчения. `supports_next_budget_review`
требует также pooled Macro>=0.72; даже true не разрешает Urgency/nested автоматически.

Verify проверяет sealed metadata/source и private output hash, не перечитывает
original train/folds или historical scores. Пользователь выполнил322 tests: OK за
47.471s, включая21 новый synthetic contract; evaluation и sealed verify завершены.
Ассистент выполнил только source/metadata checks;181 прежних definitions, включая
scientific core/F4/G1/G2, сохранены. Acceptance_not_met и закрытые scopes не меняются.

<a id="r7-category-mix-results"></a>
#### C03: minimum/gate failed, условное продолжение остановлено

Execution `endava-r7-category-mix-v1`, manifest SHA-256:
`47e0c8ec108594720c596b9fb4c93a5b1262d88d6b7a41b011f51f04cec4361f`.
33995 frozen rows/32443 groups сохранены;33986 Category rows оценены,9 unsupported
остались с исходными labels. New fits/feature fits/encoder forwards/model loads0;
405 completed fits, reserve24/nested not_run. Claims и исторические runs не меняются.

| Metric | R6-A02 | C03 equal mix |
|---|---:|---:|
|Pooled adaptive OOF Macro F1|0.652255|0.639829|
|Accuracy|0.870947|0.872447|
|Class1 TP / support51|7|4|
|Class3 TP / support97|28|19|
|Class12 TP / support32|23|23|
|Natural OOF CE без L2|0.420152|0.409930|
|Weighted OOF CE, same train-derived A02 maps|1.548648|1.612413|

Macro delta=-0.012426; Macro ниже A02 во всех3 folds, все5 screening checks=false.
Changed769/rescued356/harmed305, net+51 correct predictions. Улучшение accuracy и
natural CE не компенсирует худшие rare-class metrics, Macro и weighted CE.
Training CE/gap и epoch curves отсутствуют; отсутствие overfit не утверждается.
Descriptive complementarity:895 A02 errors исправляет хотя бы один другой base,
3491 eligible rows неверны у всех трёх. Это не работающий router, верхняя граница
Macro или основание для подбора labels/weights. Такой поиск не выполнялся.

`category_minimum_observed=false`, `supports_next_budget_review=false`.
По заранее заданному stop condition финальный recovery proposal остановлен на
Category. U02 15+12, Type3+3, nested, Endava artifacts/freeze/validation автоматически
не открываются. C03 не повторяется; новые weights/thresholds не подбираются.
Это отказ конкретной конфигурации, не доказательство невозможности иных моделей.

R6-A02 сохраняется historical research reference, не принятым Endava artifact.
Endava и overall dual-profile acceptance остаются acceptance_not_met. Следующее
Endava исследование потребует нового проверяемого основания/отдельного решения;
codebook/field chronology и связанная с source SHA lineage остаются открытыми.
Подготовленные Polaris bundle/H ZIP и frozen splits не меняются. Условие для
расходования nested reserve не выполнено; статус не превращается в completed.

<a id="r7-category-context-preparation"></a>
### U02: продолжение по запросу пользователя, без нового обучения

Умут явно попросил продолжать приближение к F1/recall targets после C03 fail.
Это новое направление research, а не изменение failed gate, minima или acceptance.
Category reference остаётся R6-A02 с adaptive OOF Macro0.652255; gap до0.72 равен
0.067745. При неизменных остальных8 классах суммарный F1 gain Class1/3 должен быть
0.677452: это арифметический сценарий, не прогноз или learnability bound.

Urgency references нельзя склеивать: R4-EU04 Macro0.559321/Oracle recall0.563621,
R6-A06 Macro0.525148/Oracle recall0.789923. При support1171 нужен TP>=937;
у A06 TP925, ещё12 до Oracle recall0.80. Его E2E TP913 требует ещё24, но Macro gap
0.194852 остаётся большим. Эти targets не сводятся к выбору одного recall threshold;
R6.1 threshold grids не повторяются. Новых accuracy evidence пока нет.

В существующем CLI подготовлены `research category-context-prepare --id
endava-r7-category-context-v1` и `research category-context-verify --id
endava-r7-category-context-v1`. Preparation сохраняет прежние Oracle T0/I0,
расширяет тот же group-rank boundary на все Type и назначает группы T в3 upstream
CF parts до Category eligibility. Каждый CF train исключает всю query group,
outer fold и I; все training rows предсказываются ровно один раз. Category0/2/10
не переименовываются и сохраняются в Urgency/context rows.

До fit проверяются support всех10 Category classes, own-training weights,27 planned
operation identities и связь со старыми control IDs/matrices/scores. Проверяются SHA
трёх старых LR и шести CSR files, E0 cache/IDs/header, без model loading/inference.
Model restoration, numerical matrix replay, resource feasibility и полный fit
equivalence audit ещё не подтверждены. Старые control/feature fits не повторяются.

Предложено15 classifier fits (12 Category +3 Urgency) и12 новых CountVectorizer
fits только внутри своих Category train scopes. Downstream Urgency сохраняет
прежние sparse/semantic matrices и W03; Category probabilities приводятся по10
колонкам, row L2 и multiplier0.25, без global renormalization/scale search.
True Category/Type и global historical OOF не становятся input features.

Preparation завершена пользователем:340 tests OK за57.484s, prepare/verify без fit.
Manifest `20e1fcdb35fa03c0ebe7ae0716f7dd4b3786159b254c4d700ca552557b24fab1`.
Исторический prepare сохраняет allocated0/current405/reserve24, training_ready=false
и training_runner_implemented=false; последующая реализация не меняет этот receipt.
Tests/prepare/verify ассистентом не запускались; выполнен только static review.
Inner E2E требует отдельного Type3+3 решения, nested остаётся not_run; Endava
validation/final и deployment закрыты, overall acceptance_not_met и Polaris ZIP сохранены.

#### U02 runtime и последующее разрешённое выполнение

В том же CLI добавлены runtime-preflight/verify, authorize, run/run-verify. Новых
runner или Markdown files нет. Пользователь выполнил368 tests: OK за103.887s,
включая28 новых contracts. Actual control probes0/1/2 и sealed runtime verify
завершены. Ассистент проверил только source/metadata и сохранность прежних definitions.
Runtime manifest SHA-256:
`d3cf40dd45d633d6c1501e51a0473f91ae26a0ca9d08584d4906ff29f4c3a9b6`.

Preflight запускает3 zero-fit control probes: проверяет historical SHA до joblib,
восстанавливает старые CSR, сверяет class order/parameters, train/inner probabilities,
metrics и CE с сохранёнными control scores. Все fit APIs заблокированы. Каждый probe
загружает1 старый classifier; это3 model loads, не обучение. Результат фиксируется
отдельным immutable runtime receipt. Он не разрешает fits, freeze или validation.
Подтверждены class/parameter/CSR и prediction/metric/loss parity трёх controls.
Семь текущих execution sources совпадают с runtime snapshots. Предварительная
совместимость control не доказывает ресурсную выполнимость новых fits или полный
historical fit equivalence. Старые модели не переобучались, training claim отсутствует.

После отдельного точного grant предусмотрено27 процессов:12 CountVectorizer fits
и15 LR fits, по1 операции в процессе. Windows Job monitor ограничивает каждый worker
180s и2GiB process-tree RSS,1 thread. Start/return receipts fsync сохраняются до
serialization; warnings, timeout или последующая ошибка останавливают весь run.
Возвращённый fit учитывается даже при ошибке сохранения. Unresolved work не получает
ложный статус zero-fit; shared claim нельзя обойти сменой runtime/run ID.

Каждый upstream vocabulary/Category LR учится только на своём eligible train;
CF probabilities для T0 исключают всю query group. FULL upstream предсказывает I0.
Исторические control matrices неизменны, добавляются10 probabilities с row L2*0.25.
Ни true Category/Type, ни global historical OOF не используются как runtime features.
Новые artifacts имеют собственные pre-save probes/fresh reload checks; это не
ретроспективное доказательство historical pre-save parity. За run загружаются18
classifier objects (15 новых reloads +3 старых controls) и12 feature objects.

После каждого classifier выводятся final train/inner natural и weighted CE без L2,
оба gap, Macro и n_iter. Это final gap diagnostics, не epoch curves и не доказательство
отсутствия overfit. Matched Oracle screening сохраняет прежние5 проверок; отдельный
U02 не закрывает Category minimum, E2E или independent acceptance. Pooled independent
OOF не строится: inner cuts пересекаются. Новые Type/outer/nested fits не разрешаются.

При полном разрешённом выполнении:405+15=420 classifier fits и12 feature fits отдельно;
До отдельного grant оставалось405 и budget0. Последующее выполнение приведено ниже.
Reserve24/not_run, targets0.72/0.80, labels/groups/splits, failed C03 и Polaris
bundle/ZIP сохраняются. Endava/overall acceptance_not_met.

#### U02: завершён, screening не пройден

User execution `p097r7u02-20261129-context-v1`, manifest SHA-256:
`24ef1209be8b7ae17af4771384e030d3d25439c6f7f989123426db99059fe4b5`.
Отдельный grant4e9bd4dd…e1284 использован:15 classifier +12 feature fits,27/27
operations returned, unresolved0, warnings0. Current420, unused nested24/not_run.
User run-verify проверил314 files без нового fit, model loading или dataset replay.
Ассистент сверил только known manifest/report/worker JSON metadata и их SHA.

| Fold | Control Macro | U02 Macro | Control U0 recall | U02 U0 recall | Delta FN | Delta FP |
|---|---:|---:|---:|---:|---:|---:|
|0|0.543774|0.552886|0.508571|0.548571|-7|+8|
|1|0.563801|0.561032|0.612676|0.626761|-2|+3|
|2|0.550779|0.552876|0.500000|0.500000|0|-4|

Mean Macro0.552785 ->0.555598 (delta+0.002813), mean Oracle AP0.421386 ->0.423749
(+0.002364). Четыре screening checks=true; no_extra_U0_FP=false. В этих overlapping
inner occurrences FN меньше на9, FP больше на7; это не9 уникальных спасённых заявок,
не независимый pooled OOF и не основание менять gate. Endava minimum0.72/recall0.80
не подтверждены, E2E не измерен, automatic promotion=false, Type/outer fits не открыты.

Urgency mean train Macro0.779166, inner0.555598; natural CE gaps0.225183/0.249238/
0.237100 и weighted CE gaps0.271537/0.282568/0.294977. Generalization gap сохраняется;
epoch curves отсутствуют, отсутствие overfit не доказано. Category FULL inner Macro
0.660616/0.579193/0.596379 не заменяет historical A02 outer OOF0.652255: scopes разные.
В FULL inner Class1 TP1/6,1/9,1/7; Class3 TP5/13,4/11,4/14. Редкие классы остаются
слабым местом, их business semantics/human label verification не подтверждены.

Все27 actual worker cleanup checks=true; максимальный sampled process-tree RSS
784.57MiB. Это текущий U02 resource evidence, не historical F0 training peak или
unique physical memory. Завершённый опыт не повторяется; claim и artifacts сохраняются.

В существующий CLI добавлены `category-context-review` и `category-context-review-verify`.
Подготовлены14 synthetic contracts;382 tests и actual review ещё ожидают user run.
Review читает18 train-only saved score JSON и27 worker metadata, без model/cache
bytes, original train CSV, новых predictions, fit или threshold search. Он сверяет
loss/metrics, rescue/harm и новые/устранённые U0 FP, описывает strata по native и
predicted Category. Native labels используются только для descriptive audit,
не runtime input, causal proof или human-verified semantics. Числа overlapping
occurrences и unique query rows разделены. Verify перечитывает sealed report,
source/parent metadata, без score/model/cache replay. Нового бюджета нет; nested
кандидат не финализирован. Polaris H и dual-profile acceptance scope сохранены.

<a id="endava-last-fixed-cycle"></a>
### Последний фиксированный метод и закрытие исследования

Умут решил завершить исследование ближайшим результатом после одного отличающегося
подхода. Это не снижение minima0.72/0.80 и не разрешение validation/final/deployment.
Стартовый счёт420. CLI cycle prepare/repair, exact grant, run и sealed verify завершён;
итог429. [Измеренный результат](#endava-final-results).
Старые claims, успешные/failed experiments и Polaris bundle/H не меняются.

**Метод:** text-only binary CountVectorizer(word1,2, min_df2, cap60000), собственный
SelectKBest(chi2,k=min(1024,vocabulary)) и HistGradientBoostingClassifier. Это новая
совместная feature/classifier recipe, не изолированная оценка эффекта дерева.
Нет encoder/cache, sampling, calibration, workflow fields или native target inputs.
Selector использует только native labels своего training scope, без sample weights;
loss HGB получает own training weights: Category A02, Type/Urgency inverse-frequency
power0.75/mean1. Labels/groups/folds не меняются, новый split не создаётся.

Одна конфигурация для трёх heads: learning_rate0.05,128 iterations,7 leaves,
depth3,min_leaf5,L2=5,max_bins2,seed42,early_stopping=false,validation_fraction=null.
CountVectorizer/selector учатся заново внутри каждого собственного outer train;
Category0/2/10 исключаются только из обучения/оценки Category и остаются в query rows.
Urgency учится на native Type0 и предсказывает все query rows. E2E использует predicted
Type gate; true Type нужен только для Oracle evaluation, true Category не feature.

| Этап | Classifier fits | Feature fits |
|---|---:|---:|
|3 frozen folds x Category/Type/Urgency|9|18|
|Full train только выбранных новых heads|0-3|0-6|
|Максимум всего|12|24|

Starting420, conditional completion429-432. Неиспользованный full-train budget
истекает, дополнительный research cycle не открывается. Model-internal LabelEncoder/
histogram binning и selector-internal LabelBinarizer не являются отдельными candidate
fits. Каждый из трёх внешних learned steps имеет fsync start/return receipt.
Windows Job ограничивает весь head process600s и2GiB sampled tree RSS,1 thread;
warning/exception останавливает run, returned fits учитываются до serialization.
Claim не удаляется, автоматического retry нет.

Критерий «ближайший» фиксируется до запуска: сумма квадратов положительных относительных
дефицитов пяти прежних targets. Далее худший дефицит, E2E FP, меньше новых heads,
стабильный ID. Равные веса targets не являются business FN/FP costs. Macro и оба recall
одной Urgency строки не заменяются лучшими числами от разных кандидатов. В ranking
попадают complete historical same-Type-gate profiles; Oracle-only evidence показывается
отдельно. По этому правилу historical reference включает Category R6-A02, Type
ET-F03-W04-R00-M01-N00 и Urgency R6-A06; его Macro/recall trade-off сохраняется.
Новый независимый Category head можно сопоставить с прежней Type/Urgency парой;
новая Type/Urgency пара оценивается совместно на всех original frozen OOF rows.
Результат не обязан быть новым методом: худший новый кандидат не вытесняет прежний.

Для каждого head сохраняются train/outer natural и weighted CE без L2, gap,
per-class metrics и post-fit staged inference curves на stages1,16,...128.
Curves не являются online optimizer loss; outer labels не выбирают checkpoint.
128 stages закреплены заранее. Новые full-train text pipelines содержат vectorizer,
selector и HGB, принимают только subject/text, имеют uncalibrated probabilities,
настоящий pre-save probe, fresh reload и independent-process loading. Batch/single,
order, deterministic inference и corruption rejection проверяются на synthetic inputs,
не считаются accuracy evidence. Bundle byte identity и extracted-runtime inference
различаются; extracted bundle runtime import пока не проверяется.

Nested остаётся not_run, reserve24 сохранён. Для фиксированного нового метода нет
inner hyperparameter selection; сравнение с многократно адаптированным историческим
OOF всё равно не является independent acceptance. Nested не повысит score само по
себе и не отменит задним числом прежний selection bias. [Методическая основа](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html).
[HGB, sample weights и staged probabilities](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html).

Run закрывает исследование даже при acceptance_not_met. Локальный итоговый ZIP
содержит HTML report, five-target ranking, recipe/dependencies/resource evidence,
runtime source allowlist и только выбранные новые full-train pipelines. Historical
heads остаются evidence references, не выдаются за materialized full-train models.
Это research package, не R7.6 accepted serving bundle, formal freeze или deployment.
CSV, row-level predictions, secrets и личные инструкции не включаются. Модели и
источники имеют SHA; joblib требует доверенных fingerprints до загрузки. Оригинальные
artifacts не перезаписываются. Sealed verify хеширует outputs/ZIP без model loading,
inference или original dataset replay.

Prepare завершает/переиспользует предыдущий U02 zero-fit review;
отдельной серии маленьких запусков не требуется. Добавлены26 synthetic contracts
последнего cycle; suite408 tests пользователь выполнил до schema repair.
Ассистент выполняет только static/source/metadata checks, ML/tests не запускает.

#### Исправление schema и продолжение незавершённой preparation

408 tests прошли за192.237s, но real reconciliation содержит84 completed outer,
11 recorded outer и5 overlapping-inner строк без status. Прежний reader ошибочно
обращался к status каждой строки. Исправление отделяет scopes, допускает recorded
outer aggregates с сохранением исходного lifecycle и читает wrapped oracle metrics.
Отсутствующий status у outer evidence теперь вызывает понятную schema error.
Original rows, labels, recipe и selection criterion не меняются.

U02 review завершён, manifest5cc2b1c881c14b9741bac0dd7c4c42bc7bb1782352e8eade8bb66726c82720b9.
3948 fold occurrences: changed153, rescued58, harmed56; U0 rescued15/lost6,
new FP41/removed FP34. Это overlapping occurrences, не unique independent cases.
Новых fits/model/cache reads не было; completed420/reserve24/not_run.

Final attempt и failure сохранены без изменения: SHA cc144890…c93b2a иf985acd0…0ab4.
На момент отказа preparation receipt, training authorization/claim и run-started отсутствовали.
`research final-cycle-repair --id endava-r7-final-cycle-v1` разрешён только для этой
известной zero-fit status failure при неизменном recipe и отсутствии training grant/claim.
Он требует completed U02 review, переиспользует его sealed verification, не повторяет
score audit. Recovery записывается отдельно, связывает original hashes и новый source;
обычный prepare не обходит failed attempt. Повтор completed repair запрещён.

Добавлены12 synthetic regressions; всего420 tests, либо38 focused `-k Final` вместе
с26 прежними final-cycle tests. Они ещё не запускались ассистентом. Выполнены AST/
compile/source checks:268 прежних definitions из исходника перед failure сохранены,
кроме schema reader, preparation/recovery verification и CLI routing; classifier,
tokenizer, recipe, цели и бюджеты прежние. Training запускает только пользователь
после отдельного прежнего exact12+24 console grant.

<a id="endava-final-results"></a>
#### Результат последнего cycle: исследование закрыто (29.11.2026)

Пользователь выполнил38 focused tests: OK за27.660s, explicit zero-fit repair,
console authorization, run и sealed verify. Исходные failure/attempt и completed
U02 review сохранены. Run `p097final-20261129-v1`, manifest SHA256
`4e11519018273a7261f6857fb1bdb1bd3700185c3b13c1f7cd49c4ab9b512ce2`.
Статус `research_closed_targets_not_met`:9 classifiers и18 feature fits завершены,
warnings0/unresolved0, total429. Новые full-train heads не выбраны;3 условных refit
не запускались, их budget истёк. Следующий research cycle не разрешён.

| Метрика | Цель | Новый chi2/HGB | Сохранённые historical references |
|---|---:|---:|---:|
|Category Macro F1|0.72|0.444287|0.652255 (R6-A02)|
|Type Macro F1|0.72|0.972498|0.991122 (ET-F03-W04-R00-M01-N00)|
|Urgency Oracle Macro F1|0.72|0.523918|0.525148 (R6-A06)|
|Oracle U0 recall|0.80|0.473954|0.789923 (R6-A06)|
|E2E U0 recall|0.80|0.446627|0.779675 (R6-A06, historical Type gate)|

Выбран `HIST-R6-A06` из5 complete comparison profiles: normalized squared shortfall
0.082896 против0.582023 у полностью нового профиля. Urgency Macro и recall относятся
к одному A06, без подстановки лучшего Macro от другого кандидата. Historical колонки
являются metadata composite отдельных heads, не новым row-level replay единого graph.
Это ближайший профиль по закреплённому правилу в данном comparison set, не доказательство
глобального оптимума или исчерпания всех методов. Более сильный historical Oracle-only
Macro не заменяет complete E2E evidence. Oracle AP у выбранной ссылки не представлен
в sealed final comparison metadata и остаётся там null. Дополнительно исходный
SHA-pinned R6.3 report подтверждает A06 AP0.430931; это source-level дополнение
ниже, без переписывания final run/ZIP. AP нового метода0.376697 не подставляется вместо него.

У A06 E2E U0: TP913, FN258, FP2183, precision0.294897, FPR0.066506.
Oracle: TP925, FN246, FP2183, precision0.297619. Близость recall к0.80 достигнута
при большом числе ложных тревог; соответствие operational FN/FP costs не установлено.
Urgency Macro0.525148 остаётся существенно ниже0.72, поэтому «почти принят» не заявляется.

У нового Category Class1 TP8/FP1203, F1=0.012678; Class3 TP60/FP6001, F1=0.019487.
Рост rare recall не компенсировал ложные срабатывания. Для трёх Category folds
weighted CE gaps0.520127/0.430502/0.398491; train Macro0.488-0.503 и outer0.444-0.447
низки одновременно. Это не подтверждает, что единственная проблема была overfit.
У Urgency natural CE gaps0.040911/0.053355/0.040187. Train/outer и staged curves
сохранены; отсутствие overfit или learnability ceiling не доказаны. Checkpoint search
по outer labels не проводился.

Все9 worker cleanup подтверждены. Максимальный sampled process-tree RSS668.27MiB,
время одного head19.85-150.84s. Это sampled RSS, не unique physical memory;
старый F0 resource enforcement по-прежнему не подтверждён. Reserve24 сохранён,
nested=`not_run`: отдельного inner selection для fixed recipe не было, а последующий
nested не повысил бы измеренные scores и не устранил бы прошлую адаптацию OOF.
Независимой оценки, Endava freeze/validation/final/deployment этот cycle не разрешал.

Research ZIP `Endava_Final_Research_p097final-20261129-v1.zip`,12 файлов, SHA256
`ba2a806d85022877787c3dadf25c54fe8513d1c06c152489ecb0bac1450f127a`.
Внутри HTML, aggregate results, recipe/dependencies, evidence links и source allowlist.
Моделей нет: выбранные heads исторические, а не новые full-train artifacts.
Independent-process reload выбранных новых heads не запускался (их0), extracted-runtime
inference не проверена. Это research evidence archive, не R7.6 accepted serving bundle.
Endava и overall dual-profile остаются `acceptance_not_met`, targets прежние.
Polaris F4/G1/G2/H и исходный ZIP сохранены. Следующий отдельный этап курса: №10,
API/adapter/UI integration с сохранением ограничений Endava и SVC confidence=null.

<a id="endava-final-selection"></a>
#### Окончательный выбор исследовательских references

По запросу Умута29.11.2026 завершён document-level selection review. Использованы
95 historical aggregate records с объявленным scope outer_adaptive_train_OOF
исходного reconciliation, результаты последующих screening и завершённого final cycle.
Row-level comparability заново не проверялась. Это не429 разных finalists:
счётчик включает fold fits, controls и другие задачи проекта. Inner means не
ранжируются вместе с pooled outer OOF. Новый fit, score replay, threshold search
и formal freeze не выполнялись; общий счёт429, nested reserve24/not_run.

| Задача | Основной reference | Почему выбран | Ограничение |
|---|---|---|---|
|Category|R6-A02|Наибольший сопоставимый pooled outer Macro0.652255; Weighted0.873434, n33986|Ни minimum0.72, ни надёжное распознавание Class1/3 не достигнуты|
|Type|ET-F03-W04-R00-M01-N00, LinearSVC|Наибольший сопоставимый Macro0.991122; Weighted0.992758, n33995|Gate также ошибается: Type0 FN148/9713; margin не probability|
|Urgency|R6-A06|Максимальный найденный Oracle U0 recall0.789923 и ближайший complete profile по прежнему five-target shortfall rule|Oracle Macro0.525148 и E2E recall0.779675 ниже minima; E2E precision0.294897|
|Urgency, reference по F1|R4-EU04|Наибольший сопоставимый Oracle Macro0.559321|Не второй активный router и не часть гибридного выбора; E2E U0 recall0.555935|

**Category.** Следующие outer результаты: A01=0.645445, A03=0.643174,
H01=0.641756, R4-EC04=0.639394, MLP C01=0.619513; новый HGB=0.444287.
A02 использует прежний sparse/frozen-embedding hybrid LR и множитель4 для Class1/3
в training weights. Эти labels не менялись, oversampling из этого не следует.
У выбранного A02 Class1: support51, TP7/FP32/FN44, recall0.137255/F1=0.155556;
Class3: support97, TP28/FP49/FN69, recall0.288660/F1=0.321839.
Class12: support32, TP23/FP2/FN9, F1=0.807018. Локальные specialists не добавляются
поверх A02 без нового проверенного fusion rule; failed experiments сохраняются.

**Type.** Следующий LR reference ET-F03-W04-R02-M00-N00 имеет Macro0.989907;
его разница с SVC около0.001215 не сопровождается заявлением statistical significance.
Для выбранного SVC Type0 precision0.989858, recall0.984763, TP9565/FP98/FN148.
Type0 используется как prediction-time gate, native Type/Category не runtime inputs.
Дополнительные calibration/refit не открываются.

**Urgency.** Ниже все четыре строки взяты из одного исторического R6.3 report,
с общей цепочкой `ET-F03-W04-R00-M01-N00 + urgency candidate`. Macro/Oracle AP
измерены на9713 native Type0, E2E U0 на33995 rows с support1171. Разные scopes
названы явно; четырёхклассовый conditional Macro не подменяет Oracle Macro.

| Candidate | Oracle Macro | Oracle U0 AP | Oracle U0 recall | E2E U0 recall | E2E precision | E2E TP/FN/FP | E2E FPR |
|---|---:|---:|---:|---:|---:|---|---:|
|R4-EU04|0.559321|0.437002|0.563621|0.555935|0.384071|651/520/1044|0.031806|
|R6-A04|0.549649|0.434444|0.651580|0.643040|0.345571|753/418/1426|0.043444|
|R6-A05|0.542836|0.432648|0.714774|0.705380|0.325967|826/345/1708|0.052035|
|R6-A06|0.525148|0.430931|0.789923|0.779675|0.294897|913/258/2183|0.066506|

A06 наследует R4-EU04 hybrid LR, увеличивая training weight U0 в3 раза.
При добавлении EU04 к document-level сравнению тем же shortfall rule получаются
0.239035/0.137746/0.094737/0.082896 для EU04/A04/A05/A06 соответственно:
основной выбор A06 не меняется. Sealed final decision по-прежнему содержит свои
исходные5 profiles; новый calculation не выдаётся за другой execution result.

Относительно EU04 A06 находит262 дополнительных U0 и добавляет1139 ложных U0.
Для упрощённой binary U0 cost модели разница равна1139*C_FP -262*C_FN:
A06 дешевле лишь при C_FN/C_FP>4.3473. Реальные costs не заданы; экономический
оптимум не заявляется. A05 остаётся документированным промежуточным trade-off,
а не автоматически выбранным вариантом. При support1171 point recall>=0.80 требует
TP>=937: A06 недостаёт12 Oracle TP и24 E2E TP. Эти числа не являются планом
подгонки threshold или обещанием будущего gain. Отставание Category/Urgency Macro
от0.72 составляет0.067745/0.194852; minima не снижаются.

Источник дополнения: `runs/p097r6asym-20261127T140238Z-2f5743fb/report.json`,
manifest SHA256 `81fbb0697e71a762bc63b72b9535c073583c9df66d305c6dc6966443b3806cc4`.
Проверены manifest pin и hashes report/A02/A06 metadata, без model deserialization,
нового inference или dataset replay. Исходный final run manifest4e115190…12ce2,
research ZIP ba2a806d…f127a, claims и Polaris bundle/H не изменялись.

**Решение о закрытии:** Category A02 + Type SVC + Urgency A06 сохраняются как
итоговый research reference profile. EU04 остаётся F1 comparison reference;
его F1 не объединяется с recall A06. R7 research закрыт, новые experiments,
specialist fusion, calibration, nested и refit не запускаются. Полноценный Endava
serving bundle не подготовлен; R7.6 acceptance, Endava freeze/validation/final и
deployment не разрешены. Endava/overall dual-profile=`acceptance_not_met`.
№9 Polaris package готов с прежними ограничениями, последующий этап №10 остаётся
интеграцией; выпуск неподтверждённого Endava predictor из этого решения не следует.
