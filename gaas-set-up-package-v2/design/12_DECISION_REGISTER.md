# 12 — Decision register
[Design index](README.md)

This register preserves settled architectural choices and their rationale. Detailed contracts belong to the linked owning documents. Status labels: AGREED, PROPOSED, OPEN, DEFERRED. Do not treat example code or schemas as finalized implementation.

| ID | Status | Decision and rationale | Owner |
|---|---|---|---|
| DEC-001 | AGREED | Adaptive and accurate product, not Markdown-only PoC; combine LLM reasoning with deterministic verification | [01](01_PRODUCT_VISION.md) |
| DEC-002 | AGREED | Wrap existing coding harness; no new agent loop | [02](02_SYSTEM_ARCHITECTURE.md) |
| DEC-003 | AGREED | Harness-independent core; avoid vendor lock-in | [08](08_TECHNOLOGY_AND_PORTABILITY.md) |
| DEC-004 | AGREED | CLI and local VS Code; agent/editor remain local, SSH/PBS for cluster | [03](03_ONBOARDING_WORKFLOW.md) |
| DEC-005 | AGREED | Continuous executing agent rather than separate stage agents; preserve context and avoid handoffs | [02](02_SYSTEM_ARCHITECTURE.md) |
| DEC-006 | AGREED | Tracks A/B first; C deferred due to migration/adoption complexity | [01](01_PRODUCT_VISION.md) |
| DEC-007 | AGREED | Shared Git initially; no speculative OR/rsync test branches; block unsupported access | [01](01_PRODUCT_VISION.md) |
| DEC-008 | AGREED | Agent chooses and executes setup commands; software strictly harness infrastructure | [02](02_SYSTEM_ARCHITECTURE.md) |
| DEC-009 | AGREED | Goal + boundaries + independent outcome tests + feedback; no executing-agent self-certification | [04](04_VALIDATION_SPECIFICATION.md) |
| DEC-010 | AGREED | Major-stage checkpoints, multiple internal objective subtests, not granular execution gates | [04](04_VALIDATION_SPECIFICATION.md) |
| DEC-011 | AGREED | Stage 0 exploration only; merge original Stages 2–3; retain other stage responsibilities | [03](03_ONBOARDING_WORKFLOW.md) |
| DEC-012 | AGREED | Agent invokes portable executable; software runs suite and updates state; native hooks optional | [07](07_SOFTWARE_INTERFACE.md) |
| DEC-013 | AGREED | Truth Tree central component; timeline with large stage stamps and smaller subtest stamps, explicit paths | [05](05_TRUTH_TREE.md) |
| DEC-014 | AGREED | One persistent Truth Tree per project in designated writable area inside local setup package | [05](05_TRUTH_TREE.md) |
| DEC-015 | AGREED | Agent supplies inputs via commands; software owns timeline, test evidence and completion status | [07](07_SOFTWARE_INTERFACE.md) |
| DEC-016 | AGREED | Separate concise agent/human decision documents; record key decisions; structured config for deterministic tests | [06](06_CONTEXT_AND_DECISION_MANAGEMENT.md) |
| DEC-017 | AGREED | Preserve significant decisions and prior validation attempts for backtracking | [05](05_TRUTH_TREE.md) |
| DEC-018 | AGREED | Researcher/agent decide file scope; software checks approved manifest, not scientific sensitivity | [04](04_VALIDATION_SPECIFICATION.md) |
| DEC-019 | AGREED | Finalization independent; manual verification pending distinguished from configuration completion | [04](04_VALIDATION_SPECIFICATION.md) |
| DEC-020 | AGREED | Development then extensive testing; unit/state/small integration tests concurrently | [10](10_TESTING_STRATEGY.md) |
| DEC-021 | AGREED | Design docs separate from implementation in gaas-set-up-package-v2/design; preserve V1 | [09](09_DEVELOPMENT_PLAN.md) |
| DEC-022 | PROPOSED | Python + development venv, JSON and Markdown, minimal dependencies | [08](08_TECHNOLOGY_AND_PORTABILITY.md) |
| DEC-023 | PROPOSED | Test IDs SSH/GIT/SYNC/INST/FINAL and precise contracts to refine; harmless baseline for new repos, no unnecessary commits for existing ones | [04](04_VALIDATION_SPECIFICATION.md) |
| DEC-024 | PROPOSED | CLI names init/status/record/checkpoint/finalize, JSON timeline and relative links, atomic persistence | [07](07_SOFTWARE_INTERFACE.md) |
| DEC-025 | DEFERRED | Hosting, MCP, RAG, native hooks, strong sandbox, alternate sync | [11](11_LIMITATIONS_AND_FUTURE_WORK.md) |
| DEC-026 | OPEN | Exact schemas, status enums, CLI syntax, dependency rules, manifest comparison, canonical policy blocks, package distribution and supported OS matrix | [09](09_DEVELOPMENT_PLAN.md) |
| DEC-027 | AGREED | Failed or unsuccessful finalization rechecks propagate: affected checkpoint marked REVALIDATE, dependents STALE, earliest affected reported as next checkpoint; history and subtest diagnostics preserved. Rationale: a refuted invariant must not leave a misleading current PASS; researcher-directed refinement 2026-12-01 | [05](05_TRUTH_TREE.md), [04](04_VALIDATION_SPECIFICATION.md) |
| DEC-028 | AGREED | Onboarding decoupled from workload-specific PBS organization: no fixed PBS execution directories or job-script paths in validated configuration, validation or instruction linting (optional context only); PBS-via-policy, authorized GAAS path scopes and site account/queue recording preserved; no PBS directory/script/scheduler validation. Rationale: harness provides infrastructure, agent organizes workloads; researcher-directed refinement 2026-12-01 | [03](03_ONBOARDING_WORKFLOW.md), [04](04_VALIDATION_SPECIFICATION.md) |
| DEC-029 | AGREED | Optional read-only localhost dashboard, pulled forward from deferred status by researcher direction before Step 4 to support live onboarding testing: Python standard library HTTP server plus one static page, no second state store, database or checkpoint controls; every view reads through the existing locking, integrity-checked `Store`/`Project` interfaces and documents are served only when recorded in the loaded timeline; binds to 127.0.0.1 only and stays independent of onboarding execution | [05](05_TRUTH_TREE.md), [11](11_LIMITATIONS_AND_FUTURE_WORK.md) |

## Rationale for alternatives not chosen
- Separate executing sessions introduce unnecessary context handoffs; independent review is still possible.
- Method-specific tests encourage rigid implementations; objective stage outcomes allow adaptive reasoning.
- Native agent hooks cannot be a universal dependency; portable checkpoint commands give software-controlled certification without claiming runtime control.
- A database or RAG adds complexity before explicit table-of-contents retrieval has been tested.
- Fine-grained gates constrain implementation; internal tests supply diagnostics without forcing a command sequence.
- Building setup executors duplicates capabilities already present in coding agents.
- Track C and alternate sync broaden scope before A/B reliability is known.

## Change protocol
When implementation exposes a conflict, record evidence, propose alternatives and seek researcher approval for changes to agreed architecture. Add or supersede a decision with rationale and update affected specifications. Do not silently promote a proposal to agreed status. Implementation refinements within agreed goals may be documented in the owning spec; report assumptions and untested behavior.
