# Данные проекта

Polaris и Endava используют независимые зафиксированные разбиения.
Исходные CSV, производные данные и модели остаются вне Git.

## Polaris

Источник: V. Marinovich, *Polaris Support Tickets - Synthetic Dataset (v2)*, 2026.
Это синтетические англоязычные обращения вымышленного сервиса, а не решения реальных операторов.
В исходнике 23 994 строки и 15 полей; после удаления 1 841 согласованного дубликата осталось 22 153 записи.

[Карточка набора](https://huggingface.co/datasets/VladislavMarinovich/polaris-support-tickets-v2) ·
[Исходный CSV](https://huggingface.co/datasets/VladislavMarinovich/polaris-support-tickets-v2/resolve/main/polaris_tickets_v2.csv) ·
[Проект источника](https://github.com/VladislavMarinovich/saas-support-rag-triage)

Лицензия: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
При публикации адаптированных данных сохраняются атрибуция, лицензия и описание изменений.

## Разбиение и доступ

| Профиль | Train | Validation | Final test |
|---|---:|---:|---:|
| Polaris | 16 153 | 4 000 | 2 000 |
| Endava | 33 995 | 9 704 | 4 850 |

Размеры закрытых выборок приведены из исторических метаданных. В Endava для Category
пригодны 33 986 train rows; остальные 9 сохранены для других задач.
Polaris validation уже использована по отдельному разрешению. Endava validation закрыта;
обе final test закрыты до №13 и явного разрешения. Их нельзя читать или хешировать.

Разбиения не пересоздаются, исходные labels/groups/folds не меняются.
Seed 42 не заменяет проверку зафиксированных fingerprints. Историческая сверка Polaris
train/validation описана в [отчёте проверок](../docs/verification.md#history).

## Поля и ограничения

Модель получает subject и text; body отображается в text, routing в department.
ID источника не является runtime UUID. В историческом train пустая тема допускается
по правилам preprocessing; в форме приложения subject и text обязательны.
Лимиты: 128/2 048 Unicode code points, тело запроса до 32 768 bytes.

[Паспорт данных и очистка](../docs/data.md#data) ·
[Источник и ограничения Endava](../docs/data.md#endava-source-review) ·
[Правила runtime-ввода](../contracts/validation-policy.json)
