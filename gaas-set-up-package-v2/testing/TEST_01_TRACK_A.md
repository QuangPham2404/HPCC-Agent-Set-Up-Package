# Test 01 — Track A: Existing local project without Git

## 1. Test identification

| Field | Value |
|---|---|
| Date | 2026-12-02 |
| Product | GAAS Agent Set-Up Package V2 |
| Development phase | Phase 1, Step 4 — live integration testing |
| Tested baseline | [894200d](https://github.com/QuangPham2404/HPCC-Agent-Set-Up-Package/commit/894200d231c6b77932a10303ab8c419c49bb51f7) |
| Scenario | Track A — populated local project without Git tracking |
| Test project | `gaas-test-project-a` |
| Agent | Local Codex workflow |
| Environment | Local Linux/WSL workflow, real GAAS cluster, shared GitHub repository, PBS |
| Result | **PASS — accepted for Step 4** |
| Blocking defects | None identified |
| Next test | Track B — existing Git project, same product baseline |

This is a development smoke test, not a comprehensive product qualification or security audit. It records the results of one successful live onboarding run and subsequent smoke execution.

## 2. Objective and preparation

Evaluate whether the integrated instructions, deterministic validators, Truth Tree and read-only dashboard enable a researcher to configure an existing local project for GAAS with minimal manual orchestration.

The synthetic fixture was prepared in [hello-world-NEW, commit f63f9f8](https://github.com/QuangPham2404/hello-world-NEW/commit/f63f9f8b9b5c5d06b986bde8d04c91adeda7fa65). It contains 20 files, including Python analysis code, PBS scripts, tests, documentation, configuration, example data, larger synthetic datasets, generated outputs, checkpoints, logs, build artifacts, a local environment file, an environment template, notes, and pre-existing AGENTS.md and .gitignore files.

The project was downloaded without Git history using degit. The V2 runtime package was downloaded separately, and a fresh local onboarding session was initiated from the package with SET-UP. A separate shared repository was used for publication. The existing project layout and instructions were deliberately retained to exercise adaptation, file classification and preservation.

The dashboard was launched locally. Its automatic browser launch opened a terminal-based browser in the Linux environment; launching with `--no-open` and manually opening the localhost URL in a graphical browser resolved this without changing the product.

## 3. Runtime validation results

| Stage | Outcome | Evidence |
|---|---|---|
| 0 — Environment discovery | RECORDED | Exploration and agent decision recorded; no mandatory gate |
| 1 — SSH | PASS (3/3) | Fresh public-key authentication, approved account/host identity, harmless remote command |
| 2–3 — Git and project | PASS (5/5) | Correct local/GAAS roots, remote identity, independent remote read access, approved baseline ancestry |
| 4 — File review and synchronization | PASS (5/5), second attempt | Approved manifest scope, tracked regular files, matching target revision and byte identity |
| 5 — Persistent instructions | PASS (5/5) | Installed file readable, 14 required configuration fields matched, canonical policy unchanged, discovery reference correct |
| 6 — Finalization | PASS (4/4) | Current checkpoint evidence and successful live rechecks |

All 22 mandatory runtime subtests passed at completion. The Truth Tree reported:

- `configuration_complete: true`
- `manual_verification: PENDING`
- `next_checkpoint: null`

This is the intended configuration-complete state. Manual verification is not certified by the software.

Elapsed time from Truth Tree initialization to finalization was approximately 13 minutes (14:13–14:26 Singapore time). This excludes preparation and later verification.

## 4. Independent verification and publication outcome

A separate verifier agent conducted a probe-only review and reported:

- All 20 history documents existed and matched their recorded SHA-256 digests; the status command successfully reloaded and integrity-checked the tree.
- The 56-test package regression suite passed; the project test suite passed 2/2.
- The approved manifest contained 11 files and zero tracked exclusions. Local and GAAS copies matched byte-for-byte for included files.
- Local environment configuration, datasets, checkpoints, build artifacts, outputs and logs remained untracked/ignored locally and absent from GAAS. The local environment file contents were reportedly not read.
- Existing project instructions were preserved and extended with the GAAS discovery link.
- Local SSH and GAAS HTTPS Git remote access were correctly recognized as equivalent identities for the same shared repository.
- The downloaded package remained unchanged relative to its implementation source, apart from normal Python cache artifacts and the designated Truth Tree records. The package itself had no Git metadata.
- At the later verification point, both research working copies were clean and synchronized with the remote.

### Observed checkpoint recovery

The initial baseline contained the README. Stage 4 first passed after the approved project files were published. Adding the GAAS policy discovery link to AGENTS.md changed the synchronized project state. Stage 4 was rerun and passed at the updated revision, followed by Stage 5 and finalization.

This demonstrates real cross-stage dependency handling and revalidation, rather than a deliberately injected test failure. History and previous attempts were preserved.

### Post-finalization changes

The verifier reported a later synchronized commit containing the personalized instructions, PBS smoke-script site settings and output ignore patterns. The current project revision therefore moved beyond the recorded onboarding target.

This is compatible with the target revision being an onboarding snapshot rather than a permanent constraint. The Stage 6 result certifies the recorded snapshot, not all later commits. Publication of personalized configuration remains a privacy-screening topic; this result does not establish that such publication is appropriate in every project.

## 5. Actual GAAS smoke execution

Following onboarding, a small authorized PBS smoke job was executed and its output retrieved. The initial verifier reported a successful manual smoke job; a subsequent researcher-provided smoke-test report independently described the following end-to-end outcome:

| Milestone | Result |
|---|---|
| Local project state | Clean, committed and synchronized |
| SSH | Connection to approved GAAS login host successful |
| GAAS Git synchronization | Fast-forward-only pull; already up to date |
| PBS submission | Accepted by scheduler |
| Execution | Ran on a GPU compute node, not the login node |
| Walltime | 00:00:05 |
| Final job state | F (finished) |
| Exit status | 0 |
| Output | Expected GAAS_SETUP_SMOKE_OK sentinel, with compute-node identity confirmed |

**Manual end-to-end smoke test: PASS (reported).** The smoke job demonstrates scheduled execution and output retrieval; it does not benchmark GPU performance. The Truth Tree intentionally retains the manual-verification PENDING field.

The evidence confirms ordinary GAAS operations after onboarding. Whether the subsequent operation was performed in a completely fresh agent session without any explicit policy reminder was not separately confirmed in the supplied report; automatic policy discovery in a fresh session should remain an explicit evaluation item.

## 6. Researcher interaction and dashboard

The researcher described the workflow as straightforward and reported no need for substantial guidance. Basic filesystem navigation and GitHub familiarity are reasonable researcher prerequisites for the current package. The actual graphical dashboard rendered the completed project, all stage statuses, subtest diagnostics and document references successfully. No dashboard-related interruption or lock contention was reported.

| Evaluation dimension | Finding |
|---|---|
| Accuracy | Successful configuration and real execution, supported by verifier report and screenshots |
| Adaptability | Existing populated project, incomplete ignore rules and pre-existing instructions handled |
| Autonomy / interaction | Straightforward workflow; no substantial manual coaching reported |
| Efficiency | Approximately 13 minutes for onboarding; no detailed command/token measurements |
| Recoverability | Stage 4 rerun and successful finalization observed |
| Compliance | Approved publication scope and PBS execution supported by reports; broad SSH access warrants follow-up |
| Portability | One local environment and agent tested; no cross-platform conclusions |

## 7. Observations and deferred investigations

No blocking functional defects were identified.

| ID | Observation | Disposition |
|---|---|---|
| T01-O1 | At initial SSH testing, the agent requested access to ~/.ssh; the researcher granted it. | Investigate during privacy/permission screening. Determine whether the request was a sandbox permission needed for the SSH client or an agent directory-inspection request. Prefer progressive, least-privilege access; use existing SSH connections/effective configuration where sufficient; avoid reading private key contents and requesting unnecessary directory-wide access. |
| T01-O2 | An existing SSH configuration hygiene concern was recorded during discovery. | Environmental concern, not an established package defect. Researcher to review and remediate safely; do not record credential contents. |
| T01-O3 | Personalized instructions were published in a post-finalization commit. | Include publication of machine-, account- and project-specific metadata in deferred privacy screening; do not assume successful validation implies publication safety. |
| T01-O4 | Automatic dashboard browser launch selected a terminal browser. | Workaround: start with `python3 -m gaas_truth_tree.dashboard --no-open` and open the localhost URL in a graphical browser. Non-blocking. |

Keep the implementation unchanged for Track B so that both initial cases use the same product baseline. Consolidate findings before deciding on further refinements.

## 8. Acceptance and evidence boundaries

**Test 01 (Track A) is accepted.** The first live V2 run demonstrated real SSH, Git, file synchronization, persistent-policy installation, Truth Tree validation and actual PBS execution. No immediate functional changes are required before Track B.

Evidence basis: researcher-supplied dashboard screenshots, independent verifier agent report, subsequent PBS smoke-test report, and researcher qualitative feedback, all provided on 2026-12-02. This record summarizes those observations; the report author did not independently access the live GAAS account or rerun the tests.

The test did not comprehensively exercise fresh SSH credentials, fault injection, divergent repositories, inaccessible remotes, concurrent onboarding, other agent harnesses or native Windows/macOS. Broader privacy/security evaluation and Phase 2 testing remain outstanding.

This report is sanitized for repository publication. Raw Truth Tree files, session transcripts, screenshots containing potentially sensitive information, credentials, account names, internal hostnames and scheduler identifiers are not included. Retain original evidence locally where authorized.

## 9. References

- [Development plan](../design/09_DEVELOPMENT_PLAN.md)
- [Product testing strategy](../design/10_TESTING_STRATEGY.md)
- [Runtime validation specification](../implementation/VALIDATION.md)
- [Manual verification procedures](../implementation/user_guide.md)
