# GAAS Agent Workflow — User Guide (V2)

## 1. Overview

AI coding agents such as Claude Code, Codex, OpenCode, and IDE-based agents can
be very useful when working with HPC projects. A convenient way to use them
with GAAS is to keep the **agent running on your local computer** and allow it
to access the cluster through SSH when cluster operations are required.

The recommended workflow is:

```text
Local computer
│
├── VS Code / terminal
├── AI agent
├── Local Git repository
│
│        SSH
│         │
│         ▼
└────── GAAS login node
          │
          ├── Cluster-side Git repository
          ├── Job submission / monitoring
          │
          ▼
         PBS
          │
          ▼
     Compute nodes
```

This provides a similar experience to working directly on the cluster while
keeping development tools and agent runtimes on your own computer.

### What is new in V2

V1 of this package relied on instructions alone. **V2 adds a small validation
program** (the *Truth Tree* software) that runs on your computer. During
onboarding it independently verifies each setup stage — SSH, Git/project
layout, file publication scope, and the installed project instructions — and
keeps a per-project record of decisions, configuration, and validation
evidence. The agent cannot mark its own work as passed; only the bundled
software can, based on what it actually observes.

You do not need to run the software yourself: your agent invokes it and
interprets the results. This guide shows the commands so you can see, repeat,
or inspect everything manually.

### Benefits

* Your AI agent continues to work normally from your local VS Code or terminal.
* Cluster commands can still be executed automatically through SSH.
* SSH key authentication avoids repeated password prompts.
* Your project remains available both locally and on GAAS through Git.
* Computation continues to run through PBS on the appropriate compute nodes.
* The shared login node remains responsive for all users.
* Each setup stage is verified by software, with persistent evidence you can
  review later.

### What is in this package

| File | Purpose |
| --- | --- |
| [`README.md`](README.md) | Researcher entry point: prerequisites, quick start, your role. |
| [`AGENTS.md`](AGENTS.md) | Onboarding instructions for your agent. Tell it `SET-UP` and it follows this file. |
| `user_guide.md` | This guide: manual procedures and reference for the supported workflow. |
| [`gaas_agent_instructions.md`](gaas_agent_instructions.md) | Template for the persistent project policy installed into your project. |
| [`SOFTWARE_REFERENCE.md`](SOFTWARE_REFERENCE.md) | Complete command, record, status, and storage reference for the validation software. |
| [`VALIDATION.md`](VALIDATION.md) | Exact checkpoint inputs (JSON schemas) and observable outcomes per stage. |
| `gaas_truth_tree/` | The validation software itself (Python, standard library only). |
| `truth_trees/` | Created at runtime: per-project onboarding records. The only writable location in this package. |
| `tests/` | Development regression tests; not needed for onboarding. |

### Local runtime prerequisites

On your **local computer** (not GAAS):

* Python 3.10 or later (`python3 --version`);
* an OpenSSH client and a Git installation;
* the coding agent of your choice, running locally.

Live checkpoint validation also needs an authorized GAAS account and an
approved shared Git repository reachable from both your computer and GAAS.
The software runs from this package folder with
`python3 -m gaas_truth_tree <command>` and needs no installation step.

### Starting point — a reusable local setup tool

Download this package **once to any convenient folder on your own computer**,
separate from research projects (for example `~/Downloads/gaas-setup-v2/`).
Open the folder with a **local** AI agent, let it read `AGENTS.md`, and issue
`SET-UP`. There is no need to download a research project first: its location
is established during Section 3.

**Reusable package invariant:** Treat every file in this package as read-only
during onboarding, with one designated exception: the software may write
per-project onboarding records under `truth_trees/`. Those records are created
and updated **only through the software's own commands** — never edit them by
hand. Never write project-specific paths, credentials, Git remotes,
configuration, logs, or generated instructions anywhere else in this package.
Project-specific changes belong in the confirmed research project or in
separately approved user configuration locations. SSH configuration and
key management are researcher-only prerequisites (Section 2).

Your research project may be outside the folder where your agent starts. The
location and permission checkpoint in Section 3 handles this transition.
**Your permission and your agent's technical workspace access are distinct:**
if your agent cannot access the confirmed local project directory, you may
need to grant/add that folder to its local workspace or reopen a **local**
agent workspace with access to both the project and this package. Your agent
must not bypass restrictions by relocating project files, modifying this
package, or running on GAAS.

### How onboarding uses the software

Onboarding proceeds through numbered stages that end in a software-verified
checkpoint. The agent's orchestration is defined in `AGENTS.md`; the commands
and records are specified in `SOFTWARE_REFERENCE.md` and `VALIDATION.md`. In
outline:

