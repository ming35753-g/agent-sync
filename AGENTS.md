# Repository Guidelines (AGENTS.md)

## Common Commands (Commands First)
- Run full unit test suite: `PYTHONPATH=src python3 -m unittest discover -s tests -v`
- Run a single test module: `PYTHONPATH=src python3 -m unittest tests.test_adapters -v`
- CLI smoke check: `PYTHONPATH=src python3 -m agent_sync list-agents`
- Local editable install check: `python3 -m pip install --no-build-isolation --no-deps -e .`

## Architecture & Key Paths
- Stack: Python 3.9+ standard library only (zero runtime third-party dependencies).
- `src/agent_sync/formats.py`: Frontmatter parsing, normalized markdown rendering, and Cursor `.mdc` conversion.
- `src/agent_sync/skills.py`: Skill folder categorization and pre-write safety validation (symlinks, case-insensitive duplicates, path escapes).
- `src/agent_sync/adapters.py`: Declarative registry of built-in AI coding agent adapters (`AgentAdapter`).
- `src/agent_sync/engine.py`: `SyncContext`, lossless timestamped backups, read-only drift inspection (`inspect_status`), and `init_project`.
- `src/agent_sync/cli.py`: `argparse` subcommand entrypoint (`agent-sync`).
- `examples/starter/`: Self-contained example rules/skills repository used by docs and tests.
- `tests/`: Standard-library `unittest` suite covering all modules and CLI flows.

## Guardrails & Definition of Done
- Keep runtime dependencies strictly at zero (Python 3.9+ stdlib only).
- Never touch client personal config files (`config.json`, `settings.json`, `config.toml`, `mcp_config.json`) in any adapter.
- Every new adapter or CLI behavior change must include unit tests and update the table in `README.md`.
- Done when `PYTHONPATH=src python3 -m unittest discover -s tests -v` passes cleanly and `git diff` has been reviewed.
