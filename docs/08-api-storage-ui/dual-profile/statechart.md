# Frontend statechart

Route = profile/ticket authority; Query = sole server projection; XState = typed draft; registry = immutable frozen command and settlement. Key: principal/session scope, epoch, profile, contract major, resource ID, filter/cursor. V1 redirects UI to Polaris v2 workspace; legacy API remains separate. Journal before network, synchronous admission, fail closed; sessionStorage metadata only, no payload. Mutation retry=false, networkMode=always, gcTime=0, no offline mutation queue.

| Event | Guard/action |
|---|---|
| WORKSPACE_CHANGED | navigation guard dirty draft, route switch; old commands continue scoped reconciliation |
| PREDICTION_RECEIVED | session/epoch/profile/ticket/command fences; invalidate Query, never overwrite draft |
| TYPE_CHANGED | Endava draft only, clear urgency; type 0 requires new selection, type 1 null |
| SUBMIT | typed valid + fresh projection + no unresolved conflicting command; freeze payload and scope |
| UNKNOWN | journal retained, lookup bounded 15 s then manual; absent not rollback |
| SETTLED | original scope receipt, refresh required before next save |
| CONFLICT | three-way base/current/draft; type+urgency treated as pair; explicit rebase |
| SESSION_EXPIRED | stop sends; same principal metadata may remain; logout clears |
| EPOCH_CHANGED | invalidate old journal/cache/session, rebootstrap |

No separate state region just for applicability. UI differentiates N/A, technical failure, unsupported model labels and unknown command; no fake confidence or risk color for Endava. Never relabel prediction basis on refresh. Session/epoch mismatch discards response; inactive workspace may settle its own command but not mutate current draft. Prototype is local simulation, not XState integration.
