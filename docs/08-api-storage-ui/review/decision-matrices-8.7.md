# Матрицы решений 8.7 (ADR-70–81)

Восстановлены из сохранённого обсуждения 8.7: исходные альтернативы и оценки 1–5. Веса: correctness 30%, recovery/concurrency 25%, architectural fit 20%, testability 15%, implementation simplicity 10%. Экспертные оценки, не измерения. Матрицы других этапов не реконструированы произвольно.

## ADR-70 · State Ownership

| Вариант | Correctness | Recovery | Fit | Testability | Simplicity | Weighted |
|---|---:|---:|---:|---:|---:|---:|
| A. Component-Local State | 2 | 2 | 2 | 3 | 5 | 2.45 |
| B. Centralized Global Store | 3 | 3 | 3 | 4 | 3 | 3.15 |
| C. Query-Centric State | 4 | 3 | 4 | 4 | 5 | 3.85 |
| D. Statechart-Centric State | 4 | 4 | 2 | 4 | 3 | 3.50 |
| E. Explicit Multi-Authority Ownership (принято) | 5 | 5 | 5 | 5 | 3 | 4.80 |

## ADR-71 · Hierarchical Statecharts

| Вариант | Correctness | Recovery | Fit | Testability | Simplicity | Weighted |
|---|---:|---:|---:|---:|---:|---:|
| A. Flat Boolean Flags | 2 | 1 | 2 | 2 | 5 | 2.05 |
| B. Flat Finite State Machine | 4 | 3 | 3 | 5 | 4 | 3.70 |
| C. Hierarchical Machine | 5 | 4 | 4 | 5 | 3 | 4.35 |
| D. Composed Hierarchical Statecharts (принято) | 5 | 5 | 5 | 5 | 3 | 4.80 |

## ADR-72 · Parallel Regions

| Вариант | Correctness | Recovery | Fit | Testability | Simplicity | Weighted |
|---|---:|---:|---:|---:|---:|---:|
| A. Sequential Workflow | 4 | 2 | 2 | 5 | 5 | 3.35 |
| B. Independent Hooks | 3 | 2 | 3 | 3 | 4 | 2.85 |
| C. Separate Actors | 4 | 4 | 4 | 4 | 2 | 3.80 |
| D. Coordinated Parallel Regions (принято) | 5 | 5 | 5 | 5 | 3 | 4.80 |

## ADR-73 · Command Lifecycle

| Вариант | Correctness | Recovery | Fit | Testability | Simplicity | Weighted |
|---|---:|---:|---:|---:|---:|---:|
| A. Fire-and-Forget | 1 | 1 | 1 | 2 | 5 | 1.55 |
| B. Request Lifecycle | 3 | 2 | 3 | 4 | 5 | 3.10 |
| C. Mutation State Machine | 4 | 3 | 4 | 5 | 4 | 3.90 |
| D. Durable-Aware Command Lifecycle (принято) | 5 | 5 | 5 | 5 | 3 | 4.80 |

## ADR-74 · TanStack Integration

| Вариант | Correctness | Recovery | Fit | Testability | Simplicity | Weighted |
|---|---:|---:|---:|---:|---:|---:|
| A. Direct Fetch in Machine | 4 | 3 | 2 | 4 | 4 | 3.35 |
| B. Component-Driven Mutation | 3 | 3 | 3 | 4 | 5 | 3.35 |
| C. Global Mutation Event Bus | 3 | 3 | 3 | 3 | 2 | 2.90 |
| D. Typed Mutation Bridge (принято) | 5 | 5 | 5 | 5 | 3 | 4.80 |

## ADR-75 · Events & Actors

