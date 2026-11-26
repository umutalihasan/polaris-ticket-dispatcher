# Контракт 9.6.IMP

См. [48 решений](decision-register-9.6.md). Существующие модули и runner 9.4/9.5/8R.8 не переписываются. Конфигурация `configs/praktikum09-baselines.json` фиксирует ровно шесть кандидатов. Отдельный engine `src/ml/baseline96.py` использует существующие factory, TaskSpec, score и loader.

| ID | Задача | Train | Validation | Вес |
|---|---|---:|---:|---|
| P01/P02 | priority | 16153 | 4000 | None / balanced |
| T01/T02 | ticket_type | 33995 | 9704 | None / balanced |
| U01/U02 | urgency | 9713 | 2763 | None / balanced |

Urgency обучается только на истинном Type 0. Для офлайн композиции прогнозы urgency вычисляются также на всех 9704 validation. Это не runtime execution. Gate использует predicted Type, outcome U0/U1/U2/N/A, failure не является N/A. Частотная цепочка G00 и четыре пары T01/U01, T01/U02, T02/U01, T02/U02. Oracle не использует gate; joint по ID, 5 сравнений Polaris и 9 Endava. Не умножать accuracy.

До fit проверяются независимые SHA-256 development, точные пути, scope, старые completed runs, ID, actual/predicted, fixed labels, metrics replay, mode. Исторические run не имеют нового manifest: новый digest фиксируется при повторном использовании, не является независимым доказательством неизменности с момента прошлого запуска. Старые файлы не модифицируются. При несовпадении stop, без автоматического refit. Контроль ссылок рассчитан на доверенную локальную файловую систему без параллельной подмены файлов; не security sandbox.

Результаты в новых локальных run. Полные probability vector и raw score, порядок classes, размер модели, sparse nnz, zero vectors, fit/transform/predict/probability seconds, convergence, reload первого eligible validation ID. Peak RSS явно NOT_MEASURED, если отдельное измерение не реализовано. Batch timing не является HTTP latency. Нет score fusion, calibration или оптимизации. Type 1 в runtime не имеет urgency score; локальные offline scores не публикуются.

[Локальные результаты и ограничения](verification-9.6.md). Ниже приведён воспроизводимый протокол, повторное обучение для закрытия этапа не требуется.

## Запуск

Из корня repo, в существующем .venv:

```powershell
python -m scripts.run_praktikum09_priority --preflight
python -m scripts.run_endava_conditional --preflight
python -m pytest tests/test_ml_baseline96.py -q
```

Далее отдельно, только по решению пользователя:

```powershell
python -m scripts.run_praktikum09_priority
python -m scripts.run_endava_conditional
python -m scripts.evaluate_praktikum09_joint --polaris-run "runs/<точный ID>" --endava-run "data/external/endava-real/runs/<точный ID>"
```

Manifest обязателен для чтения новых completed runs. Suite не обучает модели. Полярис: пять официальных строк и восемь столбцов прогнозов; D02 остаётся дополнительным сравнением. Ошибки priority фиксируются по ID, без текста. Для разбора ошибки по требованиям слайда 15 необходим отдельный локальный просмотр выбранной validation записи; не публиковать реальные тексты. Notebook 09 и 09R являются тонкими независимыми читателями, требуют указать точный suite ID; исполнены в локальных копиях с указанным suite ID; исходники остаются параметризованными. Финальные два joblib с именами из слайда 18, выбор моделей, API handoff и итоговая сдача остаются открыты. Независимая проверка напарником не проведена и не планируется автором; освобождение от требования преподавателем не подтверждено.

## Схемы

[Shared core](assets/96-01.svg) | [Isolation](assets/96-02.svg) | [Conditional graph](assets/96-03.svg) | [Evaluation](assets/96-04.svg) | [Run lifecycle](assets/96-05.svg) | [Experiment graph](assets/96-06.svg).
