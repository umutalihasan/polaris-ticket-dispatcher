# Прототип рабочего места

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** Этот макет описывает legacy Polaris. [Текущий двухпрофильный макет](../../dual-profile/prototype/index.html) работает локально, без API/DB.

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

Откройте index.html локально. Два цветовых режима. Сохраните заявку, запросите прогноз, примените его явно, измените приоритет, сохраните. Для timeout выберите ML timeout и нажмите прогноз; симулируйте reload, выберите ручное решение. Для lost commit выберите потерю ответа, сохраните, проверьте исходную команду. Для absent + reload payload исчезает; автоматической записи нет. Для conflict сначала «Другой оператор сохраняет», затем save. Прототип не выполняет реальные HTTP, PostgreSQL, XState, TanStack Query или ML. Текст TCK-000054 из отчёта train; ID, прогноз и решение имитированы, confidence отсутствуют. Счётчики code points: 128/2048; проверка canonical JSON bytes в демо не заменяет серверный body cap. Browser E2E и WCAG не выполнялись.
