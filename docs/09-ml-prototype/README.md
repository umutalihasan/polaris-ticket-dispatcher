# Практикум №9: ML-прототип

**28.11.2026:**387 completed fit, две full-train модели Polaris сохранены,
synthetic reload2/2. Nested reserve24 нетронут. [Текущее состояние](../STATUS.md).

| Часть №9 | Состояние |
|---|---|
| Baseline и пять обязательных строк | Завершены в 9.6; [результаты](verification-9.6.md) |
| Расширенные исследования | Выполнены до D02D; [выводы](d02d-results-20261128.md) |
| Выбор Polaris и сохранение двух моделей | F0 завершён; [model evidence](polaris-artifact-results-20261128.md) |
| Bundle, formal validation reload и один error case | Открыто |
| Endava acceptance | Не достигнута; [статус профиля](endava-real/README.md) |

Department — `PD-F03-W04-R02-M00-N00` (LR), Priority —
`PP-F03-W03-R00-M01-N00` (SVC). Raw LR probability не калибрована; SVC confidence
остаётся `null`. Mixed score semantics нужно согласовать с API до интеграции.

Следующий шаг —0-fit сборка bundle. Новые fit, full nested, freeze и validation
не запускаются этим статусом. Final test закрыт до №13 и отдельного разрешения.
Известный дефект parent RSS monitor описан в model evidence; fit не повторять.

## Документы и история

- [Протокол](experiment-protocol.md), [research protocol](optimization-protocol-9.7.md).
- [Пакет двух artifact fits](polaris-artifact-fits-9.7F0.md), [разрешение бюджета](polaris-artifact-authorization-20261128.md).
- [Сохранённая история статусов](progress-history-before-F0-20261128.md).
- [R6.4.H](endava-real/r6-4-h-audit-20261127.md), [R6.5](endava-real/r65-hierarchy-results-20261127.md), [R6 roadmap](endava-real/r6-extended-roadmap-20261128.md).

Исторические pinned contracts/config/source locks сохраняются как evidence.
Их слова «подготовлено», «не разрешено» или прежние fit counts относятся к дате
соответствующего этапа. Текущие результаты и открытые задачи вынесены отдельно.
