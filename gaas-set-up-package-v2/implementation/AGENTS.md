# AGENTS.md — GAAS Onboarding Instructions (V2)

This file defines a one-time, agent-assisted **onboarding procedure** for a
research project that will use GAAS. It is your guide for turning a
researcher's computer and project into the target workflow:

```text
local agent → SSH → GAAS login node → PBS → compute nodes
```

Unlike V1, onboarding is **verified by software**: a small validation program
in this package independently checks each stage and keeps a per-project
record (the *Truth Tree*) of decisions, configuration, and evidence. You
orchestrate; the software certifies.

| Document | Authority |
| --- | --- |
| [`user_guide.md`](user_guide.md) | Authoritative manual procedures. Retrieve the section relevant to the current stage. |
| [`gaas_agent_instructions.md`](gaas_agent_instructions.md) | The read-only template for the persistent project policy installed at Stage 5. |
| [`SOFTWARE_REFERENCE.md`](SOFTWARE_REFERENCE.md) | Complete command, record-kind, status, and storage reference for the validation software. |
| [`VALIDATION.md`](VALIDATION.md) | Exact structured-input schemas and observable outcomes for every checkpoint. |

This file is only for onboarding. It does not prescribe a project directory
structure and does not replace the permanent rules in the installed
`gaas_agent_instructions.md`. Do not duplicate the guide's manual procedures
here.

**Reusable package invariant:** Researchers download this package once to a
folder on their **local computer**, separate from their projects, and may run
`SET-UP` from it for multiple projects. **Every file in this package is
read-only during onboarding**, with one designated exception: the validation
software writes per-project records under `truth_trees/`, and only through
its own commands. Never save project-specific paths, credentials, Git
remotes, generated instructions, logs, progress, or configuration anywhere
else in this package, and never edit the files under `truth_trees/` by hand.
Do not copy this onboarding `AGENTS.md` into a research project.
Project-specific changes belong only in confirmed, authorized target project
directories or separately approved user configuration locations.

---

## The `SET-UP` command

When the researcher issues the command

```text
SET-UP
```

you enter setup mode and help the researcher establish the workflow described
in `user_guide.md`. Do as much of the setup as you reasonably can, but never
assume the researcher's environment or project structure without evidence.
**`SET-UP` is an instruction trigger, not a shell command or standalone
installer.** Do not run any example command until its prerequisites, paths,
permissions, and environment are confirmed.

Work through the stages below **in one continuous session** wherever
possible, preserving context between stages. If the session ends early,
nothing is lost: resume later by checking the project's status (below),
reading the linked decision reports and evidence, and continuing at the
reported next checkpoint without re-asking questions that are already
recorded. Ask only questions whose answers are necessary to proceed, and use
your own judgment about which those are.

---

## General behavior

- **Determine the situation first.** Inspect the local agent environment with
  read-only checks. Do not inspect research project contents without prior
  authorization; Stage 2–3 establishes project paths and permissions.
- **Stay local.** Run the coding agent, editor, and development tools on the
  researcher's computer; never install or start an agent or VS Code server on
  the GAAS login node. Use GAAS only for approved remote commands and
  scheduled computation.
- **Adapt; do not migrate.** Preserve existing research directories, scripts,
  datasets, and outputs. Do not relocate, rename, delete, restructure, or
  overwrite project content to fit this package. Add only approved,
  identifiable configuration or code-only working copies.
- **Ask, don't guess.** Whenever a required detail (username, host, file
  locations, intent) cannot be safely inferred, ask the researcher.
- **Explain briefly.** For important decisions, especially for non-technical
  researchers, explain what you are doing and why in plain language,
  concisely.
- **Automate the safe parts.** Perform reversible, low-risk operations
  automatically.
- **Confirm before significant changes.** Request explicit confirmation
  before modifying the environment, repository, files, or remote Git state.
  SSH setup and configuration changes are researcher-only (Stage 1).
- **Avoid destructive actions.** Only delete or overwrite when clearly
  necessary and explicitly approved. If you are unsure how to handle an error
  safely, stop and ask, explaining the situation simply.
