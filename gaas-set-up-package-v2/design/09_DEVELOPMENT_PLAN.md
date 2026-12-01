# 09 — Development plan
[Design index](README.md) · [Live development progress](../PROGRESS.md)

**Status:** Agreed, revised 2026-12-01. The architectural design baseline is complete. We are now entering Phase 1, software development. No additional standalone architecture or contract-planning phase is required. Refine implementation-level contracts as part of the component being built, without reopening agreed decisions.

Preserve V1. Work in the separate V2 implementation/ directory (to be created in Step 1). The design/ directory remains the authoritative design baseline; PROGRESS.md at the V2 root records actual development status and evidence. A separate testing/ workspace and final_product/ release directory may be introduced later. Do not create or deploy release artifacts prematurely.

## Roadmap

```mermaid
flowchart TD
 A[Architectural design and documentation — complete] --> B[Step 1: Truth Tree and CLI]
 B --> C[Step 2: Validation software]
 C --> D[Step 3: Agent instruction upgrade]
 D --> E[Step 4: Integration and development verification]
 E --> F[Phase 2: Extensive product testing]
 F --> G[Later: Distribution and deployment]
```

## Phase 1 — Development

| Step | Deliverable | Main dependency | Completion criterion |
|---|---|---|---|
| 1 — Truth Tree | State, documents, history and portable CLI | Existing design baseline | Independently functioning and tested project record lifecycle |
| 2 — Validation software | Checkpoint suites, linters, finalization | Truth Tree interfaces | Manual checkpoint invocations return accurate results and update state |
| 3 — Agent instructions | Updated V1-derived Markdown workflow | Working CLI and validators | Agent instructions integrate the actual commands, inputs and results without harness-specific dependencies |
| 4 — Integration | Initial assembled V2 product | Steps 1–3 | Integrated software checks pass; representative smoke runs completed or blockers explicitly documented |

The sequence reflects dependencies, not estimated durations. Independent modules may be developed concurrently once their interfaces are stable, but do not add unnecessary orchestration or expand scope.

### Step 1 — Develop the Truth Tree

**Goal:** Build a functioning software component that developers can use through the terminal without any LLM. This is the immediate next task.

1. Initialize the V2 implementation workspace and minimal software project. Python, a development .venv, JSON and Markdown are the preferred starting direction; exact tooling remains an implementation choice. Keep dependencies minimal and generated data out of Git.
2. Define the concrete data model: stable project identity, ordered stage stamps, subtest stamps, statuses, timestamps, messages, relative document references and historical attempts. Stage 0 is recorded exploration, not a validation gate. Retain the merged Stage 2–3.
3. Implement persistence: project initialization/selection, separate persistent per-project Truth Trees, safe reads and updates, history preservation, recovery from interrupted writes and project isolation.
4. Implement document management: accept agent and human reports and structured configuration through software commands, store them, and register relevant document paths. Distinguish supplied information from verified evidence.
5. Implement checkpoint state management: prerequisite checks, aggregate test results, record evidence, handle failure/blocked states and retries, and invalidate stale results when validated inputs change. Only trusted software validation results may set PASS through the normal interface.
6. Implement the portable CLI: project initialization, status, record submission, checkpoint dispatch and finalization interface. Names and exact syntax are to be refined. Until real validators exist, unsupported validation must fail closed or report not implemented; never expose a production command accepting arbitrary mock PASS results.
7. Run unit/state/persistence/reference tests and controlled mock-validator integration tests. Fixtures may simulate success and failure through internal test-only paths.

**Acceptance:** A developer can initialize and inspect separate projects, record and retrieve linked documents, exercise workflow transitions through test fixtures, retain prior attempts, and demonstrate that skipped or failed validation cannot produce certified completion. No LLM or actual cluster access is required for these tests.

**Read:** [Truth Tree](05_TRUTH_TREE.md), [Context management](06_CONTEXT_AND_DECISION_MANAGEMENT.md), [Software interface](07_SOFTWARE_INTERFACE.md), [Portability](08_TECHNOLOGY_AND_PORTABILITY.md), [Testing](10_TESTING_STRATEGY.md).

### Step 2 — Develop validation software

**Goal:** Implement independent, outcome-based validation of the researcher configuration and integrate each suite with the Truth Tree.

| Suite | Initial proposed contracts | Purpose |
|---|---|---|
| SSH | SSH-01–03 | Authentication, remote identity and command execution |
| Git/project | GIT-01–05 | Working copies, intended remote, access and shared revision |
| Synchronization | SYNC-01–05 | Approved file scope, tracking, target revision and consistency |
| Instruction linter | INST-01–05 | Installed file, required configuration, verified values, policy blocks and discovery |
| Finalization | FINAL-01–04 | Prior checkpoints and current critical invariants |

The design contains 22 proposed test contracts; refine exact observable conditions and applicable cases during implementation. Avoid tests of prose definitions and tests mandating particular setup commands. Run a suite at each major checkpoint, not a separate workflow gate for each subtest. Stage 0 requires no suite.

Develop each validator as an independent module returning structured results, diagnostics and sanitized evidence. Connect it to checkpoint execution and automatic Truth Tree updates. Validate the approved file manifest before substantial publication where applicable; retain researcher authorization and never treat a later PASS as a guarantee of publication safety. Agent retains responsibility for setup commands, not the validation software.

Run positive/negative unit cases and small authorized integration tests (temporary directories, bare Git remotes, mocked subprocesses and real SSH/Git checks when appropriate). Avoid unnecessary writes to real research repos, and do not use unapproved compute on GAAS.

