# 08 — Technology and portability
[Design index](README.md)

## AGREED requirements
Core software independent of Codex/Claude Code/OpenCode or any named model/agent. Works via local terminal access in CLI and local VS Code. Distinguish actual execution runtime from editor UI and host OS. No Remote-SSH agent/server on GAAS. Thin harness-specific discovery adapters allowed, not core dependencies.

## Initial implementation direction (PROPOSED)
Python with standard library where feasible, development .venv for isolated dependencies, JSON state and Markdown reports, portable command-line entry point. Keep runtime dependencies minimal. Tests/linters may use separate dev dependencies. Exact language, supported versions, dependency tooling and executable packaging remain OPEN. Avoid assuming Python or pip installed on researcher machines. A venv isolates dependencies but does not provide missing interpreter; do not distribute a copied venv across OSes. Later consider packaged Python binaries or alternative compiled executables with platform-specific release builds.

| Environment | Design consideration |
|---|---|
| Windows native PowerShell | Native SSH/Git, paths, quoting, permissions |
| WSL | Linux runtime distinct from Windows key/config/paths |
| Linux | Standard local CLI tools, approved SSH runtime |
| macOS | Local SSH/Git and filesystem/platform differences |
| Local VS Code | Extension tool permissions and actual terminal/runtime may differ from host |
| CLI | Current shell and workspace scope must be discovered |

Official supported matrix is OPEN pending testing. Do not claim universal support because interface is portable. Use safe subprocess argument handling, bounded execution, explicit paths and no automatic installation without consent. Never install our runtime or agent on GAAS merely to satisfy local dependencies.

## Integration choices
MCP could later expose the same core commands to compatible clients; it is not equivalent to skills or a security boundary. RAG may help with a larger knowledge corpus, but explicit timeline references suffice now. Dashboard may render Truth Tree via local software. Central hosting/login-node platform requires later architectural and administrator review, including resource impact and access to local project configuration. Native hooks optional, not mandatory. See [future work](11_LIMITATIONS_AND_FUTURE_WORK.md).
