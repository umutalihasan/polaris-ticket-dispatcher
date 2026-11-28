# Данные и изоляция

<a id="data"></a>
## Polaris

Источник: [Polaris Support Tickets V2](https://huggingface.co/datasets/VladislavMarinovich/polaris-support-tickets-v2),
CC BY-SA 4.0. Это синтетические англоязычные обращения.
Проверены 23 994 исходных строки; 1 841 повторный body удалён при совпадении меток.
Осталось 22 153 записи: train 16 153, validation 4 000, final 2 000.
ID, нормализованные тексты и событийные группы проверялись при подготовке №5-6.
Исходный CSV и frozen splits сейчас не пересоздаются.

Пустая историческая тема сохраняется при непустом body. Нормализация для контроля
дубликатов отделена от текста для модели. Labels не переводятся и не исправляются
по AI наблюдениям. Подробные quality/EDA отчёты и пять графиков сохранены в архиве/истории.

## Endava

Источник: IT Incidents, DOI10.17632/7pfzrjpct7.1, заявленная CC BY4.0.
title/body переименованы в subject/text, native коды остаются строками.
Тексты уже обработаны источником; точная upstream обработка и полный codebook
не подтверждены. Category не равна department, urgency не равна Polaris priority.

Frozen train содержит 33 995 записей. В Category оцениваются 33 986 строк и 10 классов;
редкие native0/2/10 не подменяются новыми labels. Oracle urgency type=0 содержит
9 713 строк; U0 support1 171. E2E оценка отдельно учитывает predicted Type gate.

## Правила продолжения

- Не открывать validation до отдельного разрешения после shortlist/freeze.
- Final/test/holdout закрыты до №13 и явного разрешения.
- Не читать/хешировать данные целиком, не регенерировать splits или groups.
- Train и run evidence читаются только по заранее известному allowlist.
- В Git нет CSV, моделей, checkpoints, embeddings и record-level predictions.

Инструкция по исходным данным: [data/README.md](../data/README.md).
Архивирование source ничего не переобучает и не меняет в данных.
