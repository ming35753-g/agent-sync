---
trigger: glob
globs: "**/*.py"
description: Python engineering guidelines applied when editing Python modules.
---

# Python Guidelines

- Check `pyproject.toml` or lockfiles before importing third-party libraries.
- Use explicit type annotations and specific exception types (avoid bare `except:`).
- Run `unittest` or `pytest` for modified modules before wrapping up.
