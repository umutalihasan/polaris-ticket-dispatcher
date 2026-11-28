# История сообщений до сверки F0

Исторические статусы ниже не описывают текущую готовность. Актуальный источник — [STATUS](../STATUS.md).

# Практикум №9: ML-прототип

**28.11.2026, R6.6.C zero-fit design подготовлен.** [Feasibility, alternatives, конкретный C01 и urgency follow-up](endava-real/r66-c-nonlinear-design-20261128.md), [proposal config](../../configs/praktikum09-r66-c-proposal.json): установленный MLP64 на прежних R4-EC04/pretrained S02 inputs, ровно 20 epochs, proposed3 classifier attempts без LR repeats/encoder training. Full dense input потребовал бы 11.74–15.32 GiB; сохраняется CSR. Дизайн фиксирует изменение minibatch weight normalization, отсутствие inner selection и отдельный resource ceiling900s/2 GiB. Это reviewable proposal, не training approval или implementation. Assistant не запускал tests/preflight/fits; completed367, reserve24, closed splits сохранены.

**28.11.2026, Recovery R1 завершён пользователем.** 78 tests OK, preflight,6 fits и verification83 outputs/9 epoch states успешны. Run `p097r66br1-20261127T194312Z-08b6fbac`, manifest `f128763d502598c0b396e5b0f0032ad4dacf4039ebf7df2e87e509d4816fc10f`. [Результаты и следующий zero-fit шаг](endava-real/r66-recovery-results-20261128.md): Category direct Macro0.581661594, hybrid0.630269937; цель 0.72 не достигнута, A02 остаётся research leader0.652254827. **Completed fits367**, B attempts7 включая failed parent, nested reserve24. Assistant прочитал aggregates и точечно сверил hashes; tests/preflight/training/pipeline verify не запускал. Pinned sources/runs не менялись. Следующий новый fit budget не назначен. Нижние блоки сохраняют историю прежних этапов.

**28.11.2026, Recovery R1 принят пользователем и подготовлен.** На явное разрешение одного дополнительного encoder attempt добавлен [отдельный manual/package](endava-real/r66-recovery-manual-20261128.md): timeout1800s, полные immutable epoch states, parent payloads без перегенерации, отдельный claim/run `p097r66br1`.21 synthetic tests подготовлен, старые 57 сохранены. Assistant не запускал tests/preflight/training/verify. Failed B1 source hashes совпали с parent claim; completed fits361, parent failed attempts1, reserve24. До execution R1 новых результатов нет.

**28.11.2026, B fold0 остановлен timeout900s.** Пользователь подтвердил 57 tests и preflight OK. Run `p097r66b-20261127T185843Z-d7271bd9` дошёл до последнего logged step1600/1698; checkpoint/result не сохранены.1 failed encoder attempt,0 completed B fits, total361, reserve24. [Разбор и отдельный recovery proposal](endava-real/r66-b-timeout-20261128.md): timeout1800s, durable full epoch states, отдельный run/source и один дополнительный encoder attempt, ещё не разрешённый. V1 claim/sources/artifacts не менялись, assistant ничего не запускал.

**28.11.2026, B preflight schema fix подготовлен.** Пользовательский preflight остановился до training на отсутствии legacy config в A+ input inventory. B теперь использует verified chain через sealed A+ runtime config; [разбор и повторная проверка](endava-real/r66-b-preflight-fix-20261128.md).31 B +26 A+ tests подготовлены, assistant ничего не запускал. Claim/completion B отсутствовали, fits361, reserve24. Completed A+ artifacts не менялись.

**28.11.2026, R6.6.B пакет подготовлен после «Devam edelim».** Принята конкретная S5a beta=.99 + importance-corrected W03 family, бюджет 3 encoder+3 hybrid LR, исполнение только пользователем. Добавлены отдельные runtime sources/config,26 synthetic tests и [manual](endava-real/r66-b-manual-20261128.md). Assistant не запускал tests/preflight/GPU check/training/extraction/verify. Completed fits всё ещё 361, reserve24; возможный total367 только после фактического завершения. Старые pinned FT02/H01/A+ artifacts не менялись.

**28.11.2026, R6.6.A+ завершён пользователем.** 26 targeted tests OK, preflight 67 inputs, audit 82.39s/около 546 MiB, verify 16 outputs. Run `p097r66audit-20261127T182328Z-d8e1a98e`, manifest `697b9757dd6c4e83ee205ecb3a95c06c445e47eaf31023d9df577224e5add2df`. [Результаты и critical review](endava-real/r66-a-plus-results-20261128.md): EC1/3 overlap сохраняется; full и 25% partial balancing дают высокую repetition; предложен [B S5a beta=.99 + corrected W03](endava-real/r66-b-s5a-proposal-20261128.md), ещё не утверждён. Assistant только прочитал aggregates, completed audit/pinned sources не менялись. Fits361, inner reserve24, AI provenance/closed splits сохранены.

**28.11.2026, R6.6.A+ implementation подготовлен.** По разрешению пользователя добавлен [zero-fit quantitative audit пакет и самостоятельный запуск](endava-real/r66-a-plus-manual-20261128.md): шесть analytical blocks, девять sampling policies, synthetic targeted tests, preflight/run/verify/status. Assistant не выполнял ни одну из этих команд; численные результаты отсутствуют. Текущий шаг: пользователь запускает targeted tests, затем preflight и audit. B не активирован, fits = 361, inner reserve = 24.

