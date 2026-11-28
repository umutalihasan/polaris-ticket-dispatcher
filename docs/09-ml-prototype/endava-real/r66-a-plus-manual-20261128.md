# R6.6.A+: пакет quantitative audit для самостоятельного запуска

**Обновление:** пользователь уже успешно выполнил все четыре шага, включая 26 tests и verify. См. [completed results](r66-a-plus-results-20261128.md). Повторять завершённый audit не требуется. Ниже сохранена исходная инструкция, а фразы об отсутствии результатов относятся к моменту выдачи пакета.

Дата: 28.11.2026. Пользователь разрешил implementation согласованного zero-fit/train-only дизайна. Код, targeted tests и команды подготовлены. **Assistant не запускал tests, preflight, audit или verify. Численные результаты пока отсутствуют.**

Исполнение выполняет пользователь в исходной CPU `.venv` Python 3.15.2. Новых зависимостей, encoder inference, training, model downloads или GPU не требуется. [Подробный дизайн](r66-a-plus-quantitative-design-20261128.md), [roadmap](r6-extended-roadmap-20261128.md), runtime config `configs/praktikum09-r66-audit.json`. Старый draft config сохраняется как закреплённый design contract, его статус не является текущим статусом implementation.

## 1. Последовательность команд

Запускать по порядку, только после успешного завершения предыдущего шага. Никакой CSV заполнять не нужно.

```powershell
Set-Location -LiteralPath 'C:\Users\umut0\Documents\Projects\polaris-ticket-dispatcher'

& .\.venv\Scripts\python.exe -B -m unittest tests.test_ml_research_r66_audit -v
if ($LASTEXITCODE -ne 0) { throw 'R6.6.A+ synthetic tests failed. Stop here.' }

& .\.venv\Scripts\python.exe -B -m scripts.audit_praktikum09_r66 --preflight
if ($LASTEXITCODE -ne 0) { throw 'R6.6.A+ preflight failed. Stop here.' }

& .\.venv\Scripts\python.exe -B -m scripts.audit_praktikum09_r66 --run
if ($LASTEXITCODE -ne 0) { throw 'R6.6.A+ audit failed. Preserve the run.' }

& .\.venv\Scripts\python.exe -B -m scripts.audit_praktikum09_r66 --verify
if ($LASTEXITCODE -ne 0) { throw 'R6.6.A+ verification failed. Preserve evidence.' }
```

Ожидаемые markers, только если соответствующая команда действительно прошла:

1. unittest: `OK`.
2. `R66_AUDIT_PREFLIGHT_OK_NO_FIT`.
3. `R66_AUDIT_COMPLETE_TRAIN_ONLY_ZERO_FIT`.
4. `R66_AUDIT_VERIFY_OK_NO_FIT`.

Эти строки не являются заявлением о прошедшем исполнении. Runtime package пока не проверен запуском. Targeted tests используют только synthetic arrays/dictionaries и mocked CSV adapters. Полный pytest suite, notebooks и существующие training controllers не запускаются.

## 2. Что проверяется перед расчётами

- Закреплённые train/fold hashes и native supports; 33995 train, 33986 Category benchmark, 9713 urgency oracle, 9663 serving, 9811 oracle/serving union.
- Frozen Type gate и его confusion matrix, включая 15 gate-lost U0.
- Exact manifest pins R3 cache, H, neural, R4, R6.3, R6.5 и AI review; читаются только явно разрешённые entries.
- E0 ID order, snapshot/revision provenance, FP32 finite/L2 contract. E1 extraction receipts, checkpoint manifest identity, train/eval ID hashes и task/fold association.
- Inner-fit FT02 восстанавливается только по recorded seed_index. Проверяются исходные ordered ID hashes; новый inner split не ищется.
- Live source hashes historical plan/cache lineage и текущего пакета. При mismatch исполнение останавливается, старые artifacts не исправляются.

Preflight не пишет run, не вычисляет новую NN геометрию и не симулирует sampling. Он читает разрешённые train/cache/OOF inputs, проверяет schemas, IDs, score semantics, finite/L2 arrays и source provenance. `--run` повторяет входные проверки перед своими расчётами. В конце audit выбранные input hashes проверяются повторно.

## 3. Выходы нового run

Run создаётся как `runs/p097r66audit-<UTC timestamp>-<suffix>`. Все его artifacts остаются локальными в игнорируемом Git каталоге runs.

