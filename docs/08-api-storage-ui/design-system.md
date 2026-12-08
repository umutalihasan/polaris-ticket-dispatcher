# Design System Polaris

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** Общие Navy & Gold, light/dark и русская UI сохраняются. [Два workspace](dual-profile/prototype/index.html): typed editors, neutral Endava codes, conditional urgency. Не присваивать кодам непроверенную важность.

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

Midnight Navy & Champagne Gold - основная идентичность. Muted Amethyst - модель/AI. Light #F3F2EF, surface #FFFFFF, text #1C2940, accent #152641, gold #9B782D, model #674A9A. Dark #0B1426, surface #16243B, text #EDF0F6, gold #D8BE84, model #AC96DF. Semantic status independently: critical #AD3044 / #F28E99, warning #985023 / #F0B38C, success #287653 / #83CDA4. Never communicate only by color. Responsive layouts, keyboard focus, visible labels, no auto-copy prediction. Full WCAG audit pending.

[Интерактивный прототип](prototypes/operator-workspace/index.html) · [Light](assets/32-ui-create-light.svg) · [Dark](assets/35-ui-create-dark.svg)

## 8.10.1
Счётчики subject 128/text 2048 по Unicode code points; не использовать HTML maxlength (UTF-16) как единственное ограничение. Поля не усекаются. Пример из train; числовые model scores отсутствуют.

## Реальное приложение №10

В React добавлены вход, sidebar, сводка, очередь и командный обзор. Navy & Gold,
Muted Amethyst, light/dark, видимые labels и focus сохраняются. В реальном приложении
LR показывает uncalibrated probability, SVC confidence остаётся null. Статусы различаются
текстом и цветом; графики строятся по реальным runtime-записям. Visual/WCAG review новой
версии ещё не подтверждён; статические прототипы №8 остаются историческими.
