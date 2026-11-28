# 9.7.R6.6.D01 — контролируемый CE + SupCon pilot

Дата подготовки: 28.11.2026. Выполнение — только пользователем из консоли.
Пакет не применён к repository его создателем. Новые тесты, preflight и обучение
создателем пакета не запускались. Проверки упаковки ограничены синтаксисом Python,
составом ZIP и SHA-256 исходных файлов.

## Подтверждённое исходное состояние

- 379 завершённых fits; 24 nested inner fits не использованы.
- C03: `runs/p097r66c03-20261128T061643Z-9823775f`, manifest
  `ea317a2c340ea8ac0329c4dd978fcd7bbed5e67d13a150525e75a05acff68000`.
- Средний inner Macro F1 C03: 0.6237583595641724. Это внутренняя оценка после
  выбора checkpoint, не независимая OOF/validation оценка и не общий лучший результат.
- D00 plan: `51b99fd8cca01dc06eab5f4cad8a26babb66873ea689bebf08d9974c8a82e07f`.
- Восстановленный D00 source: 29409 UTF-8 bytes,
  `2162b67b64884fbf368c7ff708ac40a36b9b0f06aa6f41a72ea96583fc8128a5`.
  Отсутствующий финальный LF объяснил прежнюю ошибку stdin fingerprint.
  Ожидаемые fingerprint не менялись. Теперь источник читается непосредственно из файла.
- Loss core: `67827bd51a3ddc0ffcc424d965bd0ad459b36dfb93cf9710670b5d7c81d69561`.
  Пользователь ранее сообщил 17 успешных синтетических CPU/CUDA тестов этого ядра.
  Это не утверждение об успешном выполнении нового runner.

## Гипотеза и ограничения

Общие ошибки C02/C03/LR: native class 1 часто уходит в 4; class 3 смешивается с 4/5.
Auxiliary SupCon должен проверить возможность улучшить разделимость, сохранив
native labels и основную CE траекторию выборки. Sampling, дополнительные показы,
RNG/gradient trajectory и auxiliary objective меняются совместно. Отдельный причинный
эффект SupCon без matched CE-контроля не установлен. Уменьшение loss или рост Macro
не гарантируются. AI observations остаются qualitative evidence, не ground truth.

Весь исторический материал и неудачные эксперименты сохраняются. Никакой новой
нумерации OPT/ADR, commit или push пакет не выполняет. OPT-88–93 не считаются одобренными.

## Зафиксированный pilot

| Параметр | Решение |
|---|---|
| Task | Category, все 10 native классов |
| Encoder | исходный S02 BGE; full unfreezing; без projection head |
| Основной sampler | неизменённые BR1 S5a orders и IC-W03 coefficients |
| Encoder input | прежний combine_text, joined, 256 tokens |
| Epochs | 3, без дополнительных optimizer smoke steps |
| Effective CE batch / micro | 32 / 8; последний неполный batch учитывается |
| Steps | 1698 / 1701 / 1707 по fold |
| LR encoder / head | 2e-5 / 2e-4, прежний AdamW и schedule |
| Weight decay / clip | .01 / 1.0 |
| Init seeds | 90400 / 90401 / 90402 |
| Auxiliary | каждый 16-й global step, 8 записей, 8 разных frozen groups |
| Auxiliary classes | по 2 записи native 1,3,4,5 |
| Mining | только inner-fit, frozen E0 S02/J02, без перемешивания task checkpoints |
| Positive | одинаковый native label, разные группы |
| Hard negatives | отфильтрованные top32 различных групп из pool64; 1↔4 и 3↔4/5 |
| Loss | IC-W03 CE + .1 SupCon на активном шаге; temperature .1 |
| SupCon scope | один batch из 8, не fictitious batch32 от gradient accumulation |
| Дополнительная нормировка | SupCon не делится повторно на 4,8,32 |
| Selection | inner Macro F1, затем weighted F1, затем ранний epoch |
| Hybrid | selected checkpoint → J02 subject/body 512, 768 dims; старые C02 sparse features |
| Classifier | прежний R4-EC04 LR, W03 на естественном inner-fit; 0 новых feature fits |

