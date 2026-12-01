# 09 — Development plan
[Design index](README.md)

AGREED two phases: Development then extensive testing. Preserve V1. This design directory is the baseline; future implementation/ contains working software, testing/ may hold evaluation artifacts, final_product/ may contain release copy. These outer directories are not created or finalized at this design milestone.

## Phase 1 — Development
| Workstream | Dependencies | Deliverable / acceptance |
|---|---|---|
| D1 Contracts | Design baseline + V1 inspection | Resolve exact stage IDs, schemas, test conditions and CLI; document open choices without silently changing agreed decisions |
| D2 Truth Tree | D1 state contracts | Project init, ordered stamps, document links, history, validated state transitions, no agent-assigned PASS |
| D3 CLI | D1, D2 | Explicit project selection, status/record/checkpoint/finalize interface; usable from terminal |
| D4 Validators | D1 test contracts, D2/D3 integration | SSH, Git/project, file scope/sync suites; objective results and diagnostics |
| D5 Instruction lint/finalization | D4, config contract | Installed policy checks, critical revalidation and completion report |
| D6 Instruction integration | D2–D5 contracts | Upgrade existing onboarding and persistent policy template; progressive context retrieval, reporting, approval boundaries, invocation |
| D7 Development verification | Throughout | Unit/state/link tests and small safe integration fixtures; document failures and limitations |

Ordering is proposed; independent validator modules can be developed alongside state manager once interfaces settle. Do not build general setup executors, dashboard, RAG or hosting infrastructure now. Use a separate development AGENTS.md if helpful; do not confuse it with runtime onboarding instructions.

```mermaid
flowchart TD
 A[Contracts] --> B[Truth Tree]
 A --> C[Validators]
 B --> D[CLI]
 C --> E[Lint and finalize]
 D --> F[Upgrade onboarding instructions]
 E --> F
 F --> G[Integrated development checks]
 G --> H[Phase 2 extensive evaluation]
```

## Phase 2 — Extensive testing
Test A/B end to end, fresh and existing configs, multiple agents and CLI/local VS Code, representative OS environments. Use minimal fixtures and Truth Tree evidence; analyze failures, refine instructions and validators, rerun regressions. See [10](10_TESTING_STRATEGY.md). Do not count a passing unit suite as full researcher validation.

## Handoff and change control
For each development task, read relevant design docs, inspect current implementation, propose plan, implement/test, report evidence and blockers. Keep design decisions versioned; update owning specs and decision register when authorized changes occur. Record implementation progress separately rather than rewriting design as if historical choices never existed. No production deployment before representative evaluation and unresolved policy/packaging issues are reviewed.
