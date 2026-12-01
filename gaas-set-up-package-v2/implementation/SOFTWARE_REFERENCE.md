# GAAS Setup Software Reference

The GAAS setup package provides a local, harness-independent Truth Tree and
validation CLI. It uses Python 3.10 or later with the standard library.
Live validators also need OpenSSH and Git. Development verification ran on
Linux with Python 3.12.3 and Git 2.43.0. See the
[validation contract](VALIDATION.md) for real checkpoint inputs and outcomes.

This document is the complete reference for the software: commands, records,
statuses, and storage. `AGENTS.md` describes how onboarding uses it;
`user_guide.md` describes the manual procedures around it.

## Running the software

Run `python3 -m gaas_truth_tree` from **this package folder** (the folder
containing `gaas_truth_tree/`) with your local interpreter. On Linux or
macOS you may prefer a virtual environment: create it with
`python3 -m venv .venv` and substitute `.venv/bin/python` for `python3`.
On Windows, create it with `py -3 -m venv .venv` and use
`.\.venv\Scripts\python.exe`.

```sh
python3 -m gaas_truth_tree --help
python3 -m gaas_truth_tree init demo --track A
python3 -m gaas_truth_tree init second-project --track B
printf '# Exploration\nLocal terminal; existing project.\n' | python3 -m gaas_truth_tree record demo 0 agent_decisions -
python3 -m gaas_truth_tree checkpoint demo 1
python3 -m gaas_truth_tree finalize demo
python3 -m gaas_truth_tree --json status demo
python3 -m gaas_truth_tree status second-project
```

This example leaves out live checkpoint inputs so it can run offline.
Checkpoint 1 and finalization each exit with `BLOCKED` (3) and record the
reason. The first project displays Stage 0 as `RECORDED` and
`configuration_complete` as false. The second project stays empty.

Every command requires an explicit project ID of 1–63 lowercase ASCII letters,
digits or hyphens, beginning with a letter or digit. Repeating `init` with the
same project and track reopens the existing state. Use `--json` before the
command for machine-readable output. Argument syntax errors use the standard
usage message on stderr.

| Command | Arguments |
| --- | --- |
| `init` | `PROJECT --track {A,B}` |
| `status` | `PROJECT` |
| `record` | `PROJECT STAGE KIND FILE`, with `-` for stdin |
| `checkpoint` | `PROJECT {1,2-3,4,5}` |
| `finalize` | `PROJECT`, runs Stage 6 |
| `preflight` | `PROJECT`, checks local publication scope without updating the timeline |

| Exit | Meaning |
| --- | --- |
| 0 | Successful operation or checkpoint PASS |
| 1 | Checkpoint FAIL |
| 2 | Usage error, invalid input or unknown project |
| 3 | Checkpoint BLOCKED |
| 4 | Checkpoint NOT_RUN |
| 5 | Checkpoint ERROR, invalid stored state, busy project or filesystem error |

## Records, history and certification

Runtime data lives under `truth_trees/TRUTH_TREE_<id>/` inside this package
directory. This is the only writable location in the package, and only the
software's own commands write there. Read `timeline.json`, find a stage's
`documents` or a history entry's `path`, and open that path relative to the
project tree root. Stage order is 0, 1, 2–3, 4, 5, 6. Each history entry
represents one committed record or checkpoint attempt. `latest_attempt` is
its one-based position in the history, including when the result has become
stale or requires revalidation.

| Record kind | Input and provenance |
| --- | --- |
| `agent_decisions` | Nonempty UTF-8 Markdown, agent-reported |
| `human_decisions` | Nonempty UTF-8 Markdown, researcher decision as reported |
| `configuration` | Nonempty UTF-8 JSON object, supplied |
| `manifest` | Nonempty UTF-8 JSON object, supplied at Stage 4 |
| `validation_results` | Created by the software for checkpoint attempts |