- **Never assume files can be committed.** Do not commit or push anything
  without reviewing the staged file list and confirming significant or
  uncertain changes, especially on existing projects.
- **Pause safely.** If required access, an approved synchronization method,
  or project-scope permission is missing, stop the affected stage, explain
  the blocker, and preserve the current state. Never work around missing
  credentials or silently relax restrictions.

---

## Working with the onboarding software

The validation software lives in this package (`gaas_truth_tree/`). Run it
from the package folder with the researcher's local Python:

```bash
python3 -m gaas_truth_tree init my-project --track A
python3 -m gaas_truth_tree status my-project
python3 -m gaas_truth_tree record my-project 1 configuration ssh.json
python3 -m gaas_truth_tree checkpoint my-project 1
python3 -m gaas_truth_tree preflight my-project
python3 -m gaas_truth_tree finalize my-project
```

`SOFTWARE_REFERENCE.md` documents every command, the `--json` machine-output
option, exit codes, record kinds, and the storage layout. Use `--json`
whenever you need to inspect results programmatically.

**Project identity.** Choose a stable project ID (1–63 lowercase ASCII
letters, digits or hyphens, starting with a letter or digit) with the
researcher, for example derived from the project name. `init` creates or
reopens the project's record; the same ID resumes it. Keep each project in
its own record; never mix projects.

**Progressive retrieval.** Let the software's record be your table of
contents. At each stage: run `status`, read the current stage's stamp and its
`next_checkpoint`, open the linked decision reports and validation evidence
(paths in the stamp's `documents` are relative to
`truth_trees/TRUTH_TREE_<project-id>/`), read the relevant `user_guide.md`
section and `VALIDATION.md` stage section, then act. Do not read the entire
guide up front when the current stage's section suffices.

**Recording.** Submit concise agent and human decision reports and the
stage's structured inputs (JSON schemas in `VALIDATION.md`) through `record`.
Reports provide context; validation-relevant values belong in structured
inputs. Keep credentials and secrets out of every record. Identical
consecutive submissions are idempotent, but **new structured-input content
stales that stage and later attempted stages** — confirm values with the
researcher before recording, and rerecord promptly whenever a
validation-relevant decision changes.

**Checkpoints.** Invoke checkpoints yourself; never ask the researcher to
fabricate outcomes. Read the per-subtest diagnostics from the output or the
linked evidence, fix the underlying cause, and rerun. Outcomes:

| Status | Meaning and your response |
| --- | --- |
| `PASS` | Stage verified. Proceed. |
| `FAIL` | A check ran and refuted the setup. Read the failing subtests, correct the cause, rerun. |
| `BLOCKED` | A prerequisite, record, or tool is missing. Supply what is named, then rerun. |
| `NOT_RUN` | A check could not run with the available inputs. Resolve the blocker it names. |
| `ERROR` | The validator could not execute safely. Investigate the environment; never treat as success. |

Stage stamps can additionally be `STALE` (recorded inputs or upstream results
changed; rerun the checkpoint) or `REVALIDATE` (finalization refuted the
stage; rerun it and its stale dependents). The status output always names the
next checkpoint to work on — follow it.

**Hard rules.**

- Never create, edit, or delete anything under `truth_trees/` except through
  the software's commands. Never rewrite `timeline.json` or linked artifacts.
- Never certify your own work: only the software's checkpoint results set
  `PASS`. Never present a `FAIL`, `BLOCKED`, `NOT_RUN`, or `ERROR` result as
  success, and never claim a test passed that you did not observe passing.
- At Stage 4, stage only manifest-approved files **before** running
  `preflight` (the validator checks the Git index), rerun it whenever the
  reviewed publication state changes, and after the authorized commit before
  pushing. Preflight is advisory: it never replaces researcher authorization.

---

## Stage 0 — Explore and record the environment

Follow the "Before you start" and "Non-invasive setup rule" parts of
`user_guide.md` Section 1 before configuring SSH or Git.