```text
Stage 0   Explore and record the environment (no checkpoint)
Stage 1   SSH access                        → checkpoint suite SSH-01…03
Stage 2–3 Git and project setup             → checkpoint suite GIT-01…05
Stage 4   File review and synchronization   → checkpoint suite SYNC-01…05
Stage 5   Persistent instructions           → checkpoint suite INST-01…05
Stage 6   Finalization                      → suite FINAL-01…04
```

For each project the agent initializes a project record with a stable
project ID you confirm (for example `my-project`):

```bash
python3 -m gaas_truth_tree init my-project --track A
```

The agent then submits concise decision reports and the stage's structured
inputs through the software, and invokes the stage checkpoint:

```bash
python3 -m gaas_truth_tree record my-project 1 configuration ssh.json
python3 -m gaas_truth_tree checkpoint my-project 1
python3 -m gaas_truth_tree status my-project
```

Each command prints a readable summary; adding `--json` before the command
gives machine-readable output. Checkpoint outcomes are `PASS`, `FAIL`,
`BLOCKED` (a prerequisite or input is missing), `NOT_RUN`, or `ERROR`. A
stage can also be `STALE` (an input or upstream result changed; rerun it) or
`REVALIDATE` (finalization refuted it; rerun it). The status output always
names the **next checkpoint** to work on. Full details: [SOFTWARE_REFERENCE.md](SOFTWARE_REFERENCE.md).

The per-project record (the *Truth Tree*) lives under
`truth_trees/TRUTH_TREE_<project-id>/`. It stores your decision reports,
the recorded configuration, and every validation attempt with links to its
evidence. You can reopen it at any time — including after an interrupted
session — by running `status` with the same project ID.

### Before you start — identify your environment

This guide describes the **desired end state**, not a requirement to use WSL
or a particular editor. You may work on Windows (PowerShell or WSL), macOS,
Linux, local VS Code, terminal-based agents, or with an SSH client such as
MobaXterm. **Your AI agent must run on your own computer**, not as an agent
or VS Code Remote-SSH extension process on the shared GAAS login node.

Before making changes, you and your agent should establish:

- where your chosen agent actually runs (Windows, WSL, macOS, or Linux) and
  what terminal, Python, SSH, and Git executables it can invoke;
- whether your current VS Code workspace is local or remote, whether you use
  MobaXterm, and whether VPN/MFA or existing SSH keys/configuration are
  already working;
- where your project currently resides and which remote Git host is
  permitted for your research.

Commands below illustrate an OpenSSH/Git environment. Some tools (notably
`ssh-copy-id`) are not installed in every Windows environment. A working
connection in MobaXterm does not guarantee your local agent uses the same
keys/configuration. Your agent should ask you about and reuse your existing
working connection without directly inspecting SSH files. It may explain an
equivalent **approved** researcher-executed procedure when a command is
unavailable in your environment, rather than assuming you use WSL.

### Non-invasive setup rule

**Your agent should adapt to your project, never migrating, moving, renaming,
deleting, or restructuring it merely to use this package.** Agent-assisted
setup can add a local code workspace, Git configuration, and agent instructions,
but should leave existing GAAS data, output, and project paths intact. You
prepare the SSH alias yourself before SET-UP.

Large datasets, checkpoints, and experiment outputs can remain on GAAS and
need not be copied to your computer or the Git host. Your agent should
identify proposed changes so they can be reversed later without disturbing
your research files, and obtain your confirmation before initializing Git in
an existing directory, copying files, staging, committing, or pushing. SSH
settings are changed only by you, not by the agent.

---

# 2. Set Up Key-Based SSH Access

Key-based SSH authentication is a researcher prerequisite for agent-assisted
SET-UP. **Steps 1–4 are for you to perform in your own local terminal, not
for the agent to execute.** If a working key-based OpenSSH alias already
exists in the agent's local runtime, skip key creation and configuration and
verify the existing connection. Step 5 is the agent-assisted software check.

The agent may explain these steps and help interpret checkpoint diagnostics,
but must not directly list, inspect, read, copy or modify SSH directories,
configuration files, keys or authentication files, request broad access to
`~/.ssh`, generate keys, or install public keys. OpenSSH itself may use its
normal authentication resources when executing an approved connection. If
sandbox permission is needed, scope it to the approved SSH or checkpoint
execution; do not grant blanket directory access or weaken the sandbox.

## Step 1 — Check whether you already have an SSH key

**Environment note:** The commands below assume an OpenSSH client.
Windows/PowerShell, WSL, MobaXterm, and local VS Code may use different SSH
clients or key locations. Check what *your agent* can invoke, not just what
works in your terminal. If `ssh-copy-id` is unavailable, you will need an
approved procedure to install only the **public** key on GAAS. You must
complete password/MFA prompts yourself; your agent must never record or
automate them. Verify an unfamiliar server host-key fingerprint through a
trusted cluster-admin source before accepting it.

On your local computer, run:

```bash
ls ~/.ssh
```

