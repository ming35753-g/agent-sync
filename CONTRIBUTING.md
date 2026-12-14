# Contributing to `agent-sync`

Thanks for your interest in contributing to `agent-sync`!

## Guiding Principles
1. **Zero runtime dependencies**: Core functionality must rely solely on the Python 3.9+ standard library.
2. **Safety first**: Never overwrite unmanaged user files without backing them up, never modify client personal settings or credentials, and keep `status` / `--dry-run` strictly read-only.
3. **Cross-platform compatibility**: Use `pathlib.Path`, explicit `utf-8` encoding, and LF (`\n`) line endings; avoid OS-specific shell assumptions.

## Adding a New AI Agent Adapter

1. Add a declarative `AgentAdapter` entry in `src/agent_sync/adapters.py`:
   - `detect`: Check the agent's home config directory and/or CLI binary via `shutil.which`.
   - `render_files`: Pure function returning `(target_path, rendered_content)` tuples so both `sync` and `status` stay in sync automatically.
   - `skills_dir`: Optional callable returning the flat skills target directory if the agent supports `SKILL.md` directories.
2. Add test coverage in `tests/test_adapters.py` verifying detection, rendered rule paths, and preservation of unrelated client files.
3. Update the **Supported Agents** table in `README.md`.

## Running Tests Locally

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Pull Request Checklist
- [ ] All unit tests pass locally across modified modules and full suite.
- [ ] New adapters or flags are documented in `README.md`.
- [ ] No hardcoded home paths, private dotfiles, or credentials appear in code or tests.
