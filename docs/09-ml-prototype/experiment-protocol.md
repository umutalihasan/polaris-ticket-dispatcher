# Практикум №9: протокол экспериментов

<!-- POLARIS-9.7-IMP:BEGIN -->

**28.11.2026.** Завершено 387 fit; две full-train модели Polaris сохранены, synthetic reload2/2. Nested reserve24 нетронут. Bundle, formal validation reload и API integration открыты; Endava targets не достигнуты. [Текущий статус](../STATUS.md). Validation/final закрыты.

<!-- POLARIS-9.7-IMP:END -->

<!-- POLARIS-9.6-IMP:BEGIN -->

**9.6.IMP (актуальный статус).** [Контракт 9.6.IMP](baseline-contract-9.6.md) и [48 решений](decision-register-9.6.md) имеют приоритет над историческим протоколом ниже. Шесть новых fit завершены; feature optimization не начиналась. [Локальная проверка](verification-9.6.md).

<!-- POLARIS-9.6-IMP:END -->

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**История 8R.8 (26.11.2026, до 9.6.IMP).** Исходный обязательный протокол №9 Polaris сохранён. Теперь оба профиля развиваются параллельно: 2 + 3 задачи, общие classifiers.py/classification_metrics.py/profiles.py; независимые split и metrics. Endava oracle urgency и predicted gate отдельно; никакого mapping к critical. Group robustness и normalized partial weighting в 9.7. [Endava](endava-real/README.md), [8R.8](../08-api-storage-ui/dual-profile/README.md).

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

## Принятые решения 9.1-9.3

Исполняемый notebook и общие модули Python; CLI использует те же функции. Независимые pipeline для department и priority, общий `src/text.py`. Версионированная JSON-конфигурация с проверкой типов, отдельный каталог каждого запуска, fingerprint условий, проверяемый комплект из двух выбранных моделей на следующем этапе. Воспроизводимость данных, среды, конфигурации и прогнозов.

Фиксированная схема `id,subject,text,department,priority`; только subject и text в признаках. Пустая историческая тема сохраняется, `keep_default_na=False`. `combine_text()` используется без изменений. `normalize()` предназначена только для контроля пересечений. Не изменяем исходный текст агрессивной очисткой. Профиль `text-join-v1`, отдельная проверка входа API. Справочник `contracts/taxonomy.json` версии 1.0.0.

Обязательный unigram TF-IDF baseline сохраняется. Дополнительные кандидаты: word (1,2), char_wb (3,5), гибрид FeatureUnion с равными весами. CountVectorizer при необходимости. Начальные ограничения char: min_df=2, max_features=100000; word: стандартные параметры, min_df=1. L2 и стандартная токенизация, sublinear TF только отдельным экспериментом. Разреженные матрицы, CPU, без преобразования в dense. Сравнение метрик, покрытия и ресурсов. Field-separated features согласованы для контролируемого сравнения после baseline; embeddings отложены. Расширенные эксперименты только после обязательных пяти строк отчёта.

## 9.4: D00 и P00

Train 16153, validation 4000. Исторические SHA-256 из `83ed27e0e541dc9db507c82d517fffcbba3ca981:reports/split_metadata.json`. Только эти две выборки читаются. Не запускать подготовку или повторное разбиение. Holdout зарезервирован до №13. Event ID в экспортированных CSV отсутствует; Train-only group-aware sensitivity согласована отдельно; frozen split сохраняется.

`DummyClassifier(strategy="constant")`: наиболее частая метка train, при равенстве первая в сортированном списке. Оценка на всех validation ID в исходном порядке. Macro F1 и Weighted F1 по полному справочнику, zero_division=0. Для priority: TP, FN, FP и recall critical; если истинных critical нет, recall не определена. Результаты не являются итоговой приёмкой №13.

Запуск из корня: `python -m scripts.run_praktikum09_frequency`. Каталог `runs/p09-frequency-*` содержит две строки `validation.csv`, прогнозы по ID, конфигурацию, статус и metadata. Это промежуточный эксперимент, не deployable bundle. Notebook и две выбранные модели будут подготовлены после обязательных текстовых экспериментов. Реальные результаты записывает локальный запуск, не данный документ.
