# 9.7.R6: достижение минимальных целевых показателей

Статус: OPT-55–66 утверждены пользователем; 9.7.F отложен. Предыдущие OPT-51–54 не утверждены. Исследовательское исключение из OPT-39. Исторические источники, 104 конфигурации, 312 CV fit, 7 benchmark fit, разбиение и коды классов сохраняются.

| Решение | Содержание |
|---|---|
| OPT-55 | EC/EU Macro F1 ≥ 0.72, U0 oracle и end-to-end recall ≥ 0.80; ET сохраняется как reference. |
| OPT-56 | Проверка семантики native U0, без автоматического переименования в critical. |
| OPT-57 | Отложить freeze до review R6. |
| OPT-58 | Не изменять исторические данные, manifests и splits. |
| OPT-59 | 6 политик решения; первая оценка OOF exploratory, без fit при наличии пригодных scores. |
| OPT-60 | До 8 конфигураций / 24 outer-fold classifier fits. |
| OPT-61 | До 4 конфигураций / 12 outer-fold encoder training runs; MiniLM/BGE. |
| OPT-62 | Иерархические и advanced методы только при недостаточности предыдущих, с отдельным бюджетом. |
| OPT-63 | Frozen group-aware outer folds; внутренний выбор threshold/checkpoint без доступа к outer evaluation. |
| OPT-64 | Изолированный semantic env, GPU reserve 512 MiB, один training process, synthetic smoke. |
| OPT-65 | Precision 0.40 как рабочая цель, не hard gate; false alarms, gate loss, conditional/joint metrics. |
| OPT-66 | Совместное достижение целей; при недостижении честно фиксировать failure. Validation/final test не используются для tuning. |

Порог преподавателя относится к согласованной задаче кейса (№13). Для Endava это дополнительная инженерная цель; не утверждается, что преподаватель требует её отдельно для всех native задач. Никаких новых fit на данных в R6.0. Synthetic optimizer steps не являются CV fits. Рабочие цели и запас 0.75/0.85 не являются результатами модели.

## Семантика urgency

Статус `corroborated_not_primary_verified`. Оригинальный репозиторий авторов описывает LabelEncoder, но не публикует исходный codebook: https://github.com/karolzak/support-tickets-classification . Диссертация *Transforming IT operations: harnessing natural language processing and transformers in AIOps*, таблица 4.3, явно указывает High=0, Medium=1, Low=2 для обработанного ESTD v1.0: https://pure.ulster.ac.uk/files/221499944/Transforming_IT_operations_harnessing_natural_language_processing_and_transformers_in_AIOps.pdf . В таблице 3 другой академической работы распределение High/Medium/Low/No составляет 3.40/13.90/11.39/71.31%: https://lisa.unical.it/server/api/core/bitstreams/a81677d0-17bb-4cbe-9c0b-603790194d16/content . Сравнение с ранее известными train counts поддерживает гипотезу, но не заменяет первичный codebook. Native U0 не эквивалентен автоматически Polaris critical. Сохраняется `native_urgency_0_recall`.

## Утверждённые поправки OPT-67–75

| Решение | Содержание |
|---|---|
| OPT-67 | Инвентаризация всех 32 EC и 33 EU, плюс общий ET gate. |
| OPT-68 | Восемь активных references (3 EC, 5 EU), без fit в R6.1. |
| OPT-69 | Явная семантика scores; отдельные oracle и serving coverage, включая ошибки Type gate. |
| OPT-70 | Отдельная nested verification, до 24 inner fit. Дополнительные outer refit требуют согласования. |
| OPT-71 | 18 начальных outer classifier fit и 6 условных резервных в пределах 24; нормировка весов. |
| OPT-72 | Partial unfreezing, LoRA, full adaptation; allocator ≤5 GiB, reserve ≥512 MiB, bounded fallback. |
| OPT-73 | Hard/soft hierarchy и XGBoost при необходимости; отдельный бюджет. |
| OPT-74 | Fold-local balanced sampling, oversampling, hard negatives, supervised contrastive learning; augmentation отдельно согласуется. |
| OPT-75 | Этапы R6.0–R6.7, сохранение целей и изоляции данных. |

119 утверждённых ML решений. OPT-68 расширяет OPT-59 с 6 до 8 references. Бюджет R6.3 в рамках OPT-60 сохраняется: 18+6. Предварительные 60 fit (24 inner + 24 outer classifier + 12 outer neural) не являются разрешением на все этапы сразу; neural inner fit, дополнительные outer refit и условные методы отдельно согласуются. Никаких новых fit на реальных данных в текущем пакете.