Look for files such as:

```text
id_ed25519
id_ed25519.pub
```

If you already have an SSH key that you want to use for GAAS, you may use it.
Otherwise, generate a new one.

## Step 2 — Generate an SSH key

Run locally:

```bash
ssh-keygen -t ed25519
```

Follow the prompts yourself. Choose an unused filename if the default key
already exists; never overwrite an existing key. This normally creates:

```text
~/.ssh/id_ed25519       Private key
~/.ssh/id_ed25519.pub   Public key
```

Keep the **private key** on your own computer. Do not upload or share it.

## Step 3 — Add the public key to GAAS

Use the appropriate GAAS login address:

```bash
ssh-copy-id -i ~/.ssh/id_ed25519.pub <username>@<gaas-host>
```

Use the public key corresponding to your chosen key (adjust the example path
if necessary). You may be asked for your GAAS password during this initial setup. Afterwards,
**test manually**:

```bash
ssh <username>@<gaas-host>
```

You should now be able to authenticate using your SSH key.

## Step 4 — Configure a simple SSH alias

To make cluster access easier for both you and your agent, configure an SSH
alias. Edit `~/.ssh/config` yourself and add a non-conflicting entry, using
the actual identity file you chose:

```sshconfig
Host gaas
    HostName <gaas-host>
    User <username>
    IdentityFile ~/.ssh/id_ed25519
```

For **manual, interactive terminal use**, you can now connect using:

```bash
ssh gaas
```

Your agent executes individual commands remotely instead:

```bash
ssh gaas "hostname"
```

Before starting SET-UP, verify from the same local runtime as the agent that
the trusted alias works without an interactive authentication prompt:

```bash
ssh -o BatchMode=yes -o PreferredAuthentications=publickey -o StrictHostKeyChecking=yes gaas "id -un; hostname -f"
```

Use your actual alias and confirm the expected GAAS account and host identity.
Handle any necessary key unlocking or host trust yourself. Never share the
private key or password with the agent, and never automate password entry
(`sshpass` or similar). Your agent handles no credentials.

## Step 5 — Verify with the Stage 1 checkpoint

Once the alias works from the **same local runtime your agent uses**, the
agent asks for your working SSH alias, confirmation of key-based authentication,
and the expected GAAS username and approved login hostname(s). It records the
confirmed connection values and runs the SSH checkpoint without inspecting
SSH configuration or authentication files. With your input it writes `ssh.json` ([exact fields in VALIDATION.md](VALIDATION.md)):

```json
{
  "alias": "gaas",
  "username": "your-username",
  "hosts": ["login1.gaas.example"]
}
```

and runs, from the package folder:

```bash
python3 -m gaas_truth_tree record my-project 1 configuration ssh.json
python3 -m gaas_truth_tree checkpoint my-project 1
```

The software opens a fresh, non-interactive, public-key-only SSH session and
verifies authentication, the remote account/host identity, and a harmless
probe command. If the checkpoint fails, the agent explains the named subtest
diagnostics (`SSH-01…03`) and waits for you to correct any SSH setup or host
trust problem personally. Reconfirm changed connection details, record updated
inputs if needed, and rerun the checkpoint; every attempt is retained in the
project record. Do not bypass a failed checkpoint or weaken SSH restrictions.

---

# 3. Set Up Your Project Locally and on GAAS

For this workflow, keep two Git clones of your project connected to one
approved shared Git remote:

```text
Approved Git remote
      ▲            ▲
      │            │
   push/pull    push/pull
      │            │
 Local clone    GAAS clone
      │            │
 VS Code +      PBS / cluster
 AI agent       execution
```

The **local clone** is your primary development workspace. The **GAAS clone**
is used when you need to compile, submit jobs, run cluster-specific software,
or access GAAS resources.

**Command examples:** Paths such as `~/project` are illustrative, and anything
inside angle brackets (for example `<repository-url>`) is a placeholder that
**must be replaced before executing a command**. Commands involving existing
projects must also pass the location/permission checkpoint below. Your agent
issues GAAS commands using one-shot `ssh gaas "<remote-command>"`, specifying
the approved remote working directory where needed; interactive `ssh gaas`
examples are for human-operated terminals only.

## Before creating/cloning repositories — Git and Git-host credentials

**GAAS SSH authentication and Git-host authentication are different.** Before
starting Track A or B, you and your agent should check Git access from *your
agent's local environment* and confirm how the cluster-side code copy will be
synchronized. Your agent can diagnose problems and explain choices; you must
complete any interactive login/MFA or credential enrollment personally.

1. **Check Git locally.** Your agent runs `git --version` in its local
   environment and asks whether your existing project uses Git or has a
   remote. **Your agent must not execute project-local `git status`,
   `git remote -v`, or similar inspections until you confirm that project's
   path and inspection permission at the checkpoint below**, unless you
   already approved that scope earlier. If new commits will be made, check
   that the Git author name/email are correctly configured. Your agent must
   not overwrite global Git settings without your permission.
