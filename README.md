# agent-sync

[简体中文](README.zh-CN.md)

A zero-dependency Python CLI that keeps your universal rules (`AGENTS.md`, domain rules) and reusable skills in sync across **13+ AI coding agents** — without touching client-specific themes, allowlists, credentials, or MCP configs.

## Why `agent-sync`?

Modern engineering setups often mix multiple AI coding agents across machines (OpenAI Codex CLI, Claude Code, Antigravity, Gemini CLI, Cursor, Windsurf, OpenCode, Cline, Roo Code, GitHub Copilot CLI, and more). Each tool reads instructions and skills from a different path and frontmatter dialect.

`agent-sync` maintains a **single source of truth** in any local or private dotfiles repository and distributes updates safely:

- **Zero runtime dependencies**: Pure Python 3.9+ standard library (`Linux`, `macOS`, `Windows`, `WSL`).
- **Strictly scoped writes**: Syncs only universal rule files and shared skills. Never touches `config.json`, `settings.json`, `config.toml`, `mcp_config.json`, OAuth tokens, or client allowlists.
- **Lossless backups**: Any pre-existing unmanaged rule file is backed up with a timestamp under `~/.agent-sync-backups/` before being updated. Managed files update idempotently without cluttering agent directories with `.bak` files.
- **Drift inspection**: Read-only `status` command reports `synced`, `drifted`, `unmanaged`, or `missing` files and skill counts (plain text or `--json`).
- **Safe skill organization**: Categorizes incoming skill directories (`ui`, `game`, `game-ui`, `tools`) while installing them flat into each agent's skills folder, rejecting symlinks, path escapes, and case-insensitive collisions before any write.
- **Repository bootstrapping**: `init-project` sets up `AGENTS.md`, a thin `CLAUDE.md` pointer (`@AGENTS.md`), and `.cursor/rules/*.mdc` without overwriting existing project rules.

## Supported Agents

| Agent | CLI Name | Global Rules Target | Domain Rules | Skills Sync |
| :--- | :--- | :--- | :---: | :---: |
| Cross-Agent Standard | `common` | `~/.agents/AGENTS.md` | — | `~/.agents/skills/` |
| OpenAI Codex CLI | `codex` | `~/.codex/AGENTS.md` | — | `~/.codex/skills/` |
| Claude Code | `claude` | `~/.claude/CLAUDE.md` | — | `~/.claude/skills/` |
| Antigravity | `agy` | `~/.gemini/config/rules/workflow.md` | `~/.gemini/config/rules/*.md` (frontmatter) | `~/.gemini/config/skills/` |
| Gemini CLI | `gemini-cli` | `~/.gemini/GEMINI.md` | — | — |
| OpenCode | `opencode` | `~/.config/opencode/AGENTS.md` | — | — |
| Grok Build | `grok` | `~/.grok/AGENTS.md` | `~/.grok/rules/*.md` | — |
| Muse Code | `muse` | `~/.muse/AGENTS.md` | — | *(auto-scans Codex/Claude)* |
| Windsurf | `windsurf` | `~/.codeium/windsurf/memories/global_rules.md` | `~/.windsurf/rules/*.md` | — |
| Cline | `cline` | `~/Documents/Cline/Rules/workflow.md` | `~/Documents/Cline/Rules/*.md` | — |
| Roo Code | `roo` | `~/.roo/rules/workflow.md` | `~/.roo/rules/*.md` | — |
| GitHub Copilot CLI | `copilot` | `~/.copilot/copilot-instructions.md` | — | — |
| Cursor | `cursor` | Export via `export-cursor` | Project `.cursor/rules/*.mdc` via `init-project` | — |

## Installation

```bash
git clone https://github.com/ming35753-g/agent-sync.git
cd agent-sync
python3 -m pip install .
```

Or run directly from a checkout without installing:

```bash
PYTHONPATH=src python3 -m agent_sync --help
```

## Quick Start

Try `agent-sync` safely in dry-run mode using the bundled [`examples/starter`](examples/starter) repository:

```bash
# List all 13 built-in adapters and which ones are detected locally
agent-sync list-agents

# Preview what would be synced to detected agents (zero files modified)
agent-sync sync --source examples/starter --dry-run

# Sync to detected agents (or specify --agents codex,claude,common)
agent-sync sync --source examples/starter

# Inspect drift and installed skill counts without mutating disk
agent-sync status --source examples/starter
agent-sync status --source examples/starter --json
```

You can also set `AGENT_SYNC_SOURCE=/path/to/your-agent-dotfiles` in your shell profile so `--source` can be omitted.

## Common Commands

```bash
# Sync only selected agents
agent-sync sync --source ~/agent-dotfiles --agents common,codex,claude

# Sync to all 13 supported agent paths regardless of local installation
agent-sync sync --source ~/agent-dotfiles --all

# Organize newly dropped skills in your source repo without installing them
agent-sync organize --source ~/agent-dotfiles --dry-run
agent-sync organize --source ~/agent-dotfiles

# Bootstrap AGENTS.md, CLAUDE.md (@AGENTS.md), and .cursor/rules/*.mdc in a project
agent-sync init-project /path/to/your-repo --source ~/agent-dotfiles

# Print normalized core rules (no markers) for pasting into Cursor User Rules
agent-sync export-cursor --source ~/agent-dotfiles
```

## Source Repository Layout

Point `--source` (or `AGENT_SYNC_SOURCE`) at any directory with this layout:

```text
your-agent-dotfiles/
├── rules/
│   ├── core.md                  # Required: single source of truth for core rules
│   └── domains/                 # Optional: glob or model-triggered domain rules
│       ├── python.md
│       └── sql-migration.md
├── skills/                      # Optional: flat or grouped (ui/game/game-ui/tools)
│   └── tools/
│       └── my-skill/
│           └── SKILL.md
└── templates/
    └── AGENTS.md                # Optional: template used by `init-project`
```

## Safety Boundaries

- **No secrets or client configs**: `agent-sync` never reads or writes API keys, OAuth tokens, MCP configs, or client settings JSON/TOML files.
- **Preserves local-only skills**: Only skills present in your source repo are updated in target skill directories; machine-local or company-specific skills remain untouched.
- **Symlink & collision guard**: Skill planning validates all directories up front and aborts before any move or write if it encounters symlinks, path escapes, duplicate case-insensitive names, or conflicting destinations.

## Development & Testing

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on adding new agent adapters or submitting pull requests.

## License

[MIT](LICENSE)
