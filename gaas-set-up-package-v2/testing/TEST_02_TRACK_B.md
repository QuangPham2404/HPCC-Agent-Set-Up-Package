# Test 02 — Track B: Existing Git project

## 1. Test identification

| Field | Value |
|---|---|
| Date | 2026-12-02 |
| Product | GAAS Agent Set-Up Package V2 |
| Development phase | Phase 1, Step 4 — live integration testing |
| Tested baseline | [894200d](https://github.com/QuangPham2404/HPCC-Agent-Set-Up-Package/commit/894200d231c6b77932a10303ab8c419c49bb51f7) |
| Scenario | Track B — existing local Git checkout and shared remote |
| Test project | gaas-test-project-b |
| Agent | Local Codex workflow |
| Environment | Same local setup package and real GAAS/GitHub/PBS environment as Test 01 |
| Result | **PASS — accepted for Step 4** |
| Blocking defects | None identified |

## 2. Objective and preparation

Verify that V2 adapts to an established Git repository rather than recreating it, preserves the existing project and history, handles already-tracked files through researcher decisions, and isolates multiple Truth Trees in one reusable package.

The researcher cloned the existing synthetic fixture repository locally, reused the setup package from [Test 01](TEST_01_TRACK_A.md), and initiated Track B onboarding. The starting project revision was f63f9f8. No implementation changes were made between the two tests.

## 3. Runtime validation

| Stage | Outcome | Evidence |
|---|---|---|
| 0 — Environment discovery | RECORDED | Exploration recorded |
| 1 — SSH | PASS (3/3) | Public-key authentication and approved identity |
| 2–3 — Git and project | PASS (5/5) | Existing baseline matches advertised tip; local SSH and GAAS HTTPS identify the same remote |
| 4 — File review and synchronization | PASS (5/5) | Minimal manifest: include .gitignore, exclude empty; one changed path and zero tracked exclusions |
| 5 — Persistent instructions | PASS (5/5) | 14 configuration fields match; canonical policy verbatim; reference discovery |
| 6 — Finalization | PASS (4/4) | All live rechecks passed |

All 22 mandatory subtests passed on their first checkpoint attempts. Final state: configuration_complete=true, manual_verification=PENDING, next_checkpoint=null. Manual verification remains outside the software certification contract.

The probe-only verifier reported that all 18 history documents existed and matched their recorded SHA-256 digests and embedded filename hashes. The status command reloaded and verified the record without errors.

## 4. Git, file review and project preservation

- The existing baseline and history were preserved. The onboarding commit changed only .gitignore (seven added lines).
- The agent detected and corrected a duplicate ignore entry before preflight and honestly documented the mistake in its decision report. No checkpoint retry was required.
- The existing tracked .env contained only benign synthetic runtime settings. The researcher explicitly authorized keeping it tracked after content review. An ignore pattern does not untrack existing files; this decision was documented. This is not a recommendation to retain credential-bearing files.
- Local and GAAS repositories used equivalent remote identities despite differing transport methods.
- The installed policy matched the validated configuration and canonical policy. Existing AGENTS.md conventions were preserved, with a single discovery reference in the final project state.
- The policy was initially left uncommitted by design. After finalization, the researcher elected to publish the personalized instructions and discovery link, then update the smoke-script site settings and PBS-output ignore patterns.
- At subsequent verification, local, GAAS and origin pointed to the same newer revision; both working trees were clean and all 21 tracked files were byte-identical between local and GAAS. GAAS updates were fast-forward only.

The later commits do not invalidate the historical onboarding snapshot. Stage 6 PASS certifies the recorded target, not every subsequent revision. Publication of personalized configuration in a public repository remains a privacy-screening concern.

## 5. Multi-project isolation and package reuse

The same downloaded package supported both projects. The verifier reported that the Track A record remained untouched and continued to pass integrity verification, while a separate Track B record was created. The package source remained unchanged relative to the repository; only runtime Truth Tree records grew.

This provides live evidence for reusable packaging and sequential multi-project isolation. It does not establish concurrent onboarding safety under arbitrary workloads.

## 6. Manual execution and project tests

Two PBS smoke runs reportedly completed on a GPU compute node, with finished scheduler state and the expected GAAS_SETUP_SMOKE_OK sentinel. Output files were covered by the subsequent ignore patterns. The verifier suggested that one run occurred before and one after the site-settings adaptation; that ordering explanation is not independently established.

**Manual end-to-end execution: PASS (reported).** SSH, shared Git synchronization, PBS submission, compute-node execution and output retrieval were demonstrated. This does not constitute a GPU performance test.

The project test suite passed 2/2. The package regression baseline remains 56 tests, reported passing in Test 01; no separate package regression rerun was reported for Test 02.

## 7. Evaluation and observations

| Dimension | Finding |
|---|---|
| Accuracy | All mandatory checks passed; live Git and PBS results verified by the supplied report |
| Adaptability | Reused existing Git history and chose minimal publication |
| Recoverability | Corrected duplicate ignore entry before preflight; no checkpoint failures |
| Compliance | Researcher-approved handling of tracked benign configuration; fast-forward-only GAAS update; PBS execution |
| Isolation | Track A record unchanged and still verifies |
| Efficiency / autonomy | No checkpoint retries; no detailed elapsed-time, token, or researcher-interaction measurements supplied |
| Portability | Same local agent/environment as Test 01; no new platform coverage |

| ID | Observation | Disposition |
|---|---|---|
| T02-O1 | Current HEAD advanced beyond the onboarding target. | Expected ordinary work; target remains a snapshot. |
| T02-O2 | Personalized instructions were published after finalization by researcher choice. | Include in consolidated privacy and permission screening; validation does not certify publication privacy. |
| T02-O3 | Existing tracked benign .env retained by explicit decision. | Correct Git semantics and contextual behavior; assess credential-bearing and other sensitive files separately. |
| T02-O4 | Duplicate ignore entry corrected before preflight. | Non-blocking; honest self-correction demonstrated. |

No blocking functional defects identified.

## 8. Step 4 conclusion and limitations

Both representative live cases passed using the same V2 implementation baseline: Track A (existing non-Git project) and Track B (existing Git project). Combined evidence: 44/44 mandatory runtime subtests passed at finalization across the two runs, 38/38 history documents verified, successful manual PBS smoke execution, and multi-project isolation. The 56-test development regression suite was reported passing in Test 01.

**Test 02 and the Step 4 functional smoke-test milestone are accepted.** Consolidated privacy and permission screening is the next planned activity before Phase 2. Carry forward the SSH directory-access concern from Test 01, personalized configuration publication, Truth Tree data sensitivity and dashboard access boundaries. No immediate functional redesign is indicated.

The evidence is the researcher-supplied probe-only verifier report dated 2026-12-02, not an independent live probe by this report author. Fresh-session automatic discovery without a policy reminder, fresh SSH setup, adverse/failure scenarios, repeated-run reliability, cross-harness and native platform coverage remain open evaluation items. The test is not a security audit or comprehensive qualification.

This public report omits credentials, account identifiers, internal hostnames, private filesystem paths, scheduler identifiers and raw Truth Tree records. Original evidence should remain local where authorized.

## 9. References

- [Test 01 — Track A](TEST_01_TRACK_A.md)
- [Development plan](../design/09_DEVELOPMENT_PLAN.md)
- [Testing strategy](../design/10_TESTING_STRATEGY.md)
- [Validation specification](../implementation/VALIDATION.md)