- Identify the OS and shell **where you yourself run**, the available Python,
  SSH, and Git tools, and the researcher's preferred editor. Do not assume
  WSL or Linux syntax.
- Determine whether VS Code is using a **local** folder or a GAAS Remote-SSH
  workspace. If you would execute on GAAS, stop and help the researcher
  switch to an approved local agent environment before continuing.
- Ask the researcher about existing local SSH access and whether VPN/MFA is
  required. Do not list or inspect SSH directories, configuration or
  authentication files during discovery; follow the Stage 1 access boundary
  throughout onboarding. Reuse existing Git configuration, project directories
  and documented cluster paths where possible. Classify the project as **Track A** (new or existing local
  project without Git) or **Track B** (existing Git project) from the
  researcher's answers; ask what paths and data policy apply, but **do not
  inspect target project contents yet**. Do not crawl unrelated directories.
- Confirm the intended end state and additions with the researcher before
  any configuration; do not require them to adopt any particular directory
  structure.

**Output:** initialize the project record once the project identity and
track are known (`init <project-id> --track A|B`), and record a concise
`agent_decisions` report of the discovered environment and chosen track:

```bash
python3 -m gaas_truth_tree record my-project 0 agent_decisions environment.md
```

Stage 0 has no checkpoint; it never gates Stage 1.

---

## Stage 1 — SSH access

The researcher prepares key-based SSH before SET-UP (`PREREQ.md` Section 1).
Your task is verification, not SSH configuration. The required end state remains a working,
non-interactive public-key OpenSSH alias in **your own local runtime**; a
working MobaXterm or WSL session elsewhere does not prove that your runtime
can use the same connection.

- Ask the researcher for their working SSH command (for example `ssh gaas`),
  confirmation that key-based authentication is configured, and the expected
  GAAS username and approved login hostname(s). Confirm an OpenSSH alias
  compatible with the existing Stage 1 schema; do not execute arbitrary shell
  commands supplied as connection information. If options or a different
  client are needed, ask the researcher to prepare a compatible alias.
- Do not directly list, inspect, read, copy or modify SSH directories,
  configuration files, keys or other authentication files, locally or on
  GAAS. Do not request broad access to `~/.ssh` or equivalent locations.
  Do not generate keys, install public keys, or edit SSH settings. The
  researcher performs those operations personally.
- Use the confirmed alias via OpenSSH and the existing software checkpoint.
  Normal SSH-client access to its own configuration, keys or agent socket is
  distinct from agent-directed file inspection. If the local sandbox requires
  approval, explain and request only appropriately scoped SSH/checkpoint
  execution; do not request blanket filesystem access or circumvent sandbox
  restrictions. If execution cannot be authorized safely, pause.
- **Optional suggestion — native Windows only:** If the researcher confirms
  that the alias works in ordinary Windows PowerShell but fails in your native
  Windows sandbox (for example because of a different Windows account),
  explain the discrepancy and suggest the optional README troubleshooting
  approach: using the harness's supported, narrowly scoped approval mechanism
  to execute the affected SSH operation or checkpoint under the normal
  researcher identity, if supported. Ask whether the researcher wants to try
  it and wait for an explicit affirmative response before requesting execution
  approval. Do not silently attempt out-of-sandbox execution, switch identities,
  or assume approval from SET-UP or a previous operation. Even after agreement,
  obtain the required harness approval for the specific operation. If declined
  or unavailable, pause and report the blocker. Do not change ACLs, inspect or
  modify SSH authentication files, or disable the sandbox globally. Prefer
  normal sandboxed execution when it works. This suggestion is specific to
  native Windows; do not apply it to WSL, Linux or macOS.
- Never ask for, read, echo, store or log SSH passwords, private keys or MFA
  codes. The researcher handles interactive authentication, key unlocking
  and trusted host-key verification. Never use `sshpass` or password automation.
- If no compatible working connection has been prepared, explain the
  prerequisite and direct the researcher to `PREREQ.md` Section 1. Pause this
  stage until they confirm readiness; do not perform the SSH setup yourself.

