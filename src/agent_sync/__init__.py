"""agent-sync: Cross-agent rules and skills synchronization CLI."""

from __future__ import annotations

__version__ = "0.1.0"

from agent_sync.adapters import ADAPTERS, SUPPORTED_AGENTS, detect_installed_agents, get_adapter
from agent_sync.engine import RuleBundle, SyncContext, init_project, inspect_status, load_rules
from agent_sync.formats import MANAGED_MARKER

__all__ = [
    "__version__",
    "ADAPTERS",
    "MANAGED_MARKER",
    "RuleBundle",
    "SUPPORTED_AGENTS",
    "SyncContext",
    "detect_installed_agents",
    "get_adapter",
    "init_project",
    "inspect_status",
    "load_rules",
]
