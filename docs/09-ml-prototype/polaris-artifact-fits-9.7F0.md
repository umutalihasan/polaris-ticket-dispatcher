# №9.F0 — два full-train artifact fits Polaris

Дата:28.11.2026,Asia/Tomsk. Пользователь подтвердил точное предложение2fits ответом
«Devam edelim şimdi.» после вопроса о Department LR + Priority SVC. Разрешение
относится к двум artifact-generation fits; не к freeze, validation или final.
Training-authorized=true в новом config — отдельный record, старый review draft
с false и исторические manifest/source/claim не перезаписываются. Новых OPT/ADR нет.

## Неизменная конфигурация

Department: PD-F03-W04-R02-M00-N00 — historical LogisticRegression,C=3,
class_weight=balanced,max_iter500,random_state42. Priority: PP-F03-W03-R00-M01-N00 —
LinearSVC,C=1,dual=auto,max_iter5000,tol0.0001,random_state42; W03 alpha0.75 через
historical normalized sample_weight, НЕ class_weight=balanced. Никаких изменений
classifier/optimizer/seed/feature parameters или calibration. Historical factory
src.ml.optimization.pipeline_factory используется непосредственно и сохраняет
pickle module identity TextInput. F03 — word+char sparse union,join subject/text,N00.

Только data/train.csv,16153rows, точный известный train SHA и исходные supports.
Features строго subject/text, labels отдельно; ID/department/priority не features.
Нет чтения validation/final/Endava, изменения labels/folds/splits, group regeneration,
нового CV, nested fitting, threshold/feature/hyperparameter search. Original factory
imports cv_protocol/data_pipeline, но их loaders/splitters никогда не вызываются.

## Бюджет и исполнение

Два последовательных child process, ровно1 model.fit на child. Общий fit budget2,
completed385→387 только после2 successful fit returns. Две fitted feature pipelines
входят в эти2 classifier fits; это не4 отдельных ML fits. Nested24 не расходуется;
новый budget не берётся из исчерпанного classical reserve. Tests и preflight0fit.
Training/test/preflight/verify выполняет пользователь, ассистент ничего не запускает.

Original CPU .venv Python3.15.2, pinned packages (включая косвенный Matplotlib),
threads1. Wall180s/worker, RSS2GiB/worker по sampled/OS peak; parent memory не входит
в worker cap, global hard-memory enforcement не заявлен. Heartbeat каждые10s.
Лимит включает child initialization, fit и serialization/diagnostics, не parent
preflight. Timeout/RSS violation останавливает run, без fallback, cap increase/retry.

Parent и каждый child имеют audit guard. Windows Popen list/quoted-commandline
forms допускаются только для точного Python/worker/task/run/cwd. Все другие shell,
network, encoder library imports запрещены. Read allowlist — один train + source/
historical JSON; dataset/run enumeration запрещено. TEMP/JOBLIB/MPL cache находится
в новом runtime/<task> subtree: там допустимы вспомогательные writes/enumeration.
Вспомогательный font/temp cache не включён в sealed scientific evidence inventory.
Старые datasets/runs/claims/model artifacts никогда не изменяются и не загружаются.

Exclusive stage claim создаётся до первого attempt; each attempt — до worker;
worker-started — до imports; fit-started — непосредственно до fit; fit-returned —
сразу после возвращения fit, до диагностики/serialization. При convergence warning
fit остаётся учтённым как returned, но весь run не признаётся завершённым. При
ошибке сохранить claim и все частичные receipts; никаких automatic retry/resume.
Повторный --run только показывает состояние существующего claim и не обучает.
Ручное удаление claim не разрешено. Partial accounting виден через --status.

## Loss/overfit diagnostics и scope

После каждого fit вычисляются train Macro/Weighted F1, per-class и critical counts,
рядом сохранены неизменные historical OOF metrics этого же candidate config.
Разность full-train apparent score и historical adaptive OOF — descriptive gap:
модели обучены на разных объёмах train, это не matched fold train/eval сравнение.
Она не доказывает отсутствие overfit, не заменяет nested или independent final.

Для LR сохраняются train unweighted/weighted CE без L2. Для SVC — weighted mean
OvR squared hinge, сумма по class axis, без L2. Это диагностические числа, не
полная optimizer objective/epoch loss. CE и hinge не сравниваются между собой.
Per-epoch validation loss/early stopping не добавляются: закрытая validation
не используется и параметры ранее выбранных fixed linear models не меняются.
Никаких новых утверждений о достижении Endava targets или final quality.

## Artifacts и reload

Новые models/department.joblib и models/priority.joblib — полные fitted pipelines.
Их metadata содержит classes order, params, weights, feature/source/env/train pins,
байты/SHA, receipts и task score semantics. Department — raw predict_proba,
calibrated=false. Priority SVC — raw margin; confidence=null. Нет sigmoid/softmax
под видом probabilities. Константа score_type существующего mixed API остаётся
вопросом будущей интеграции; этот runner не меняет OpenAPI/UI/production adapter.

Каждый child загружает только собственный только что записанный и хешированный
joblib, сравнивает classes,labels,confidence,scores на одном авторском synthetic
input до/после reload. Ожидается2/2 models matched. Это serialization smoke,
НЕ formal slide19 check на той же validation записи и не оценка качества synthetic
ticket. Ground truth этому input не назначается.

18 declared evidence files плюс manifest и два stage receipts. --verify hashes
18 файлов, source/plan/claim linkage; не загружает модели и не обучает. --export-json
содержит16 aggregate/receipt JSON + export manifest, без joblib, raw train text,
ID lists, record predictions или runtime scratch. Модельные файлы остаются локально.

## Что после результата

Проверить два fit receipts, model hashes, отсутствие convergence warning, train/OOF
gap, score semantics и synthetic reload2/2. Если всё корректно, артефакты для
страницы18 готовы; страница19 formal validation reload, пример ошибки страницы15,
immutable freeze/9.7.G и API integration остаются отдельными шагами. Это не финальная
сдача всего практикума. Full nested24 и minimum targets0.72/0.80 сохраняются.
Final test до №13 и отдельного разрешения. Нового обучения сверх этих2fits нет.