По fold: 106 auxiliary batches = 848 дополнительных показов. Дополнительный объём
проходов около 1.56%, но class 1 получает на 61–63% больше показов. Это не новые
независимые примеры. В D00 auxiliary group coverage class 1 — 100%, class 3 — около
98%; максимальный совокупный row repeat class 1 — 28/30/35. В fold1 максимальный
group repeat class1 равен 61 при заранее заданном лимите 64. Лимиты не ослаблялись.

## Fits и изоляция

Ровно 3 encoder fits + 3 hybrid LR fits = 6. Прямой neural readout, epoch evaluation,
checkpoint restoration и extraction не являются дополнительными fits. При успехе
всех шести: 385 completed fits. Nested reserve остаётся 24.

Каждый encoder и LR обучается только на своём frozen inner-fit. Inner используется
для выбора encoder checkpoint и exploratory сравнения. Новых split search, outer
refit или outer scoring нет. Historical BR1 hybrid, обученный на полном outer-train,
не используется как unbiased inner baseline. C02/C03/LR сравниваются на совпадающих
inner IDs. Validation закрыта до authorized freeze; independent final test — до №13
и отдельного разрешения. Минимумы Category/Type/Urgency Macro F1 .72 и оба U0 recall
.80 сохраняются; общие Polaris/API требования также не меняются.

## Epoch evidence и ресурсы

После каждого epoch: natural train и inner Macro/weighted F1, сопоставимый W03 CE
`sum(w*CE)/sum(w)`, W03 objective `sum(w*CE)/N`, unweighted CE, отдельно optimization
IC-CE и active SupCon. Эти разные loss-величины не смешиваются при оценке overfit.

Receipt-last checkpoint: текущий encoder/head, лучший encoder/head, AdamW, CPU/CUDA
и Python RNG, история, next draw и auxiliary cursor. В том же fit проверяется полная
загрузка состояния и совпадение прогнозов на заранее фиксированных первых 32 inner
записях. Дополнительный optimizer step для проверки не выполняется. После выбора
best checkpoint его файл загружается и сопоставляется со сохранёнными inner scores.
Bit-for-bit продолжение обучения не проверяется; автоматического resume нет.

Один worker за раз; GPU allocator максимум 5 GiB, минимум 512 MiB свободно. CPU LR
RSS ≤2 GiB; semantic worker RSS ≤4 GiB для полного checkpoint. Таймаут encoder и
extraction по 1800 s; LR 180 s. Свободный диск ≥16 GiB. Реальные пиковые затраты
encoder не доказаны синтетическими loss-тестами; первый fit ограничен этими caps.
Extraction batch8 фиксирован, автоматических OOM fallback/retry нет. Загрузок новых
моделей или зависимостей нет. Cached timings не объявляются API latency.

## Установка и выполнение

Используйте команды из корневого `README_RU.md`. Installer только добавляет новые
файлы; конфликт с отличающимся файлом останавливает установку. Ожидаемое число
файлов указано в manifest. CPU regression и semantic tests запускаются раздельно.
Сначала `--preflight`, затем явно `--run`.

При ошибке сохраните вывод, claim и частичные artifacts. Не удаляйте claim и не
повторяйте обучение. `--status` сообщает состояние без нового fit; `--verify`
проверяет запечатанный run без model loading. Новый пакет не запускает старые R6.3
18-fit эксперименты.

## Передача результатов

`--export-json` использует точный run из exclusive claim и явный whitelist публичных
JSON. В архив входят plan, aggregate report, fold metrics/resources и флаги
restoration. `scope.json` с ID, CSV predictions, NPY/NPZ, веса и полные state/RNG JSON
остаются локально. Структура fold/epoch сохраняется. `export-manifest.json` содержит
ссылку на SHA локального полного manifest и хеши экспортированных файлов; такой
архив не заменяет полную локальную проверку private artifacts.
