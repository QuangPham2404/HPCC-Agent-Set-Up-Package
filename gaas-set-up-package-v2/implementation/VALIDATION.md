# Validation contract

Run commands from this setup package folder (the folder containing
`gaas_truth_tree/`). Use the local Python, OpenSSH and Git clients and an
authorized GAAS account and repository. The remote probes expect a POSIX
shell, `hostname -f`, Git and GNU `stat` on GAAS. Run from the local runtime
the agent will use.

Record each JSON example as a separate file with real, approved values.
Placeholders in these examples are illustrative. Keep secrets out of every
record. The CLI accepts the files with the following commands.

```sh
python3 -m gaas_truth_tree init my-project --track B
python3 -m gaas_truth_tree record my-project 1 configuration ssh.json
python3 -m gaas_truth_tree checkpoint my-project 1
python3 -m gaas_truth_tree record my-project 2-3 configuration project.json
python3 -m gaas_truth_tree checkpoint my-project 2-3
python3 -m gaas_truth_tree record my-project 4 manifest manifest.json
python3 -m gaas_truth_tree preflight my-project
# Review the files and obtain researcher authorization before publishing.
# Deploy the approved revision through the normal shared Git workflow.
python3 -m gaas_truth_tree record my-project 4 configuration sync.json
python3 -m gaas_truth_tree checkpoint my-project 4
python3 -m gaas_truth_tree record my-project 5 configuration instructions.json
python3 -m gaas_truth_tree checkpoint my-project 5
python3 -m gaas_truth_tree finalize my-project
python3 -m gaas_truth_tree --json status my-project
```

Stop and resolve a nonzero checkpoint or preflight outcome before relying on
the result. Stage 0 remains optional exploration. Track A can use an
authorized harmless baseline commit. Track B can reuse an existing approved
baseline.

## Stage 1 input and outcomes