2. **Choose an approved Git host and visibility.** Check whether your source
   code may be sent to GitHub or another host under your project/institutional
   rules, and discuss private versus public visibility before publishing
   anything. Never assume uploading unpublished code is allowed.
3. **Check local Git-host authentication.** Reuse a working credential
   manager, provider login (for example GitHub CLI, if already installed), or
   your user-managed Git SSH key. A key for `ssh gaas` does **not** grant
   access to `git@github.com`. Never give your agent passwords, PATs, private
   keys, or MFA codes to read, display, persist, or transmit.
4. **Check cluster-side repository access separately.** Public Git
   repositories usually allow read-only HTTPS cloning on GAAS. Private
   repositories may not be accessible from the cluster. **Never put personal
   Git-host credentials or private keys on GAAS.** V2 supports only shared
   Git that both sides can access by approved means (see *Supported and
   unsupported scenarios* below); if GAAS cannot access your chosen remote,
   onboarding is blocked at this stage rather than working around it.
5. **Check the scope before cloning.** Check whether the Git remote already
   contains large datasets or sensitive tracked content. A new `.gitignore`
   will not remove those files from Git history or prevent a full clone.
   Review an alternative code-only plan first.

Proceed only after you understand the chosen repository, authorization, and
synchronization path.

## Project location and permission checkpoint (both tracks)

At the appropriate point in your track below, **your agent must pause before
the first project-specific file inspection, directory creation, clone, Git
initialization, or edit** in a location you have not already approved. This
checkpoint happens *within project setup*; it is not a separate preliminary
installation step. The setup-package folder must remain read-only.

Your agent should summarize the intended setup and ask you to confirm:

1. **Exact locations:** your existing or proposed **local research project
   directory**, the **GAAS-side project/code working directory**, and any
   additional relevant data/script directories. `~/project` and
   `/home/<username>/<project>` are illustrative placeholders, not assumed
   paths.
2. **Repository relationship:** your existing or proposed Git remote and which
   code working copies it will connect. Your agent should not assume all
   research data belongs in Git; Section 3A determines that scope.
3. **Permissions by scope:** separate permission to inspect specified
   locations and to perform needed **additive** changes (creating a
   directory, initializing Git in place, adding `.gitignore` or agent
   instructions). Directory access does **not** authorize overwrites,
   deletion, publication, bulk transfer, commit, or push; your agent must
   obtain further confirmation at the relevant steps.
4. **Workspace access:** your agent should verify that it can actually reach
   your approved local path and that GAAS access uses approved SSH. If its
   workspace/sandbox blocks access, you may need to grant access or reopen an
   appropriately scoped **local** workspace.

**Your agent must not proceed without your confirmation of the locations and
permission for the intended operation.** If anything remains uncertain, it
should stop and ask you. It keeps project-specific answers in the session or
in the software-managed project record, never elsewhere in this package.

| Track | When to perform the checkpoint |
| --- | --- |
| **A — new or existing local project without Git** | After deciding the local/GAAS paths, **before** creating local folders, initializing Git, or cloning to GAAS. |
| **B — existing Git project** | After identifying the repo URL and any existing local/GAAS clones, **before** cloning into, inspecting, or changing the project folders. |

## Track A — new project, or existing local project without Git

Use this track when starting a fresh project, or when your files already
exist locally but Git is not configured. **Do not reorganize existing
files**; the Git variant below works in place.

**Step 1 — Create an empty repository on your Git host.** In your browser,
create a new repository and leave it **empty**: do not add a README,
`.gitignore`, or license. Copy the repository URL, for example
`git@github.com:<you>/<project>.git`. Creating this Git-host repository
requires your approval, and uploading research code to this host must be
permitted.

**Step 2 — Apply the location/permission checkpoint**, then set up the
project locally. For a genuinely new project:

```bash
mkdir ~/project && cd ~/project     # confirmed new local project path
git init                            # start a Git repository here
echo "# My Project" > README.md     # create an initial file
git add README.md
git commit -m "Initial commit"      # harmless shared baseline
git branch -M main
git remote add origin git@github.com:<you>/<project>.git
git push -u origin main
```

For an **existing local project without Git**, do not run the fresh-project
`mkdir` example. With approval, run `git init` *in place* if it is not
already a repository, and establish the same kind of harmless initial commit
(for example a README) as the shared baseline. All substantial staging is
governed by Section 3A's manifest review — and **if establishing the initial
baseline itself requires staging or reviewing existing project files** (for
example, when the researcher wants the project's own files as the baseline
rather than a README-only commit), **complete that file review first**,
using Section 3A, before the baseline commit. Never bypass the data review
just because the commit is "only the baseline". Existing remotes and tracked
work must be reused rather than overwritten.

