# 01 — Product vision
[Design index](README.md)

## Motivation
Running coding agents, remote IDE servers and related development processes on shared login nodes creates avoidable load; autonomous exploration can also stray beyond approved storage or workflows. V1 demonstrates a local-first, agent-assisted alternative: local editing/reasoning, SSH for scoped remote operations, PBS for compute. Centralized service deployment is a separate question and will be evaluated after the product works.

V1 is an instruction-driven reusable package: README, user guide, onboarding AGENTS.md (SET-UP conversation trigger), and a personalized persistent policy template. The initial WSL/CLI pilot exercised existing SSH and Git settings and included Case C; it demonstrated useful adaptation and handoff but did not establish fresh setup or VS Code reliability. See [pilot record](../../PROGRESS.md).

## AGREED objectives
- Adaptability: use the LLM to discover actual environments, ask necessary questions, reuse existing arrangements and select implementation steps.
- Accuracy: use deterministic, independent tests, linters and state tracking to verify results, rather than accepting the executing agent's assertion.
- Non-invasive onboarding: preserve existing directories, data and work. Guide correct behavior rather than mandate a rigid research directory layout.
- Harness independence: support terminal-enabled coding agents in CLI and local VS Code, without implementing our own LLM loop.
- Product usability: clear progress, actionable errors, resumable investigation and project-specific historical records.

## Scope
| Track | Starting point | V2 scope |
|---|---|---|
| A | New project or existing local project without Git | Establish approved local Git project, remote and GAAS working copy |
| B | Existing Git project | Reuse remote and existing working copies, create only approved missing copies |
| C | Existing GAAS-only research tree | Preserve V1 guidance; extensive automation and testing deferred |

Initially support approved shared-Git synchronization (GitHub or approved equivalent), not every possible transfer mechanism. If a private remote cannot be accessed from GAAS under approved credential policy, report a blocker; do not make it public, copy personal credentials or silently switch to rsync. Git-based scope is not a requirement that all research groups publish code. Track C is deferred partly because established groups may reasonably reject changes to mature workflows.

## Non-goals
No new coding agent, mandatory custom installer for SSH/Git operations, full sandbox, universal migration system, RAG/vector store, native hook dependency, MCP dependency or central login-node service in the first upgrade. No requirement to reproduce the reference-workflow-package layout.

## Success
A supported researcher completes configuration through a continuous local agent session; independent checkpoints demonstrate the intended outcomes; the Truth Tree provides inspectable evidence and decision history; manual PBS verification remains clearly distinct from configuration completion. Broader deployment requires representative testing, not merely a successful demo. See [testing](10_TESTING_STRATEGY.md) and [limitations](11_LIMITATIONS_AND_FUTURE_WORK.md).
