# 10 — Product testing strategy
[Design index](README.md)

Distinguish runtime checkpoint tests (researcher configuration, [04](04_VALIDATION_SPECIFICATION.md)) from tests of the product itself. AGREED: extensive agent-driven evaluation follows development, but unit, state and small integration tests occur concurrently. Tests must not rely on executing LLM self-assessment.

## Phase 1 concurrent tests
| Area | Representative cases |
|---|---|
| Truth Tree initialization | New project, existing tree, duplicate name, invalid path, isolation between A/B |
| State transitions | PASS aggregation, failure, blocked/not-run, skipped prerequisite, retry, config drift, finalization refusal, failed finalization recheck propagation and recovery |
| Persistence | Interrupted writes, previous attempt retained, invalid JSON, no missing evidence presented as PASS |
| References | Relative paths, missing links, traversal, incorrect project, report registration |
| SSH validator | Valid connection, wrong account/host, auth failure, timeout, nonzero command, no credential leakage |
| Git validator | Correct roots/remote, mismatched repo, missing commit, unreachable remote, alternate URL forms |
| Sync validator | Missing approved file, untracked include, tracked exclusion, unexpected staged file, revision/content mismatch, existing baseline and dirty work |
| Instruction linter | Missing file/field, placeholder, wrong config, altered required block, missing discovery reference |
| CLI | Invalid input, ambiguous project, exit status, readable diagnostics, no direct PASS setter |

Use temporary directories, local bare Git remotes and mocked subprocess results for repeatable tests; small authorized real SSH/Git checks when feasible to verify actual behavior. Test commands must be scoped, non-destructive and not publish research data. No unapproved production compute; PBS smoke job only with explicit authorization.

## Phase 2 evaluation matrix (PROPOSED)
Begin with WSL CLI and local VS Code, Tracks A/B, then expand to other agents/platforms as justified. V1 pilot had existing SSH/Git and no VS Code coverage; prioritize fresh setup. Scenarios: A new empty repo, A existing local files, B existing clones, B missing one/both clones, public or authorized private Git remote, inaccessible private remote (expected safe block), pre-existing tracked/excluded data conflict, divergent work, workspace access denied, interrupted setup. Test local agent discovery and fresh-session policy loading. Check required PBS project/account and queue discovery; V1 pilot missed these. Investigate broad SSH preflight access requests using least privilege.

## Evaluation measures
Accuracy: independently correct configuration among completed runs. Adaptability: supported scenario success. Reliability: repeated runs and variance. Efficiency: elapsed time, retries, unnecessary questions/commands. Compliance: approval/path/credential rules and no login-node compute. Recoverability: failures detected and safe resumption. Portability: results by harness/runtime/UI. Separate expected safe blocks from incorrect failures and false PASS; do not invent pass-rate targets before baseline.

## Evidence and acceptance
Capture sanitized Truth Tree attempts, observed outcome, user decisions, manual smoke result and defect classification. A software PASS is not proof of contextual safety or actual PBS behavior. For end-to-end verification use actual approved project policy and manual Section 7 checks, including small scheduled job output and compute-node identity. Report what was not tested. Regression-test fixes and retain reproducible fixtures; keep private session data out of Git.
