# R6.6.B Recovery R1: отдельный ручной запуск

Дата:28.11.2026, Asia/Tomsk. Пользователь явно ответил «DEVAM EDELİM» на вопрос об **одной дополнительной encoder попытке** после [timeout failure](r66-b-timeout-20261128.md). Принят [recovery proposal](../../../configs/praktikum09-r66-b-recovery-proposal.json): новая policy `endava-r66-b-s5a-icw03-recovery1-v1`, runtime `configs/praktikum09-r66-recovery.json`. Старый proposal JSON сохранён с первоначальным статусом, последующее разрешение фиксирует отдельный runtime config.

**Обновление после исполнения: пользователь завершил78 tests, preflight,6 fits и verification83 outputs/9 epoch states.** [Результаты и critical review](r66-recovery-results-20261128.md): hybrid Macro0.630269937, цель0.72 не достигнута; completed total367, B attempts7 вместе с failed parent, reserve24. Assistant не запускал tests/preflight/serialization check/training/extraction/pipeline verify; прочитал aggregates и точечно сверил hashes. Старые pinned sources, failed run/claim/failure/progress и новый completed run не переписаны. Команды ниже сохраняют контракт выполненного запуска; повторять завершённое обучение не требуется.

## 1. Авторизованный budget и границы

Recovery R1:3 encoder attempts +3 hybrid LR attempts. Вместе с failed parent будет максимум7 B attempts:1 failed +6 потенциально completed. Только после успешных шести fits completed total367. Folds1/2 и LR ранее не запускались. Дополнительный retry относится к fold0, который начинает с original pretrained S02 заново; старых weights для продолжения нет.

Новые run/claim: `runs/p097r66br1-<UTC>-<suffix>`, `runs/p097r66br1-claim-v1.json`, `runs/p097r66br1-completion-v1.json`. Старый `p097r66b-20261127T185843Z-d7271bd9` только immutable parent evidence. Старую команду B1 не использовать для recovery и не удалять её claim.

Не меняются: native labels, frozen groups/outer folds, recorded inner split/ID hashes, S5a beta=.99, IC-W03, initialization seeds90400/1/2,3 epochs, optimizer steps1698/1701/1707, LR/scheduler, micro8/accum4/effective32 и inner checkpoint ranking. Prepared parent sampler files копируются **byte-for-byte**, с проверкой file/array hashes. Новые sampling schedules или удачные simulation seeds не выбираются.

## 2. Сначала targeted tests

Команды выполняет пользователь в исходной CPU `.venv`. Отдельный semantic Python выбирается автоматически по прежнему фиксированному пути. Новых packages/model downloads нет.

```powershell
Set-Location -LiteralPath 'C:\Users\umut0\Documents\Projects\polaris-ticket-dispatcher'
& .\.venv\Scripts\python.exe -B -m unittest tests.test_ml_research_r66_recovery tests.test_ml_research_r66_balanced tests.test_ml_research_r66_audit -v
```

Подготовлен21 новый synthetic test и57 прежних regression tests, всего78. Новый test module использует temporary directories с фиктивными bytes/JSON, typed scalar trees и mocked processes. Real train/model/GPU/optimizer execution в этих tests нет. Проверяются receipt-last publication, отсутствие overwrite, сохранение partial file, integrity mismatch, полные state sections/RNG, counters, scalar types и kill без retry. Пользовательский результат: `Ran 78 tests in 0.799s`, `OK`; assistant tests не запускал.

## 3. Read-only preflight

```powershell
& .\.venv\Scripts\python.exe -B -m scripts.run_praktikum09_r66_recovery --preflight
```

Проверяются:

- Parent claim/plan/failure/attempt/start/progress pins, неизменность всех B1 sources и отсутствие неожиданного completed checkpoint/новых attempts в parent.
- Train/fold/gate и прошлые H01/FT02/A+ contracts через прежние проверенные adapters, без нового split search и без повторения completed A+ calculations.
- Три parent sampler payloads и exact ordered scope/weight hashes. No sampling simulation/reselection.
- CPU environment и прежняя H01/R4-EC04 factory/W03. Factory inspection не вызывает fit.
- Semantic environment3.13.5, snapshot/revision/BF16/cap/reserve. Никакой BGE model loading, forward или optimizer step.
- Memory-only roundtrip трёх маленьких CPU tensors через установленный Safetensors: float array, byte RNG-like array и scalar step. Это проверка serialization backend, не ML smoke и не запись на диск.
- Минимум8GiB свободного диска для полных epoch states. Preflight не создаёт run/claim/checkpoint.

