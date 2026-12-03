# GAAS Agent Setup Package (V2)

A small, easy way to use AI coding and research agents (Claude Code, Codex,
OpenCode, VS Code Copilot, terminal-based agents, and similar) with the
**GAAS** cluster — without running the agent itself on the shared login node,
and with **software-verified setup** instead of instructions alone.

The recommended setup is:

```text
local agent → SSH → GAAS login node → PBS → compute nodes
```

You keep working in the tools you already know. The agent stays on **your**
computer and only reaches GAAS over SSH when a cluster task actually requires
it. This keeps the shared login node responsive for everyone while making
agent-assisted work more convenient.

What is new in V2: a small validation program (the *Truth Tree* software,
Python standard library only) independently verifies each onboarding stage —
SSH access, Git/project layout, approved file publication scope, and the
installed project instructions — and keeps a per-project record of decisions,
configuration, and evidence. The agent cannot mark its own work as passed;
only the bundled software can, based on what it actually observes.

---

## What's in this package

| File | What it is for |
| --- | --- |
| [`user_guide.md`](user_guide.md) | The manual, step-by-step setup and reference guide. Follow this yourself if you want to set everything up by hand, or if you want to see exactly what the agent-assisted setup is doing. |
| [`gaas_agent_instructions.md`](gaas_agent_instructions.md) | Template for persistent GAAS rules. Onboarding installs and **personalizes a project-local copy** with the verified configuration. |
| [`AGENTS.md`](AGENTS.md) | Automatic onboarding instructions. Tell a compatible local agent `SET-UP` and it will follow this file. |
| [`SOFTWARE_REFERENCE.md`](SOFTWARE_REFERENCE.md) | Complete command, record, and status reference for the validation software. |
| [`VALIDATION.md`](VALIDATION.md) | Exact checkpoint inputs (JSON schemas) and verified outcomes per stage. |
| `gaas_truth_tree/` | The validation software (Python 3.10+, standard library only). |
| `truth_trees/` | Created at runtime: per-project onboarding records. The only writable location in this package. |
| `tests/` | Development regression tests; not needed for onboarding. |

`AGENTS.md` is only for the one-time setup. After that,
`gaas_agent_instructions.md` governs how your agent uses GAAS day to day.
The package template stays unchanged; each project gets its own reviewed,
configured copy.

---

## Prerequisites

On your **local computer** (never on the GAAS login node):

* Python 3.10 or later (`python3 --version`);
* an OpenSSH client and a Git installation;
* the coding agent of your choice, running locally.

Onboarding also needs an authorized GAAS account and, for the supported
workflow, an approved shared Git repository that both your computer and GAAS
can access by approved means. No installation step is required: the software
runs from this folder with `python3 -m gaas_truth_tree <command>`.

### Set up key-based SSH access before SET-UP