**Step 3 — Clone the repository on GAAS** using an approved GAAS-side access
method (an HTTPS URL for public repositories):

```bash
ssh gaas "git clone <approved-clone-url>"
```

Do not try to clone a private repository from GAAS unless the approved access
method is already in place. If GAAS cannot access the remote, onboarding is
blocked at Stage 2–3 (see *Supported and unsupported scenarios*).

## Track B — existing Git project

Use this track when your project already has a Git repository. After the
location/permission checkpoint, **reuse existing clones rather than clone
over them**. If a suitable local clone does not already exist:

```bash
git clone <repository-url>
cd <repository>
```

Only if the **confirmed GAAS-side directory does not already contain an
appropriate working copy**, clone the same repository on GAAS using an
approved access method:

```bash
ssh gaas "git clone <approved-repository-url>"
```

You now have:

```text
Local machine
~/project

GAAS
~/project
```

connected through the same approved Git repository.

## Record the project and run the Stage 2–3 checkpoint

With the paths, remote, branch, and an approved **baseline revision**
confirmed (Track A typically uses the harmless initial commit; Track B
reuses an approved existing revision), your agent records `project.json`
([exact fields in VALIDATION.md](VALIDATION.md)):

```json
{
  "local_root": "/home/you/work/my-project",
  "gaas_root": "/home/you/code/my-project",
  "remote_name": "origin",
  "remote_url": "https://git.example/team/my-project.git",
  "branch_ref": "refs/heads/main",
  "baseline_revision": "0123456789abcdef0123456789abcdef01234567",
  "pbs_account": "approved-account",
  "pbs_queue": null,
  "gaas_paths": [
    {"path": "/scratch/you/datasets", "access": "read-only"}
  ]
}
```

Notes:

- `gaas_root` is the authorized GAAS project directory. For a project cloned
  from the approved repository, the confirmed GAAS clone directory is the
  default project scope; for an existing GAAS project directory, you specify
  the authorized project directory. In either case your agent briefly
  verifies the intended path and its access permissions with you before
  recording it. `gaas_paths` records additional explicitly authorized paths
  (home, scratch, dataset or shared directories) with their access level —
  your home directory is not automatically a working scope. Access
  boundaries are enforced as recorded expectations; SSH visibility alone
  never widens them.
- `pbs_account`/`pbs_queue` record site-specific scheduler settings you
  confirm; use `null` when your site does not use them. The software never
  contacts PBS.
- Workload **PBS execution directories and job-script locations are not
  onboarding fields**. Your agent decides them per workload during ordinary
  research, within the authorized GAAS paths. Known ones may be noted as
  optional context in decision reports.

Then the agent runs:

```bash
python3 -m gaas_truth_tree record my-project 2-3 configuration project.json
python3 -m gaas_truth_tree checkpoint my-project 2-3
```

The software verifies both directories are Git working-tree roots, that both
copies' remotes point at the approved repository, that the branch is
readable from both sides, and that the baseline revision exists in both
copies and is reachable from the branch. Resolve any `GIT-01…05` failure,
then rerun. A harmless baseline commit is expected for new repositories; do
not add test commits to established repositories.

## Supported and unsupported scenarios

V2 supports:

* **Track A** — new projects, or existing local projects without Git;
* **Track B** — existing Git projects;

in both cases synchronized through an **approved shared Git remote** that
both your computer and GAAS can access by approved means.

The following are **outside the current V2 supported scope** and will block
onboarding rather than being improvised around:

* **Track C — GAAS-only projects** (research files exist only on GAAS). The
  older V1 package (`gaas-set-up-package/`) retains guidance for this case.
* **Alternative synchronization methods** — direct file transfer,
  `rsync`/`scp` workflows, or private remotes GAAS cannot access by approved
  means. Do not install personal Git-host credentials on GAAS to force a
  private remote to work.
* Running the agent, an agent server, or a VS Code Remote-SSH server on the
  GAAS login node.

If your project falls outside the supported scope, stop and consult your
cluster administrators about an approved path before continuing.

---

# 3A. Review research data and approve the file manifest

This step belongs **after identifying or initializing the Git working copies,
but before the first substantial `git add`, commit, push, or transfer**.
Using your agent is strongly recommended, especially for projects with large
scientific outputs, unfamiliar directory structures, or many file types; you
must review the final proposal.

**Step 1 — Inventory the project without modifying it.** Have your agent
inspect only the project scope you approved. It should classify files into:
(a) source, scripts, small configuration, and documentation to track; (b)
datasets, checkpoints, models, compiled artifacts, logs, intermediate/
simulation outputs and other files to keep on GAAS; (c) uncertain/sensitive
files requiring your decision. Your agent should avoid recursive scans or
transfers of huge datasets when filenames, directory summaries, and targeted
inspection are sufficient.

