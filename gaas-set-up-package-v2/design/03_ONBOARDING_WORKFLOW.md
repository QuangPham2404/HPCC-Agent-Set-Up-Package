# 03 — Onboarding workflow
[Design index](README.md)

This specification revises [V1 AGENTS.md](../../gaas-set-up-package/AGENTS.md) and [manual guide](../../gaas-set-up-package/user_guide.md). Preserve their applicable procedures and safety requirements; V2 supersedes the V1 prohibition on all package-local state only for designated Truth Tree directories. SET-UP remains an agent instruction trigger, not an assumed shell command.

## Global boundaries
Determine actual runtime and relevant user intent before changes; ask only necessary questions. Confirm exact project directories, permissions and intended end state before inspecting or modifying them. Folder access is not authorization for publication, transfer, deletion or overwrite. Preserve existing SSH keys, project layouts, data, Git changes and policy files. No broad directory crawls, unrelated user paths, sudo, unauthorized software installation or access workarounds. Keep agent/editor local; use lightweight one-shot SSH on login node; builds/runs/experiments go through PBS. User handles passwords, host-key verification, MFA and Git authentication; never collect/log private keys, tokens or codes or use password automation. Respect cluster path read/write scopes. Pause safely if blocked.

```mermaid
flowchart TD
 S0[0: Explore and record] --> S1[1: SSH]
 S1 --> S23[2-3: Git and project]
 S23 --> S4[4: File review and sync]
 S4 --> S5[5: Persistent policy]
 S5 --> S6[6: Finalize and handoff]
```
Stage IDs retain V1 references; exact internal IDs proposed. Stage 0 has no validation gate. All later stages have one suite each (see [04](04_VALIDATION_SPECIFICATION.md)).

## Stage 0 — Environment discovery
Goal: understand actual local OS/shell/runtime, SSH/Git tools, CLI or local VS Code, existing access, VPN/MFA needs, project track and user intent before setup. Distinguish WSL from Windows native clients; do not assume sample paths or command syntax. No unapproved project-content inspection. Stop if agent is remote on GAAS. Output: environment record and supported track; initiate project Truth Tree once identity is known. No PASS/FAIL tests; record exploration rather than certify it.

## Stage 1 — SSH
Goal: working public-key, non-interactive connection from actual local agent runtime to intended GAAS account. Reuse valid alias/key; confirm any significant config edits; use approved public-key installation and user-managed interaction. Never weaken host checking. Output: actual connection specification, expected account/approved host identity, decisions and test results. Checkpoint SSH suite.

## Stage 2–3 — Git and project setup (merged)
Goal: approved local and GAAS Git working copies of intended repository. First establish Git-host/visibility permission, separate cluster from Git credentials, confirm exact paths and access/create permissions, and ensure actual workspace access. Existing remote contents must be reviewed for large or sensitive data before clone. Track A: initialize in place for existing local work or create approved new workspace; reuse existing config; create approved remote if needed. Track B: reuse existing correct clones/remotes; create missing copies only. Do not force clone over existing files or resolve divergence destructively.
For an empty/new remote, an approved harmless initial README or dedicated tiny fixture can establish a shared revision without publishing research files. Do not overwrite an existing README, introduce test commits into an established repository unnecessarily, or delete a fixture without consent. If using a fixture, removal requires normal approved commit/sync and does not erase history. Existing repositories can use an approved existing revision. Substantial file staging/publication is deferred until Stage 4; if an existing local project cannot safely establish the baseline without its file review, conduct that review early rather than bypassing it; document dependency and refine sequencing in development.
Output: confirmed local root, GAAS code root, remote identity/URLs, branch/revision, authorized additional paths and scopes, decisions. Discover or ask for required PBS account/project and queue per site policy (V1 pilot gap); never invent values. Workload PBS execution directories and job-script locations are not onboarding outputs: the agent determines them during ordinary research based on the actual workload, and may record known ones only as optional context in decision reports. Checkpoint GIT suite. If no approved shared Git access, block V2 supported flow.

## Stage 4 — File review and synchronization
Goal: approved file scope is tracked and synchronized. Perform targeted authorized inventory; researcher and agent decide file inclusion/exclusion, project-specific gitignore, ambiguous paths and publication permission. Show staged filenames/dry-run and get approval before substantial commit/push. Never blanket git add on existing project. Existing tracked or historical sensitive data is not fixed by gitignore: stop, consult, do not rewrite history/untrack/delete automatically. Use local primary working copy, approved push, GAAS fast-forward-only update; stop on divergence. Do not force clean unrelated changes. Output: approved explicit manifest, baseline/target revision, decisions, verification results. Run pre-publication scope checks as appropriate and checkpoint SYNC suite after synchronization.

## Stage 5 — Persistent instructions
Goal: install personalized project-local gaas_agent_instructions.md copied from reusable template, not the setup AGENTS.md. Check existing files, preserve other agent rules, get approval for additions/replacements. Populate actual runtime, local root, SSH, username, authorized GAAS paths/scopes, Git mode/remote/branch and confirmed scheduler account/queue settings; resolve placeholders and inactive conflicting examples. Workload PBS execution/job paths are optional context, never validated or matched. Preserve login-node, PBS, access and credentials rules. Determine actual harness discovery mechanism, use supported reference or explicit per-session read instruction as fallback. Where practical verify in fresh agent session. Output: installed file path, discovery mechanism and validated config. Checkpoint INST suite; file existence alone cannot prove model compliance.

## Stage 6 — Finalization
Goal: all mandatory checkpoints passed and critical outcomes still hold. Software finalizes; agent summarizes configured/reused/blocked items, Truth Tree location and remaining manual tests. If complete state exactly distinguishes configuration complete from manual verification pending. Direct researcher to [V1 guide Section 7](../../gaas-set-up-package/user_guide.md) adapted to actual project, including small authorized scheduled PBS smoke job, code sync, exclusions and local agent location. Stop onboarding session; ordinary work uses personalized project policy. No automatic compute on login node.

## Records
Record key agent/human decisions especially Stages 1, 2–3 and 4; record significant approvals at any stage. Use [report formats](06_CONTEXT_AND_DECISION_MANAGEMENT.md) and [software interface](07_SOFTWARE_INTERFACE.md). Do not directly edit timeline or claim passing without a software test.
