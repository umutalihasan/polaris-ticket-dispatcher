# 7R: двухпрофильная архитектура

<!-- POLARIS-9.6-IMP:BEGIN -->

**9.6.IMP (актуальный статус).** Офлайн ML: [48 решений](../09-ml-prototype/decision-register-9.6.md). Hard gate и отдельные pipeline сохранены; runtime не реализуется в 9.6.IMP. [Локальная проверка](../09-ml-prototype/verification-9.6.md).

<!-- POLARIS-9.6-IMP:END -->

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**История 8R.8 (26.11.2026, до 9.6.IMP).** Статус: целевая архитектура и контракты приняты, runtime implementation предстоит в №10. [Локальная проверка 8R.8](../08-api-storage-ui/dual-profile/closure-8R8.md).

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

Принято DP-CT01..20. Ограничение research-only отменено. Целевой runtime предусматривает одновременную работу Endava-native и Polaris в одном приложении; это академический демонстратор, не подтверждение пригодности кодов Endava для эксплуатации в исходной компании.

| AR | Решение |
|---|---|
| AR01 | Один Core, ML Service, PostgreSQL и React |
| AR02 | Общая функциональная ML основа, отдельные адаптеры |
| AR03 | Dataset, domain, task, run и model identity независимы |
| AR04 | Два одновременно доступных runtime workspace |
| AR05 | Typed inference graphs, sequential P0 |
| AR06 | Oracle, predicted gate и ручное решение оцениваются отдельно |
| AR07 | Domain labels, eligible и trained vocabulary разделены |
| AR08 | Доверенная активация bundle только своего профиля |
| AR09 | Training CSV и runs вне runtime |
| AR10 | Privacy-aware profile telemetry |
| AR11 | V1 неизменен; v2 adapters используют общие use cases |
| AR12 | AF/CF/EF/DP fitness, доказательства отдельно от плана |

ADR-01,05,11 сохраняются; ADR-02,03,04,06,07,09,10,12,13 расширяются; ADR-08 пересматривается только в части графа. Содержимое ADR №7 сверено с поставленным индексом, не с исходными полными карточками.

5R DQ01..09 и 6R EDA-D01..10 сохраняются. 43 699 development rows; Endava V1 split frozen; ни один final test не открывается. 6R: 122 passed + 17 subtests по сообщённому локальному выводу; combined Macro F1 0.520844, grouped inner 0.500569 vs random 0.509172 (один fold). Эти результаты не являются доказательством runtime readiness.

См. [контракты](../08-api-storage-ui/dual-profile/README.md).