**Step 2 — Draft a project-specific `.gitignore`.** Use actual directory
names; do not blindly exclude a directory that holds valuable source or
reproducibility metadata. A *starting example only*:

```gitignore
# Adjust paths to the actual research project; do not apply blindly
datasets/
checkpoints/
build/
outputs/
*.ckpt
*.log
.env
```

Datasets and results need not be transferred to your computer or the Git
host. Some projects deliberately version-control *small* sample data or
result summaries; your agent should confirm those exceptions with you. Do
not put private keys, access tokens, credentials, or secrets in Git.

**Step 3 — Record the approved manifest.** The researcher-approved scope is
recorded as a structured `manifest.json` through the software ([exact rules in VALIDATION.md](VALIDATION.md)):

```json
{
  "include": ["src/main.py", "scripts/run.pbs"],
  "exclude": ["datasets/", "outputs/", "private-notes.txt"]
}
```

`include` lists the explicit files approved for publication — every file you
intend to add or change between the baseline and the published revision must
be listed (unchanged baseline files need not be). `exclude` lists paths that
must never be tracked or published; an entry ending in `/` excludes that
directory and everything below it. Keep the researcher's actual decision
(your approval) in the corresponding decision report; the manifest record
itself does not authenticate approval.

```bash
python3 -m gaas_truth_tree record my-project 4 manifest manifest.json
```

**Step 4 — Handle already-tracked data separately.** `.gitignore` does
**not** untrack files that Git already tracks and does not remove files from
prior commits. If large or sensitive files are already tracked, **stop and
consult** about an approved cleanup or alternative repository; your agent
must not delete local files, rewrite history, or publish the repository
automatically.

The remaining steps publish the approved scope in order: **stage → preflight
→ authorize → commit → recheck → push → synchronize → checkpoint.**

**Step 5 — Stage only the approved files.** With the manifest approved, your
agent stages exactly the approved paths:

```bash
git add src/main.py scripts/run.pbs
```

A project `.gitignore` is itself a repository file: include it in the
manifest's `include` list when it is to be published, or keep purely local
exclusions in `.git/info/exclude` instead. The preflight software inspects
the **Git index**, so every included file must already be fully staged when
it runs — an intent-to-add entry (`git add -N`) alone is rejected. Never
stage unreviewed files.

**Step 6 — Run the publication preflight.** The agent runs the local
preflight, which compares your staged changes and any commits since the
baseline against the approved manifest without altering the project record:

```bash
python3 -m gaas_truth_tree preflight my-project
```

A passing preflight does **not** replace your authorization, and it does not
certify a stage.

**Step 7 — Review the staged changes and obtain authorization.** Inspect the
actual staged content (`git diff --cached --stat` and
`git diff --cached --name-only`) and authorize the publication explicitly.
If anything you reviewed changes afterwards, restage as needed and rerun the
preflight before publishing.

**Step 8 — Commit, recheck the publication scope, and push.** Commit the
approved files, rerun the preflight to recheck the scope now that the
changes are committed, and push the approved revision:

```bash
git commit -m "Approved project files"
python3 -m gaas_truth_tree preflight my-project
git push
```

**Step 9 — Synchronize the GAAS copy and run the Stage 4 checkpoint.**
Update the **GAAS** clone with `git pull --ff-only` (stop on divergence),
then record the deployed revision and run the checkpoint:

```bash
ssh gaas "cd <approved-gaas-project-root> && git pull --ff-only"
```

```json
{
  "target_revision": "123456789abcdef0123456789abcdef012345678"
}
```

```bash
python3 -m gaas_truth_tree record my-project 4 configuration sync.json
python3 -m gaas_truth_tree checkpoint my-project 4
```

The software verifies the included files exist as regular files in both
copies, are tracked in the target revision, that nothing outside the
approved scope was published, that both copies are checked out at the target
revision on the approved branch, and that the file bytes match the target
Git blobs exactly. Resolve any `SYNC-01…05` failure (the diagnostics name
the affected files), then rerun.

The recorded `target_revision` is an **onboarding verification snapshot**,
not a permanent restriction: ordinary research work continues on the
approved branch and may move past it.

---

# 4. Using VS Code

If you normally use VS Code Remote SSH, the main change is simply **which
copy of the project you open**.

### Previous workflow

```text
VS Code
   │
Remote SSH
   │
   ▼
GAAS project
   │
VS Code server + extensions + agent
run remotely
```

### Recommended workflow

```text
VS Code
   │
   ▼
Local project
   │
AI extension / agent
runs locally
   │
├── edit local files
│
└── SSH → GAAS when needed
```

You can continue using the normal VS Code interface, extensions, integrated
terminal, Git tools, and AI agent features. The difference is that the
development environment now runs on your own computer.

