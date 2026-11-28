# 9.7.R6.6.A: подготовка завершена, human review ожидается

**Последующее изменение workflow:** пользователь отказался от заполнения. [AI-assisted review](r66-assistant-review-20261128.md) завершён отдельно по всем 265 записям; human annotations по-прежнему не заявляются. Описанный ниже ручной шаг больше не обязателен. Исторический нулевой summary сохранён.

Дата: 28.11.2026. Источник: переданная пользователем консоль. Assistant прочитал только этот вывод, не запускал tests, preflight, prepare, summarize или verify и не открывал private tickets.

## Выполнено пользователем

- 12 synthetic tests завершились `OK`.
- Preflight: `R66_REVIEW_PREFLIGHT_OK_NO_FIT`.
- Preparation: `R66_REVIEW_PREPARED_NO_FIT`.
- Run: `runs/p097r66review-20261127T171631Z-94f1f19a`.
- Preparation manifest SHA-256: `699cd027bbdaad6f79f05945dbc9bd2a7c1c3a495f47e3340dd7ee689f97dc12`.
- Выбрано 265 уникальных ID из 236 frozen групп. Верхняя граница 268 учитывала возможные пересечения когорт; меньшее итоговое число не является ошибкой.
- Все запрошенные когорты набраны: EC1 51, EC3 97, EC12 32, четыре control cohorts по 12, 20 mixed pairs / 40 memberships. Дополнительные категории в итоговом составе происходят из mixed pairs, scope модели не изменяется.

## Первый summary

Пользователь запустил summarize до заполнения формы:

| Поле | Значение |
|---|---:|
| selected | 265 |
| completed | 0 |
| pending | 265 |
| in_progress | 0 |
| status | partial |
| new_fits | 0 |

Первый `aggregate-review.json` и его private annotation snapshot сохраняются. Summary manifest SHA-256: `3f137869eb6ee31d57f68d9c0ba488d55d1391ad914a5d9c9b9b7afcaeb441d3`.

Этот summary подтверждает отсутствие завершённых human annotations, а не качество модели, label noise или недостаточность контекста. Model-ready выводы по R6.6 пока отсутствуют. Успешная отдельная verification preparation/summary в переданном выводе не показана; assistant её не предполагает.

## Следующее ручное действие

Открыть private review.html и review.csv этого run. Начать с первых десяти review ID. Изменять только поля наблюдений, первые четыре столбца и исходные labels не трогать. При неизвестной семантике оставить unknown, при недостатке основания использовать uncertain/insufficient, не угадывать correct_category.

После сохранения формы создать новую версию, сохраняя исходный пустой summary:

```powershell
& .\.venv\Scripts\python.exe -B -m scripts.prepare_praktikum09_r66_review --summarize --summary-name aggregate-review-v2.json
& .\.venv\Scripts\python.exe -B -m scripts.prepare_praktikum09_r66_review --verify --summary-name aggregate-review-v2.json
```

Команды выполняет пользователь. При завершении первых десяти строк ожидается completed=10, остальные строки pending или in_progress по фактическому заполнению, status остаётся partial. В чат достаточно передать aggregate-review-v2.json и вывод команд. Private HTML, ticket texts и snapshots не требуются.

## Неизменные ограничения

Completed 9.7 fits = 361, reserved nested inner fits = 24, classical reserve = 0. В preflight все validation/final/freeze/deployable flags false. R6.6.B и дополнительные trainings не утверждены этим подготовительным результатом. Модельные targets сохраняются. [Полная инструкция и поля формы](r66-review-manual-20261128.md).
