# 9.7.R6.6: Data-centric Learning, анализ альтернатив и проект решений

**Приоритетное уточнение пользователя 28.11.2026:** AI review принят только как AI evidence. Перед B обязателен [R6.6.A+ quantitative audit](r66-a-plus-quantitative-design-20261128.md), включая urgency и sampling alternatives. Предложенный ранее S3/CE не выбран окончательно. [Extended roadmap](r6-extended-roadmap-20261128.md) добавляет отдельные C/D/E и advanced urgency, без автоматического fit budget. Нижний текст сохраняет происхождение раннего draft.

**Обновление 28.11.2026:** пользователь отказался от ручного заполнения. [AI-assisted review 265 текстов и 20 пар завершён отдельно](r66-assistant-review-20261128.md), без human verification и без изменения исходных labels. Ручной review ниже сохраняется как исторический/необязательный вариант. R6.6.B остаётся отдельным proposed training budget, не запущенным assistant.

Дата: 27.11.2026. Статус: **проект следующего этапа, не разрешение на новое обучение**. Документ следует доступному порядку branch-истории: закрытие evidence, разбор причин, альтернативы, рекомендуемый контракт, отдельный бюджет, критерии и решения для review. Это новая разработка плана, не восстановленная дословная стенограмма.

На момент исходного draft была подготовлена только документация. Обновление 28.11.2026: реализован только [zero-fit R6.6.A Review Preparation](r66-review-manual-20261128.md), исходники и synthetic tests ещё не выполнялись assistant. Tests, preflight, выборку, human review, summarize и verification пользователь запускает самостоятельно. Код training R6.6.B не реализован, training budget не утверждён.

## 1. Исходное состояние и связь с предыдущими решениями

OPT-87 задаёт data-centric направление при недостаточности переноса и hierarchy. Он не утверждает автоматически конкретный sampler, loss или дополнительный бюджет. OPT-88-93 остаются неутверждёнными предложениями с неполностью восстановленными формулировками. Ниже используются новые локальные draft IDs R66-P01-P06, без их отождествления с OPT-88-93 и без изменения исторического реестра.

Завершены H и R6.5. Последний run: `runs/p097r65hier-20261127T165039Z-93f4a33b`, manifest SHA-256 `0e826be93078724a655673f722c8fa2390bc322c303c0c7f000b7d46023b9841`. Пользователь выполнил 6 fits и отдельную verification 20 файлов, новые fits при verification отсутствовали. [Закрытие R6.5](r65-hierarchy-results-20261127.md).

| Область | Reference / результат | Значение | Вывод |
|---|---|---:|---|
| Category | A02 Macro F1 | 0.652254827 | Текущий quality reference, ниже 0.72 |
| Category | FT02 direct Macro F1 | 0.576151686 | Обычная BGE adaptation сама по себе не помогла |
| Category | H01 Macro F1 | 0.641756345 | Контроль для нового trained-encoder hybrid |
| Urgency | R4-EU04 Macro F1 | 0.559320638 | Quality reference сохраняется |
| Urgency | R65-HARD Macro F1 / E2E U0 recall | 0.555209849 / 0.544833476 | Цели не достигнуты |
| Urgency | R65-SOFT Macro F1 / E2E U0 recall | 0.545064848 / 0.703672075 | Рост recall оплачивается false alarms |

Учёт: **361 completed 9.7 fits**, classical reserve = 0, **24 reserved nested inner fits не использованы**. Исторические реестры: 131 approved numbered ML decisions, 81 ADR. Новые draft IDs их не увеличивают.

R6.6 здесь относится к Category. Невыполненные Urgency targets остаются открытыми и не исключаются из общей приёмки. Нелинейная Urgency hierarchy остаётся отдельным будущим предложением, её бюджет не включён в этот этап.

## 2. Почему следующий вопрос касается данных и представления

Из [train-only аудита](r6-4-h-audit-20261127.md) и A02:

| Native Category | Поддержка | Frozen groups | A02 TP | A02 F1 | Ошибка всех трёх EC references |
|---|---:|---:|---:|---:|---:|
| 1 | 51 | 48 | 7 | 0.155556 | 44 |
| 3 | 97 | 97 | 28 | 0.321839 | 65 |
| 12, контроль редкого класса | 32 | 27 | 23 | 0.807018 | 9 |

References общих ошибок: R4-EC04, A02, H01. Класс 12 реже классов 1/3, но распознаётся лучше. Поэтому гипотеза «достаточно просто увеличить вес всех редких классов» не считается доказанной.

В H01-соседстве соответствующего outer-train свой класс есть в top-5 только для 9/51 запросов EC1 и 24/97 EC3. Для контрольных EC4/5 это 98/100 и 93/100. Частоты классов влияют на соседство; эти числа не являются верхней границей обучаемости.

В frozen группах обнаружены разные labels: 70 EC групп / 850 строк. Буквальных дубликатов subject/body в проверенном scope не найдено. Следовательно, mixed labels не объявляются автоматически ошибочной разметкой.

При десяти классах Macro F1 равно среднему их F1. Условно, если восемь остальных F1 не изменятся, для подъёма A02 с 0.65225 до 0.72 сумма F1 классов 1 и 3 должна вырасти примерно с 0.4774 до 1.1548, то есть их среднее примерно до 0.5774. Это алгебраический ориентир при сильном допущении, не прогноз: исправление одного класса может ухудшить precision/F1 других.

## 3. Проверяемые гипотезы

| ID | Гипотеза | Какой факт нужен | Что нельзя заключать заранее |
|---|---|---|---|
| H1 | При natural sampling редкие классы редко представлены в optimizer batches | Экспозиция строк/групп/классов в исходном inner-train и проекте sampler | Что повторение создаёт новую информацию |
| H2 | Часть разных labels описывает очень похожие видимые обращения | Локальное сравнение subject/body и исходных labels | Что label нужно автоматически исправить |
| H3 | Полезное различие в тексте есть, но текущее представление его не выделяет | Содержательный review ошибок и контрольных успешных EC12 | Что новая loss гарантирует 0.72 |
| H4 | Различие определяется отсутствующим контекстом или потеряно при обработке источника | Явные контекстные пробелы, наличие/отсутствие первичного codebook | Что это установленный irreducible error или предел качества |

Первичный codebook Category не верифицирован. До его получения нельзя уверенно назвать native code конкретным бизнес-подразделением. По существующей data card источник предварительно очищался от части символов, чисел и контактных сведений. Возможная потеря информации является гипотезой для review, а не разрешением открыть raw unsplit источник или скачать новый dataset.

## 4. Альтернативы и рекомендуемая последовательность

| Вариант | Преимущество | Ограничение / риск | Fit budget | Рекомендация |
|---|---|---|---:|---|
| A. Train-only Error & Learnability Review | Проверяет основания до нового обучения | Человеческий review не заменяет codebook | 0 | Первый шаг |
| B. Group-balanced sampling + обычная CE в encoder | Чаще показывает редкие классы без повторного class weighting | Меняет совместную training policy; возможен overfit редких текстов | 3 encoder + 3 LR | Первый условный training candidate после A |
| C. Group-balanced sampling + исходная W03 CE | Сохраняет старую форму weighted loss | Балансировка sampling и loss может чрезмерно усилить редкие классы | Ещё 3 + 3 | Не включать автоматически |
| D. Group-balanced sampling + importance-corrected W03 | Сохраняет ожидаемую прежнюю weighted objective | Сложнее проверить; меняет экспозицию/дисперсию, но не целевую class mass | Ещё 3 + 3 | Возможная отдельная controlled ablation |
| E. Supervised contrastive learning | Проверяет геометрию class representations | Нужны корректные positive pairs и реальный contrastive batch | Ещё 3 + 3 | После review предыдущего результата |
| F. Hard-negative mining | Фокусируется на смешиваемых классах | Риск label noise и утечки через mining | Ещё 3 + 3 | После отдельного контракта E |

