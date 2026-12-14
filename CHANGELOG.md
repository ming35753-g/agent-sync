# Changelog

All notable changes to `agent-sync` will be documented in this file.

## [0.1.0] - 2026-12-14

### Added
- Zero-dependency Python 3.9+ CLI (`agent-sync`) with subcommands: `sync`, `status`, `list-agents`, `organize`, `init-project`, and `export-cursor`.
- Declarative adapters and local detection for 13 AI coding agents (`common`, `codex`, `claude`, `agy`, `gemini-cli`, `opencode`, `grok`, `muse`, `windsurf`, `cline`, `roo`, `copilot`, `cursor`).
- Lossless timestamped backups (`~/.agent-sync-backups/`) for pre-existing unmanaged rule files and idempotent re-runs for managed files.
- Read-only `status` command with plain-text and `--json` drift reporting (`synced`, `drifted`, `unmanaged`, `missing`) and skill install counts.
- Safe skill categorization (`ui`, `game`, `game-ui`, `tools`) with pre-write symlink, path-escape, duplicate, and destination-conflict checks.
- Bundled starter repository (`examples/starter`) and cross-platform standard-library `unittest` suite.
