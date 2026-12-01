# GAAS setup package V2 — design baseline

**Date:** 2026-12-01. **Status:** architectural design baseline complete. See [V2 development progress](../PROGRESS.md) for current implementation and testing status.

V2 evolves the existing local-agent onboarding PoC into an adaptive, accurate software product. Define the goal, let the coding agent reason and execute, and independently verify observable outcomes with software. The agent remains local; GAAS access is via SSH and computation via PBS. The Truth Tree is a persistent, software-managed timeline and document index per project.

```mermaid
flowchart TD
 U[Researcher: CLI or local VS Code] <--> A[Continuous coding agent]
 A --> E[Approved local / Git / GAAS operations]
 A <--> C[Universal executable interface]
 C --> V[Checkpoint validators and linters]
 V --> E
 C <--> T[Project Truth Tree]
 V --> T
```

## Reading map

| Document | Authority / when to read |
|---|---|
| [01_PRODUCT_VISION](01_PRODUCT_VISION.md) | Objectives, scope, non-goals |
| [02_SYSTEM_ARCHITECTURE](02_SYSTEM_ARCHITECTURE.md) | Responsibilities and execution loop |
| [03_ONBOARDING_WORKFLOW](03_ONBOARDING_WORKFLOW.md) | Stage goals, boundaries and outputs |
| [04_VALIDATION_SPECIFICATION](04_VALIDATION_SPECIFICATION.md) | Runtime test contracts |
| [05_TRUTH_TREE](05_TRUTH_TREE.md) | Timeline, state and persistence |
| [06_CONTEXT_AND_DECISION_MANAGEMENT](06_CONTEXT_AND_DECISION_MANAGEMENT.md) | Reports, structured inputs and navigation |
| [07_SOFTWARE_INTERFACE](07_SOFTWARE_INTERFACE.md) | Commands and interface semantics |
| [08_TECHNOLOGY_AND_PORTABILITY](08_TECHNOLOGY_AND_PORTABILITY.md) | Runtime and packaging |
| [09_DEVELOPMENT_PLAN](09_DEVELOPMENT_PLAN.md) | Four development steps, dependencies and acceptance criteria |
| [V2 PROGRESS](../PROGRESS.md) | Live development tracker, evidence and next task |
| [10_TESTING_STRATEGY](10_TESTING_STRATEGY.md) | Product correctness and evaluation |
| [11_LIMITATIONS_AND_FUTURE_WORK](11_LIMITATIONS_AND_FUTURE_WORK.md) | Limits, risks, deferred work |
| [12_DECISION_REGISTER](12_DECISION_REGISTER.md) | Settled decisions, rationale and open choices |

## Repository boundaries

```text
gaas-set-up-package/          # V1, preserved
gaas-set-up-package-v2/
  PROGRESS.md                # live V2 engineering progress tracker
  design/                    # this authoritative design baseline
  implementation/            # future development workspace
  testing/                   # optional future evaluation workspace
  final_product/             # optional future release staging
```
The design baseline and V2 progress tracker exist; implementation starts separately. The eventual distributed package is not this design directory. Its runtime Truth Trees are local generated data, not repository documentation.

## Status vocabulary and precedence

AGREED = settled architecture; PROPOSED = concrete candidate subject to implementation review; OPEN = unresolved; DEFERRED = outside initial scope. Unless explicitly marked agreed, exact schemas, commands, test mechanics and folder layouts are proposals. The decision register governs architectural choices; each linked specification owns its domain's detailed contracts. Resolve contradictions explicitly with the researcher and update the owning document and decision register; do not silently change agreed requirements. Examples are not literal site configuration.

## Development handoff

Read this file, the decision register, the development plan and [current progress](../PROGRESS.md); inspect V1 before changing behavior. Retrieve the component specifications relevant to the current task. Plan, implement, test and report against explicit acceptance criteria. Do not treat the onboarding AGENTS.md as instructions for the development agent. A separate development AGENTS.md may be added later. Do not deploy or claim V2 tests have passed merely because design documents exist.

## Sources

- [V1 onboarding](../../gaas-set-up-package/AGENTS.md), [manual guide](../../gaas-set-up-package/user_guide.md), [persistent instruction template](../../gaas-set-up-package/gaas_agent_instructions.md), [V1 README](../../gaas-set-up-package/README.md).
- [V1 progress and pilot observations](../../PROGRESS.md), baseline commit b8037d4fc0d2d088b3f2b099cebe0c886382e855.
- Design discussions leading to this baseline, 2026-12-01.
- Inspiration: [OpenAI Harness Engineering](https://openai.com/index/harness-engineering/); adapted principles, not a claim that this product duplicates that system.
