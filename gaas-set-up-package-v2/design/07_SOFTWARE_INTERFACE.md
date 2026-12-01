# 07 — Software interface
[Design index](README.md)

AGREED: portable executable commands, invoked by agent (or human); software orchestrates tests and owns state writes. No native hooks required. Exact command names and parameters below PROPOSED, not existing commands.

| Operation | Candidate invocation | Contract |
|---|---|---|
| Initialize | hpcc init | Create/select explicit project Truth Tree, never overwrite existing history |
| Status | hpcc status | Return current stage, statuses, diagnostics, relevant paths |
| Record | hpcc record | Accept typed configuration/decision report, validate shape, store and link |
| Checkpoint | hpcc checkpoint STAGE | Verify prerequisites, run full suite, persist evidence, compute status |
| Finalize | hpcc finalize | Verify mandatory prior stages and recheck critical invariants; persist completion result |

Project selection must be explicit or unambiguous; avoid implicit updates to last-used project. Stage 0 record operation does not certify validation. Reading linked documents is allowed; core mutations through software only. A report cannot set PASS. No command should offer arbitrary status assignment.

## Inputs and outputs
Use typed arguments or structured input files/stdin for reports/configuration, validate schema and authorized paths, avoid shell injection and secrets in arguments/logs. Commands should work from actual local agent runtime, regardless of UI. Output concise human-readable summary and machine-readable status (proposed JSON option), stable test IDs, expected/observed sanitized diagnostics, relative evidence references. Proposed exit semantics: zero success, nonzero failed validation or blocked/error; distinguish usage/internal errors in structured output. Exact codes and CLI syntax OPEN.

## Checkpoint transaction
1. Resolve project and stage, load validated state and configuration.
2. Check prerequisite status and input completeness.
3. Run applicable tests with bounded timeouts, no interactive credential capture or destructive changes.
4. Record result of each test, including errors/not-run; append historical attempt.
5. Compute current stage status, update references and timeline consistently; invalidate stale dependent results as appropriate, and for finalization mark refuted checkpoints as requiring revalidation while preserving history and diagnostics.
6. Return diagnostic and next actionable information, not instructions to weaken policy.

If interrupted, do not leave a new PASS without its evidence. Repeated requests are safe for read-only checks and record separate attempts. Stop rather than retry indefinitely. State mutation and file-write integrity belong to [Truth Tree](05_TRUTH_TREE.md). Finalize cannot report success if required tests fail or are skipped; manual verification remains pending unless separately performed and recorded with provenance.

## Boundary
Agent may execute ordinary setup commands outside our interface. Thus software controls certification, not all shell operations. Optional native hooks may automate invocation later without changing core semantics. User approval and pre-publication checks remain necessary before consequential actions. No hidden assumption of tamper resistance.
