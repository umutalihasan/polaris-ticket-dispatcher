# Реестр 42 SVG

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** 42 схемы исходного Polaris сохраняются. [8 новых SVG](dual-profile/assets/README.md) описывают текущий dual-profile target (всего 50 в двух индексах).

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

Все диаграммы - самостоятельные SVG, без Mermaid и внешних ресурсов. Это новая визуальная библиотека на основе утверждённой архитектуры; исходные SVG из чата не восстановлены побайтно.

### 01-system · Системная архитектура

![Системная архитектура](assets/01-system.svg)

### 02-domain-mapping · Поля CSV → Domain → API

![Поля CSV → Domain → API](assets/02-domain-mapping.svg)

### 03-validation · Границы валидации

![Границы валидации](assets/03-validation.svg)

### 04-versions · Независимые версии

![Независимые версии](assets/04-versions.svg)

### 05-public-api · Public API · ресурсы

![Public API · ресурсы](assets/05-public-api.svg)

### 06-create · Создание заявки

![Создание заявки](assets/06-create.svg)

### 07-detail-projection · Согласованный detail

![Согласованный detail](assets/07-detail-projection.svg)

### 08-save-decision · SaveDecision · CAS

![SaveDecision · CAS](assets/08-save-decision.svg)

### 09-inbox-cursor · Inbox · cursor-keyset

![Inbox · cursor-keyset](assets/09-inbox-cursor.svg)

### 10-ml-inference · ML · dual inference

![ML · dual inference](assets/10-ml-inference.svg)

### 11-model-bundle · Immutable model bundle

![Immutable model bundle](assets/11-model-bundle.svg)

### 12-deadline · Единый deadline

![Единый deadline](assets/12-deadline.svg)

### 13-compute-admission · Compute admission

![Compute admission](assets/13-compute-admission.svg)

### 14-health · Health / readiness

![Health / readiness](assets/14-health.svg)

### 15-score-semantics · Семантика confidence

![Семантика confidence](assets/15-score-semantics.svg)

### 16-erd · ERD · пять бизнес-таблиц

![ERD · пять бизнес-таблиц](assets/16-erd.svg)

### 17-contextual-fk · Контекстные FK

![Контекстные FK](assets/17-contextual-fk.svg)

### 18-command-registry · Durable command registry

![Durable command registry](assets/18-command-registry.svg)

### 19-lock-order · Общий lock order

![Общий lock order](assets/19-lock-order.svg)

### 20-terminalization · Atomic terminalization

![Atomic terminalization](assets/20-terminalization.svg)

### 21-revision-race · Два оператора · один revision

![Два оператора · один revision](assets/21-revision-race.svg)

### 22-problem-details · Problem Details

![Problem Details](assets/22-problem-details.svg)

### 23-command-recovery · Unknown outcome recovery

![Unknown outcome recovery](assets/23-command-recovery.svg)

### 24-retry-budget · Retry policy

![Retry policy](assets/24-retry-budget.svg)

### 25-restore-epoch · Restore fencing

![Restore fencing](assets/25-restore-epoch.svg)

### 26-trust-boundary · Trust boundary

![Trust boundary](assets/26-trust-boundary.svg)

### 27-session-scope · Session lifecycle

![Session lifecycle](assets/27-session-scope.svg)

### 28-state-ownership · State ownership

![State ownership](assets/28-state-ownership.svg)

### 29-workspace-statechart · Parallel workspace statechart

![Parallel workspace statechart](assets/29-workspace-statechart.svg)

### 30-conflict-review · Three-way review

![Three-way review](assets/30-conflict-review.svg)

### 31-query-bridge · Mutation bridge

![Mutation bridge](assets/31-query-bridge.svg)

### 32-ui-create-light · UI create · light

![UI create · light](assets/32-ui-create-light.svg)

### 33-ui-saved-light · UI saved · light

![UI saved · light](assets/33-ui-saved-light.svg)

### 34-ui-manual-light · UI manual · light

![UI manual · light](assets/34-ui-manual-light.svg)

### 35-ui-create-dark · UI create · dark

![UI create · dark](assets/35-ui-create-dark.svg)

### 36-ui-saved-dark · UI saved · dark

![UI saved · dark](assets/36-ui-saved-dark.svg)

### 37-ui-manual-dark · UI manual · dark

![UI manual · dark](assets/37-ui-manual-dark.svg)

### 38-verification · Fitness functions · verification

![Fitness functions · verification](assets/38-verification.svg)

### 39-progressive-scope · Progressive scope P0 → P2

![Progressive scope P0 → P2](assets/39-progressive-scope.svg)

### 40-risk-heatmap · Risk heatmap

![Risk heatmap](assets/40-risk-heatmap.svg)

### 41-swot · SWOT

![SWOT](assets/41-swot.svg)

### 42-timeout-sequence · Timeout/reload/manual sequence

![Timeout/reload/manual sequence](assets/42-timeout-sequence.svg)
