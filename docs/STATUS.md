# Текущий статус - 28.11.2026

Последний завершённый шаг: **№9.F0, две full-train модели Polaris**.
387 completed fit; 24 nested inner fit не использованы. Реестры 131 номерных
ML-решений и 81 ADR сохраняются; новые номера этим обновлением не назначены.

| Готово | Граница результата |
|---|---|
| Baseline9.6, пять обязательных Polaris строк | Historical development evidence, не final test |
| Controlled research до R6.6.D02D | Train-only; не независимая приёмка |
| Department LR + Priority SVC, metadata, model SHA | Две fitted pipelines, ещё не delivery bundle |
| Synthetic reload2/2 | Serialization smoke, не formal validation reload слайда 19 |

## Что дальше

| Задача | Статус |
|---|---|
| Delivery bundle без обучения | Открыто: использовать готовые два joblib и metadata |
| SVC/API | `priority_confidence=null`; global score_type/adapter/UI ещё согласовать и проверить |
| Worker RSS monitor | Дефект открыт: parent следил за launcher PID; будущий monitor должен проверять actual PID/process tree |
| Nested selection, immutable freeze и validation9.7.G | Не выполнены; требуют отдельного решения, reserve24 сохранён |
| №9: formal reload на том же validation record, один critical error case, итоговый notebook | Открыто; закрытые данные сейчас не читать |
| Endava Category/Urgency | Цели 0.72/0.80 не достигнуты; новый training budget не назначен |
| №10 | Core/ML/DB/UI integration, identity adapter и миграции |
| №12-16 | Runtime/fault/concurrency/WCAG, final evaluation, deployment, docs и защита |

Недоступные оригиналы части ADR - архивное ограничение. Независимая рецензия
не проведена; Умут не планирует её, освобождение преподавателем не подтверждено.
Это не закрытые задачи приёмки. Все роли выполняет Умут, кроме внешнего рецензента.


## Что осталось с первых практикумов

- Самостоятельно разобрать и защитить упражнения №1; AI examples не заменяют работу студента.
- Уточнить у преподавателя трактовку routing/kb_autoresolve и применение Macro F1 к каждой модели. До ответа сохраняется строгий порог для обеих.
- Реальные сроки SLA и целевая среда API не предоставлены. Модель срока реакции не входит в MVP.
- Пустая историческая тема уже допускается при непустом body; рабочая форма остаётся строже.

## Последние результаты

| Polaris | Train Macro F1 | Historical train OOF Macro F1 |
|---|---:|---:|
| Department LR |0.999882|0.993259|
| Priority SVC |1.000000|0.998410|

OOF critical TP/FN/FP=557/3/0, recall0.994643. Это adaptive train OOF, не independent
test. Small apparent gap не доказывает отсутствие overfit. Endava A02 Category
Macro0.652255; R4-EU04 Urgency Macro0.559321 и E2E U0 recall0.555935. Эти числа
не объединяются в результат одной успешно принятой системы.

Два fit завершены без convergence warnings. Worker self-reported OS peak около
521/519 MiB. Parent monitor ошибочно записал около 4 MiB launcher memory: live RSS
enforcement для этого run не подтверждён. Старые measurements не исправляются
задним числом; завершённые fit не повторяем.

[Model evidence и ограничения](09-ml-prototype/polaris-artifact-results-20261128.md) ·
[D02D выводы](09-ml-prototype/d02d-results-20261128.md) ·
[Backlog](02-initiation/backlog.md) · [Verification](verification.md).

При текущем обновлении выполнен только source/document/static review.
Tests, ML runners, inference, SQL и notebooks ассистентом не запускались.
Validation/final не открывались. Push не входит в текущую операцию commit.
