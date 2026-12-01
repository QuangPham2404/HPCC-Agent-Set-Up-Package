# 06 — Context and decision management
[Design index](README.md)

AGREED: progressive disclosure with explicit file references, not a huge session transcript or semantic search. Timeline acts as table of contents. Agent queries status, finds relevant stamp, reads only linked docs needed for the current stage, reasons and executes, submits concise records, invokes checkpoint. Product instructions are separate from runtime project records.

## Document classes
| Class | Format | Origin / authority |
|---|---|---|
| Stage goals and boundaries | Markdown | Reusable product specification |
| Agent decisions | Markdown | Agent-reported implementation choices and rationale |
| Human decisions | Markdown | Researcher choices recorded by agent; not independently authenticated |
| Configuration | JSON | Agent/researcher supplied values, individually verified where possible |
| Approved manifest | JSON | Researcher-approved scope recorded by agent |
| Validation results | JSON | Software-observed evidence |
| Timeline | JSON | Software-generated index and progress |

Use clear stage-specific filenames (e.g. 01_ssh.md, 02_03_git_project.md, 04_file_synchronization.md); separate docs/agent_decisions and docs/human_decisions. Record key stages 1, 2–3, 4 in particular, plus relevant approvals/decisions in any other stage. Do not force a lengthy report for each command.

## Proposed report templates

```markdown
# Stage 1 — Agent decisions
## Decision
Reuse the existing SSH key and approved alias.
## Rationale
Avoid unnecessary credential changes.
## Changes made
Updated approved host entry (if authorized).
## Outstanding issues
None / concise blocker.
```

```markdown
# Stage 4 — Human decisions
## Approved scope
Explicit approved file list / manifest reference.
## Exclusions
Datasets, outputs, other confirmed paths.
## Authorization
Researcher's actual decision and scope, timestamp if known.
## Unresolved
Any questions or restrictions.
```

Record only what actually occurred. If approval is absent, record pending; never fabricate it. Avoid sensitive raw content and chain-of-thought transcripts; concise decision rationale suffices.

## Structured inputs (proposed)
Environment: OS/shell/runtime, local vs remote, tools, track.
SSH: approved connection arguments/alias, expected username and trusted host identity, no key contents.
Project: local/GAAS roots, repository identity and allowed URLs, branch/ref and revision, required PBS account/queue if applicable, authorized additional paths/access scopes. Workload PBS execution directories and job-script paths are not structured inputs; they are optional context the agent determines during research and records in decision reports if useful.
Manifest: explicit project-relative include files, exclusions/rules, approved baseline/target scope, approval reference. Example:
```json
{
  "include": ["src/main.py", "scripts/run.pbs"],
  "exclude": ["datasets/", "outputs/"]
}
```
Exact schema and exclusion matching OPEN. Markdown explains choices; software tests consume structured values, not free-form text. Paths and configuration may themselves be private: keep local, redact diagnostics, do not commit. Preserve historical revisions through software interface. Do not treat an agent-reported fact or approval as independent validation evidence.
