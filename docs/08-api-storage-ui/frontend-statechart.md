# Frontend Workflow & Statechart

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:BEGIN -->

**Актуализация 8R.8 (26.11.2026).** [Актуальная statechart](dual-profile/statechart.md): route-owned profile, scope query/command/draft, no overwrite stale response, type change clears urgency. Ниже исходная Polaris statechart.

<!-- POLARIS-DUAL-PROFILE-8R8-CLOSURE:END -->

React rendering; Router navigation; Query server projection; XState draft/workflow; session command registry sole frozen payload owner; PostgreSQL durable truth. One active workspace parallel prediction/decision. Prediction failure or arrival never changes draft/basis. Explicit apply or manual basis. Actor stores commandRef only, not envelope. Reserve synchronously before await; metadata-only sessionStorage journal before send (fail closed if unavailable). Mutation retry=false, networkMode=always; opaque execution ID only. Registry settles even after route unmount in same verified session; generation fences UI callbacks. Confirmed receipt then independent refresh; no new save until projection verified. Conflict three-way: baseline/draft/server, explicit rebase then new key; CAS remains authoritative. Unknown outcome bounded lookup single-flight by key: 15s design budget including request time, no automatic mutation; same-key resubmit only original frozen payload, same principal and epoch, explicit action. Absent is not proof rollback. Reload loses payload, keeps metadata; if absent manual review. Expiry differs from logout (clear journal) and epoch (fence). No cross-principal cache reuse; session-scoped QueryClient. No server state duplication.

![Workspace](assets/29-workspace-statechart.svg)

## 8.10.1
Проверка длины в форме - локальная подсказка, не authority; Unicode code points. 413 означает отказ текущей попытки до admission, не завершает уже неизвестный command; lookup исходного key при необходимости.
