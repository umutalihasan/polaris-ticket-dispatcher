# 9.7.R6.6.A: подготовка и ручное выполнение review

**Обновление по указанию пользователя:** ручное заполнение больше не требуется. Выполнен отдельный [AI-assisted review всех 265 записей](r66-assistant-review-20261128.md), с явным AI provenance и без human verification. Старые CSV/summary не переписаны; инструкции ниже сохранены для необязательного human review, а не как блокирующий следующий шаг.

Дата: 28.11.2026. Статус: **пользователь выполнил 12 tests, preflight и preparation; human review пока не заполнен**. Первый summary: 265 selected, 0 completed, status partial. [Текущий progress, run и SHA-256](r66-review-progress-20261128.md). Assistant реализацию не запускал и не проверял исполнением. Tests, preflight, подготовку выборки, human review, summarize и verify выполняет пользователь. Модельных результатов R6.6 пока нет. [Решения и границы](r66-data-centric-decision-proposal-20261127.md).

## Цель этого пакета

Подготовить локальную train-only выборку для чтения и форму наблюдений, затем получить обезличенный aggregate report. Модели, tokenizer и embeddings не создаются и не загружаются. Training CLI в пакете отсутствует. Число completed 9.7 fits остаётся 361, reserved nested inner fits = 24. R6.6.B, SCL/HNM и дополнительные fits не разрешаются этим пакетом.

Подготовлены три файла реализации: `src/ml/research_r66_review.py`, `scripts/prepare_praktikum09_r66_review.py`, `configs/praktikum09-r66-review.json`. Targeted synthetic tests: `tests/test_ml_research_r66_review.py`, 12 test methods. Это число подготовленных checks, не утверждение их успешного прохождения.

Операции используют только Python standard library и исходный .venv Python 3.15.2. Ничего устанавливать не требуется. Controller ограничивает data opens точным pinned train.csv и запрещает data directory enumeration. Исторические файлы только читаются по точным ссылкам. Summary/verify не открывают файлы в data. Новые prediction/model fit отсутствуют; читаются ранее сохранённые hard predictions.

## Что будет создано

После ручного `--prepare` появится новый `runs/p097r66review-<UTC>-<id>`:

| Файл | Назначение | Можно редактировать |
|---|---|---|
| plan.json | Source/input pins и правила выборки | Нет |
| preparation-summary.json | Состав подготовленной выборки, 0 fits | Нет |
| review-input.jsonl | Private тексты и исходные ID для review | Нет |
| review.html | Локальный экран чтения с alias R001, R002 и т.д. | Нет |
| review-template.csv | Неизменяемый исходный шаблон | Нет |
| review.csv | Рабочая форма наблюдений пользователя | **Только поля наблюдений** |
| manifest.json | Хеши пяти неизменяемых preparation files | Нет |

Mutable review.csv намеренно не входит в preparation manifest. В HTML исходные тексты экранированы, scripts и remote assets отсутствуют. Model predictions спрятаны в раскрываемый блок: рекомендуется сначала читать текст, затем смотреть прогнозы.

Выборка: все 51 EC1, 97 EC3, 32 EC12, до 48 control records EC4/5 и до 40 records из 20 mixed-label групп. Пересечения объединяются по исходному ID, максимум 268 уникальных записей. Имеющиеся mixed-label группы не объявляются ошибками разметки.

## Шаг 1. Запустить подготовленные synthetic tests

В PowerShell:

```powershell
Set-Location -LiteralPath 'C:\Users\umut0\Documents\Projects\polaris-ticket-dispatcher'
& .\.venv\Scripts\python.exe -B -m unittest discover -s tests -p 'test_ml_research_r66_review.py' -v
```

Эти tests используют маленькие словари в памяти, без dataset files и estimator.fit. Ожидаемый успешный итог: `OK`. При ошибке сохранить вывод и не переходить к подготовке реальных примеров.

## Шаг 2. Выполнить preflight без создания выборки

```powershell
& .\.venv\Scripts\python.exe -B -m scripts.prepare_praktikum09_r66_review --preflight
```

Ожидаемый marker: `R66_REVIEW_PREFLIGHT_OK_NO_FIT`. Preflight проверит только pinned train/folds, нужные manifest-listed historical predictions и R6.5 aggregate evidence. Он посчитает состав будущей выборки, но не создаст private output или claim. В консоли только counts/hashes, без ticket texts/ID. Проверить all zero-fit и closed-split flags.

## Шаг 3. Подготовить локальные файлы

Только после успешных предыдущих шагов:

```powershell
& .\.venv\Scripts\python.exe -B -m scripts.prepare_praktikum09_r66_review --prepare
```

Ожидаемый marker: `R66_REVIEW_PREPARED_NO_FIT`. Консоль сообщит run ID, manifest SHA-256, число строк, полный путь к private_html и editable_csv. Открыть указанный review.html локально и редактировать указанный review.csv. Таблица уже создана, копировать или перезаписывать template не нужно.

