# 04 — Runtime validation specification
[Design index](README.md)

AGREED: binary outcome-based tests at stage checkpoints, not tests of qualitative definitions or specific command sequences. PROPOSED: following test IDs/contracts and concrete mechanics; refine with fixture tests before implementation sign-off. Each executed check returns PASS or FAIL with observed evidence and concise diagnostic. Missing prerequisites, timeout or inability to execute must never be PASS; distinguish BLOCKED/ERROR/NOT_RUN operationally. All required applicable tests must pass for stage PASS. Do not add granular gates merely because internal tests are detailed. Stage 0 has no suite.

## SSH suite (Stage 1)
Inputs: approved SSH connection, actual local runtime, expected username and trusted permitted host identity.
| ID | PASS | FAIL / diagnostic |
|---|---|---|
| SSH-01 | Fresh non-interactive public-key authentication succeeds | Authentication failure, timeout, unexpected prompt |
| SSH-02 | Observed account and cluster identity match approved expected values | Expected vs observed mismatch |
| SSH-03 | Harmless remote command returns expected sentinel and zero exit code | Wrong output or nonzero exit |

Use bounded, read-only probes with BatchMode=yes and public-key authentication; do not disable host verification. Ensure connection reuse does not falsely demonstrate fresh authentication (implementation detail). Expected host set must come from trusted site/user confirmation, not simply accept whatever probe returns. Never log credentials or use verbose auth logs indiscriminately.

## Git/project suite (Stage 2–3)
Inputs: authorized local and GAAS project roots, remote identity and branch/ref, known approved baseline revision, authorized remote access.
| ID | PASS | FAIL / diagnostic |
|---|---|---|
| GIT-01 | Local path is intended Git working-tree root | Missing/wrong root or not a working tree |
| GIT-02 | GAAS path is intended Git working-tree root | Missing/wrong root or not a working tree |
| GIT-03 | Both configured remotes resolve to intended repository identity | Remote mismatch; compare normalized identity, not literal HTTPS vs SSH string |
| GIT-04 | Required read access to intended remote succeeds from both runtimes | Authentication/network/ref access failure |
| GIT-05 | Known approved commit exists in local and GAAS repositories and is reachable via intended remote ref | Missing or different approved revision |

Candidate tools: git rev-parse, remote inspection, bounded noninteractive git ls-remote, commit/ref checks. For new repositories establish approved harmless baseline before research publication; existing repos reuse approved revision. GIT-05 verifies common baseline, not necessarily clean or identical HEADs yet. Remote read access does not prove write access: actual approved push during sync (or approved new-repo baseline push) provides evidence; do not push a test commit to established repositories solely to validate. If no write is needed, record that limitation rather than claim push permission verified.

## File scope and synchronization suite (Stage 4)
Inputs: approved manifest of explicit include files and exclusion rules/paths; baseline tracked inventory for existing repo; intended target commit/branch and approved roots. Manifest semantics (glob patterns, baseline exceptions and case handling) must be finalized before implementation.
| ID | PASS | FAIL / diagnostic |
|---|---|---|
| SYNC-01 | Each required included regular file exists at intended local and GAAS location | Missing or wrong type |
| SYNC-02 | Each approved included file is tracked in target revision | Missing from target Git tree |
| SYNC-03 | Explicit exclusions are not tracked in approved target scope; no unapproved newly staged/published paths relative to baseline | Tracked excluded or unexpected new paths; stop for conflicts |
| SYNC-04 | Intended approved revision is deployed locally and on GAAS and corresponds to intended remote ref | Ref/commit mismatch |
| SYNC-05 | Approved file contents match intended revision/working copies under defined comparison policy | Path-specific mismatch |

Use repository-relative paths, reject traversal/ambiguous paths and symlink escapes; define handling of Git filters, line endings, LFS/submodules and legitimate dirty work before claiming equality. Do not require unrelated existing work to be clean or silently overwrite it. Existing tracked files outside new manifest are not automatically errors unless explicitly conflicting with approved exclusion/scope; report conflict, never silently untrack. Compare target tree/staging against approved scope before publication, not just after. Secret/large-file scanners may provide supplemental warnings but cannot determine sensitivity; no claim that manifest checks prove historical contents safe. No bulk content download for validation. Use hashes or Git object checks where appropriate.

## Installed instructions suite (Stage 5)
Inputs: confirmed installation path, structured verified project config, required field/placeholder inventory, canonical mandatory policy blocks, declared discovery mechanism.
| ID | PASS | FAIL / diagnostic |
|---|---|---|
| INST-01 | Required personalized file exists at approved local path | Missing/wrong location |
| INST-02 | Required configuration fields populated, required placeholders absent | Missing field or unresolved placeholder |
| INST-03 | Parsed configuration matches verified SSH, repo, paths, scopes and confirmed scheduler account/queue settings | Field-level mismatch |
| INST-04 | Required policy blocks present and unchanged under defined canonical comparison | Missing/modified block |
| INST-05 | Supported reference exists or explicitly recorded manual-read fallback is present | Missing/unsupported reference or fallback |

Use structured config section and static linter, not subjective prose scoring. Exact canonical blocks and parsing contract OPEN. Contextual contradictions may merit separate reviewer/user check; static checks do not prove behavior. Fresh-session instruction loading remains manual/product evaluation if not mechanically verifiable. Workload PBS execution directories and job-script paths are not validated fields: the linter neither requires nor matches them (it accepts them only as optional, well-formed context keys), because the agent fixes them during ordinary research based on the actual workload.

## Finalization suite (Stage 6)
| ID | PASS | FAIL / diagnostic |
|---|---|---|
| FINAL-01 | Every mandatory prior checkpoint currently PASS, required inputs/evidence present | Missing, failed, stale or skipped checkpoint |
| FINAL-02 | Critical SSH probes still pass | Connectivity/identity regression |
| FINAL-03 | Required project/repository/sync invariants still pass | Paths or approved revision drift |
| FINAL-04 | Installed instruction checks still pass | Missing or inconsistent policy |

A failed or unsuccessful recheck (FAIL/ERROR/BLOCKED) marks the rechecked checkpoint as requiring revalidation and stales dependent checkpoints; the Truth Tree reports the earliest affected checkpoint as the next checkpoint. The affected stage keeps its historical results, and the failed finalization attempt retains the underlying failing subtest diagnostics to support agent-driven correction. A recheck that merely could not run (NOT_RUN) only fails finalization; it does not refute the prior PASS.

On success report configuration complete — manual verification pending. No PBS job submission as an automatic gate unless separately approved in a later design. Manual smoke tests verify actual ordinary usage, PBS submission/output, and instruction discovery.

## Suite execution
Software owns test selection, execution, result aggregation and persistence. Agent provides inputs and invokes one checkpoint command; it cannot supply its own PASS result. Precondition failure blocks progression. Record all attempts and per-test diagnostics, including skipped checks; no infinite automatic retry. Revalidate affected checkpoints if config changes; finalization rechecks critical facts and propagates refuted checkpoints as above. Output must be usable by both human and agent, with no secrets. Product tests for these validators belong in [10](10_TESTING_STRATEGY.md).
