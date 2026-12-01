# 05 — Truth Tree
[Design index](README.md)

## AGREED design
Truth Tree is a timeline, not a literal graph/tree database. It serves as authoritative software-managed record of verified progress, test ledger, table of contents, external context and historical debugging record. A project has its own persistent directory; the researcher can return to it after onboarding. Stage stamps contain summary status, timestamp, success/error message and explicit document paths; smaller subtest stamps contain individual outcomes and optional evidence links. Subtests are diagnostic, not additional gates.

```mermaid
flowchart TD
 T[Timeline: table of contents] --> S1[Stage 1 stamp]
 T --> S2[Stage 2-3 stamp]
 S1 --> A[SSH-01 PASS]
 S1 --> B[SSH-02 PASS]
 S1 --> D[Decision / config / evidence paths]
 S2 --> C[GIT-04 FAIL]
 C --> E[Diagnostic evidence]
```

## Proposed runtime layout
```text
distributed-setup-package/
  docs/                        # reusable product knowledge
  src/                         # or packaged executable
  truth_trees/                 # local generated state; never committed
    TRUTH_TREE_project_A/
      timeline.json
      docs/
        agent_decisions/
        human_decisions/
        configuration/
        validation_results/
      history/                 # proposed prior attempts / revisions
    TRUTH_TREE_project_B/
      ...
```
This is inside the downloaded setup package but separate from its reusable files, and outside the research project. V1 read-only invariant is revised only for designated state. No credentials, tokens, private keys, passwords or MFA codes in records. Ignore generated trees in Git and protect local permissions. Ensure upgrade/download does not overwrite existing records. Project naming must handle collisions and unsafe names; use an explicit stable identifier and reject ambiguity (exact strategy OPEN).

## Proposed stamp representation
```json
{
  "stage": "01",
  "name": "SSH setup",
  "status": "PASS",
  "timestamp": "2026-12-01T09:05:00+08:00",
  "message": "SSH connection verified",
  "tests": [
    {"id": "SSH-01", "status": "PASS", "message": "Authentication succeeded"},
    {"id": "SSH-02", "status": "PASS", "message": "Remote identity matched"},
    {"id": "SSH-03", "status": "PASS", "message": "Remote command succeeded"}
  ],
  "documents": {
    "agent_decisions": "docs/agent_decisions/01_ssh.md",
    "human_decisions": "docs/human_decisions/01_ssh.md",
    "configuration": "docs/configuration/ssh.json",
    "validation": "docs/validation_results/01_ssh.json"
  }
}
```
Illustration only. Full timeline includes project identity, track, schema version (proposed), ordered stage stamps, current status and finalization state. Each stamp points directly to relevant documents, not entire report text. Paths relative to Truth Tree root, validated for existence and containment; never link to nonexistent documents as though present. Subtest links optional.

## Status and transitions
Stage 0 is recorded exploration (RECORDED, no PASS/FAIL gate). Remaining stage status initially PENDING; validation invocation checks prerequisites, runs suite, records attempt and computes PASS only when all mandatory tests pass. FAIL, BLOCKED/ERROR or NOT_RUN must not be misrepresented as success. Later checkpoints cannot be certified while prior mandatory stages fail or are missing; changing validated inputs invalidates affected results (proposed dependency rules). Finalization rechecks critical invariants. Preserve latest view plus earlier attempts and significant decision changes with timestamps; don't overwrite historical evidence. Failed retry cannot leave misleading current PASS. When a finalization recheck refutes an earlier checkpoint, that stage is marked REVALIDATE (rerun required), attempted dependents become STALE, and the earliest affected stage is reported as the next checkpoint; prior attempts and evidence stay preserved in the ledger and the linked finalization artifact.

## Ownership and durability
Agent reads timeline and submits reports/inputs through executable commands, never directly rewrites core state. Software manages timeline, references, validation evidence and history. Distinguish reported data from verified observations; recorded human approval is not independent proof. Same-user filesystem access is not a tamper-proof boundary. Proposed implementation: simple JSON + Markdown, atomic writes, recoverable interrupted updates, avoid concurrent writers or reject them safely. No database or RAG required. The optional local dashboard consumes the same state through the same storage interface rather than maintaining a second source of truth.

See [context](06_CONTEXT_AND_DECISION_MANAGEMENT.md), [interface](07_SOFTWARE_INTERFACE.md), [tests](10_TESTING_STRATEGY.md).