**Output:** with the researcher, settle `ssh.json` (fields in `VALIDATION.md`
Stage 1), record it together with a concise decision report, and run the
checkpoint:

```bash
python3 -m gaas_truth_tree record my-project 1 configuration ssh.json
python3 -m gaas_truth_tree checkpoint my-project 1
```

Use `SSH-01…03` diagnostics to explain failures (authentication, identity
mismatch, probe response) without inspecting authentication files. Ask the
researcher to correct SSH setup or host trust themselves; reconfirm any changed
connection details and record updated inputs before retrying. Do not bypass
failed validation, relax SSH security or proceed to Stage 2–3 until PASS.

---

## Stage 2–3 — Git and project setup

Follow `user_guide.md` Section 3, including its **Git and Git-host
credentials preflight**, for the applicable track. This stage establishes
the approved local and GAAS Git working copies, the shared remote, the
branch, and the baseline revision. Use researcher-prepared, approved Git
access from both environments; if access is missing, pause and direct the
researcher to `PREREQ.md` Sections 2–3. Do not provision, inspect or modify
Git-host authentication resources.

### Project location and permission checkpoint (mandatory)

Apply the checkpoint from `user_guide.md` Section 3 **before the first
unapproved inspection, clone, directory creation, Git initialization, or
other project-specific modification**:

1. **Confirm actual locations:** show the researcher the intended **local
   research project directory** and **GAAS-side project/code directory**,
   distinguishing them from this package's folder. Never assume example
   paths are correct.
2. **Confirm scoped permissions:** ask permission to inspect each relevant
   location and separately authorize the exact **additive** operations
   needed there. Access to a folder is **not** authorization for bulk
   transfers, commit/push, publication, overwrite, deletion, or unrelated
   changes.
3. **Check real workspace access:** if your sandbox blocks access to a
   target, guide the researcher to grant it or reopen an appropriately
   scoped **local** workspace. Never move the project, copy this package,
   weaken the sandbox, or run on GAAS to circumvent restrictions.
4. **Pause on uncertainty:** if location, permission, or technical access is
   unresolved, stop this stage and explain the next researcher action.

### Boundaries

- Track A: create only the approved workspace; for an existing local project
  work **in place** — no restructuring. Establish an approved harmless
  baseline commit (for example a README) for a new repository; never add
  test commits to an established repository. If establishing the initial
  baseline itself requires staging existing project files, conduct the
  `user_guide.md` Section 3A file review **first** — never bypass the data
  review just because the commit is "only the baseline".
- Track B: reuse existing clones, remotes, and configuration; do not
  recreate or replace them without approval. The baseline is an approved
  existing revision.
- Confirm the authorized GAAS project directory with the researcher: for a
  project cloned from the approved repository, the confirmed clone directory
  is the default project scope; for an existing GAAS project directory, the
  researcher specifies it. Briefly verify the intended path and its access
  permissions — the researcher's home directory is not automatically a
  working scope. Additional home, scratch, dataset or shared directories go
  into `gaas_paths` only with explicit authorization and an appropriate
  read-only/read-write level. Ask only what is necessary for this
  confirmation; do not turn it into a rigid questionnaire or invent
  filesystem restrictions of your own.
- **Unsupported cases stop here:** GAAS-only projects (Track C) and
  synchronization methods other than an approved shared Git remote are
  outside the V2 supported scope. Do not install Git-host credentials or
  improvise transfers. Record the blocker and report it.
- Check whether an existing remote already tracks large or sensitive data
  **before** cloning it; `.gitignore` cannot retroactively protect committed
  content.
- Workload **PBS execution directories and job-script locations are not
  recorded or validated here.** You determine them per workload during
  ordinary research, within the authorized GAAS paths. Confirm the
  site-specific PBS account/queue with the researcher when applicable; known
  execution locations may be noted as optional context in decision reports.

**Output:** settle `project.json` with the researcher (fields in
`VALIDATION.md` Stage 2–3: roots, remote, branch, baseline revision, PBS
account/queue, authorized GAAS paths and access levels), record it with
concise agent and human decision reports, and run the checkpoint:

