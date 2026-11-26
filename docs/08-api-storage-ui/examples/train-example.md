# Обезличенная заявка из train

Источник: локальный отчёт автора по существующему `data/train.csv`, строка данных 40 (без заголовка), `TCK-000054`. Набор Polaris Support Tickets V2 - синтетические англоязычные обращения, CC BY-SA 4.0; [описание источника](https://huggingface.co/datasets/VladislavMarinovich/polaris-support-tickets-v2). В предоставленном тексте нет явных личных идентификаторов. Source ID используется только здесь и в записи происхождения; runtime UUID независим.

- subject: Scheduled report didn't send
- body → text: My daily report for our GA4 account is missing again. This is the second time this week it hasn't come through. Can you guys fix this?
- routing → department (историческая метка): `engineering`
- priority (историческая метка): `medium`

Демонстрационный прогноз: `engineering / medium`, обе confidence = null, `demo-v1` - placeholder, модель не обучалась. Решение оператора: `engineering / high`, basis P-01, revision 1. Это не оценка качества модели и не факт реальной обработки. [Запрос](create-request.json), [прогноз](predict-response.json), [решение](decision-response.json), [карточка](detail-response.json), [dry-run](../review/dry-run.md). Макеты сокращают текст визуально, сохранённый текст не усекается.

[Результаты анализа и лимиты](../review/data-evidence-8.10.1.json). Train/validation = 16153/4000; пересечения ID не обнаружены локальным скриптом. Происхождение split сверить с артефактами №6, holdout не открывать.