**28.11.2026, следующий этап R6.6.A+.** Пользователь принял AI review с сохранением provenance. До обучения B требуется [quantitative audit по шести блокам и sampling panel](endava-real/r66-a-plus-quantitative-design-20261128.md). [Расширенная roadmap](endava-real/r6-extended-roadmap-20261128.md) сохраняет C/D/E, advanced urgency, nested, freeze и validation как отдельные этапы. Подготовлены design/draft config; численных audit результатов ещё нет. B остаётся предложением 3 encoder + 3 hybrid LR, sampler/loss не выбраны, обучение не разрешено. Manual CSV не требуется; fits = 361, inner reserve = 24.

**28.11.2026, AI-assisted R6.6.A завершён.** Пользователь отказался от ручного заполнения. Assistant прочитал все 265 выбранных текстов и 20 mixed pairs, сохранил отдельные AI observations и агрегаты. [Результаты и ограничения](endava-real/r66-assistant-review-20261128.md). Human verification отсутствует; исходные labels, человеческий CSV и старые summaries не изменялись. Tests/preflight/training/pipeline verify assistant не запускал. Completed fits = 361, inner reserve = 24. Новые training budgets не утверждены.

**28.11.2026, R6.6.A preparation выполнена пользователем.** 12 tests и preflight успешны, выбрано 265 local train-only records. Первый summary partial: 0 completed, 265 pending. [Progress и следующий ручной шаг](endava-real/r66-review-progress-20261128.md), [поля формы](endava-real/r66-review-manual-20261128.md). Assistant ничего не запускал. Completed fit total остаётся 361; 24 inner fits не использованы. Результатов human review пока нет.

**Следующий проект решений:** [9.7.R6.6 Data-centric Learning, альтернативы и R66-P01-P06](endava-real/r66-data-centric-decision-proposal-20261127.md). Сначала предлагается train-only zero-fit review. Дальнейшие 3 encoder + 3 hybrid classifier fits являются отдельным неутверждённым budget. Assistant не запускал tests, preflight или training; completed total остаётся 361.

**27.11.2026, после ручного R6.5.** Пользователь завершил P-HIER-LR: 6 classifier fits и verification 20 файлов, без новых fits при проверке. HARD Macro F1 0.555210, SOFT 0.545065; цели не достигнуты. [Результаты и следующий шаг](endava-real/r65-hierarchy-results-20261127.md). Учёт: **361 completed 9.7 fits**, 24 inner fits не использованы, classical reserve = 0. Validation/final test закрыты. Исторические реестры 131 номерных ML-решений и 81 ADR сохраняются; OPT-88-93 не присваиваются автоматически. Assistant не запускал tests, preflight, training или verification R6.5. Нижние блоки сохраняют состояние прежних этапов.

<!-- R64H-AUDIT-20261127:BEGIN -->

**27.11.2026, актуальное продолжение.** 9.7.R6.4.H завершён, manifest, checkpoint restoration, шесть fold caches и aggregate metrics проверены без повторного обучения. Выполнен train-only аудит ошибок и обучаемости. Учёт: 355 fits, 131 утверждённое ML-решение, 81 ADR; classical reserve = 0, 24 nested inner fits не использованы. [Результаты и ограничения](endava-real/r6-4-h-audit-20261127.md), [предложения R6.5/R6.6 и отдельные бюджеты](endava-real/r6-next-proposals-20261127.md). OPT-88-93 не утверждены. Validation и final test закрыты. Нижние блоки сохраняют историю прежних этапов.

<!-- R64H-AUDIT-20261127:END -->

**R6.5, контракт ручного исполнения.** [P-HIER-LR: контракт и команды](endava-real/r65-hierarchy-manual-20261127.md). Пользователь завершил запуск; повторное обучение не требуется. Новые OPT-88-93 автоматически не утверждаются.

<!-- POLARIS-9.7-IMP:BEGIN -->

**9.7 (актуальный статус).** 57 решений согласованы. Реализация Controlled Optimization подготовлена; локальный preflight, реальные CV и validation ещё не выполнены. [Решения](decision-register-9.7.md), [протокол](optimization-protocol-9.7.md), [матрица](optimization-matrix-9.7.md), [проверка](verification-9.7.md). Final test закрыт до №13.

<!-- POLARIS-9.7-IMP:END -->

<!-- POLARIS-9.6-IMP:BEGIN -->

**9.6.IMP (история baseline).** [Реестр 48 решений](decision-register-9.6.md), [контракт](baseline-contract-9.6.md). Все 15 baseline методов, 5 conditional chains и 14 joint evaluations измерены. 9.7 согласован. [Локальная проверка](verification-9.6.md).

<!-- POLARIS-9.6-IMP:END -->

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**История 8R.8 (26.11.2026, до 9.6.IMP).** Текущий этап №9: 9.4/9.5 baseline выполнены, 9.6 следующий. [Протокол](experiment-protocol.md), [Polaris department](department-9.5.md), [Endava](endava-real/README.md), [8R.8](../08-api-storage-ui/dual-profile/closure-8R8.md).

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

<!-- 96-closure-start -->

## Статус этапа 9.6.IMP

Базовые эксперименты и локальная проверка завершены: 15 методов для пяти задач, 5 conditional chains, 14 joint evaluations. Следующий этап: 9.7 Controlled Optimization.

[Результаты и ограничения](verification-9.6.md). Окончательный выбор моделей, итоговые bundles, runtime и финальная оценка ещё не выполнены.

<!-- 96-closure-end -->
