# Источник данных

V. Marinovich, *Polaris Support Tickets - Synthetic Dataset (v2)*, 2026.
- [Карточка](https://huggingface.co/datasets/VladislavMarinovich/polaris-support-tickets-v2)
- [CSV](https://huggingface.co/datasets/VladislavMarinovich/polaris-support-tickets-v2/resolve/main/polaris_tickets_v2.csv)
- [Проект автора](https://github.com/VladislavMarinovich/saas-support-rag-triage)
- Лицензия набора: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). При публикации адаптированных данных сохранять атрибуцию, лицензию и обозначать изменения. Исходный набор и производные CSV в репозиторий не включены.

По карточке: 23 994 строки, 15 полей, английский язык, имитация работы вымышленного сервиса. Разметка синтетическая, не исторические решения реальных операторов. Набор включает несколько каналов, не только email. Пригодность для курса: выбираем весь набор как источник кандидатов и после проверки оставляем не менее 12 000 пригодных записей, если это возможно.

## Получение файла (PowerShell)

Из корня репозитория:

```powershell
Invoke-WebRequest -Uri 'https://huggingface.co/datasets/VladislavMarinovich/polaris-support-tickets-v2/resolve/main/polaris_tickets_v2.csv' -OutFile 'data/polaris_tickets_v2.csv'
Get-FileHash data/polaris_tickets_v2.csv -Algorithm SHA256
```

Сохранить хеш и ревизию источника при №5. Не изменять исходный CSV. Если ссылка изменится, скачать CSV через вкладку Files карточки. На этапе №5–6 файл проанализирован, хеш и результаты в [паспорте](../docs/05-data-quality/data-card.md). `python -m scripts.prepare_data` создаёт локальные `data/cleaned.csv`, `data/removed_duplicates.csv`, `data/train.csv`, `data/validation.csv`, `data/test.csv`. Не добавлять данные, метки теста и модели в Git.
