"""Allow running the package via `python -m agent_sync`."""

from __future__ import annotations

from agent_sync.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