`ssh.json` uses an existing approved OpenSSH alias and researcher- or
site-confirmed hostname values. The client's configured trust must already be
in place. The probe restricts authentication to public key, disables session
sharing and forwarding, and uses strict host-key checking. It reads OpenSSH's
authentication confirmation in memory and stores only the outcome. Hostname
matching is case-insensitive. [OpenSSH client configuration](https://man.openbsd.org/ssh_config)

```json
{
  "alias": "approved-gaas",
  "username": "researcher",
  "hosts": ["login1.gaas.example", "login2.gaas.example"]
}
```

| ID | Observable outcome |
| --- | --- |
| SSH-01 | A new noninteractive client session confirms public-key authentication. |
| SSH-02 | The remote effective login name and hostname match the approved values. |
| SSH-03 | The lightweight remote shell command returns a complete sentinel response with exit 0. |

Later GAAS probes recheck the approved account and hostname before entering the
project directory. Authentication or host-trust failure needs user correction.
The validators never request passwords or MFA input.

## Stage 2–3 input and outcomes

```json
{
  "local_root": "/home/researcher/work/my-project",
  "gaas_root": "/home/researcher/code/my-project",
  "remote_name": "origin",
  "remote_url": "https://git.example/team/my-project.git",
  "branch_ref": "refs/heads/main",
  "baseline_revision": "0123456789abcdef0123456789abcdef01234567",
  "pbs_account": "approved-account",
  "pbs_queue": null,
  "gaas_paths": [
    {"path": "/scratch/researcher/datasets", "access": "read-only"}
  ]
}
```

Use canonical absolute roots and a full branch ref. The baseline and target
must be full 40- or 64-character lowercase commit IDs. Supply an empty
`gaas_paths` list if there are no additional scopes. The GAAS project root
is the authorized project directory confirmed with the researcher (for a
cloned project, the confirmed clone directory) and the initial read-write
scope. Use explicit `null` for an account or queue that the researcher
confirms is inapplicable. The scope and scheduler values are recorded
expectations. These checks do not contact PBS or test scheduler
entitlements.

Workload PBS execution directories and job-script locations are not
onboarding fields: the agent determines them during ordinary research based
on the actual workload. Record known ones, if useful, as optional context in
Stage 2–3 decision reports, which never invalidate checkpoints. All
computational workloads still run through PBS under the installed policy,
within the authorized GAAS path scopes.

The Git probes support credential-free HTTPS URLs and SSH URLs including
SCP-style Git syntax. Fetch URLs in each runtime and the local push URL must
identify the approved repository. The repository path is case-sensitive and
the hostname is case-insensitive. Standard-port SSH and HTTPS URLs can match
when their repository paths match after stripping a trailing slash and
`.git` suffix. Nonstandard ports remain transport-specific. Git's existing
approved credential setup is used in noninteractive mode. The validator
does not fetch, push or probe write privileges. [Git ls-remote reference](https://git-scm.com/docs/git-ls-remote)

| ID | Observable outcome |
| --- | --- |
| GIT-01 | The approved local directory is the canonical root of a working tree. |
| GIT-02 | The approved GAAS directory is the canonical root of a working tree on the checked host and account. |
| GIT-03 | Both effective fetch URLs and the local push URL match the approved shared repository. Each checked direction must resolve to one URL. |
| GIT-04 | The configured remote advertises the required branch when queried separately from both runtimes. |
| GIT-05 | Both copies contain the baseline and advertised tip as commits. The advertised tips agree and the baseline is an ancestor of that tip in both copies. |

## Stage 4 input and outcomes

`manifest.json` records the researcher's approved scope. Keep the
researcher's actual decision in the corresponding human report. The
manifest submission does not authenticate the approval.

```json
{
  "include": ["scripts/run.pbs", "src/main.py"],
  "exclude": ["datasets/", "outputs/", "private-notes.txt"]
}
```

Use 1–128 explicit include files and at most 128 exclusion entries. An
exclusion ending in `/` matches that directory and its descendants. Other
exclusions match exact paths. Exclusions are matched case-insensitively to
avoid different policies across runtimes. Include paths use exact Git
spelling. Use portable slash-separated ASCII names, such as letters, digits,
spaces, dots, underscores and hyphens. Traversal, glob patterns, symlink
components in included paths and case-ambiguous includes are rejected.
Unchanged baseline files can remain outside the include list if they do not
match an exclusion. No deletion or rename outside the include list is
permitted by this contract.

Run `preflight` after recording the approved manifest, **staging the
approved files**, and before the authorized commit and push — it inspects
the Git index, so each included file must already be fully staged (an
intent-to-add entry alone is rejected; a published `.gitignore` must be an
included file itself). It checks the local branch and remote identities,
stage-zero index entries (including rejection of unmerged or
intent-to-add-only included entries), tracked exclusions and paths affected
by staging or commits since the baseline. It returns a standalone diagnostic
and leaves checkpoint stamps and history unchanged. Review the actual staged
paths and obtain researcher authorization before publication, rerun it
after the authorized commit to recheck the scope before pushing, and again
whenever the reviewed publication state changes — even if preflight passes.

```json
{
  "target_revision": "123456789abcdef0123456789abcdef012345678"
}
```

This `sync.json` describes the intended deployed commit. The local checkout
must have enough complete Git history for the scope audit. Scope considers
the net diff, paths modified by commits selected between baseline and target,
and the current local staged diff. A disallowed file that was committed and
later deleted still fails. Git working data outside the requested scope can
remain dirty when it is unstaged and unchanged in the publication history.
[Git log reference](https://git-scm.com/docs/git-log)

Included content is compared as raw Git blob bytes. Both copies must match
the approved commit's blobs, including whitespace and line endings. A
checkout transform that changes file bytes, an LFS-expanded file or a
submodule is outside this initial contract. The total included bytes per
copy are capped at 32 MiB for lightweight probes. No remote file contents
are transferred. [Git hash-object reference](https://git-scm.com/docs/git-hash-object)

| ID | Observable outcome |
| --- | --- |
| SYNC-01 | Each included file is present as a regular file in both copies. |
| SYNC-02 | Each listed include is a tracked regular Git blob in the target tree. |
| SYNC-03 | Target and publication changes satisfy the approved scope, with no tracked exclusions, case collisions against includes or unapproved paths in introduced commits or the local staged diff. |
| SYNC-04 | Both copies have the configured branch checked out at the target commit. Separate live queries agree that the approved remote advertises that commit. |
| SYNC-05 | The included file bytes in each working copy hash to the corresponding Git blob ID in the target. |

## Stage 5 input and outcomes

```json
{
  "installed_file": "/home/researcher/work/my-project/gaas_agent_instructions.md",
  "discovery": {"mode": "manual"}
}
```

The approved instruction file must be named `gaas_agent_instructions.md` and
live under the local project root. Use a single top-level fenced
`gaas-config` JSON block with these keys.

| Fields | Values |
| --- | --- |
| `runtime` | Python's local `sys.platform`, for example `linux` in WSL |
| `ssh_alias`, `gaas_username`, `gaas_hosts` | Stage 1 values, with hosts lowercased, deduplicated and sorted |
| `local_root`, `gaas_root`, `gaas_paths`, `remote_name`, `remote_url`, `branch_ref`, `pbs_account`, `pbs_queue` | Exact Stage 2–3 values, using the normalized local path representation |
| `sync_method` | `shared-git` |
| `target_revision` | Stage 4 target revision |

The linter neither requires nor matches workload PBS paths. `pbs_execution_dir`
and `pbs_job_script` may appear only as optional context keys: when present
they must be a string or `null` without recognized placeholders, and their
absence or modification never affects the outcome. Put broader workload
context in the file's prose or decision reports.

Open the fence with three backticks followed by `gaas-config`. Put strict JSON
on the next lines and close it with three backticks on their own line.
Copy `POLICY` verbatim from the [bundled linter](gaas_truth_tree/validators/instructions.py).
Place it between the exact `<!-- GAAS POLICY BEGIN -->` and
`<!-- GAAS POLICY END -->` markers, each on its own line.

For manual discovery, include the exact standalone marker
`<!-- GAAS DISCOVERY: MANUAL READ BEFORE GAAS WORK -->`. Alternatively set
`"discovery":{"mode":"reference","file":"/absolute/project/AGENTS.md"}` and
put one standalone `[GAAS instructions](gaas_agent_instructions.md)` link
outside code fences in that approved file. The URL-encoded link destination
is relative to the reference file. Both files are UTF-8, regular project-local
files without symlink components. Static checks cover the declared discovery
reference and canonical policy block. Fresh-session loading and contextual
consistency require review.

| ID | Observable outcome |
| --- | --- |
| INST-01 | The approved project-local instructions are a readable, regular UTF-8 file. |
| INST-02 | The structured block has the required fields and types, with no recognized placeholders. |
| INST-03 | The fields equal the relevant checkpoint inputs and observed Python platform. |
| INST-04 | The canonical GAAS policy block is present once and unchanged. |
| INST-05 | The manual-read marker is present once, or the approved discovery file has the exact project-local link. |

## Stage 6 input and outcomes

No additional configuration is required. The service refuses to start live
rechecks if an earlier mandatory stage is missing, failed, skipped or stale.
It verifies the linked evidence through the Truth Tree loader.

| ID | Observable outcome |
| --- | --- |
| FINAL-01 | Stages 1, 2–3, 4 and 5 currently pass and their linked artifacts pass integrity checks. |
| FINAL-02 | The SSH suite still passes. |
| FINAL-03 | The Git and synchronization suites still pass using current inputs and observations. |
| FINAL-04 | Installed configuration, policy and discovery still pass. |

Final PASS sets configuration complete and manual verification pending. The
validator does not submit jobs. A failed or unsuccessful recheck (FAIL,
ERROR or BLOCKED on FINAL-02, FINAL-03 or FINAL-04) marks the rechecked
checkpoint `REVALIDATE`, stales attempted dependent checkpoints and reports
the earliest affected checkpoint as the next checkpoint; rerun that
checkpoint and its stale dependents before finalizing again. The failed
finalization attempt and its underlying failing subtest diagnostics remain
in the history and linked evidence. A recheck that could not run only fails
finalization. Run finalization again, after recovery, to check current
external state.

## Reproduce the development verification

The `tests/` directory holds the development regression suite; it is not
needed for onboarding. Run it from this package folder:

```sh
python3 -m unittest discover -s tests -v
```

The suite exercises actual Git against a disposable bare repository and two
working copies. It substitutes a controlled POSIX shell for the GAAS SSH
connection and injects OpenSSH client responses for authentication cases.
The production CLI and registry run in the workflow integration test, with
transport substitutions scoped to the test process. Real GAAS, network Git,
PBS and native Windows or macOS were outside this execution. To verify a real
environment, use an authorized small project, follow the commands above, and
inspect the linked validation artifacts in the project's `timeline.json`.
