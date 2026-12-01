# №8. API, хранилище и интерфейс

Подготовлены контракты, схема БД и макеты рабочего места для Polaris и Endava.
Core сохраняет исходный прогноз и решение оператора отдельно; связь с прогнозом
идёт через prediction_id. Оператор может работать вручную при недоступности ML.

**Текущая версия:** [контракт двух профилей](dual-profile/README.md),
[схема V2](dual-profile/database/schema-v2.sql), [двухпрофильный макет](dual-profile/prototype/index.html).
Материалы V1 сохранены для Polaris. Работающий HTTP/ML/DB/UI сценарий относится к №10.
[Код и порядок локальной проверки №10](../10-integration/README.md).

![Архитектура двух профилей](dual-profile/assets/01-system.svg)

## Основные материалы

| Тема | Документы |
|---|---|
| Принятые решения | [Baseline](baseline.md), [81 ADR](adr-index.md), [матрицы выбора](review/decision-matrices-8.7.md) |
| API и поля | [Domain](domain.md), [Public API](public-api.md), [Internal ML](internal-ml.md) |
| Данные и транзакции | [DDL V1](database/schema.sql), [транзакции](database/transactions.md), [пример train](examples/train-example.md) |
| Отказы и безопасность | [Ошибки](error-contract.md), [безопасность](security.md), [риски](review/risks.md) |
| Интерфейс | [Дизайн](design-system.md), [statechart](frontend-statechart.md), [макет V1](prototypes/operator-workspace/README.md) |
| Требования и контроль | [Требования](review/requirements.md), [23 поправки](review/corrections.md), [25 fitness functions](review/fitness-functions.md) |
| Обоснование и согласованность | [SWOT](review/swot.md), [consistency](review/consistency.md), [SVG-индекс](svg-index.md) |
| Проверки и открытые вопросы | [Итоговый контроль](review/final-review-8.10.2.md), [dry-run](review/dry-run.md), [peer review](review/peer-review.md), [backlog](review/open-items.md) |

## Что подтверждено

Историческая сверка Polaris train/validation, PostgreSQL 17.9 DDL и SQL smoke завершены.
Это не проверка работающего API или конкурентных транзакций; final test не читался.
[Контрактные и браузерные проверки](review/package-verification.md),
[локальные доказательства](review/local-evidence-8.10.2.json).

13 исходных ADR сохранены; ещё 68 карточек являются краткими реконструкциями,
полные оригиналы доступны не для всех. Независимая рецензия не проведена.
Данные о старых тестах и исправлениях находятся в отчётах, без повторения здесь.
[Закрытие 8R.8](dual-profile/closure-8R8.md) · [Общий статус](../backlog.md#current-status).