| Artifact | Содержание |
|---|---|
| `plan.json` | Input/source hashes, environment, scopes, inner identity, AI provenance |
| `geometry.json` | E0/E1, class-to-class distributions, same/other margins, top-1/5/10, row/group и fold summaries |
| `category-errors.json` | Старые sealed metrics, common/paired errors, class template/group profiles |
| `duplicates-exact.json` | Exhaustive raw field-pair, normalized field-pair и joined-view conflicts |
| `duplicates-near.json` | Bounded candidate coverage, separate lexical/template/semantic flags и conflict strata |
| `text-structure.json` | Subject/body lengths, overlap, отдельно нормированный field cosine, thread/footer/workflow heuristics и error strata |
| `availability.json` | Marker presence и availability ledger; без первичной chronology состояния остаются unknown |
| `urgency-errors.json` | Шесть references, U0/U1/U2 confusion и margins, AP/PR, conditional/E2E, FP/FN, common/paired errors |
| `sampling.json` | Девять policies × три recorded inner scopes, exposure/coverage/repetition/concentration, три simulation seeds и joint loss mass |
| `summary.json` | Zero-fit/accounting flags, module coverage, B остаётся не выбранным |
| `resources.json` | Наблюдаемый RSS и wall time, не serving benchmark |
| `progress.jsonl` | Progress без исходного текста и original IDs |
| `private-*.json[l]` | Локальные ID/group/pair/marker evidence для разбирательства, не public reports |
| `manifest.json` | Hashes всех 16 outputs, current sources и zero-fit flags |

E1 vectors не смешиваются между checkpoint/task/fold. NN references только matching outer-train, same group исключён. Все EC1/3/12 и U0 queries сохраняются; control caps применяются один раз на task/class до fold partition.

Sampling exposure и repetition показываются отдельно за один epoch и суммарно за три. Natural shuffle имеет нулевое repetition внутри epoch, но cumulative repetition за три epochs включает обычные повторные предъявления каждого исходного объекта. Relative exposure multiplier сравнивает class exposure с natural reference. Loss mass приводится также в сумме по всем классам: uncorrected W03 при новом sampler может менять не только relative class weights, но и общий ожидаемый масштаб loss.

Near candidates включают same frozen groups, непустые normalized subject blocks и уже вычисленные selected-query NN pairs. До 8192 pair indices на большой block, до 150000 retained unique pairs, без полного Cartesian product или all-train N×N search. Доли относятся только к examined candidates. Semantic cosine не объявляется lexical duplicate или ошибкой native label.

## 4. Ресурсы и failure handling

Один CPU worker, один численный поток, 2 GiB observed worker RSS, wall limit 1200 секунд. Enforcement sampled, не hard OS memory cap. Запуск не подтверждает пригодность будущей модели под API latency contract. Автоматического retry или удаления claim нет.

Если audit не завершился:

```powershell
& .\.venv\Scripts\python.exe -B -m scripts.audit_praktikum09_r66 --status
```

`runs/p097r66audit-claim-v1.json`, partial outputs, progress и `failure.json` сохраняются. Повторный `--run` не начинает второй расчёт. После failure сначала анализ причины и отдельное решение о продолжении; не удалять claim для обхода защиты. Interrupted parent может оставить run без failure.json, это тоже incomplete evidence.

`--verify` проверяет sealed output hashes, accounting/flags и current source identity. Он не читает train/cache заново, не пересчитывает статистику и не повторяет audit. Это artifact-integrity verification, не независимая статистическая или nested проверка.

## 5. Следующее решение

После успешного audit пользователь передаёт console summary/manifest reference. Assistant читает конкретные новые aggregate reports и готовит critical results review, SWOT/weighted comparison и решение о дальнейшем методе.

Не выбирать sampler только по более ровным class masses. Сравнить rare exposure, unique group coverage, repeated multiplicity, margins, template conflicts и availability uncertainty. Concentration diversity не является independent sample count или потолком F1. AI descriptions не становятся native class semantics/gold/pseudo-labels; human verification по-прежнему отсутствует.

R6.6.B остаётся предложением **3 encoder + 3 hybrid LR = 6 fits для одной family**. Sampler, loss и exact config ещё не утверждены. Encoder sampling/loss change оценивается совместно; отдельные matched training controls в эти шесть fits не включены. Acceptance targets, 361 completed fits, 131 approved numbered ML decisions, 81 ADR и 24 unused nested inner fits сохраняются. Validation/final test закрыты, final только №13 и с явным разрешением. Git commit/push не выполнялись.
