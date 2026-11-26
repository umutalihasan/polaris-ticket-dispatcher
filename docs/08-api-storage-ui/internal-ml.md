# Internal ML API

[OpenAPI](../../contracts/internal-ml.openapi.yaml). Только subject/text. Два независимых ответа в одном all-or-nothing результате. `score_type=raw_class_probability`, два score [0,1] либо null, не гарантия accuracy; выбирать индекс через classes_. Immutable manifest: model_version, taxonomy_version, preprocess_version, library versions, two artifacts, SHA-256, source trust. Hash не доказывает происхождение; joblib только из доверенного deployment. Startup smoke и readiness. ML stateless, без DB credentials, без command registry. Capacity принадлежит реально работающему compute; отмена ожидания не освобождает слот до завершения. X-Deadline-At - предлагаемый wire header, clock-skew policy открыта; локальный monotonic clock для elapsed. Parallel strategy P1 только после benchmark.

![Inference](assets/10-ml-inference.svg)

## 8.10.1
POST /predict: subject ≤128, text ≤2048 Unicode code points, body ≤32768 bytes UTF-8 identity. 413 не сообщает durable outcome. Если корректный public request получил internal 413, Core трактует как integration/configuration fault, не как ошибку исходного пользовательского поля; после проверки terminal outcome выдаёт соответствующий public Problem. Сериализовать canonical payload без лишних пробелов.
