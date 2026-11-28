# 9.7.R6.6.D01 FIX1 — изоляция временных файлов

## Причина и evidence

28.11.2026 исходный run `runs/p097r66d01-20261128T094246Z-26e21bd6`
остановлен в конструкторе Model, при импорте BERT → Torch Dynamo → tempfile.
Audit hook запретил запись пробного файла вне worker scope: `D01_UNLISTED_WRITE_BLOCKED`.
`failure.json`: accepted_completed_fits=0; `encoder-started.json`: optimizer_steps=0.
Pinned traceback вместе с исходным call order показывает остановку до создания optimizer.
Это вывод по статическому trace и точному inventory, не отдельная runtime step instrumentation.
Исходные claim, plan, failure, log, scopes и sampling payload не изменяются.

## Исправление

Новые файлы с именем FIX1, новый claim и отдельный run. Старые исходники остаются
immutable и включены в prerequisites новой source lock. Все экспериментальные
параметры сравниваются с исходным D01 config; исключены только runtime revision,
пути нового claim/completion, дополнительные source pins и parent recovery evidence.
3 encoder + 3 LR остаются исходным бюджетом. 379 completed fits, nested reserve 24.

Каждый worker использует новый `_runtime/<stage>` внутри собственного fold.
TMP/TEMP/TMPDIR, tempfile.tempdir, Inductor/Triton/extensions/XDG направлены туда
до импорта Torch. Разрешение enum добавлено только для scratch и четырёх точных
каталогов failed parent для сверки inventory. Глобальный TEMP и произвольные data/run
пути не разрешаются. Никакого отключения guard, network, повторного optimizer smoke,
обновления пакетов или загрузки моделей из сети.

Preflight теперь создаёт отдельный probe directory и два aggregate JSON receipt.
Он проверяет реальную цепочку импорта BertModel/AdamW и временный I/O под тем же guard,
но не создаёт pretrained model/optimizer objects, не выполняет forwards или steps.
Поэтому marker NO_FIT сохраняется, но утверждение files_written=0 больше не применяется.
Проверка VRAM training feasibility и полного checkpoint restore остаётся будущим
результатом реального ограниченного запуска, а не результатом import probe.

Обучение, epoch train/inner CE/Macro logging, checkpoint selection, loss, sampling,
seed, LR и fit budget не изменены. Не выполняются outer refit/scoring или validation.
Minimum acceptance targets не снижены; final test закрыт до №13 и явной авторизации.

Новый run связывает parent evidence и probe receipts через plan/manifest. Cache/temp
явно являются private scratch, не model evidence и не включаются в aggregate export.
Экспортирует только прежний allowlist JSON, без IDs, predictions, weights и RNG.
После любой новой ошибки остановиться: автоматического retry/resume нет, claim не удалять.

## Проверки автора пакета

Выполнены только чтение исходников/метаданных, синтаксическая компиляция строк и
побайтовая проверка ZIP. Unit tests, import probe, preflight, установка и обучение
автором пакета не выполнялись. Runtime результат предоставит пользователь.