### Using other editors and SSH tools

- **VS Code:** Open the **local** project folder with `File → Open Folder`
  (or `code <local-project-path>`). Do not use a GAAS Remote-SSH workspace
  for the agent session, because its server/extensions may run on the shared
  login node. A local VS Code window can still run SSH commands to GAAS from
  its integrated terminal.
- **MobaXterm:** You can keep using it for manual SSH/file access. It is not
  automatically the execution environment for the AI agent. Check that your
  agent's own local SSH client has the correct alias and keys; do not assume
  a MobaXterm session grants access to PowerShell, WSL, or the editor.
- **Windows PowerShell / WSL / macOS / Linux:** Use the shell, path syntax,
  Git installation, and SSH configuration belonging to your agent's actual
  local runtime. `~` paths and example command syntax elsewhere in this
  guide may need to be adapted. No particular editor or OS is required.

If your agent cannot use your existing SSH method safely, it should stop and
ask you for help rather than installing a remote coding agent or VS Code
server on GAAS.

---

# 5. Install the Persistent GAAS Agent Instructions

Copy the provided:

```text
gaas_agent_instructions.md
```

from this package into the root of your **confirmed local project**, and
customize **that project-local copy**. Keep the original inside this package
unchanged. For example:

```text
project/
├── gaas_agent_instructions.md
├── README.md
├── src/
├── scripts/
└── ...
```

Your agent performs this step for you: it checks for an existing file,
obtains your approval for any addition or replacement, and does not
overwrite an existing project `AGENTS.md` or other agent policy file. If the
project already has one, it preserves those rules and proposes a minimal,
reviewed reference to the GAAS instructions instead.

### Personalize the installed copy

Your agent configures the copied file and asks you to review the changes:

- Fill its **`gaas-config` block** with the confirmed onboarding values: the
  local Python platform, local project root, SSH alias, GAAS username and
  hostnames, GAAS project root and additional authorized paths, the shared
  Git remote/branch, the onboarding target revision, and the site PBS
  account/queue (`null` when inapplicable). These must match the values
  recorded at Stages 1–4 — the software verifies them.
- Workload PBS execution directories and job-script paths are **not** part of
  the verified configuration; your agent decides them per workload during
  ordinary research and may note current ones only as optional context.
- Remove every placeholder; mark inapplicable settings `null`. Do not store
  passwords, tokens, private keys, or MFA information anywhere in the file.
- Inspect the finished project-local file for unresolved required values and
  contradictory instructions. If a working connection, path authorization,
  or the synchronization method is missing, onboarding is **not yet
  complete**.

The original file in this package is **never edited**.

This file tells your agent, for ordinary work: how to connect to GAAS; which
commands to use for cluster operations; how to submit and monitor PBS jobs;
what operations must remain off the login node; and what cluster usage rules
it must follow.

### Verify with the Stage 5 checkpoint

The agent records the installed file's location and the chosen discovery
mechanism (see Section 6) in `instructions.json`:

```json
{
  "installed_file": "/home/you/work/my-project/gaas_agent_instructions.md",
  "discovery": {"mode": "manual"}
}
```

and runs:

```bash
python3 -m gaas_truth_tree record my-project 5 configuration instructions.json
python3 -m gaas_truth_tree checkpoint my-project 5
```

The software lints the installed file: it must be a readable project-local
file named `gaas_agent_instructions.md`, its `gaas-config` block must be
complete, placeholder-free, and equal to the recorded onboarding inputs, the
canonical policy block must be present unchanged, and the declared discovery
mechanism must be in place (`INST-01…05`). File existence alone cannot prove
your agent follows the instructions; Section 6 and your own review remain
important.

---

# 6. Make Your Agent Read the Instructions

Different AI agents support persistent project instructions in different
ways. The goal is simply:

> Whenever the agent performs GAAS-related work, it should read and follow
> `gaas_agent_instructions.md`.

## Simple method — manual read (always supported)

The installed file contains a standing marker for this mode. At the beginning
of a session, tell your agent:

> Read `gaas_agent_instructions.md` and follow these instructions for all
> GAAS-related operations in this session.

This works with almost any agent that can access files in your project.

## Recommended method — reference link

If your agent supports persistent project instructions (for example
`AGENTS.md`, `CLAUDE.md`, or IDE-specific project instructions), configure it
once to point at the installed file. The supported mechanism is a single
standalone Markdown link in the approved instruction file:

```markdown
[GAAS instructions](gaas_agent_instructions.md)
```

Record that file in `instructions.json` as
`"discovery": {"mode": "reference", "file": "/absolute/path/AGENTS.md"}` and
rerun the Stage 5 checkpoint; the software verifies the exact link. Refer the
agent to the **personalized project-local copy**, never the template in this
package.