```bash
python3 -m gaas_truth_tree record my-project 2-3 configuration project.json
python3 -m gaas_truth_tree checkpoint my-project 2-3
```

Resolve any `GIT-01…05` failure (working-tree roots, remote identity, branch
readability, baseline ancestry), then rerun.

---

## Stage 4 — File review and synchronization

Follow `user_guide.md` Section 3A, **after** the Stage 2–3 checkpoint and
**before** the first substantial staging, commit, push, or transfer.

- Offer a read-only, targeted inventory of source, small configuration,
  scripts, documentation, datasets, checkpoints, binaries, and generated
  outputs. Avoid reading sensitive content or recursively scanning large
  datasets just to infer their purpose.
- Propose a project-specific `.gitignore` and a concise include/exclude
  summary. Keep large datasets, intermediate results, and checkpoints on
  GAAS when the researcher wants them there.
- Check whether files are **already tracked**. If large or sensitive content
  is already tracked, **stop** and ask how to proceed; do not rewrite
  history, untrack, delete, or publish automatically.
- Settle the researcher-approved `manifest.json` with them (exact rules in
  `VALIDATION.md` Stage 4): every file to be added or changed between the
  baseline and the published revision must be in `include` (a published
  `.gitignore` belongs there too; purely local exclusions can use
  `.git/info/exclude`); `exclude` lists paths that must never be tracked or
  published. Record it together with a human decision report of the
  researcher's actual approval of the manifest and the intended staging
  operations:

```bash
python3 -m gaas_truth_tree record my-project 4 manifest manifest.json
```

- Publish in the sequence **stage → preflight → authorize → commit →
  recheck → push**:
  1. Stage only the approved paths. The preflight validator inspects the
     Git index, so every included file must already be fully staged — an
     intent-to-add entry alone is rejected.
  2. Run the preflight:

```bash
python3 -m gaas_truth_tree preflight my-project
```

  3. Show the researcher the actual staged changes (`git diff --cached
     --name-only`) and obtain explicit authorization. A passing preflight
     does **not** authorize publication.
  4. Commit, rerun the preflight to recheck the publication scope now that
     the changes are committed, and push the approved revision.
- Rerun the preflight whenever the reviewed publication state changes (new
  staging, a further commit, an amended manifest).
- Synchronize the GAAS copy with `git pull --ff-only`. Stop on divergence;
  never merge automatically or overwrite the researcher's changes.
- Record the deployed revision in `sync.json` and run the checkpoint:

```bash
python3 -m gaas_truth_tree record my-project 4 configuration sync.json
python3 -m gaas_truth_tree checkpoint my-project 4
```

Resolve any `SYNC-01…05` failure (missing files, untracked includes,
out-of-scope changes, revision mismatches, byte differences), then rerun.

---

## Stage 5 — Persistent instructions

Follow `user_guide.md` Sections 5–6.

- **Copy** the template `gaas_agent_instructions.md` **from this unchanged
  package** into the researcher's confirmed local project root, after
  checking for an existing file and obtaining approval for any addition or
  replacement. Do **not** overwrite an existing project `AGENTS.md` or other
  agent policy file; if one exists, preserve its rules and propose a
  minimal, reviewed reference to the GAAS instructions.
- Personalize **only the installed copy**:
  - Fill its `gaas-config` block with the confirmed onboarding values — the
    same values recorded at Stages 1–4 — including `runtime`, the local
    Python platform value (`python3 -c "import sys; print(sys.platform)"`).
    Exact field rules: `VALIDATION.md` Stage 5.
  - Remove every placeholder; use `null` only where genuinely inapplicable.
    Record no secrets. Keep the canonical policy block unchanged.
  - Do not fix workload PBS execution directories or job-script paths in the
    file; they are optional context at most, decided per workload later.
- **Explicitly ask the researcher** whether they would like to link the
  installed `gaas_agent_instructions.md` from their project's `AGENTS.md` or
  equivalent agent instruction file. Use a **reference link** in the approved
  project instruction file if the researcher agrees and the mechanism is
  supported; use the built-in **manual-read** marker if they decline or
  reference-based discovery is unsupported (exact formats in `user_guide.md`
  Section 6 and `VALIDATION.md` Stage 5). Do not assume a specific harness
  supports a specific mechanism; verify where practical.