Prepare a working OpenSSH connection to GAAS yourself, before starting the
agent-assisted setup. If you already have a working key-based alias (for
example `ssh gaas`), reuse it. Otherwise, follow [Section 2 of the manual
guide](user_guide.md#2-set-up-key-based-ssh-access), Steps 1–4, in your own
local terminal: select or generate a key, install only the public key using
an approved procedure, and configure an alias. Never overwrite an existing
key or share a private key, password or MFA code with the agent.

From the same local environment your agent will use (for example WSL rather
than a separate Windows SSH client), verify the alias yourself. Complete any
required VPN, key unlocking and trusted host-key checks personally. For an
existing trusted alias, a non-interactive check is:

```bash
ssh -o BatchMode=yes -o PreferredAuthentications=publickey -o StrictHostKeyChecking=yes gaas "id -un; hostname -f"
```

Substitute your actual alias. Confirm the returned account and hostname are
those approved for your GAAS connection. If it fails, resolve the connection
in your own terminal first; the Stage 1 software checkpoint independently
verifies fresh public-key authentication during onboarding.

The agent will ask for your working alias, confirmation of key-based access
and the expected GAAS identity, not access to your SSH directory. OpenSSH
itself may still need its normal authentication resources; an appropriately
scoped permission to run SSH is distinct from permission for the agent to
inspect those files. If execution is blocked, do not grant blanket directory
access or weaken your sandbox merely to complete setup.

#### Optional suggestion — native Windows only

Some native Windows coding-agent sandboxes use a different Windows account
from your ordinary PowerShell session. In that case, an SSH alias that works
for you may fail inside the agent's sandbox. If you encounter this problem,
or already know that your agent uses a separate Windows identity, you may
choose to add the following to your initial `SET-UP` message or send it
when the problem arises:

```text
SET-UP

My SSH alias works under my regular Windows account. If your Windows sandbox
cannot use that connection, explain the issue and suggest requesting scoped
approval to execute the affected SSH operation or validation checkpoint under
my normal researcher identity. Ask me whether I want to try this first.
Do not inspect or modify SSH authentication files, change ACLs, or disable
the sandbox globally.
```

This is an optional suggestion for **native Windows execution only**, not a
required setup step. It does not apply to agents running in WSL, Linux or
macOS. The ordinary `SET-UP` message remains sufficient when SSH works in
the agent's normal environment. Only use a supported, narrowly scoped
approval mechanism if you choose to try it and explicitly authorize the
operation; the suggestion itself is not execution approval. If that mechanism
is unavailable or you decline, the agent should pause rather than bypass
restrictions.

---

## Download only this package (without Git history)

From a terminal on your **local computer**, run:

```bash
npx degit QuangPham2404/HPCC-Agent-Set-Up-Package/gaas-set-up-package-v2/implementation gaas-setup-v2
cd gaas-setup-v2
```

This downloads only the package folder, not the entire repository, and
creates a plain directory **without a `.git/` folder**, so the downloaded
package is not tied to this repository's Git history. It does not initialize
Git in your research project either.

**Requirement:** `npx` needs Node.js and npm installed locally. If they are
not available, ask your local agent to help obtain just this folder using an
approved download method, without copying the repository's `.git/` metadata.

---

## One local tool, multiple research projects

Keep the downloaded package in any convenient **local** directory (for
example `~/Downloads/gaas-setup-v2/`), **separate from** your research
projects. It is a reusable **onboarding tool**, not a project template or the
place to store your research code.

**Native Windows permissions:** New Truth Tree directories inherit the
workspace's Windows access control lists (ACLs), rather than imposing a
creator-only ACL. Use a private local workspace whose inherited permissions
allow your researcher account and approved agent sandbox identity to access
the records, but not unrelated users. The dashboard also needs to list
`truth_trees/` and access the project lock. The package does not grant or
repair permissions automatically. If an older package created inaccessible
records, preserve them; use a fresh package for testing or ask an authorized
administrator to review narrowly scoped permissions. Linux, WSL and macOS
retain owner-only directory creation (mode 0700).

```text
Local computer
├── gaas-setup-v2/            # reusable tool, downloaded once
├── research-project-A/       # separate project, configured as needed
└── research-project-B/       # another project, same setup tool
```

**Reusable package invariant:** every file in the package remains unchanged
during onboarding, with one designated exception — the validation software
writes per-project onboarding records under `truth_trees/`, and only through
its own commands. You can inspect those records (they are plain JSON and
Markdown), but neither you nor the agent should edit them by hand. Never
store project-specific paths, credentials, Git remotes, logs, generated
files, or setup state anywhere else in the package. The agent adds approved
configuration to the **target project** or an explicitly approved user
configuration location instead.

You can run `SET-UP` again for another project without downloading the
package again; each project gets its own record under `truth_trees/`.

---

## Supported project scenarios

| Scenario | Supported? |
| --- | --- |
| **Track A** — new project, or existing local project without Git | Yes |
| **Track B** — existing Git project | Yes |
| Synchronization through an approved shared Git remote | Yes (the supported method) |
| **Track C** — project exists only on GAAS | Not in V2 (blocked; the older V1 package retains guidance) |
| Direct file transfer / `rsync`/`scp` synchronization, or private remotes GAAS cannot access by approved means | Not in V2 (blocked, to avoid credential workarounds) |
| Running the agent, an agent server, or VS Code Remote-SSH on the GAAS login node | Never |

If your project falls outside the supported scope, the agent will stop and
explain the blocker rather than improvise. Ask your cluster administrators
about an approved path.

---

## Starting `SET-UP` with a local coding agent

1. Download the package (above) and open its folder with your **local** AI
   agent — the same runtime that will later work on your research project.
2. Make sure the agent can read `AGENTS.md`.
3. Tell the agent:

   **`SET-UP`**

4. Answer the agent's questions. These are not a fixed questionnaire; the
   agent asks only what it needs, such as:
   * your working key-based OpenSSH alias (for example `ssh gaas`) and
     expected GAAS username and login hostname(s), not credentials;
   * where your project currently lives and whether it uses Git;
   * which files and folders belong to the project, and whether large
     datasets or results should stay only on GAAS;
   * your preferred agent or editor.
5. At the project stage, confirm the **local and GAAS project paths** and
   authorize the specific inspections or **additive** changes the agent
   needs. Confirmation is not blanket permission to commit, push, delete, or
   overwrite files.
6. Approve the proposed file manifest before anything is published, and
   review the personalized `gaas_agent_instructions.md` installed into your
   project.

During onboarding the agent works stage by stage (SSH → Git and project →
file review and synchronization → persistent instructions → finalization),
recording your decisions and invoking the validation software at each
checkpoint. You can follow along with:

```bash
python3 -m gaas_truth_tree status my-project
```

or keep a read-only visual dashboard of every project record open while the
agent works (`python3 -m gaas_truth_tree.dashboard`; see
[SOFTWARE_REFERENCE.md](SOFTWARE_REFERENCE.md)), or do the same setup
manually by following `user_guide.md`.

---

## Your participation and authorization

Some things always remain yours; the agent never takes them over:

* **Credentials:** passwords, MFA codes, host-key acceptance, SSH private
  keys, and Git-host logins. The agent never collects, stores, or automates
  them.
* **Approvals:** inspecting project locations, any additive change there,
  the published file list (every commit and push), GAAS working-copy
  updates, and replacing any existing file.
* **Manual verification:** the final smoke tests in `user_guide.md`
  Section 7, including a small scheduled PBS job.

The validation software enforces its own side: only its checkpoint results
can mark a stage as passed, and it refuses to finalize while any stage is
missing, failed, or stale.

---

## Configuration handoff and the Truth Tree

When all stages pass, the software reports **"Configuration complete; manual
verification pending."** The agent then summarizes what was configured, what
was reused, and what remains unverified, and directs you to the manual tests
in `user_guide.md` Section 7. Configuration completion is deliberately
distinguished from manual verification — a passing checkpoint suite does not
claim your PBS job, data exclusions, or agent location were tested by a human.

Everything the onboarding produced is recorded in the project's **Truth
Tree** at `truth_trees/TRUTH_TREE_<project-id>/` inside this package:
`timeline.json` (the stage stamps and history) plus linked decision reports,
recorded configuration, and validation evidence. Open `timeline.json` to find
the document paths, or view any project in the read-only dashboard
(`python3 -m gaas_truth_tree.dashboard`). The records stay available for
later review or for resuming an interrupted onboarding with the same project
ID.

If a later finalization recheck finds that something drifted (for example the
GAAS copy no longer matches), the affected checkpoint is flagged for
revalidation and the record shows exactly which subtests failed.

---

## After setup: ordinary research work

Complete **Section 7 — Test the Setup** in `user_guide.md` before relying on
the workflow. Then close this package's workspace and open **your local
research project** in your preferred editor or agent.

From that point on, the installed `gaas_agent_instructions.md` governs
day-to-day GAAS operations: SSH usage, shared-Git synchronization
(fast-forward only on GAAS), PBS job submission and monitoring, and the
cluster usage rules. **Ordinary research work does not require this package
or its validation commands.** Keep the unchanged package in its local folder
for onboarding another project, or for rerunning onboarding if the project's
connection, authorized paths, remote, or branch change significantly.

You should not normally need to run your coding agent directly on the GAAS
login node.

---

## Scope / proof of concept

This is an initial workflow to make agent-assisted GAAS usage easier and more
suitable for a shared HPC environment.

The instruction files and validation software provide a recommended workflow,
behavioral guidance, and deterministic setup verification; they are **not** a
security sandbox and do not technically enforce every cluster policy. More
advanced technical controls (such as agent sandboxing or centrally managed
onboarding) may be added separately in the future.