| Вариант | Correctness | Recovery | Fit | Testability | Simplicity | Weighted |
|---|---:|---:|---:|---:|---:|---:|
| A. Callback Chains | 2 | 2 | 2 | 3 | 5 | 2.45 |
| B. Global Event Bus | 3 | 3 | 3 | 3 | 3 | 3.00 |
| C. Actor per Component | 4 | 4 | 4 | 4 | 2 | 3.80 |
| D. Typed Selective Actor Topology (принято) | 5 | 5 | 5 | 5 | 4 | 4.90 |

## ADR-76 · Guards

| Вариант | Correctness | Recovery | Fit | Testability | Simplicity | Weighted |
|---|---:|---:|---:|---:|---:|---:|
| A. UI Disabled Only | 2 | 1 | 2 | 2 | 5 | 2.05 |
| B. Inline Guards | 4 | 3 | 4 | 4 | 5 | 3.85 |
| C. Centralized Guard Engine | 4 | 4 | 3 | 4 | 2 | 3.60 |
| D. Composable Pure Policies (принято) | 5 | 5 | 5 | 5 | 4 | 4.90 |

## ADR-77 · Draft Protection

| Вариант | Correctness | Recovery | Fit | Testability | Simplicity | Weighted |
|---|---:|---:|---:|---:|---:|---:|
| A. Discard on Navigation | 2 | 1 | 2 | 5 | 5 | 2.50 |
| B. Persistent Browser Drafts | 4 | 3 | 2 | 3 | 2 | 3.00 |
| C. Route Blocker Only | 4 | 3 | 4 | 5 | 5 | 4.00 |
| D. Command-Aware Navigation (принято) | 5 | 5 | 5 | 5 | 3 | 4.80 |

## ADR-78 · Optimistic Concurrency

| Вариант | Correctness | Recovery | Fit | Testability | Simplicity | Weighted |
|---|---:|---:|---:|---:|---:|---:|
| A. Last Write Wins | 1 | 1 | 1 | 4 | 5 | 1.85 |
| B. Automatic CAS Retry | 3 | 2 | 2 | 4 | 4 | 2.80 |
| C. Conflict Modal + Refresh | 4 | 4 | 4 | 4 | 5 | 4.10 |
| D. Three-Way Review + Explicit Rebase (принято) | 5 | 5 | 5 | 5 | 3 | 4.80 |

## ADR-79 · Reconciliation

| Вариант | Correctness | Recovery | Fit | Testability | Simplicity | Weighted |
|---|---:|---:|---:|---:|---:|---:|
| A. Error Then Retry | 1 | 1 | 1 | 3 | 5 | 1.70 |
| B. Same-Key Retry Only | 4 | 3 | 4 | 4 | 4 | 3.75 |
| C. Workspace-Local Polling | 4 | 4 | 4 | 4 | 4 | 4.00 |
| D. Scoped Recovery Coordinator (принято) | 5 | 5 | 5 | 5 | 3 | 4.80 |

## ADR-80 · Session & Epoch

| Вариант | Correctness | Recovery | Fit | Testability | Simplicity | Weighted |
|---|---:|---:|---:|---:|---:|---:|
| A. Global Auth Boolean | 2 | 1 | 2 | 3 | 5 | 2.20 |
| B. Clear Cache on Logout | 3 | 3 | 3 | 4 | 5 | 3.35 |
| C. Full Global Session Machine | 5 | 5 | 4 | 5 | 2 | 4.50 |
| D. Scope-Aware Session Coordinator (принято) | 5 | 5 | 5 | 5 | 3 | 4.80 |

## ADR-81 · Verification

| Вариант | Correctness | Recovery | Fit | Testability | Simplicity | Weighted |
|---|---:|---:|---:|---:|---:|---:|
| A. Snapshot Only | 2 | 1 | 2 | 2 | 5 | 2.05 |
| B. Manual UI Tests | 3 | 2 | 3 | 2 | 3 | 2.60 |
| C. Transition Unit Tests | 4 | 4 | 4 | 5 | 5 | 4.25 |
| D. Progressive Model-Based Verification (принято) | 5 | 5 | 5 | 5 | 3 | 4.80 |
