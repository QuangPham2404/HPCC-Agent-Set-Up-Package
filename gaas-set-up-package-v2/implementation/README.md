# GAAS Truth Tree

Step 1 provides a local, harness-independent project timeline and document
index. It runs on Python 3.10 or later using the standard library. Development
verification ran on Linux with Python 3.12.3.

## Run from the implementation directory

Use `python3 -m gaas_truth_tree` with your local interpreter. To use the
development environment on Linux or macOS, create it with
`python3 -m venv .venv` and substitute `.venv/bin/python` for `python3`.
On Windows, create it with `py -3 -m venv .venv` and use
`.\.venv\Scripts\python.exe`.

```sh
python3 -m gaas_truth_tree --help
python3 -m gaas_truth_tree init demo --track A
python3 -m gaas_truth_tree init second-project --track B
printf '# Exploration\nLocal terminal; existing project.\n' | python3 -m gaas_truth_tree record demo 0 agent_decisions -
printf '{"alias":"example-gaas"}\n' | python3 -m gaas_truth_tree record demo 1 configuration -
python3 -m gaas_truth_tree checkpoint demo 1
python3 -m gaas_truth_tree finalize demo
python3 -m gaas_truth_tree --json status demo
python3 -m gaas_truth_tree status second-project
```

The example checkpoint exits with `NOT_RUN` (4) and finalization exits with
`BLOCKED` (3). Each invocation records its outcome and required subtest
diagnostics. The first project displays Stage 0 as `RECORDED` and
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

| Exit | Meaning |
| --- | --- |
| 0 | Successful operation or checkpoint PASS |
| 1 | Checkpoint FAIL |
| 2 | Usage error, invalid input or unknown project |
| 3 | Checkpoint BLOCKED |
| 4 | Checkpoint NOT_RUN |
| 5 | Checkpoint ERROR, invalid stored state, busy project or filesystem error |

## Records, history and certification

Runtime data lives under `truth_trees/TRUTH_TREE_<id>/` inside the implementation
directory. Read `timeline.json`, find a stage's `documents` or a history
entry's `path`, and open that path relative to the project tree root. Stage
order is 0, 1, 2–3, 4, 5, 6. Each history entry represents one committed record
or checkpoint attempt. `latest_attempt` is its one-based position in the
history, including when the result has become stale.

| Record kind | Input and provenance |
| --- | --- |
| `agent_decisions` | Nonempty UTF-8 Markdown, agent-reported |
| `human_decisions` | Nonempty UTF-8 Markdown, researcher decision as reported |
| `configuration` | Nonempty UTF-8 JSON object, supplied |
| `manifest` | Nonempty UTF-8 JSON object, supplied at Stage 4 |
| `validation_results` | Created by the software for checkpoint attempts |

Keep credentials and other secrets out of all documents and test diagnostics.
Use concise reports. Configuration and manifest fields receive basic JSON shape
checks in Step 1. Their domain rules are deferred to Step 2. Checkpoints 1–5
require stage configuration, with an additional manifest at Stage 4. Stage 0
can record discovery without gating Stage 1. Reports provide context. Put
validation-relevant values and approved scope in structured inputs.

Each checkpoint requires current PASS stamps for all preceding checkpoints.
Software selects the proposed test IDs and derives status with precedence
`ERROR`, `FAIL`, `BLOCKED`, `NOT_RUN`, `PASS`. Missing test results are
`NOT_RUN`. A successful Stage 6 requires all four finalization subtests and
sets configuration complete with manual verification pending. Step 1 ships an
empty validator registry, so real invocations fail closed. The CLI accepts no
caller-supplied validation results. Controlled fixtures call the internal
dispatch path in the tests.

New structured input content stales that stage and subsequent attempted
checkpoints. Every committed upstream retry stales later attempts, even when the
retry passes. Identical consecutive submissions for a stage and kind are
idempotent. Validators receive supplied structured inputs for their stage and
earlier stages, including Stage 0. This keeps input visibility aligned with
invalidation.

## Persistence and independent verification

Project operations acquire a nonblocking OS lock. Documents are versioned,
hashed and written before publishing the timeline via atomic replacement. A
pre-publication interruption leaves the last committed timeline readable.
A temporary file or unreferenced artifact can remain after an interruption.
A matching unreferenced artifact can be reused on retry. The loader validates
the stored projection and all referenced files, including prior attempts.
A missing or altered artifact produces an integrity error. These checks assume
local storage and cooperating software users. Same-user filesystem access can
alter both records and their integrity metadata. Native Windows and macOS
behavior and crash durability on network filesystems remain unverified.
History and reference verification are linear in the number and size of
committed artifacts.

Run the tests from the implementation directory.

```sh
python3 -m unittest discover -s tests -v
```

Tests use temporary project trees and cover the real CLI as well as the full
workflow with fixture outcomes. For manual verification, run the example
commands and compare `demo` with `second-project` in `status`. Find the report
path in Stage 0, open it within the reported project root, and inspect the
checkpoint and finalization events in `timeline.json`. Run the example
checkpoint a second time to see both attempts retained. Repository ignore
rules exclude the generated trees, virtual environment and Python cache.
