# 02 — System architecture
[Design index](README.md)

## AGREED model
A specialized HPCC harness augments existing coding harnesses (Codex, Claude Code, OpenCode, others). One continuous executing agent preserves researcher context and avoids handoffs. A separate reviewer agent may be used for contextual checks, but it is optional and cannot replace objective tests.

```mermaid
flowchart TD
 CLI[CLI] --> A[Local continuous coding agent]
 IDE[Local VS Code] --> A
 A --> W[Setup commands and approved changes]
 A <--> I[Goals, boundaries, stage instructions]
 A <--> X[Portable CLI interface]
 X --> V[Validators / linters]
 X <--> T[Truth Tree manager]
 V --> T
 V --> W
 W --> L[Local project]
 W --> G[Approved Git remote]
 W --> H[GAAS via SSH]
 H --> P[PBS compute nodes]
```

| Owner | Responsibilities |
|---|---|
| Agent | Explore, reason, ask, propose, execute approved SSH/Git/project setup, report decisions, correct failures |
| Researcher | Confirm project intent, paths, access, publication, file scope and significant changes; perform interactive authentication and manual smoke tests |
| Software | Validate observable outcomes, lint artifacts, maintain project state/index/history, provide diagnostics, independently finalize |
| Optional reviewer | Review contextual suitability or contradictions independently of executing agent; results remain probabilistic |

The software is strictly harness infrastructure, not a comprehensive library of setup executors. The agent chooses commands and methods within supported scope. Validators may themselves run read-only SSH/Git probes as needed. No universal interception of agent shell commands is assumed.

## Execution loop
```mermaid
flowchart TD
 A[Read stage goal and Truth Tree] --> B[Agent reasons and executes within boundaries]
 B --> C[Submit decisions and configuration]
 C --> D[Invoke checkpoint executable]
 D --> E[Software checks prerequisites and runs applicable tests]
 E --> F[Record evidence and update timeline]
 F --> G{All required tests pass?}
 G -->|Yes| H[Next stage]
 G -->|No| I[Return diagnostic]
 I --> B
```

Stage boundaries are coarse; tests within each stage may be detailed but are not individual workflow gates. Stage 0 is recorded exploration only. Finalization independently checks all mandatory stages and current critical outcomes. Avoid unbounded correction loops; stop for unresolved permissions, policy, authentication or repeated failures.

## Control layers
Written boundaries remain mandatory for agent behavior. Software enforces its own state transitions and certification; native runtime hooks are optional future integration. Pre-action approvals/checks are needed for safety-sensitive actions, since post-action validation cannot undo disclosure. See [workflow](03_ONBOARDING_WORKFLOW.md), [validation](04_VALIDATION_SPECIFICATION.md), [interface](07_SOFTWARE_INTERFACE.md).

## Compatibility
Core logic does not depend on a named agent or UI. Thin adapters or instruction-discovery configuration may be needed; they must not fork core behavior. VS Code must execute locally, not through a GAAS Remote-SSH extension host. A local agent can still use SSH for approved cluster operations.
