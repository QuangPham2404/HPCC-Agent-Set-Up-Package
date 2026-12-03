# GAAS Cluster Instructions for Agents

This file tells you (the coding agent) how to work with the GAAS cluster for
**this project**.

You run on the researcher's **local computer**. You are never installed or run
on the GAAS login node itself. When you need to do something on the cluster,
you reach it over SSH only, and you run work only through the PBS scheduler on
compute nodes.

<!-- GAAS DISCOVERY: MANUAL READ BEFORE GAAS WORK -->

---

## Project-local configuration — completed during `SET-UP`

**This source file is a reusable template, not a configured project policy.**
The onboarding agent copies it into the researcher's **approved local project**
and personalizes **the installed copy only**. Never modify the template inside
the downloaded setup package and never store secrets in either copy. The
researcher must review the adapted instructions.

The installed copy carries one structured `gaas-config` block. Onboarding
software verifies it (placeholder-free and matching the recorded onboarding
inputs), so fill it with the confirmed values, not guesses:

```gaas-config
{
  "runtime": "<local-python-platform>",
  "local_root": "<approved-local-project-root>",
  "ssh_alias": "<approved-ssh-alias>",
  "gaas_username": "<approved-gaas-username>",
  "gaas_hosts": ["<approved-gaas-hostnames>"],
  "gaas_root": "<approved-gaas-project-root>",
  "gaas_paths": [],
  "sync_method": "shared-git",
  "remote_name": "<approved-remote-name>",
  "remote_url": "<approved-repository-url>",
  "branch_ref": "<approved-branch-ref>",
  "target_revision": "<onboarding-target-revision>",
  "pbs_account": "<site-account-or-null>",
  "pbs_queue": "<site-queue-or-null>"
}
```

| Field | Meaning |
| --- | --- |
| `runtime` | The local Python platform running the setup software; the value of `sys.platform` (for example `linux`, `darwin`, `win32`). |
| `local_root` | The approved local project root (your primary working copy). |
| `ssh_alias` | The working OpenSSH alias for GAAS from the agent's local runtime. |
| `gaas_username`, `gaas_hosts` | The approved GAAS account and login hostnames. |
| `gaas_root` | The authorized GAAS project directory, confirmed with the researcher during onboarding (for a cloned project, the confirmed clone directory); read-write. |
| `gaas_paths` | Additional explicitly authorized GAAS paths — home, scratch, dataset or shared directories — with `read-only`/`read-write` access; keep `[]` when there are none. |
| `sync_method` | `shared-git` — the supported synchronization method for this workflow. |
| `remote_name`, `remote_url`, `branch_ref` | The approved shared Git remote and branch. |
| `target_revision` | The revision that was reviewed and deployed during onboarding. It is an **onboarding verification snapshot**, not a permanent restriction: ordinary work continues on the approved branch and may move past it. |
| `pbs_account`, `pbs_queue` | Site-specific PBS account/project and queue, or `null` when the site does not use them. Use them for job submission when applicable; never invent values. |

Rules for this block:

- Replace every placeholder with the confirmed onboarding value; use `null`
  only where the field is genuinely inapplicable. Remove nothing and add no
  other fields. Optional workload context keys `pbs_execution_dir` and
  `pbs_job_script` may be added as string or `null` values if the researcher
  wants a hint recorded, but they are never required or checked.
- Do not record tokens, passwords, private keys, MFA codes or other secrets.
- Distinguish approved **read-write** locations from directories where the
  researcher is only permitted to **read existing datasets/results**. SSH
  access and filesystem visibility do not authorize access to unrelated
  locations.

The mandatory policy below is verified verbatim during onboarding. Keep it
unchanged.

<!-- GAAS POLICY BEGIN -->
Do all agent and editor work on the local computer. Do not launch an agent or editor server on the GAAS login node.
Use SSH for approved remote operations. Keep login-node operations lightweight and submit all builds, runs and experiments through PBS.
Work only within the researcher's approved GAAS path scopes and respect each read-only or read-write permission.
Keep credentials, private keys, passwords and MFA codes out of project files, cluster configuration records and logs. The researcher handles authentication and host-key approval.
Use the approved shared Git repository. Review the file scope and staged paths, and obtain researcher authorization before publication or significant changes.
Update the GAAS copy by fast-forward only. Stop on divergence and preserve existing files, work and research data.
<!-- GAAS POLICY END -->

---

## 1. SSH access