Таблица является инженерной оценкой, не измеренными вероятностями успеха. Результаты long-tail исследований показывают, что балансировка представления и classifier не обязана одинаково помогать; перенос выводов с изображений на Endava не предполагается. [Kang et al., Decoupling Representation and Classifier](https://arxiv.org/abs/1910.09217).

## 5. R6.6.A: конкретный zero-fit review

Новая реализация этого шага должна читать только точный закреплённый train, frozen folds и необходимые manifest-pinned исторические predictions. Используются прежние labels и ID, они не переписываются. Новые split и модели не создаются. Источники: R4-EC04, A02, H01; для сопоставления encoder-выхода FT02, когда это нужно.

### 5.1. Ограниченный набор для одного исполнителя

| Когорта | Правило | Планируемое число записей |
|---|---|---:|
| Все EC1 | Все исходные Category=1 в допустимом train | 51 |
| Все EC3 | Все исходные Category=3 в допустимом train | 97 |
| Редкий успешный контроль EC12 | Все Category=12 | 32 |
| Контроли EC4 и EC5 | По 12 общих правильных и 12 общих ошибочных прогнозов трёх references на класс | До 48 |
| Mixed-label группы | 20 детерминированно выбранных из 70 групп; по 2 строки с разными labels | До 40 |

Основная часть: до 228 записей, с mixed pairs до **268 уникальных ID** после устранения пересечений когорт. Это выборка для review, не новая модельная evaluation sample. Не утверждается, что изучены все 850 строк mixed групп.

Для control cohorts выбирать не более одной строки frozen группы в рамках класса/контрольной части; общий список исключает повтор одного ID. Если квота не набирается, сообщить фактический support, не подменять критерии. Для full EC1/3/12 все строки сохраняются, даже если у них общая группа.

Детерминированный порядок: SHA-256 от фиксированной строки `R66-REVIEW-v1|cohort|class|group|id`. Для mixed группы выбирать два разных native labels в закреплённом числовом порядке, затем по одной строке на label по тому же hash. Порядок выбора не оптимизируется по удобству примеров.

### 5.2. Что человек фиксирует по каждому примеру

- Понятна ли наблюдаемая тема subject/body: yes/no/uncertain.
- Есть ли смысловое отличие от соседнего сравниваемого обращения: yes/no/uncertain.
- Требуется ли отсутствующий бизнес-контекст: yes/no/uncertain, с коротким обоснованием.
- Известна ли семантика native code из первичного источника: verified/unknown.
- Похоже ли различие на шаблонную или лексическую вариацию: yes/no/uncertain.
- Достаточно ли данных для вывода: sufficient/insufficient.
- Итог наблюдения: visible_distinction / context_missing / unresolved_overlap / semantics_unknown / insufficient_evidence.

Наблюдение не является новым target label. Поле correct_category не заполняется предположениями. Если semantics_unknown не позволяет проверить правильность labels, это фиксируется явно. Не использовать true sub_category, business_service, urgency, impact или ticket_type как скрытые признаки Category-модели.

### 5.3. Артефакты и privacy

Предлагаемые будущие артефакты: plan.json, review-input.jsonl, review-template.csv, заполненный пользователем review.csv, aggregate-review.json, manifest.json. Они должны создаваться в отдельном новом локальном review-run. Это перечень будущих файлов, не уже существующий результат.

Тексты и ID для чтения человеком остаются локально, в исключённом из Git run. В документацию и передаваемый отчёт входят агрегаты и обезличенные выводы. Не нужно присылать в чат полный корпус или private review-input. Review-run не становится обучающим dataset, не меняет исходные labels и не используется для оценки final quality.

Общий train/OOF уже адаптивно исследуется, и данный review влияет на будущие гипотезы. Поэтому последующий outer OOF остаётся exploratory. Ни ручное чтение, ни новый sampler не устраняют необходимость nested проверки.

### 5.4. Когда переходить к training proposal

Если есть наблюдаемые различия и разумная гипотеза недостаточной экспозиции/представления, рассмотреть B. Если преобладает неизвестная семантика или недостающий контекст, сначала сформулировать конкретный запрос к codebook/контексту, а не объявлять sampler решением. Даже частичный review должен различать просмотренные и непросмотренные когорты. Переход к обучению не автоматический и требует review отчёта и отдельного бюджета.

## 6. R6.6.B: предлагаемый первый training contract

Локальные имена: `R66-BAL01-DIRECT` и `R66-BAL01-HYBRID`, два readout одной training family. Это будущие candidate IDs, не trained models.

### 6.1. Изменение первоначального предложения

В раннем P-EC-BAL предлагалось оставить W03 и менять только sampler. Этот вариант не был утверждён или запущен. Новый рекомендуемый проект: **group-balanced sampler + unweighted encoder CE**, с сохранением W03 у отдельного hybrid LR head на natural outer-train.

Причина: после class-uniform sampling редкие классы уже чаще попадают в обучение. Непосредственное повторное применение inverse-frequency W03 дополнительно увеличивает их вклад. Это не автоматически неверно, но является более сильной политикой, которую нельзя незаметно принять за чистый sampler effect. Рекомендуемый B явно меняет совместную sampling/loss policy. Его сравнение с FT02/H01 не заявляется причинной оценкой одного параметра.

### 6.2. Sampling и objective

Для каждого fold encoder видит только прежний inner-fit, выделенный из outer-train. K=10 исходных поддерживаемых Category. На каждом draw: равновероятно выбрать класс, затем frozen группу этого класса, затем равновероятно строку с выбранным label внутри этой группы. В mixed группе нельзя случайно взять строку другого label.

Для строки i класса c в группе g: `q_i = 1 / (K * G_c * n_cg)`, где G_c и n_cg вычисляются только по данному inner-fit. Сумма q_i равна 1. Вероятности, counts и их hashes сохраняются. Группы не переносятся между fit/holdout/evaluation. Пропущенный training class или некорректная вероятность останавливает запуск.

Sampling с возвращением, N draws на эпоху, N равно прежнему размеру inner-fit, 3 эпохи. Это class balance в ожидании, не обещание равных counts каждого minibatch. Duplicated draws не считаются новыми независимыми записями. Помимо class exposure публикуются unique ID/group coverage, число повторов и максимальная частота повтора по классу.

Encoder CE имеет веса 1 и усредняется по фактическому effective batch, включая последний неполный batch. Нормировать loss по случайному составу minibatch или добавлять скрытые class multipliers нельзя. Model initialization seed сохраняется как в FT02: `90400 + outer_fold`. Sampling stream задаётся отдельно: NumPy SeedSequence `[90400 + outer_fold, epoch, 6601]`, epoch=1,2,3.

Для возможной альтернативы D исходные W03 weights w_i должны корректироваться как `w_i / (N*q_i)`, а не повторно применяться без поправки. Тогда ожидаемая старая weighted objective сохраняется. D не входит в первый budget; эта формула объясняет отличие исследовательских вариантов.

### 6.3. Что сохраняется от FT02 и H01

| Элемент | Контракт |
|---|---|
| Исходный encoder | Тот же локальный pretrained BGE S02, pinned revision; новый старт каждого fold |
| Не использовать как initialization | Уже обученный FT02 или H01, иначе изменится смысл контроля |
| Вход обучения | Прежний combine_text(subject,text), max 256 tokens, без новых полей |
| Адаптация | Full unfreezing, BF16, dropout 0.1, 3 epochs, effective batch 32 |
| Optimizer | Прежний AdamW: encoder 2e-5, head 2e-4, weight decay 0.01, clip 1, warmup около 10% |
| Inner holdout | Точные прежние group-aware split identities, без нового поиска разбиения |
| Checkpoint | Только inner holdout: Macro F1, затем Weighted F1, затем ранняя эпоха |
| Direct readout | Из выбранного checkpoint, без нового отдельного classifier fit |
| Hybrid readout | Selected fold checkpoint -> исходная J02 extraction -> прежний R4-EC04 sparse+LR |
| Hybrid head | Natural eligible outer-train, исходная W03/R02/fusion; без sampler в LR |
| Evaluation | Те же 33 986 допустимых EC записей, все 10 прежних labels |

Для J02 сохраняется известное различие с encoder training input: separate fields и исходные лимиты extraction. Оно одинаково с H01 и не вводится как новая независимая гипотеза. Новый learned global cache запрещён. Outer evaluation не участвует в sampler, loss weights, vocabulary, checkpoint choice или mining. Для hybrid LR разрешён полный eligible outer-train, включая прежний inner holdout, как в H; outer evaluation остаётся отдельно.

Реализация должна быть отдельным adapter/config, без правок manifest-pinned FT02/H01 source. Обучение на всём outer-train после выбора checkpoint не добавляется. Новые normalization, threshold policies, feature selection и calibration не включаются.

## 7. Раздельный бюджет и исполнение

| Подэтап | Реальное обучение | Статус |
|---|---:|---|
| R6.6.A review | 0 fits | Проектируется; пользователь исполняет будущие команды |
| R6.6.B encoder | 3 training sessions | Отдельный proposed budget |
| R6.6.B hybrid LR | 3 classifier fits | Тот же proposed budget B |
| R6.6.B direct head evaluation / extraction | 0 дополнительных fits | Inference учитывается отдельно |
| SCL или HNM | По дополнительным 3 encoder + 3 classifier | Условные будущие отдельные бюджеты |
| Nested verification | 0 в A/B | 24 inner fits сохраняются |

Первый training proposal B = **6 fits**, не 18 и не неопределённый поиск. При полном успешном исполнении B completed total станет 367. Сейчас он остаётся 361. Новые encoder сессии не оплачиваются исчерпанным classical reserve. Любая начатая real attempt фиксируется до запуска; retry после ошибки автоматически не разрешается.

CPU: исходный .venv Python 3.15.2. Semantic: исходный отдельный Python 3.13.5 и прежние pinned packages. Нет установки библиотек, скачивания моделей, XGBoost или смены precision без отдельного решения. GPU allocator ≤5 GiB, free reserve ≥512 MiB, один training process. До реального обучения ресурсный протокол должен быть зафиксирован и выполнен пользователем. Любые synthetic optimizer steps учитываются отдельно и не скрываются под zero-operation marker. Старый smoke не подменяет новый необходимый контроль изменённого training path.

Assistant может готовить код и документацию; пользователь самостоятельно выполняет targeted synthetic tests, preflight, smoke, run и verify. Эти операции assistant не запускает. CPU LR resource limits остаются 180 секунд / 2 GiB sampled RSS / один поток. Время extraction и cached LR не выдаётся за API latency. Изменение GPU sampled reserve не считается гарантией глобального memory peak.

## 8. Почему SCL и hard negatives не объединяются с первым sampler опытом

SCL изучалась для fine-tuning языковых моделей, но результаты других задач не гарантируют улучшение Endava. [Gunel et al., Supervised Contrastive Learning for Pre-trained Language Model Fine-tuning](https://arxiv.org/abs/2011.01403).

Нужны отдельные loss weight, temperature, positive-pair и batch contracts. Gradient accumulation до effective batch 32 не означает, что contrastive loss видит одновременно 32 embeddings. Если loss считается на microbatch 8, positives и negatives ограничены этим microbatch, пока не определён иной механизм. Пример возможного будущего P×K batch: 4 класса × 2 записи из разных frozen групп. Это иллюстрация отдельного контракта, не утверждённая конфигурация.

Hard negatives добываются только внутри разрешённого training scope соответствующего fold. Нельзя брать пары из outer-evaluation review и подавать их в обучение этого же fold; нельзя использовать encoder, видевший нужную внешнюю оценку, для скрытого global mining. Inner holdout не становится mining pool. Memory bank, cross-batch negatives и synthetic augmentation требуют отдельных решений.

## 9. Метрики, остановка и независимость

Category: pooled и fold Macro/Weighted F1, accuracy, полная confusion matrix, precision/recall/F1/TP/FP/FN и support всех десяти классов. Особое сравнение EC1/3/12, деградации EC4/5 и остальных классов. Paired corrected/regressed с A02 и H01 на одинаковых eligible ID. Direct сравнивается с FT02, hybrid с H01 и A02. Новые режимы сортировки не выбираются по outer OOF.

Рост выше A02, улучшение rare-class counts и отсутствие неприемлемого обмена precision на recall являются evidence для следующего review, но не заменяют acceptance. Промежуточная Macro 0.66/0.68 не объявляется достаточной. При ухудшении сохраняются результаты и отдельно пересматривается следующий budget, без автоматического добавления epochs, seeds, sampler strength или удаления классов.

Цели неизменны: EC/ET/EU Macro F1 ≥0.72; для urgency oracle и E2E native U0 recall ≥0.80 одновременно у одного кандидата. Polaris Department/Priority Macro F1 ≥0.72 и critical recall ≥0.80 остаются отдельным исходным контрактом. Native U0 не переименовывается автоматически в Polaris critical. Рабочие urgency precision/FPR ориентиры не превращаются в новые hard gates. API ≤2 секунды и операторский сценарий требуют отдельной продуктовой проверки.

Полная nested model-selection проверка обязательна до независимых утверждений о выбранной политике. Старый inner checkpoint holdout её не заменяет. Для neural+hybrid family inner protocol должен отдельно считать encoder и LR fits; нельзя объявить прежний резерв 24 универсальным разрешением на все варианты и outer refits. Validation закрыт до отдельно разрешённого freeze. Final test только на практикуме №13 с явным разрешением, без открытия/хеширования до этого.

## 10. Проект решений в стиле branch workflow

Все строки имеют статус **предложение**, не approved decision. Подготовка этого документа и просьба пользователя о подробном анализе сами по себе не расходуют training budget.

| Draft ID | Предлагаемое решение | Ограничение |
|---|---|---|
| R66-P01 Evidence Closure | Сохранить отрицательный результат R6.5, R4/A06 references и все historical artifacts | Без повторного обучения LR hierarchy |
| R66-P02 Error & Learnability Review | Сначала R6.6.A, до 268 train-only review ID, агрегаты отдельно от private текста | 0 fits, исходные labels неизменны |
| R66-P03 Sampling & Loss Contract | Для первого условного B: group-balanced sampler + unweighted encoder CE, hybrid LR W03 сохраняется | Явная совместная policy, не pure sampler ablation |
| R66-P04 Bounded Training Budget | Одна BGE family × 3 folds, плюс 3 hybrid LR | Всего максимум 6 real attempts; B отдельно от A |
| R66-P05 Isolation & Manual Execution | Сохранить все pins/folds/scopes/resources, команды выполняет пользователь | Нет held-out доступа, download, auto-retry, commit/push |
| R66-P06 Conditional Escalation | SCL/HNM и nested планировать отдельно по результатам | Резерв 24 inner fits не тратить автоматически |

Подготовлен отдельный **R6.6.A Review Preparation** пакет с synthetic tests, read-only preflight, local review manifest, HTML и template. [Ручные команды](r66-review-manual-20261128.md) предназначены только для пользователя, assistant их не запускал. Training B и SCL/HNM не реализованы и не считаются утверждёнными этим документом.

## 11. Дополнительные источники метода

Определение вероятностного sampling и режима replacement следует проверять по версии документации, соответствующей установленному Torch; переход на текущую stable-версию библиотеки не требуется. [PyTorch data utilities](https://docs.pytorch.org/docs/2.14/data.html#torch.utils.data.WeightedRandomSampler). Group hierarchy и q_i в этом проекте являются нашим явным исследовательским контрактом, а не обещанием стандартного sampler автоматически соблюдать group isolation.

Методические ссылки не являются экспериментальными результатами Polaris. Полные тексты tickets, новые codebooks, datasets, pretrained weights или сторонние реализации не скачивались. Изменены только документы текущего repository, архив branch-истории и completed runs сохраняются.