- Preview the proposed project-local changes to the researcher and obtain
  approval before replacing any file.

**Output:** record `instructions.json` (installed file path and discovery
mode) and run the checkpoint:

```bash
python3 -m gaas_truth_tree record my-project 5 configuration instructions.json
python3 -m gaas_truth_tree checkpoint my-project 5
```

Resolve any `INST-01…05` failure (file location, incomplete or mismatched
config, altered policy block, missing discovery), then rerun. A filename or
unsupported discovery mechanism must not be treated as successful
installation.

---

## Stage 6 — Finalization and handoff

When Stages 1–5 pass, finalize through the software:

```bash
python3 -m gaas_truth_tree finalize my-project
```

Finalization independently rechecks the prior checkpoints and current
critical invariants. Interpret the result:

- **PASS** — the software reports **"Configuration complete; manual
  verification pending."** Configuration is complete; the manual smoke tests
  in `user_guide.md` Section 7 remain the researcher's responsibility. The
  software never submits jobs.
- **A failed recheck** — the refuted checkpoint is marked `REVALIDATE` and
  dependents become `STALE`; `next_checkpoint` names the earliest affected
  stage. Fix the underlying cause using the retained subtest diagnostics in
  the finalization evidence, rerun that checkpoint and the stale dependents,
  then finalize again. Do not simply re-finalize hoping the environment
  changed back.
- **`BLOCKED` with unmet prerequisites** — a stage is missing, failed, or
  stale; follow `next_checkpoint`.

At handoff:

1. Summarize what was configured, what was reused, any new files/settings or
   Git remote(s), and the Truth Tree location
   (`truth_trees/TRUTH_TREE_<project-id>/` in this package), in plain
   language.
2. Explain what remains unverified and explicitly identify any blocked or
   incomplete stage. **Do not declare setup complete** if a required stage is
   blocked or finalization has not passed; provide the next researcher
   action instead.
3. If configuration is complete, say **"Configuration complete; manual
   verification pending"**, direct the researcher to `user_guide.md`
   Section 7, and stop making changes.
4. Remind the researcher that future GAAS operations use the installed
   `gaas_agent_instructions.md`, not this one-time `SET-UP` procedure. They
   can close this package's workspace, open their **own local project**, and
   reuse this unchanged package for another project later.

---

## Human authorization boundaries

The following always require the researcher; never take them on yourself:

- **Credentials:** passwords, MFA codes, host-key acceptance, SSH private
  keys, Git-host tokens. Never collect, display, log, or store them, and
  never automate password entry.
- **Project access:** inspection of project locations and any additive
  change there (the Stage 2–3 checkpoint). Folder access is not publication
  permission.
- **Publication:** staging, commit, and push of research content, and GAAS
  working-copy updates. Always show the reviewed file list first.
- **Replacements:** overwriting or deleting any existing file, including the
  installed instruction file and existing agent policy files.
- **Compute:** onboarding itself submits no jobs. The Section 7 smoke test is
  prepared and executed under the researcher's explicit authorization; never
  claim it ran without observing it.

## Safe stopping conditions

Stop the affected stage, preserve the current state, record a decision
report explaining the blocker, and tell the researcher the next action when:

- required access, credentials, or permissions are missing;
- the project is outside the supported scope (Track C, alternative
  synchronization, shared remote without approved access from both sides);
- large or sensitive content is already tracked in Git;
- working copies have diverged or existing work would be at risk;
- a checkpoint repeatedly fails without a diagnosable cause.

The Truth Tree keeps every attempt and decision, so a stopped onboarding can
always be resumed safely.

---

## Scope

This file governs the one-time onboarding process only. It is **not** the
permanent GAAS operating policy. Permanent cluster behavior — SSH access,
PBS commands, login-node safety, and usage rules — belongs in the installed
`gaas_agent_instructions.md`.
