# Endava-real: независимый контур данных и runtime профиль

<!-- POLARIS-9.7-IMP:BEGIN -->

**28.11.2026.** Завершено 387 fit; две full-train модели Polaris сохранены, synthetic reload2/2. Nested reserve24 нетронут. Bundle, formal validation reload и API integration открыты; Endava targets не достигнуты. [Текущий статус](../../STATUS.md). Validation/final закрыты.

<!-- POLARIS-9.7-IMP:END -->

<!-- POLARIS-9.6-IMP:BEGIN -->

**9.6.IMP (актуальный статус).** T01/T02 и U01/U02 выполнены; oracle 2763, predicted gate 9704. [Контракт](../baseline-contract-9.6.md). [Локальная проверка](../verification-9.6.md).

<!-- POLARIS-9.6-IMP:END -->

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**История 8R.8 (26.11.2026, до 9.6.IMP).** Актуальная цель: полноценный второй workspace в общем runtime, а не research-only. 9.6: ticket_type standard/balanced, conditional urgency standard/balanced и predicted-gate evaluation; 9.7-9.12: selection и bundle. Локально сообщены 144 passed + 17 subtests (6.14 s), 25 targeted tests (2.42 s), pip check OK, все 4 OpenAPI OK, PostgreSQL 17 schema-v2 COMMIT и smoke ROLLBACK с exit 0. Повторные 9 baseline-метрик совпали. Exact prediction parity: Polaris frequency 4000/4000, department 4000/4000, Endava 41579/41579 строк выходного CSV, отличий 0; схемы совпали. Это не число уникальных Endava tickets. Источник: вывод пользователя от 26.11.2026; HTTP, конкурентные транзакции и production latency не проверены. [Итог](../../08-api-storage-ui/dual-profile/closure-8R8.md).

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

**Актуальный статус 8R.8:** ограничение research-only отменено. [Dual-profile contracts](../../08-api-storage-ui/dual-profile/README.md), [7R architecture](../../07-architecture/dual-profile-addendum.md), [5R quality](5R/quality-report.md), [6R EDA](6R/README.md). Ниже сохранено описание выполненного 9.5R эксперимента; оно не означает отказ от будущей runtime интеграции.

Цель: проверить архитектуру классификации на реальных обработанных обращениях, не подменяя основную таксономию Polaris. Исходный набор: IT Incidents, DOI 10.17632/7pfzrjpct7.1, https://data.mendeley.com/datasets/7pfzrjpct7/1, заявленная лицензия CC BY 4.0. Исходная работа: https://github.com/karolzak/support-tickets-classification. Побайтовое совпадение с исходной публикацией Endava не установлено. CSV из предоставленного ZIP закреплен SHA-256 в configs/endava-real.json. Тексты очищены авторами источника; это не исходные необработанные сообщения.

## Контракт и границы

- title -> subject, body -> text; технический ID ENDAVA-xxxxxx соответствует номеру строки закрепленного источника, не ID исходной системы.
- Исходные числовые коды сохраняются строками. Не определяем их семантику без словаря источника. Никаких искусственных меток.
- Вход: только общий combine_text(subject, text). Метаданные, ID, тип, категория, срочность и влияние не входят в признаки.
- Категория не эквивалентна department; urgency не эквивалентна priority. Для ticket_type=1 коды urgency=3 и impact=4 постоянны. Условная задача urgency ограничена type=0, классы 0,1,2; значение кодов неизвестно.
- 13 исходных категорий. Для category benchmark минимум 20 записей на класс до разбиения; коды 0, 2, 10 (9 записей) сохраняются в train, но исключаются из обучения и оценки category. Иные задачи могут использовать их. 10 оцениваемых классов; класс 12 имеет малую поддержку.
- Seed 42, случайное разбиение по category, 70/20/10 с округлением вниз validation/test, малые классы train-only. Ни дат, ни event ID нет. Проверены ID и нормализованные body/join без пересечений; это не гарантия независимости событий. Разбиение фиксируется до обучения. Ввиду уже изученной общей статистики test не полностью слепой на уровне агрегатов, но прогнозы на нем не вычисляются.
- Эксперименты: category freq, text, balanced; ticket_type freq; conditional urgency freq. TF-IDF defaults + LogisticRegression(max_iter=500, random_state=42), меняется только class_weight. Общие fit_frequency, score, make_text_classifier (совместимая обёртка make_department_model сохранена). Оценка по исходным кодам, macro/weighted F1, accuracy, precision/recall/F1/support, confusion matrix. Critical recall не определен.
- Отдельный аудит: повтор balanced, train-only vocabulary, две перестановки меток, word cosine ближайших соседей. Это не полноценная проверка семантических шаблонов. Выбор окончательной модели отложен.
- В 9.5R runtime не изменялся. В 8R.8 приняты v2 API, целевая SQL схема и UI для обоих профилей; реализация №10. Основная таксономия Polaris не меняется. Не читаем Polaris raw/train/validation/holdout. Endava test создается при разбиении; последующие скрипты читают только train/validation и метаданные.

## Исторический запуск 9.5R из корня

```powershell
python -m pytest tests/test_endava_real.py -v
python -m scripts.run_endava_real
python -m scripts.audit_endava_real --run-id <ID_из_вывода>
```

Подготовка отказывается перезаписывать существующий prepared. Каждый запуск создает новый каталог. CSV и runs исключены из Git локальным .gitignore. Архив не копируется в репозиторий. В Git следует хранить код, конфигурацию и обезличенные агрегаты, а не исходные тексты. Не добавлять автоматически predictions и ID ошибок. В 9.5R модели не сериализовались; в 9.6.IMP сохранены локальные baseline candidates, не bundles для deployment. Исторические результаты 9.4/9.5 сохранены; общий ML core refactored в 8R.8, exact replay подтверждён.

## Следующий этап

9.6.IMP завершён. Следующий этап: локальный preflight контролируемой оптимизации 9.7, прежде всего category и conditional urgency. Результаты разных таксономий нельзя считать сопоставимыми напрямую. Согласованы v1 Polaris и v2 dual-profile; runtime интеграция №10.

## Контрольный запуск

reference-evidence.json содержит фактические агрегаты предоставленного CSV, разбиение, результаты и аудит в изолированной среде Linux (Python 3.13.5, sklearn 1.8.0). Category: macro F1 0.082490 / 0.465827 / 0.520844; weighted F1 0.579060 / 0.852025 / 0.824190. Это не результаты локальной Windows-среды пользователя. Локальные метрики и exact replay подтверждены 26.11.2026.

<!-- 96-closure-start -->

## Статус этапа 9.6.IMP

Базовые эксперименты и локальная проверка завершены: 15 методов для пяти задач, 5 conditional chains, 14 joint evaluations. Следующий этап: 9.7 Controlled Optimization.

[Результаты и ограничения](../verification-9.6.md). Окончательный выбор моделей, итоговые bundles, runtime и финальная оценка ещё не выполнены.

<!-- 96-closure-end -->