На этом шаге записи только отбираются для human review. Ни обучения, ни новой оценки модели нет. Existing claim не разрешает создавать ту же выборку повторно: завершённая preparation будет проверена, незавершённая требует разбора. Claim/run не удалять для обхода ошибки.

## Шаг 4. Заполнить review.csv

Первые четыре столбца `review_id`, `category`, `cohorts`, `pair_ids` неизменяемы. Строки можно переставлять, но нельзя удалять, дублировать или добавлять. Исходные labels не исправляются. `semantics` по умолчанию `unknown`; это не завершает review автоматически.

| Поле | Вопрос | Разрешённые значения |
|---|---|---|
| topic_clear | Понятна ли тема обращения? | yes / no / uncertain |
| text_distinction | Видно ли содержательное отличие от сравниваемого обращения/другого класса? | yes / no / uncertain |
| missing_context | Нужен ли отсутствующий бизнес-контекст? | yes / no / uncertain |
| semantics | Подтверждено ли значение native code первичным источником? | unknown / verified |
| template_variation | Похоже ли различие на вариацию шаблона? | yes / no / uncertain |
| evidence | Достаточно ли данных для наблюдения? | sufficient / insufficient |
| observation | Какое наблюдение лучше описывает пример? | Один код ниже |
| semantics_source | Первичный источник значения кода | Обязательно только при verified |
| notes | Короткое пояснение, допускается турецкий | Свободный локальный текст |

Коды observation:

- `visible_distinction`: в тексте есть наблюдаемое различие. Само по себе это не доказывает правильность native label.
- `context_missing`: для определения категории требуется неуказанная информация.
- `unresolved_overlap`: видимые формулировки не позволяют уверенно объяснить отличие.
- `semantics_unknown`: отсутствие словаря кодов мешает выводу.
- `insufficient_evidence`: пока недостаточно оснований.

Если пары нет или отличие оценить нельзя, `text_distinction=uncertain` допустимо. Не заполнять поля предположениями ради завершения. Не вводить correct_category. `verified` без semantics_source будет отклонено. Сохранить CSV как UTF-8; подготовленная версия содержит BOM. Перед summarize закрыть редактор файла.

Работу можно делать частями: сначала EC1, затем EC3, затем EC12 и control/mixed cohorts. Пустые поля не считаются выполненным review. Есть отдельные counts pending, in_progress, complete. Реальное codebook не заменяется уверенностью модели или мнением reviewer.

## Шаг 5. Сформировать aggregate report

```powershell
& .\.venv\Scripts\python.exe -B -m scripts.prepare_praktikum09_r66_review --summarize
```

Ожидаемый marker: `R66_REVIEW_SUMMARY_WRITTEN_NO_FIT`. Даже частичный review разрешён, но report явно помечается partial. Будут созданы aggregate-review.json, private immutable snapshot aggregate-review.annotations.csv и aggregate-review.manifest.json. Консоль также печатает SHA-256 summary manifest, его нужно сохранить. Summary не содержит ticket IDs, subject, text, notes или semantics_source. Он содержит только denominators, counts наблюдений и ответы по классам.

Файлы не перезаписываются. После дополнительного заполнения можно явно создать новую версию:

```powershell
& .\.venv\Scripts\python.exe -B -m scripts.prepare_praktikum09_r66_review --summarize --summary-name aggregate-review-v2.json
```

Snapshot сохраняет состояние review для каждой версии. Последующее изменение mutable review.csv не разрушает возможность проверки прежнего summary. Не пересылать private snapshots и review-input.jsonl.

## Шаг 6. Проверить подготовку и summary

```powershell
& .\.venv\Scripts\python.exe -B -m scripts.prepare_praktikum09_r66_review --verify --summary-name aggregate-review.json
```

Если создан v2, указать aggregate-review-v2.json. Marker: `R66_REVIEW_VERIFY_OK_NO_FIT`. Проверяется подготовленный manifest и соответствие summary сохранённому private annotation snapshot, без обучения и доступа к data. Для проверки одной preparation использовать `--verify` без summary-name.

## Что передать для обсуждения

Достаточно: вывод targeted tests, preflight/preparation markers, run ID, preparation manifest SHA-256, **aggregate-review.json** выбранной версии и вывод verify. Не нужно присылать private HTML, исходные тексты, review-input.jsonl или annotation snapshots.

Пока пользователь не выполнил эти шаги, нет результатов R6.6.A. Даже complete human review не означает достижения ML targets и не утверждает R6.6.B. После aggregate review решается, есть ли основание для отдельного budget 3 encoder + 3 hybrid fits. Все минимумы и data isolation остаются прежними; validation/final test закрыты, independent final test только на практикуме №13 и с явным разрешением.
