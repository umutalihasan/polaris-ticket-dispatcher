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

<a id="endava-source-review"></a>
### Документальный review Endava, 29.11.2026

Прочитаны только публичные карточка, README и source scripts, без CSV, models
или split access. [Карточка DOI](https://data.mendeley.com/datasets/7pfzrjpct7/1)
указывает на fork gabrielpreda; [upstream README](https://github.com/imironica/Support-Tickets-Classification#4-code-highlights)
описывает очистку и кодирование опубликованных данных. Это source-level evidence,
не восстановленная точная история нашего файла.

В [upstream script, commit 8a3c189](https://github.com/imironica/Support-Tickets-Classification/blob/8a3c189056b4197dc701a2947cd03cc579c97b5b/0_preprocess_data.py)
семь label columns кодируются LabelEncoder. Text cleaning удаляет email metadata,
числа и неалфавитные символы, затем фильтрует слова по словарю; формат строк
тоже меняется. Поэтому отсутствие quoted/forwarded markers в R7 не доказывает,
что исходных email threads не было. Это объяснение ограничения, не измерение
потери информации или learnability ceiling конкретного frozen train.

[Fork script, commit 1bed358](https://github.com/gabrielpreda/Support-Tickets-Classification/blob/1bed35888df69ba7a9129dbf802e7d09843abbd2/0_preprocess_data.py)
отличается: объединяет title/body, кодирует пять полей и сохраняет mapping в
`outputs/<column>.feature`. Его схема не соответствует девяти полям нашего
import contract. Такой mapping нельзя автоматически принять за codebook DOI.
Ни внешний mapping, ни внешние pickle/model files не загружались.

Локальный `src/ml/endava_data.py` фиксирует source member, SHA и rename title/body,
но не связывает этот SHA с конкретным upstream script/mapping. Category 1/3 и U0
остаются native codes; business meaning, U0=business critical и field chronology
не подтверждены. Исходные labels и targets 0.72/0.80 не меняются.

| Поля | Решение для prediction-time |
|---|---|
|subject, text|Разрешённые inputs текущего контракта; исходная email chronology не установлена|
|Category, Urgency|Targets, не реальные labels на вход модели; описания классов для semantic prototypes пока не подтверждены|
|ticket_type|Oracle research scope отдельно; runtime gate только predicted, с собственным leakage-safe cross-fitting|
|sub_category1/2, business_service, impact|Наличие в CSV не доказывает доступность при создании заявки; как новые inputs не разрешены|
|Structural context|Вычисляется из subject/text; опубликованная очистка ограничивает интерпретацию markers|
|ID, group, fold|Только lineage/split control, не признаки модели|

Дальнейшее подтверждение требует codebook, связанного с исходным file SHA,
и истории заполнения workflow fields. По просмотренным документам это не закрыто.
Ручной CSV, relabeling, повтор preprocessing и новый fit не требуются. Новая
модельная гипотеза и budget остаются отдельным решением; общий аудит не повторяем.

## Правила продолжения

- Не открывать validation до отдельного разрешения после shortlist/freeze.
- Final/test/holdout закрыты до №13 и явного разрешения.
- Не читать/хешировать данные целиком, не регенерировать splits или groups.
- Train и run evidence читаются только по заранее известному allowlist.
- В Git нет CSV, моделей, checkpoints, embeddings и record-level predictions.

Инструкция по исходным данным: [data/README.md](../data/README.md).
Архивирование source ничего не переобучает и не меняет в данных.