Keep credentials and other secrets out of all documents and test diagnostics.
Use concise reports. The CLI checks JSON shape on ingestion, and the
validators enforce the [stage-specific fields and scope](VALIDATION.md).
Checkpoints 1–5 require stage configuration, with an additional manifest at
Stage 4. Stage 0 can record discovery without gating Stage 1. Reports
provide context. Put validation-relevant values and approved scope in
structured inputs.

Each checkpoint requires current PASS stamps for all preceding checkpoints.
Software selects the proposed test IDs and derives status with precedence
`ERROR`, `FAIL`, `BLOCKED`, `NOT_RUN`, `PASS`. Missing test results are
`NOT_RUN`. A successful Stage 6 requires all four finalization subtests and
sets configuration complete with manual verification pending. The production
CLI uses the bundled validators and accepts no caller-supplied results.
Controlled tests can supply outcomes through an internal dispatch path or
exercise the bundled validators against disposable repositories.

New structured input content stales that stage and subsequent attempted
checkpoints. Every committed upstream retry stales later attempts, even when
the retry passes. Identical consecutive submissions for a stage and kind are
idempotent. Validators receive supplied structured inputs for their stage and
earlier stages, including Stage 0. This keeps input visibility aligned with
invalidation.

An unsuccessful finalization recheck marks each affected checkpoint
`REVALIDATE` and stales attempted dependent checkpoints. The Truth Tree
reports the earliest affected checkpoint as the next checkpoint, and the
failed finalization attempt keeps the underlying failing subtest
diagnostics in its linked evidence. Rerun the affected checkpoint, then the
stale dependents, then finalization. A recheck that merely could not run
fails finalization without invalidating the prior PASS.

## Persistence and independent verification

Project operations acquire a nonblocking OS lock. Documents are versioned,
hashed and written before publishing the timeline via atomic replacement.
A pre-publication interruption leaves the last committed timeline readable.
A temporary file or unreferenced artifact can remain after an interruption.
A matching unreferenced artifact can be reused on retry. The loader validates
the stored projection and all referenced files, including prior attempts.
A missing or altered artifact produces an integrity error. These checks assume
local storage and cooperating software users. Same-user filesystem access can
alter both records and their integrity metadata. Native Windows and macOS
behavior and crash durability on network filesystems remain unverified.
History and reference verification are linear in the number and size of
committed artifacts.

## Optional dashboard

A read-only, localhost web dashboard can visually inspect Truth Tree projects
while onboarding runs. Start it from this package folder:

```sh
python3 -m gaas_truth_tree.dashboard
```

The server binds to 127.0.0.1 only, prints its URL (by default
`http://127.0.0.1:8765/`) and opens the browser. Use `--port PORT` to
choose another port and `--no-open` to skip opening a browser. Press Ctrl+C
to stop.

The page lists every project under `truth_trees/`, shows the overall
configuration status, stage progression and the next checkpoint, per-subtest
results and diagnostics, and the full attempt history including failures,
retries, staleness and revalidation events. Linked decision reports,
configuration and validation evidence open in a side viewer. The view
refreshes automatically every few seconds (with a manual refresh and toggle),
so it can stay open during an active onboarding session.

The dashboard is optional and independent of onboarding: it only reads
records through the same locking, integrity-checked storage interface as the
CLI, never writes project data, and offers no checkpoint controls. A project
record being written concurrently appears as temporarily busy and is retried
automatically; missing or invalid records are reported per project.

## Development tests

The `tests/` directory contains the development regression suite; it is not
needed for onboarding. Run it from this package directory:

```sh
python3 -m unittest discover -s tests -v
```

Tests use temporary project trees and cover the real CLI as well as the full
workflow with simulated SSH and disposable Git repositories. For manual
verification, run the example commands and compare `demo` with
`second-project` in `status`. Find the report path in Stage 0, open it within
the reported project root, and inspect the checkpoint and finalization events
in `timeline.json`. Run the example checkpoint a second time to see both
attempts retained. Repository ignore rules exclude the generated trees,
virtual environment and Python cache.
