# Проверка OPT-10

## Компоненты

- `src/ml/shortlist_opt10.py`: verification, selection, preview, freeze, verify-frozen.
- `scripts/run_praktikum09_opt10.py`: отдельный CLI без команды validation.
- `tests/test_ml_shortlist_opt10.py`: десять fixture-тестов.

## Проверка в локальной среде разработки

```powershell
python -m pytest -q tests/test_ml_optimization.py tests/test_ml_cv_protocol.py tests/test_ml_resource_profile.py tests/test_ml_optimization_runs.py tests/test_ml_baseline96.py tests/test_ml_shortlist_opt10.py
```

Результат в изолированной Linux-среде, scikit-learn 1.8.0: 65 passed (55 прежних и 10 новых). Новые тесты используют синтетические предсказания, включая полную цепочку из 81 кандидата. Прежние тесты могут выполнять fit на синтетических fixtures. Фактические наборы train/validation/final в этой среде не читались.

## Проверка фактической цепочки пользователя

```powershell
$normRun = 'runs/p097-20261126T162258Z-3c5076b7'
python -m scripts.run_praktikum09_opt10 --preview --previous-run $normRun
```

Preview не создаёт run и не изменяет файлы. Проверяются шесть stages, исходные SHA-256 и environment, train pins, folds, 81 candidate evidence, 81 полный OOF набор, pooled/fold метрики и идентичность N00/N01. Вычисляются shortlist и условные/joint метрики на OOF. Ожидаются 79 представителей и до 10 кандидатов, `OPT10_PREVIEW_OK_NO_FIT`. Фактический результат ещё не получен. При ошибке не изменять источник, не отключать guard и не продолжать freeze.

## После отдельного решения о завершении исследований

Для исходной цепочки 81 кандидата CLI поддерживает `--freeze --previous-run <normalization-run>` и `--verify-freeze --previous-run <freeze-run>`. Не выполнять сейчас. Расширенная исследовательская цепочка Endava потребует отдельного контракта. Не использовать старый validation runner для OPT-10 freeze. Holdout Polaris и final test Endava остаются закрыты до практикума №13.