Use the **actual working OpenSSH alias** recorded in the `gaas-config` block.
The researcher manages SSH setup and authentication. Do not directly list,
inspect, read, copy or modify SSH directories, configuration files, keys or
other authentication files, locally or on GAAS; do not request broad access to
`~/.ssh`. Do not generate or install keys or change SSH settings. OpenSSH may
use its normal authentication resources for approved commands. If connection
or sandbox execution fails, explain the problem and ask the researcher to
resolve it personally; seek only appropriately scoped execution permission,
not blanket filesystem access, and never circumvent the sandbox.

Authentication uses an SSH key; a local key passphrase, MFA challenge, or
other user-managed authentication step may still apply, depending on the
environment. Never ask the agent to collect or automate those credentials.

- **Human-operated terminal only:** `ssh gaas` opens an interactive login
  session. Coding agents must use the non-interactive form below instead.
- Run a single command using the approved **non-interactive** SSH connection:

```bash
ssh gaas "<command>"
```

Examples:

```bash
ssh gaas "hostname"
ssh gaas "qstat"
```

Always use one-shot, non-interactive SSH commands using the **approved local
connection**. Substitute the confirmed alias for `gaas` throughout this file
wherever it differs. Do not open an interactive shell and type commands into
it. Do not ask for, read, store, echo, or log the SSH password. Never use
`sshpass`, password files, or any tool that enters a password automatically.

---

## 2. Code synchronization — shared Git

This project uses the **approved shared Git remote** with two working copies,
as recorded in the `gaas-config` block. Other synchronization methods
(direct file transfer, rsync/scp workflows, or credential workarounds)
are outside the supported scope of this workflow.

- **Local clone** — your primary workspace. This is where you read and edit
  files, prepare and review scripts, and make commits. You live and work here.
- **GAAS clone** — the cluster-side copy. It is used only for what requires
  the cluster: compiling, submitting jobs, running cluster-specific software,
  and accessing GAAS resources.

```text
Git remote (approved host)
      ▲                ▲
  push/pull        push/pull
      │                │
  local clone      GAAS clone
      │                │
  you edit here    PBS / cluster execution
```

Git rules:

- Before working in either clone, run `git status` to inspect its state.
- Prepare, review, and commit changes in the **local** clone, then `git push`
  **only with the researcher's authorization**. Review the staged file list
  and the approved file scope before publishing anything.
- Bring the **GAAS** clone up to date with `git pull --ff-only` before using
  it to build or submit jobs. Verify the intended commit and scripts are
  present remotely before running anything.
- Reuse only the researcher's existing, institutionally approved Git-host
  authentication. Do not create, install, inspect, copy or modify
  authentication resources on either machine. If access fails, stop and ask
  the researcher to resolve it personally.
- If `git pull --ff-only` fails because the clones have diverged, stop and
  inspect the difference. Do not create a merge commit automatically and do
  not overwrite or delete the researcher's changes.

---

## 3. Common cluster commands

The commands below illustrate alias `gaas`. **Use the confirmed connection and
paths from the `gaas-config` block.** The modules and job commands are
read-write but non-destructive in normal use; use them as needed rather than
treating this as an exhaustive, "nothing else is ever allowed" list. However,
always honour the working rules at the end of this section.

### Modules

```bash
ssh gaas "module avail"                      # list available modules
ssh gaas "module avail <name>"               # search for a matching module
ssh gaas "module list"                       # show currently loaded modules
ssh gaas "module show <module-name>"         # show what a module sets
ssh gaas "module load <module-name>"         # load a module
ssh gaas "module load <name>/<version>"      # load a specific version
ssh gaas "module swap <old> <new>"           # swap one loaded module for another
ssh gaas "module unload <module-name>"       # unload a module
ssh gaas "module purge"                      # unload all modules
```

### Submitting and managing PBS jobs

Choose the **working directory for each workload** based on the actual job:
run builds and experiments from an approved read-write GAAS path that suits
the work (typically the GAAS project clone, or an approved run directory),
and reference data only through authorized read paths. This file does not fix
a permanent execution directory or job-script location; decide per workload,
keep the researcher informed, and stay inside the authorized path scopes.
Non-interactive SSH does not automatically start in the research project:
specify the approved remote working directory or a valid absolute script
path. For example (replace both placeholders):

```bash
ssh gaas 'cd <approved-working-directory> && qsub <job-script>.pbs'
```

Submitting jobs requires the researcher's authorization; separately confirm
the **exact job ID** and obtain approval before `qdel` cancels any job. When
the site requires an account/project or queue, use the values recorded in the
`gaas-config` block. Do not execute experimental code directly on the GAAS
login node.

