# Интеграция в существующий репозиторий

Историческая инструкция поставки №7, не актуальный план изменений после 9.6.IMP.

Архив содержит Markdown-документы и SVG-иллюстрации `docs/07-architecture/`. Распакуйте его в корень существующего `polaris-ticket-dispatcher`, не удаляя `.git`, `.venv`, данные, notebooks и lock-файлы. Старые README, backlog и traceability не заменяются автоматически, поскольку локальная версия после №6 изменялась на Windows/Python 3.15.

В корневом README обновите версию на 0.3 (архитектура), текущую задачу на №8 и строку №7 на `Подготовлена [архитектура](README.md), проверка преподавателем предстоит`. В блоке статуса укажите №1–7 вместо №1–6, сохранив данные о выполненных тестах и окружении. В ближайших задачах отметьте T04 как документ готов и добавьте ссылку на `docs/07-architecture/backlog.md`, A01–A03. В `docs/02-initiation/backlog.md` отметьте T04 как «Документ готов, проверка предстоит» и следующую задачу №8. В `docs/traceability.md` добавьте ссылку на `07-architecture/verification.md` и ADR. В `docs/verification.md` добавьте факт проверки документов №7, но не утверждайте, что проведены runtime tests.

Проверить из корня (PowerShell):

```powershell
git status --short
.\.venv\Scripts\python.exe -m pytest -q -rs
git add docs/07-architecture README.md docs/02-initiation/backlog.md docs/traceability.md docs/verification.md
git --no-pager diff --cached --stat
git commit -m "Complete practical 7: architecture and implementation backlog"
git remote -v
```

Если origin настроен и доступен, `git push` (при первой публикации `git push -u origin main`). Проверьте, что удалённый репозиторий содержит новый commit и SVG-схемы отображаются. Тесты прежнего кода не подтверждают реализацию архитектуры №7. Архив сам не выполняет Git-команды.

## Обновление визуального пакета

Если предыдущий №7 уже распакован, замените только `docs/07-architecture/` файлами из этого архива. Остальные файлы проекта не меняются. Проверьте отображение SVG по относительным ссылкам. Если изменения №7 уже закоммичены, создайте отдельный commit `Enhance practical 7 with SVG architecture diagrams`.

## Визуальная редакция v2

Замените только файлы в `docs/07-architecture/` этим архивом. Содержимое прежних ADR и backlog сохранено. Все Mermaid-блоки вынесены в `diagram-sources/`; GitHub отображает SVG. После распаковки `git add docs/07-architecture` и `git commit -m "Refine practical 7 architecture diagrams and remove Mermaid rendering dependency"`.