Where practical, verify in a fresh agent session that the rules are actually
loaded. A filename or unsupported instruction mechanism must not be silently
treated as successful installation.

---

# 7. Finalize Onboarding and Test the Setup

## Finalize through the software

When Stages 1–5 pass, your agent runs:

```bash
python3 -m gaas_truth_tree finalize my-project
```

Finalization rechecks the prior checkpoints and current critical invariants
(SSH, Git/synchronization, installed instructions) in one last live pass. A
successful finalization reports **"Configuration complete; manual
verification pending."** — configuration is complete, but the manual tests
below remain your responsibility. The software never submits jobs.

If a finalization recheck fails, the affected checkpoint is marked
`REVALIDATE` and dependent checkpoints go `STALE`; the status output names
the earliest affected checkpoint as the next one. Your agent fixes the
underlying cause, reruns that checkpoint and the stale dependents, and
finalizes again.

## Manual verification tests

Before using the workflow for normal project work, perform these simple
checks yourself.

**Test 1 — SSH access.** From your local computer:

```bash
ssh gaas "hostname"
```

You should receive the GAAS hostname without needing to enter your password.

**Test 2 — Ask your agent to access GAAS.** From your **local** agent, try a
simple request such as:

> Check which GAAS host I am connected to.

Your agent should perform something equivalent to `ssh gaas "hostname"`
rather than attempting to start another agent on GAAS.

**Test 3 — Check PBS.** Ask your local agent to inspect your current jobs; it
should use an appropriate command such as `ssh gaas "qstat"` per the
installed project instructions.

**Test 4 — Verify code synchronization and data exclusions.** Before any
experiment, verify that the local and GAAS-side **approved code files** match
the reviewed revision. Inspect `git status` and `git log -1 --oneline` in
each working copy. Confirm that large datasets, credentials, checkpoints and
generated outputs are **not** staged, uploaded, or transferred unexpectedly.

**Test 5 — Confirm where the agent is running.** Ask your agent to explain
which computer/OS is executing it and which SSH client it uses. If using VS
Code, ensure the opened workspace is **local**, not GAAS Remote-SSH. Confirm
that the intended work does not create agent or VS Code server processes on
the login node.

**Test 6 — Submit a small test job.** Confirm the approved GAAS working
directory for the test, your permission to submit, and any site-required
queue/account settings. Do not guess a queue or project allocation. With
approval, create `gaas_setup_smoke.pbs` in the **local research project**
from this minimal example (adapt resource directives to actual GAAS policy):

```bash
#!/bin/bash
#PBS -N gaas_setup_smoke
#PBS -l select=1:ncpus=1
#PBS -l walltime=00:02:00
#PBS -j oe

cd "$PBS_O_WORKDIR" || exit 1
printf 'GAAS_SETUP_SMOKE_OK host=%s\n' "$(hostname)"
```

Deploy only this approved script to the chosen GAAS working directory
through the shared Git workflow. Your agent asks for your approval before
submitting, then uses an equivalent non-interactive command (substitute the
real alias and authorized directory):

```bash
ssh gaas 'cd <approved-working-directory> && qsub gaas_setup_smoke.pbs'
```

Capture the **job ID** returned by `qsub`; inspect `qstat -f <job-id>` where
supported and the job's actual PBS output path. A successful scheduled job
prints `GAAS_SETUP_SMOKE_OK` and a **compute-node hostname**. Completed jobs
may disappear from `qstat`, so inspect their output/status records.

If PBS rejects the submission or the marker is missing, report the error and
leave the test **unverified**. **Never** run the test computation directly on
the login node as a workaround. You perform the final manual verification
before trusting the workflow.

---

# 8. Normal Workflow After Setup

Once configured, you can close this package's workspace and open **your own
local research project** with your agent. Keep the package in its original
local folder for future projects; apart from the software-managed
`truth_trees/` records it must not contain the current project's
configuration, paths, or state.

Day-to-day usage should feel very similar to a normal local agent workflow:

```text
You:
"Run this experiment on GAAS."

        ↓

Local agent:
reads project instructions
edits files if necessary

        ↓

Agent accesses GAAS:
ssh gaas ...

        ↓

Cluster repository updated as required (fast-forward only)

        ↓

Agent submits:
qsub ...

        ↓

PBS executes job on compute node

        ↓

Agent checks:
qstat ...

        ↓

Agent retrieves output and continues working
```

The important architectural change is simply:

```text
Agent runtime → local computer

Cluster access → SSH

Computation → PBS / compute nodes
```

Ordinary research work follows the installed `gaas_agent_instructions.md`
alone; it does not require running this package's `SET-UP` procedure or its
validation commands again. If the project's connection, authorized paths,
remote, or branch change significantly later, ask your agent whether to rerun
onboarding for the project — the software will detect the drift during
finalization or at the next checkpoint rerun.