**Acceptance:** Every implemented checkpoint can be manually invoked against suitable environments, returns accurate PASS/FAIL or explicit blocked/error status, records its subtests and evidence, and updates the correct project's timeline. Finalization refuses missing, failed or stale required checkpoints and distinguishes configuration complete from manual verification pending. Document any integration cases not yet exercised.

**Read:** [Workflow](03_ONBOARDING_WORKFLOW.md), [Validation](04_VALIDATION_SPECIFICATION.md), [Truth Tree](05_TRUTH_TREE.md), [Interface](07_SOFTWARE_INTERFACE.md), [Testing](10_TESTING_STRATEGY.md).

### Step 3 — Upgrade agent instructions

**Goal:** Evolve the V1 workflow to use working V2 software, preserving adaptability, local execution and existing safety rules.

| V1 file | V2 upgrade |
|---|---|
| AGENTS.md | Revised stages, timeline-first navigation, report/config submission, checkpoint invocation, failure correction and finalization |
| README.md | Researcher-facing entry point and actual software/runtime instructions |
| user_guide.md | Manual procedures, supported A/B Git scope, executable usage and manual verification |
| gaas_agent_instructions.md | Structured personalized config, required policy preservation and linter compatibility |

Inspect V1 before editing V2 copies. Keep V1 unchanged. Stage-specific documentation may be split for progressive disclosure where helpful. Keep human and agent decision reports concise. Instruct the agent to invoke the software and never directly rewrite core state or certify its own work. Preserve approval boundaries, project layout, existing policies, local-only agent execution, SSH/PBS rules and the user's role in credentials. Do not assume native hooks or a specific agent instruction discovery mechanism.

**Acceptance:** Updated instructions reference actual implemented commands, inputs, statuses and file locations; stages and checkpoint dependencies match the software; blocked cases have safe handling; personalized instructions can be checked by the linter. No unresolved illustrative command is presented as a working interface.

**Read:** [Architecture](02_SYSTEM_ARCHITECTURE.md), [Workflow](03_ONBOARDING_WORKFLOW.md), [Context](06_CONTEXT_AND_DECISION_MANAGEMENT.md), [Interface](07_SOFTWARE_INTERFACE.md), [Portability](08_TECHNOLOGY_AND_PORTABILITY.md).

### Step 4 — Integration and development verification

**Goal:** Assemble the initial working V2 package and verify the components interact correctly before extensive evaluation.

- Connect the entry point, instructions, portable executable, Truth Tree, validators and linters into the reusable local package.
- Run the full development-level software test suite, including cross-component state updates, failure handling, document references, finalization and regression checks.
- Run one or two lightweight, representative agent-driven onboarding smoke tests using authorized fixtures/environments. Use minimal projects and record actual results and blockers, rather than claim universal compatibility.
- Inspect Truth Tree history and diagnostics, correct obvious integration defects, and record remaining limitations for Phase 2.
- Keep runtime Truth Trees private and separate from committed product/design files.

**Acceptance:** Integrated software checks pass; the package can exercise a representative onboarding flow or has explicit documented blockers. Before declaring the product ready for extensive testing, review unresolved blockers; a blocked smoke test is not an end-to-end success. No broad deployment claim.

**Read:** [Testing strategy](10_TESTING_STRATEGY.md), [Limitations](11_LIMITATIONS_AND_FUTURE_WORK.md).

## Concurrent testing during Phase 1

| Step | Development tests |
|---|---|
| Truth Tree | Initialization, state transitions, persistence, history, document reference integrity and project isolation |
| Validation software | Positive/negative test cases, controlled mocks and small authorized real SSH/Git checks |
| Agent instructions | Consistency with implemented interface, stage contracts and linter |
| Integration | Full software regression suite and lightweight agent-driven smoke runs |

Do not postpone basic software correctness tests until Phase 2. See the [testing strategy](10_TESTING_STRATEGY.md) for detailed cases.

## Phase 2 — Extensive product testing

After integration, evaluate Track A and B end to end: fresh and existing configurations, representative operating systems, CLI and local VS Code, multiple coding harnesses, authorized public/private Git workflows and expected blocked cases. Use minimal fixtures and Truth Tree evidence to identify failure patterns, measure adaptability, accuracy, efficiency, reliability, compliance, recoverability and portability, and refine the product. Run regressions after fixes. Manual PBS verification is separate from configuration completion. A passing unit suite does not establish researcher deployment readiness.

## Later — Distribution and deployment

Resolve packaging and supported runtime matrix after sufficient product evidence. Hosting, dashboard, native hooks, MCP, RAG and broader Track C/alternate sync coverage remain deferred, not prerequisites. Consider implementation/ as the working product and final_product/ as a possible reviewed release copy later. See [limitations](11_LIMITATIONS_AND_FUTURE_WORK.md).

## Development handoff and change control

For each step, read its linked specifications and inspect the existing implementation, settle the necessary concrete contracts, implement and test, and report evidence and limitations. Update [V2 PROGRESS.md](../PROGRESS.md) after meaningful milestones, with actual test outcomes and the next task. Do not mark work complete merely because it was planned or code was written. Preserve historical progress entries. Keep design decisions versioned; if implementation evidence requires an architectural change, discuss it and update the owning specification and [decision register](12_DECISION_REGISTER.md) explicitly. The onboarding AGENTS.md is not a development-agent instruction file.
