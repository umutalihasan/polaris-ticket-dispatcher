# Источник данных

<!-- POLARIS-9.7-IMP:BEGIN -->

**28.11.2026.** Завершено 387 fit; две full-train модели Polaris сохранены, synthetic reload2/2. Nested reserve24 нетронут. Bundle, formal validation reload и API integration открыты; Endava targets не достигнуты. [Текущий статус](../docs/STATUS.md). Validation/final закрыты.

<!-- POLARIS-9.7-IMP:END -->

<!-- POLARIS-9.6-IMP:BEGIN -->

**9.6.IMP (актуальный статус).** 9.6.IMP использует только четыре pinned development CSV. Не запускать подготовку, не читать или хешировать закрытые split. [Контракт](../docs/09-ml-prototype/baseline-contract-9.6.md). [Локальная проверка](../docs/09-ml-prototype/verification-9.6.md).

<!-- POLARIS-9.6-IMP:END -->

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**История 8R.8 (26.11.2026, до 9.6.IMP).** Два независимых frozen split: Polaris 16153/4000/2000 и Endava 33995/9704/4850 (размеры final из исторических метаданных). Endava category train eligible 33986; 9 редких записей остаются в train для других задач. Не запускать повторную подготовку. Только train/validation в development, оба final закрыты до №13; не читать и не хешировать. CSV, runs, joblib вне Git. Runtime tickets создаются независимо от training records. [Endava](../docs/09-ml-prototype/endava-real/README.md).

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

V. Marinovich, *Polaris Support Tickets - Synthetic Dataset (v2)*, 2026.
- [Карточка](https://huggingface.co/datasets/VladislavMarinovich/polaris-support-tickets-v2)
- [CSV](https://huggingface.co/datasets/VladislavMarinovich/polaris-support-tickets-v2/resolve/main/polaris_tickets_v2.csv)
- [Проект автора](https://github.com/VladislavMarinovich/saas-support-rag-triage)
- Лицензия набора: [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). При публикации адаптированных данных сохранять атрибуцию, лицензию и обозначать изменения. Исходный набор и производные CSV в репозиторий не включены.

По карточке: 23 994 строки, 15 полей, английский язык, имитация работы вымышленного сервиса. Разметка синтетическая, не исторические решения реальных операторов. Набор включает несколько каналов, не только email. Пригодность для курса: выбираем весь набор как источник кандидатов и после проверки оставляем не менее 12 000 пригодных записей, если это возможно.

## Историческое получение файла (PowerShell, №5)

Не выполнять команды подготовки и полного хеширования на текущем этапе 9.7. Использовать только зафиксированные development split.

Из корня репозитория:

```powershell
Invoke-WebRequest -Uri 'https://huggingface.co/datasets/VladislavMarinovich/polaris-support-tickets-v2/resolve/main/polaris_tickets_v2.csv' -OutFile 'data/polaris_tickets_v2.csv'
Get-FileHash data/polaris_tickets_v2.csv -Algorithm SHA256
```

Сохранить хеш и ревизию источника при №5. Не изменять исходный CSV. Если ссылка изменится, скачать CSV через вкладку Files карточки. На этапе №5–6 файл проанализирован, хеш и результаты в [паспорте](../docs/05-data-quality/data-card.md). `python -m scripts.prepare_data` создаёт локальные `data/cleaned.csv`, `data/removed_duplicates.csv`, `data/train.csv`, `data/validation.csv`, `data/test.csv`. Не добавлять данные, метки теста и модели в Git.

<!-- POLARIS-08-9:BEGIN -->
## Связь с контрактами №8

Runtime `subject` и `text` обязательны; исторический пустой subject допустим в training preprocessing. `body` отображается в `text`, `routing` - в `department`. ID исходного набора не является runtime UUID. [Domain](../docs/08-api-storage-ui/domain.md), [валидация](../contracts/validation-policy.json), [taxonomy](../contracts/taxonomy.json).

Не менять утверждённое разбиение 16 153 / 4 000 / 2 000. Для обезличенного примера использовать только существующий train; границы длины изучать только по train/validation. Не читать или использовать holdout до №13. Числовые лимиты утверждены в 8.10.1.
<!-- POLARIS-08-9:END -->

<!-- POLARIS-08-10-1:BEGIN -->
## Уточнение 8.10.1

Лимиты утверждены: subject 128, text 2048 Unicode code points, body 32768 bytes. Пример TCK-000054 выбран из предоставленного отчёта train. [Data evidence](../docs/08-api-storage-ui/review/data-evidence-8.10.1.json). Holdout не открывать; provenance train/validation подтверждён по артефактам №6 (8.10.2).
<!-- POLARIS-08-10-1:END -->

<!-- POLARIS-08-10-2-EVIDENCE:BEGIN -->
## Историческая целостность split (8.10.2)

Train и validation совпали по SHA-256 с `reports/split_metadata.json` из commit `83ed27e0e541dc9db507c82d517fffcbba3ca981`. Использовать неизменные 16153/4000 записей; seed 42 не является заменой проверки хеша. `python scripts/verify_praktikum08_split_history.py` читает только два утверждённых CSV и исторические метаданные. Holdout не проверялся и закрыт до №13. [Доказательства](../docs/08-api-storage-ui/review/local-evidence-8.10.2.json).
<!-- POLARIS-08-10-2-EVIDENCE:END -->