Успешные markers: `R66BR1_SEMANTIC_PREFLIGHT_OK_NO_FIT`, затем `R66BR1_PREFLIGHT_OK_NO_FIT`.

## 4. Запуск шести fits

Только после tests/preflight:

```powershell
& .\.venv\Scripts\python.exe -B -m scripts.run_praktikum09_r66_recovery --run
```

Порядок тот же: fold0 encoder -> extraction -> LR, затем folds1/2. Encoder timeout **1800s/fold**, extraction1800s/fold, CPU LR180s/2GiB/one thread. GPU allocator upper bound5GiB, reserve512MiB, один training process. Это ограничения, не обещание времени. Controller завершает child при timeout/Ctrl+C; автоматического training retry/fallback нет.

Каждые100 optimizer steps пишутся elapsed time и sampled resources; model initialization, tokenization, inner evaluation, checkpoint commit и outer prediction имеют отдельные stage records. Полный encoder step budget за R1 остаётся5106. Parent logged step1600 хранится как lower-bound evidence, exact parent step count неизвестен и не подменяется точным числом.

## 5. Полный epoch checkpoint

В каждом fold создаются immutable `epoch1`, `epoch2`, `epoch3`. После inner evaluation и фиксации best selection сохраняются:

1. `training-state.safetensors`: текущие model/head tensors, best inner model, AdamW tensor slots и CPU/all-CUDA RNG tensors. Всё detached/cloned на CPU, без shared tensor storage и без pickle.
2. `state.json`: типизированные optimizer groups/non-tensor state, parameter-name order, epoch/next epoch/draw cursor, optimizer count, inner history/best key, Python RNG state, dtype/shape inventory и source/input/payload lineage. Tuple/int keys сохраняются typed codec. NumPy RNG в training не потребляется: точные indices уже находятся в immutable payload.
3. `receipt.json`: committed marker с hashes первых двух файлов. Пишется последним. Binary partial публикуется одним rename внутри новой проверенной epoch directory. Partial файлы не удаляются, существующие epoch directories не перезаписываются.

CPU/metadata integrity tests не доказывают способность возобновить training bit-for-bit. Этот пакет сохраняет необходимые компоненты и проверяет commit/hash/schema; **CLI автоматического resume нет**. Любое будущее продолжение после нового сбоя требует отдельной reconciliation/проверки состояния. Старый failed parent по-прежнему не resumable.

Не меняется learning objective/число updates; checkpoint I/O добавляет wall/storage overhead. Final selected checkpoint определяется тем же inner Macro -> weighted -> earliest правилом; outer text не tokenized/forwarded до selection.

Практические primary references: [PyTorch checkpoint guidance](https://docs.pytorch.org/tutorials/beginner/saving_loading_models.html) описывает сохранение optimizer state вместе с model state; [Safetensors Torch API](https://huggingface.co/docs/safetensors/api/torch) описывает flat dense/contiguous tensors. Implementation сверялся также с локальным исходником установленного Safetensors0.8.0; версии environment не менялись.

## 6. Результат и verification

После успешного execution marker: `R66BR1_COMPLETE_TRAIN_ONLY`.

```powershell
& .\.venv\Scripts\python.exe -B -m scripts.run_praktikum09_r66_recovery --verify
```

Ожидаемый marker при успехе: `R66BR1_VERIFY_OK_NO_FIT`. Проверяются83 sealed outputs,9 epoch receipts/metadata, selected checkpoint/cache pins, source identity и accounting7 attempts/6 completed/1 failed parent. Данные, модели и metrics не пересчитываются. Полные state files занимают несколько GiB, integrity hashing может занять время.

`report.json` содержит direct/hybrid Macro/Weighted/per-class/fold results, paired corrected/regressed counts против A02/H01/FT02/R4, fixed-R4-EU04 joint, resources, parent failure и новых completed fits. Cached timing не является API benchmark. Успех исполнения не означает достижения Category Macro F1>=.72.

## 7. При сбое

```powershell
& .\.venv\Scripts\python.exe -B -m scripts.run_praktikum09_r66_recovery --status
```

Claim и все artifacts сохраняются. Повторный `--run` не начинает новые fits. Status показывает receipts present, без заявления об их уже выполненной integrity verification. Если есть full committed epoch state, он сохраняет progress; дальнейшее использование не активируется автоматически. Не менять pinned sources, claims, manifests, epochs или parent evidence для обхода защиты.

Target thresholds,24 nested reserve,131 numbered ML decisions/81 ADR и AI/human provenance сохранены. No urgency training, no manual CSV, no validation/final. Final independent test только №13 с явным разрешением. Git commit/push не выполняются. Assistant анализирует console/report после самостоятельного исполнения пользователем.