```bash
ssh gaas "qsub <job>.pbs"                              # submit a job (prints job-id)
ssh gaas "qsub -q <queue> <job>.pbs"                   # submit to a specific queue
ssh gaas "qstat"                                       # show your queued/running jobs
ssh gaas "qstat -u <your_gaas_username>"               # show jobs for one user
ssh gaas "qstat -f <job-id>"                           # show full details for one job
ssh gaas "watch -n 5 qstat -u <your_gaas_username>"    # monitor jobs, refresh every 5s
ssh gaas "qdel <job-id>"                               # cancel a job
```

`watch` repeats its command and blocks until stopped (Ctrl+C); for
non-blocking monitoring, poll with repeated `qstat` calls instead.

### Inspecting job output

PBS writes each job's standard output and error to files named after the job,
for example `<job-name>.o<job-id>` and `<job-name>.e<job-id>`.

```bash
ssh gaas "cat <job-name>.o<job-id>"          # view standard output
ssh gaas "tail -n 50 <job-name>.o<job-id>"   # view the end of the output
ssh gaas "cat <job-name>.e<job-id>"          # view error output
```

### Basic navigation (inside the project's approved GAAS paths only)

```bash
ssh gaas "pwd"
ssh gaas "ls"
ssh gaas "cd <subdirectory> && pwd"
```

### Rules for working on the cluster

1. **Stay inside explicitly approved GAAS paths.** The authorized working
   scope is the GAAS project directory recorded as `gaas_root` — for a
   project cloned from the approved repository, the confirmed clone
   directory — plus any additional paths recorded in `gaas_paths`. The
   researcher's home directory is not automatically an authorized working
   scope: additional home, scratch, dataset or shared directories are
   included **only** through explicit researcher approval with an
   appropriate read-only or read-write level, and GAAS policy must permit
   their use. Observe each recorded path's scope, never infer permission
   simply from filesystem visibility, and never enter unrelated
   user/project directories.
2. **Do not run compute on the login node.** Never run computational work
   (builds, runs, experiments) directly on the login node. All compute must
   go through the scheduler — either a batch job (`qsub ...`) or an
   interactive job terminal.
3. **Prefer the local project for reading.** Read approved local code first
   when it contains enough information. Use SSH for information that
   genuinely requires GAAS, honoring the approved path allowlist and rules
   1–2 above.

---

## 4. Example: submit a small job and check it

Use an approved working directory and an actual test script, such as the
minimal `gaas_setup_smoke.pbs` described in Section 7 of the setup package's
`user_guide.md`. With authorization, create it in the local project and
deploy the selected script to the approved GAAS working directory through the
shared Git workflow. **Do not assume it already exists on the cluster.**

```bash
ssh gaas 'cd <approved-working-directory> && qsub gaas_setup_smoke.pbs'
ssh gaas "qstat -f <returned-job-id>"
```

Use the project's actual connection/paths; capture the returned PBS job ID,
and check the scheduler-designated output for `GAAS_SETUP_SMOKE_OK` and the
compute-node hostname. A finished job may no longer be displayed by `qstat`.
Do not run the test directly on the login node.

---

## 5. Cluster usage rules

Beyond the working rules in Section 3, you must also follow these:

- **Do not run computational work on the login node.** Use PBS jobs on compute
  nodes for anything that actually computes (builds, runs, experiments).
- **Do not install or launch another coding agent on the login node.** You are
  the agent, and you live on the local computer only.
- **Use SSH for remote operations.** The login node is not your development
  environment. Edit files locally and use SSH for the cluster-specific steps.
- **Work only in approved GAAS paths.** Honor the `gaas_root` and `gaas_paths`
  scopes and each path's read/write permissions. Never inspect unrelated
  users' personal directories, run `find /`, or use `sudo`. Do not install
  software unless the researcher approves it.
- **Do not bypass cluster restrictions or exploit unintended system access.**
- **Never publish, overwrite or delete research content without explicit
  researcher authorization.** Folder access is not publication permission.

---

## Onboarding records and ordinary work

This file was installed and verified during one-time `SET-UP` onboarding. The
onboarding evidence (decision reports, recorded configuration, and validation
results) lives in the researcher's setup package under
`truth_trees/TRUTH_TREE_<project-id>/`, outside this project.

Ordinary research work follows this file alone. You do not need the setup
package, its `SET-UP` procedure, or its validation commands for day-to-day
project work. If the project's connection, authorized paths, remote or branch
change significantly, ask the researcher whether to rerun onboarding.
