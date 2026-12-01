# 11 — Limitations and future work
[Design index](README.md)

| Known limitation | Initial handling |
|---|---|
| Agent can skip executable | Software leaves checkpoints incomplete and refuses finalization; cannot force arbitrary agent compliance |
| Same-user agent can edit underlying files | Software ownership convention and integrity tests, not a security sandbox |
| Post-action checks cannot undo disclosure | Approval and scope check before publication; stop on unresolved risk |
| Sensitivity/context cannot be inferred deterministically | Researcher/agent decide; manifest checks verify stated scope; optional independent reviewer |
| Agent-recorded approval is not authenticated proof | Keep reported approval separate from verified facts |
| Existing Git history may already contain sensitive content | Review before clone/publication; gitignore is not retroactive; no automatic history rewrite |
| Read access does not prove push permission | Observe approved push when needed; report untested write ability |
| Static policy checks do not prove instruction loading/compliance | Manual/fresh-session and cross-harness evaluation |
| Past PASS can become stale | Revalidate critical outcomes and invalidate affected stages on config change or refuting finalization recheck |
| Python/runtime unavailable | Development venv only; final distribution OPEN |
| Platform and harness variability | Explicit test matrix, thin adapters, no universal compatibility claims |
| PBS site-specific settings | Confirm account/queue during onboarding where applicable; execution directories and job scripts are agent-determined during research; no PBS directory/script/scheduler validation; manual scheduled smoke test |

## DEFERRED capabilities
- Extensive Track C automation and testing; V1 guidance retained for reference.
- rsync/scp and alternative synchronization validation; block unsupported shared-Git configurations rather than improvise.
- Local dashboard features beyond read-only inspection (the implemented dashboard is intentionally view-only; see DEC-029).
- Native hooks and MCP adapters: optional automation/interface improvements.
- RAG: revisit only when knowledge volume or retrieval needs justify it.
- Centralized platform/login-node hosting: decide after core development/testing; consult administrators about load, permissions, local access and architecture.
- Strong runtime isolation/security enforcement: separate administrator-level problem, not implied by current software state.
- Standalone release packaging and final_product staging: evaluate with actual user environment needs.

Do not overengineer deferred features in Phase 1. Known limits should remain visible in user-facing reports, not be hidden behind certification. No general researcher deployment claim yet.
