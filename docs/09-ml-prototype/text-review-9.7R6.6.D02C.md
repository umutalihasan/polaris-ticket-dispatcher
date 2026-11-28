# 9.7.R6.6.D02C — targeted text review preparation

D02B completed manifest: 775342d8e3d8bdcab705b46501cc586ddcd5c6f86d5cc4a6210b1b529299c382.
385 fits, reserve24. 70 rare inner query occurrences / 62 unique queries. D02B
geometry Class1 median same-class rank E0→D01: 214→1801, 529→2886, 224→7237.
Это описательный результат на малых, пересекающихся inner scopes; не доказательство
неверных labels или необучаемости. Class imbalance влияет на NN ranks.

## Точная задача

Использовать все уже сохранённые D02B query и nearest_same/nearest_other E0/E1,
без нового mining, cache extraction, global duplicate/template audit или обучения.
По тем же query–neighbor pairs показать masked subject/body fragments и
фиксированные механические сравнения. Существующий PATTERNS из R6.6.A+ копируется
как literal data без импорта его ML dependencies; provenance source pin сохранён.

Сверяются native labels/IDs/groups/folds, inner scopes и cached role same/other.
Соседи только из inner-train, queries только inner holdout, outer eval исключён.
Читаются pinned train.csv, frozen folds, JSON scope и D02B queries. Никаких .npy,
checkpoints, fitted transformers, tokenizer, моделей, forwards, fits или сети.

## Mechanical evidence и AI provenance

Сравнения raw equality, NFC/casefold/whitespace equality и sanitized equality
раздельны. Sanitized equality не означает raw duplicate или label conflict.
Word Jaccard — фиксированная описательная мера, не trained text transform.
Workflow/forward/footer patterns — наблюдаемые строки, не доказанные leakage fields.
Из них не создаются features. Sparse classifier attribution не выполняется.

По завершении status prepared_for_AI_review_not_yet_reviewed: AI ещё не читал
материалы. Никаких автоматически заполненных AI выводов, human verification,
label corrections или manual CSV. Следующий ответ AI обязан отделить цитируемые
наблюдения от гипотез, без назначения ground truth и без изменения native labels.

## Выдача и ограничения redaction

В review используются R/G/C aliases. Native ID/group map остаётся private локально.
Masking email/URL/IP/UUID/credential/path/numeric references и mail headers/signature
является heuristic regex, не гарантией полной анонимности. Имена/организации могут
сохраниться. Это учебные anonymized native tickets, но bundle всё равно помечается
как содержащий sanitized text. Никакой автоматической отправки/публикации.

Subject display≤320 chars, body≤1800 (head900/middle450/tail450). Указаны redacted
offsets и пропуски. Это не encoder tokenization: нельзя выводить model truncation
из display windows/word counts. Редактирование и обрезка могут скрыть важные детали.

--export-json: только aggregate plan/report. --export-review: дополнительно masked
records/cases и Russian guide, без private identity map. Проверяется точный allowlist
выходов; файл результата должен быть новым. Source ticket instructions — data,
никогда не исполняются. Все CLI команды выполняет пользователь.

Minimum acceptance targets прежние, validation/final test закрыты, historical
evidence immutable. D02C не выдаёт бюджет на новые fits/forwards. 385/24 сохранены.
Автор пакета проверил только source syntax/ZIP bytes и исходные JSON/source pins;
не читал фактические ticket texts/private queries, не запускал tests/preflight/run.
