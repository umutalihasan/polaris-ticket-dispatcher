# Polaris F0 - результат двух full-train fits

28.11.2026. Пользователь завершил run `runs/p097polarisart-20261128T130614Z-6f748ae1`.
Manifest SHA-256: `72e91740c75bd47220b5ac4a8d25e5fed3311dfa4d94e729f5a8ee4a3ec7724b`.

| Task | Candidate | Train Macro | Historical OOF Macro | Fit seconds |
|---|---|---:|---:|---:|
|Department|PD-F03-W04-R02-M00-N00|0.999882330|0.993259370|8.36|
|Priority|PP-F03-W03-R00-M01-N00|1.000000000|0.998409898|5.66|

Обе модели обучены только на frozen Polaris train16153, прежними factory/weights.
LR завершился за 29 iterations,SVC за 89; convergence warnings нет. Сохранены полные
pipelines, classes order, weights, source/env/train pins и metadata. Accounting:
385+2=387; nested reserve24, Endava/encoder/CV fits0. Новых OPT/ADR номеров нет.

## Файлы и score semantics

Модели локально в `runs/p097polarisart-20261128T130614Z-6f748ae1/models/`:

- `department.joblib`:3120371 bytes, SHA-256 `647444e5d1727739eeb58e51b0d61c5caea7384a1ab042339d5cdf0c02db7806`.
- `priority.joblib`:1979177 bytes, SHA-256 `18a306c2db49a736244646dcd1c87f6a35c71420f1c23395d9e9585c5c686e27`.

Они не включены в Git. Department выдаёт raw predict_proba, calibration=false.
Priority SVC выдаёт raw margins, confidence=null. Нельзя превращать их в probability
простым sigmoid/softmax. Existing API global score_type требует отдельной сверки
с mixed LR/SVC adapter; API integration не выполнена.

## Что говорит сравнение с OOF

Train−historical OOF Macro gap:Department0.006622959,Priority0.001590102.
Train Priority critical560/560, но historical OOF TP/FN/FP=557/3/0 и recall0.994643.
Счётчики не подменяются train результатом. Это apparent full-train score против
старого adaptive OOF, не matched fold или independent test. Overfit absence
не доказано. CE и SVC hinge diagnostic имеют разные определения и не сравниваются.

Synthetic serialization/reload совпал 2/2 по labels/classes/scores на одном синтетическом
input без ground truth. Formal slide19 same-validation-record reload ещё открыт.
Сохранение моделей не означает final acceptance или закрытие всего №9.

## Известный дефект monitor

| Task | Launcher PID | Worker PID | Parent peak bytes | Worker self-reported OS peak bytes |
|---|---:|---:|---:|---:|
|PD|30692|15804|4153344|546365440|
|PP|23924|26840|4153344|544673792|

Parent supervisor следил за Windows launcher, а не actual Python worker. Около 4 MiB
в monitor.json не является памятью обучения. Self-reported worker peak около 521/519 MiB
ниже 2 GiB, но live RSS enforcement не подтверждён. Kill launcher не доказывает
остановку descendants при timeout. Это открытый дефект resource supervision,
который нужно исправить actual PID handshake/process-tree accounting/cleanup
перед будущими resource-sensitive workers. Старый runner/source/manifest закреплён
pins и не исправляется задним числом. Fit повторять не требуется и не разрешено.

## Область review

Проверены hashes16 JSON в пользовательском export, связь с локальным 18-file manifest,
claim/completion и 27 source pins. Наличие модельных файлов подтверждено по точным
путям; ассистент не загружал joblib и не запускал tests/training/inference/runner.
Model hashes взяты из sealed artifacts; это не новый independent model replay.
Validation/final не открывались. [Безопасный aggregate](../../reports/praktikum09-polaris-artifact-summary-20261128.json).

Дальше:0-fit bundle, API score semantics, отдельные nested/freeze/validation решения,
formal reload/error case и vertical integration №10. Endava цели 0.72/0.80 не меняются.
