"""Built-in adapters and installation detection for 13+ AI coding agents."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from agent_sync.formats import (
    render_frontmatter_markdown,
    render_plain_markdown,
    split_frontmatter,
)

DomainRule = Tuple[str, str]
RenderedFile = Tuple[Path, str]


@dataclass(frozen=True)
class AgentAdapter:
    """Declarative specification for how an AI coding agent reads rules and skills."""

    name: str
    display_name: str
    description: str
    supports_skills: bool
    supports_domain_rules: bool
    detect: Callable[[Path], bool]
    render_files: Callable[[Path, str, Sequence[DomainRule]], List[RenderedFile]]
    skills_dir: Optional[Callable[[Path], Path]] = None
    note: Optional[str] = None


def _render_common(home: Path, core: str, _domains: Sequence[DomainRule]) -> List[RenderedFile]:
    return [(home / ".agents" / "AGENTS.md", render_plain_markdown(core))]


def _render_agy(home: Path, core: str, domains: Sequence[DomainRule]) -> List[RenderedFile]:
    cfg_root = home / ".gemini" / "config"
    files: List[RenderedFile] = [
        (cfg_root / "rules" / "workflow.md", render_frontmatter_markdown("trigger: always_on", core))
    ]
    for fname, raw in domains:
        fm, body = split_frontmatter(raw)
        files.append(
            (cfg_root / "rules" / fname, render_frontmatter_markdown(fm or "trigger: model_decision", body))
        )
    return files


def _render_codex(home: Path, core: str, _domains: Sequence[DomainRule]) -> List[RenderedFile]:
    return [(home / ".codex" / "AGENTS.md", render_plain_markdown(core))]


def _render_claude(home: Path, core: str, _domains: Sequence[DomainRule]) -> List[RenderedFile]:
    return [(home / ".claude" / "CLAUDE.md", render_plain_markdown(core))]


def _render_grok(home: Path, core: str, domains: Sequence[DomainRule]) -> List[RenderedFile]:
    files: List[RenderedFile] = [(home / ".grok" / "AGENTS.md", render_plain_markdown(core))]
    for fname, raw in domains:
        files.append((home / ".grok" / "rules" / fname, render_plain_markdown(raw)))
    return files


def _render_muse(home: Path, core: str, _domains: Sequence[DomainRule]) -> List[RenderedFile]:
    return [(home / ".muse" / "AGENTS.md", render_plain_markdown(core))]


def _render_gemini_cli(home: Path, core: str, _domains: Sequence[DomainRule]) -> List[RenderedFile]:
    return [(home / ".gemini" / "GEMINI.md", render_plain_markdown(core))]


def _render_opencode(home: Path, core: str, _domains: Sequence[DomainRule]) -> List[RenderedFile]:
    return [(home / ".config" / "opencode" / "AGENTS.md", render_plain_markdown(core))]


def _render_windsurf(home: Path, core: str, domains: Sequence[DomainRule]) -> List[RenderedFile]:
    files: List[RenderedFile] = [
        (home / ".codeium" / "windsurf" / "memories" / "global_rules.md", render_plain_markdown(core))
    ]
    for fname, raw in domains:
        files.append((home / ".windsurf" / "rules" / fname, render_plain_markdown(raw)))
    return files


def _render_cline(home: Path, core: str, domains: Sequence[DomainRule]) -> List[RenderedFile]:
    rules_dir = home / "Documents" / "Cline" / "Rules"
    files: List[RenderedFile] = [(rules_dir / "workflow.md", render_plain_markdown(core))]
    for fname, raw in domains:
        files.append((rules_dir / fname, render_plain_markdown(raw)))
    return files


def _render_roo(home: Path, core: str, domains: Sequence[DomainRule]) -> List[RenderedFile]:
    rules_dir = home / ".roo" / "rules"
    files: List[RenderedFile] = [(rules_dir / "workflow.md", render_plain_markdown(core))]
    for fname, raw in domains:
        files.append((rules_dir / fname, render_plain_markdown(raw)))
    return files


def _render_copilot(home: Path, core: str, _domains: Sequence[DomainRule]) -> List[RenderedFile]:
    return [(home / ".copilot" / "copilot-instructions.md", render_plain_markdown(core))]


def _render_cursor(_home: Path, _core: str, _domains: Sequence[DomainRule]) -> List[RenderedFile]:
    return []


_ADAPTER_LIST: Tuple[AgentAdapter, ...] = (
    AgentAdapter(
        name="common",
        display_name="Common (~/.agents)",
        description="Cross-agent AGENTS.md and shared skills directory",
        supports_skills=True,
        supports_domain_rules=False,
        detect=lambda _home: True,
        render_files=_render_common,
        skills_dir=lambda home: home / ".agents" / "skills",
    ),
    AgentAdapter(
        name="codex",
        display_name="OpenAI Codex CLI",
        description="~/.codex/AGENTS.md and ~/.codex/skills",
        supports_skills=True,
        supports_domain_rules=False,
        detect=lambda home: (home / ".codex").exists() or bool(shutil.which("codex")),
        render_files=_render_codex,
        skills_dir=lambda home: home / ".codex" / "skills",
    ),
    AgentAdapter(
        name="claude",
        display_name="Claude Code",
        description="~/.claude/CLAUDE.md and ~/.claude/skills",
        supports_skills=True,
        supports_domain_rules=False,
        detect=lambda home: (home / ".claude").exists() or bool(shutil.which("claude")),
        render_files=_render_claude,
        skills_dir=lambda home: home / ".claude" / "skills",
    ),
    AgentAdapter(
        name="agy",
        display_name="Antigravity",
        description="~/.gemini/config/rules/*.md (frontmatter) and ~/.gemini/config/skills",
        supports_skills=True,
        supports_domain_rules=True,
        detect=lambda home: (
            (home / ".gemini" / "config").exists()
            or (home / ".gemini" / "antigravity").exists()
            or bool(shutil.which("agy"))
        ),
        render_files=_render_agy,
        skills_dir=lambda home: home / ".gemini" / "config" / "skills",
    ),
    AgentAdapter(
        name="gemini-cli",
        display_name="Gemini CLI",
        description="~/.gemini/GEMINI.md",
        supports_skills=False,
        supports_domain_rules=False,
        detect=lambda home: (home / ".gemini" / "settings.json").exists() and bool(shutil.which("gemini")),
        render_files=_render_gemini_cli,
    ),
    AgentAdapter(
        name="opencode",
        display_name="OpenCode",
        description="~/.config/opencode/AGENTS.md",
        supports_skills=False,
        supports_domain_rules=False,
        detect=lambda home: (home / ".config" / "opencode").exists() or bool(shutil.which("opencode")),
        render_files=_render_opencode,
    ),
    AgentAdapter(
        name="grok",
        display_name="Grok Build",
        description="~/.grok/AGENTS.md and ~/.grok/rules/*.md",
        supports_skills=False,
        supports_domain_rules=True,
        detect=lambda home: (home / ".grok").exists() or bool(shutil.which("grok")),
        render_files=_render_grok,
    ),
    AgentAdapter(
        name="muse",
        display_name="Muse Code",
        description="~/.muse/AGENTS.md",
        supports_skills=False,
        supports_domain_rules=False,
        detect=lambda home: (
            (home / ".muse").exists()
            or (home / ".config" / "muse").exists()
            or bool(shutil.which("muse"))
        ),
        render_files=_render_muse,
        note="Muse Code automatically scans ~/.codex/skills and ~/.claude/skills when present.",
    ),
    AgentAdapter(
        name="windsurf",
        display_name="Windsurf",
        description="~/.codeium/windsurf/memories/global_rules.md and ~/.windsurf/rules/*.md",
        supports_skills=False,
        supports_domain_rules=True,
        detect=lambda home: (home / ".codeium" / "windsurf").exists() or (home / ".windsurf").exists(),
        render_files=_render_windsurf,
    ),
    AgentAdapter(
        name="cline",
        display_name="Cline",
        description="~/Documents/Cline/Rules/workflow.md and domain rules",
        supports_skills=False,
        supports_domain_rules=True,
        detect=lambda home: (home / "Documents" / "Cline").exists(),
        render_files=_render_cline,
    ),
    AgentAdapter(
        name="roo",
        display_name="Roo Code",
        description="~/.roo/rules/workflow.md and domain rules",
        supports_skills=False,
        supports_domain_rules=True,
        detect=lambda home: (home / ".roo").exists(),
        render_files=_render_roo,
    ),
    AgentAdapter(
        name="copilot",
        display_name="GitHub Copilot CLI",
        description="~/.copilot/copilot-instructions.md",
        supports_skills=False,
        supports_domain_rules=False,
        detect=lambda home: (home / ".copilot").exists(),
        render_files=_render_copilot,
    ),
    AgentAdapter(
        name="cursor",
        display_name="Cursor",
        description="Export User Rules via `export-cursor`; project rules via `init-project`",
        supports_skills=False,
        supports_domain_rules=False,
        detect=lambda home: (home / ".cursor").exists(),
        render_files=_render_cursor,
        note=(
            "Cursor stores global User Rules inside app settings. Run `agent-sync export-cursor` "
            "to copy global rules, and `agent-sync init-project <repo>` to generate .cursor/rules/*.mdc."
        ),
    ),
)

ADAPTERS: Dict[str, AgentAdapter] = {adapter.name: adapter for adapter in _ADAPTER_LIST}
SUPPORTED_AGENTS: Tuple[str, ...] = tuple(adapter.name for adapter in _ADAPTER_LIST)


def get_adapter(name: str) -> AgentAdapter:
    """Look up a built-in adapter by canonical name."""
    key = name.strip().lower()
    if key not in ADAPTERS:
        raise ValueError(f"Unsupported agent: {name}")
    return ADAPTERS[key]


def detect_installed_agents(home: Path) -> List[str]:
    """Detect agents installed on this machine; `common` is always included."""
    return [adapter.name for adapter in _ADAPTER_LIST if adapter.detect(home)]
