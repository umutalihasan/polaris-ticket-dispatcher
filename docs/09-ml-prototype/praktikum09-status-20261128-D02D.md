# Практикум №9 — положение проекта на 28.11.2026

Это отдельный snapshot статуса, не изменение historical evidence или acceptance.
Под «№9» понимается весь практикум. Буквальная страница9 содержит frequency baseline
и давно пройдена. Текущее исследование9.7.R6.6.D02D — расширенная ветка шага10
на странице16 («Проверяем одну гипотезу»), существенно сверх минимального baseline.

| Страницы оригинала | Задача | Доказанное состояние |
|---|---|---|
|5–14|Splits, IDs, labels, freq/text, predictions, метрики|Baseline9.6 завершён; пять обязательных Polaris строк и исполненные копии notebook зафиксированы в verification-9.6.md|
|15–16|Ошибка и одна гипотеза|Глубокое расширенное исследование идёт; отдельный учебный error case для итоговой сдачи ещё нужно явно закрепить, не считать rare-geometry его автоматической заменой|
|16, расширение9.7|Оптимизация реальных данных|D01FIX1,D02A,B,C и отдельный AI review завершены; D02D только подготовлен,0new fits|
|17|Выбор версии по target|Есть historical candidates; окончательная immutable shortlist/freeze для расширенного профиля не заявлена|
|18–19|Сохранить выбранную пару и подтвердить reload2/2|Historical model artifacts/checkpoint restoration существуют; финальный chosen bundle/metadata и приёмочный reload выбранной пары ещё не закрыты|
|20|Notebook, пять строк, выбор, ошибка, передача API|Часть артефактов уже готова; единая сдача с финальным выбором/двумя моделями/metadata/API контрактом остаётся открытой|

## Уже имеющиеся учебные результаты

Исторический Polaris development validation (26.11; не новый запуск и не final):
Department text Macro F1=0.932873; Priority text=0.993122 и critical recall=0.981308;
Priority balanced=0.996436 и critical recall=1.0. Пять обязательных строк (Department
freq/text; Priority freq/text/balanced) находятся в verification-9.6.md. Высокое
качество синтетического Polaris не доказывает перенос на Endava.

Endava Category/Type/Urgency — дополнительный реальный профиль с native taxonomy,
он не переименовывается в Polaris Department/Priority. Его targets не достигнуты
автоматически из-за хороших Polaris цифр. Всего385 завершённых9.7 fits; nested24
не израсходованы. D02D — только cache geometry. Не объявлять процент готовности.

## Что завершить для сдачи №9

1. Получить и разобрать единственный bounded D02D результат; оформить train-only
   вывод и explicit stop/shortlist decision. Не продолжать бесконечную цепочку audits.
2. Согласовать финальный выбор и границы текущего прототипа. Любые новые fit/refit,
   freeze и доступ к validation требуют отдельного разрешения по существующему протоколу.
3. Собрать ссылки на уже исполненные notebook, пять строк, происхождение datasets/
   splits/run, обоснование выбора и один конкретный false alarm/missed critical case.
4. Подготовить именно выбранные Department/Priority models + metadata, затем
   подтвердить загрузку и совпадение2/2 на разрешённом сохранённом примере.
   Не открывать validation ради этого без разрешения; существующие evidence — только history.
5. Передать API контракт в №10: subject/text join, две независимые predictions,
   confidence с оговорённой семантикой, оператор может исправить результат.

На странице17 оригинал относит Macro F1≥0.72 и critical recall≥0.80 к независимой
проверке №13. Сегодняшняя сдача №9 — воспроизводимый прототип и обоснованный выбор.
Это не снижение принятых целей Endava и не разрешение смотреть final test.

Следующие практикумы: №10 рабочая вертикаль; №11 Git/review/build; №12 testing;
№13 heldout quality; №14 deploy; №15 docs; №16 rehearsal. Завершение №9 не делает
текущий research run deployable.

Источник: Polaris_Codex_Handoff/originals/course_materials/Практикум № 9. Первый ML-прототип диспетчера.pptx
SHA-256: d1f8528ff2b72af4f3b7ca88f30b3cedf3bed9379220f56ffc57b00bf162d15f

Historical baseline source: docs/09-ml-prototype/verification-9.6.md
SHA-256: 19a2a8383b65f209fca729770bf39f572537409718d565cd69ffd0266a5139aa
