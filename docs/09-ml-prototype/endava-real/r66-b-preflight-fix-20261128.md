# R6.6.B: исправление цепочки legacy config provenance

Дата: 28.11.2026. Пользователь сообщил preflight failure: `KeyError: configs/praktikum09-r6-preflight.json` в `input_context`, до semantic check и до создания нового B run/claim.

## Причина

A+ проверял старый preflight config внутри `configuration()` по `preflight_config_sha256` своего runtime config. Этот файл не был зарегистрирован в `History.checked`, поэтому его нет в `plan.input_sha256`. B ошибочно считал этот inventory исчерпывающим dependency registry и напрямую индексировал отсутствующий key.

Это schema-assumption bug, не обнаруженный hash mismatch и не разрешение пропускать integrity checks. Runtime config A+ присутствует в sealed `plan.source_sha256` с pin `2972dc54f6270f9f6d6539d1a60827cdb3da10c3a44fe9f3ee60edbe33999c8a`; он содержит legacy config pin `d48435685de9bbb3241d37db350083e5143f7065a322b890748a0e64f989c3cd`.

## Исправление

Новый B helper следует цепочке: pinned A+ manifest -> A+ plan -> runtime-config source hash -> verified runtime config -> `preflight_config_sha256` -> verified legacy config. Оба config файла регистрируются в новом B `History`, чтобы участвовать в final input recheck. Если input inventory также содержит legacy pin, он должен совпасть с authoritative config pin. Missing/malformed pins, неверная policy, конфликт и hash mismatch останавливают preflight; unverified fallback отсутствует.

Изменены только ещё не использованные B source/tests и documentation. Completed A+ source/config/manifest, native data, frozen folds и historical evidence не менялись. В момент read-only inspection B claim и completion отсутствовали. Новых fits0, completed total361, nested reserve24. Assistant не запускал tests/preflight/training/verify.

Добавлены пять synthetic regression tests: точная missing-inventory ситуация; missing runtime pin; missing legacy pin; конфликтующие pins; hash mismatch без retry. Теперь31 B tests +26 A+ regression tests. Их результат ещё не получен.

## Повторная проверка пользователем

Сначала выполнить tests, затем preflight. Это повтор preflight после code fix, не повтор training и не удаление claim.

```powershell
& {
    Set-Location -LiteralPath 'C:\Users\umut0\Documents\Projects\polaris-ticket-dispatcher'
    & .\.venv\Scripts\python.exe -B -m unittest tests.test_ml_research_r66_balanced tests.test_ml_research_r66_audit -v
    if ($LASTEXITCODE -ne 0) { throw 'Tests failed; stop.' }
    & .\.venv\Scripts\python.exe -B -m scripts.run_praktikum09_r66_balanced --preflight
    if ($LASTEXITCODE -ne 0) { throw 'Preflight failed; stop.' }
}
```

После успеха остаётся прежний принятый budget3 encoder+3 hybrid LR и manual workflow из [B manual](r66-b-manual-20261128.md). Дополнительные fits, smoke optimizer steps, inner split search, validation/final доступ не добавлены.
