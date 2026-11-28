# 9.7. Проверка реализации

Статус: пакет исходного кода, до локального preflight. Никаких измеренных результатов оптимизации нет.

Проверка на синтетических fixtures в среде сборки: 30 новых tests + 16 baseline96 tests = 46 passed. Проверены 7 sparse features, 3 classifiers, normalized weight endpoints, parity F00, N01, fixed folds, negative split access, worker timeout и RSS rejection, stage chain, shortlist, synthetic validation claim, manifest tampering и budget. В end-to-end fixture используется сокращённая матрица из пяти кандидатов, монитор подменён; настоящие worker tests отдельно проверяют spawn. Это не 243 реальных CV fit и не полная regression suite. Среда сборки отличается от целевой Windows/Python 3.15/scikit-learn 1.9.1.

Локально предстоит: targeted pytest, guarded regression (исключение старого split reconstruction test), preflight на pinned train, проверка fold support и group sizes, стадии A-E, анализ freeze до validation, validation, notebook. Не запускать `test_actual_splits_when_data_available` без отдельной политики, он открывает cleaned.csv. Не читать final split.

Известные ограничения: group feasibility неизвестна до preflight; Polaris exact groups не устраняют все template зависимости; RSS polling не hard cap; native urgency коды не подтверждены codebook; raw scores не calibrated; финальный artifact selection в 9.9 и production integration в №10. Пакет не меняет runtime или contracts.

[Протокол](optimization-protocol-9.7.md) | [Матрица](optimization-matrix-9.7.md).
