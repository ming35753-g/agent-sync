"""Core synchronization, lossless backup, drift inspection, and repo bootstrapping."""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from agent_sync.adapters import (
    ADAPTERS,
    DomainRule,
    detect_installed_agents,
    get_adapter,
)
from agent_sync.formats import is_managed_content, render_cursor_mdc
from agent_sync.skills import plan_skills

DEFAULT_AGENTS_TEMPLATE = """# Project Guidelines (AGENTS.md)

> Shared repository instructions compatible with OpenAI Codex CLI, Claude Code, Antigravity,
> Gemini CLI, OpenCode, Cursor, Windsurf, Cline, Roo Code, and other AI coding agents.

## Common Commands (Commands First)
- Dev server: `<command>`
- Unit tests (single / full): `<command>`
- Typecheck / lint: `<command>`
- Production build: `<command>`

## Architecture & Key Paths
- Stack: `<languages, frameworks, and key versions>`
- Key directories: `<core source paths and generated/vendor directories that must not be edited>`

## Definition of Done & Guardrails
- Done when: `<tests pass, lint clean, git diff reviewed>`
- Guardrails: `<sensitive config, database constraints, or protected modules>`
"""


@dataclass(frozen=True)
class RuleBundle:
    """Loaded rule files from a source configuration repository."""

    core: str
    domains: Tuple[DomainRule, ...]


@dataclass
class FileStatus:
    """Drift state of a single target rule file."""

    path: Path
    state: str  # synced | drifted | unmanaged | missing

    def to_dict(self) -> Dict[str, str]:
        return {"path": str(self.path), "state": self.state}


@dataclass
class AgentStatus:
    """Read-only inspection summary for one agent."""

    agent: str
    display_name: str
    installed: bool
    files: List[FileStatus] = field(default_factory=list)
    skills_dir: Optional[Path] = None
    expected_skills: int = 0
    installed_skills: int = 0
    missing_skills: List[str] = field(default_factory=list)

    @property
    def overall(self) -> str:
        states = {item.state for item in self.files}
        if not self.files and self.skills_dir is None:
            return "manual"
        if "unmanaged" in states:
            return "unmanaged"
        if "missing" in states or self.missing_skills:
            return "missing"
        if "drifted" in states:
            return "drifted"
        return "synced"

    def to_dict(self) -> Dict[str, object]:
        data: Dict[str, object] = {
            "agent": self.agent,
            "display_name": self.display_name,
            "installed": self.installed,
            "overall": self.overall,
            "files": [item.to_dict() for item in self.files],
        }
        if self.skills_dir is not None:
            data["skills"] = {
                "dir": str(self.skills_dir),
                "expected": self.expected_skills,
                "installed": self.installed_skills,
                "missing": list(self.missing_skills),
            }
        return data


def load_rules(source_dir: Path) -> RuleBundle:
    """Read `rules/core.md` and optional `rules/domains/*.md` from `source_dir`."""
    core_path = source_dir / "rules" / "core.md"
    if not core_path.is_file():
        raise FileNotFoundError(
            f"Missing core rules file: {core_path}. "
            "Pass `--source <dir>` pointing to a repository containing `rules/core.md` "
            "(see `examples/starter` for layout)."
        )
    core = core_path.read_text(encoding="utf-8-sig")
    domains_dir = source_dir / "rules" / "domains"
    domains: List[DomainRule] = []
    if domains_dir.is_dir():
        for path in sorted(domains_dir.glob("*.md"), key=lambda p: p.name):
            domains.append((path.name, path.read_text(encoding="utf-8-sig")))
    return RuleBundle(core=core, domains=tuple(domains))


class SyncContext:
    """Stateful execution context for synchronizing rules and skills."""

    def __init__(
        self,
        source_dir: Path,
        home: Path,
        dry_run: bool = False,
        backup_root: Optional[Path] = None,
        organize: bool = True,
    ) -> None:
        self.source_dir = source_dir.resolve()
        self.home = home.resolve()
        self.dry_run = dry_run
        self.backup_root = (
            backup_root.resolve() if backup_root is not None else self.home / ".agent-sync-backups"
        )
        self.organize = organize
        self.actions: List[str] = []
        self.notes: List[str] = []
        self.skill_dirs: Optional[List[Path]] = None
        self.timestamp = datetime.now().strftime("%Y%m%d%H%M%S")

    def log(self, message: str) -> None:
        prefix = "[DRY-RUN] " if self.dry_run else ""
        self.actions.append(f"{prefix}{message}")

    def note(self, message: str) -> None:
        if message not in self.notes:
            self.notes.append(message)

    def _backup_file(self, target: Path, label: str = "existing file") -> None:
        try:
            rel = target.relative_to(self.home)
        except ValueError:
            rel = Path(target.name)
        backup = self.backup_root / self.timestamp / rel
        self.log(f"Backup {label}: {target} -> {backup}")
        if not self.dry_run:
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, backup)

    def _backup_if_unmanaged(self, target: Path) -> None:
        if not target.exists() or target.is_dir():
            return
        try:
            existing = target.read_text(encoding="utf-8")
        except OSError:
            existing = ""
        if is_managed_content(existing):
            return
        self._backup_file(target, "existing file")

    def write_text(self, target: Path, content: str) -> None:
        if target.exists() and not target.is_dir():
            try:
                if target.read_text(encoding="utf-8") == content:
                    self.log(f"Unchanged: {target}")
                    return
            except OSError:
                pass
            self._backup_if_unmanaged(target)
        self.log(f"Write: {target}")
        if not self.dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")

    def organize_skills(self) -> List[Path]:
        if self.skill_dirs is not None:
            return self.skill_dirs
        folders: List[Path] = []
        skills_root = self.source_dir / "skills"
        for source, target in plan_skills(skills_root):
            if self.organize and source != target:
                self.log(f"Classify: {source.name} -> {target.relative_to(self.source_dir)}")
                if not self.dry_run:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    source.rename(target)
                folders.append(source if self.dry_run else target)
            else:
                folders.append(source)
        self.skill_dirs = folders
        return folders

    def sync_skills_to(self, dest_dir: Path) -> None:
        for skill_dir in self.organize_skills():
            target_dir = dest_dir / skill_dir.name
            self.log(f"Sync skill: {skill_dir.name} -> {target_dir}")
            if not self.dry_run:
                dest_dir.mkdir(parents=True, exist_ok=True)
                if target_dir.is_symlink():
                    target_dir.unlink()
                elif target_dir.exists():
                    shutil.rmtree(target_dir)
                shutil.copytree(skill_dir, target_dir)

    def sync_agent(self, agent_name: str, rules: RuleBundle) -> None:
        adapter = get_adapter(agent_name)
        for target_path, content in adapter.render_files(self.home, rules.core, rules.domains):
            self.write_text(target_path, content)
        if adapter.skills_dir is not None:
            self.sync_skills_to(adapter.skills_dir(self.home))
        if adapter.note:
            self.note(f"{adapter.display_name}: {adapter.note}")


def inspect_status(
    source_dir: Path,
    home: Path,
    agents: Optional[Sequence[str]] = None,
) -> List[AgentStatus]:
    """Inspect sync and drift status without mutating any files."""
    resolved_source = source_dir.resolve()
    resolved_home = home.resolve()
    rules = load_rules(resolved_source)
    skill_plan = plan_skills(resolved_source / "skills")
    expected_skill_names = [src.name for src, _ in skill_plan]

    installed_set = set(detect_installed_agents(resolved_home))
    selected = list(agents) if agents is not None else sorted(
        installed_set, key=lambda name: list(ADAPTERS).index(name)
    )

    results: List[AgentStatus] = []
    for agent_name in selected:
        adapter = get_adapter(agent_name)
        file_statuses: List[FileStatus] = []
        for target, expected_content in adapter.render_files(resolved_home, rules.core, rules.domains):
            if not target.exists():
                state = "missing"
            else:
                try:
                    actual = target.read_text(encoding="utf-8")
                except OSError:
                    actual = ""
                if actual == expected_content:
                    state = "synced"
                elif is_managed_content(actual):
                    state = "drifted"
                else:
                    state = "unmanaged"
            file_statuses.append(FileStatus(path=target, state=state))

        skills_dir: Optional[Path] = None
        missing_skills: List[str] = []
        installed_skills = 0
        if adapter.skills_dir is not None:
            skills_dir = adapter.skills_dir(resolved_home)
            for name in expected_skill_names:
                candidate = skills_dir / name
                if candidate.is_dir():
                    installed_skills += 1
                else:
                    missing_skills.append(name)

        results.append(
            AgentStatus(
                agent=adapter.name,
                display_name=adapter.display_name,
                installed=adapter.name in installed_set,
                files=file_statuses,
                skills_dir=skills_dir,
                expected_skills=len(expected_skill_names),
                installed_skills=installed_skills,
                missing_skills=missing_skills,
            )
        )
    return results


def init_project(
    project_dir: Path,
    source_dir: Optional[Path] = None,
    dry_run: bool = False,
) -> List[str]:
    """Initialize AGENTS.md, a thin CLAUDE.md pointer, and optional Cursor .mdc rules."""
    actions: List[str] = []
    prefix = "[DRY-RUN] " if dry_run else ""
    resolved_project = project_dir.resolve()

    template_text = DEFAULT_AGENTS_TEMPLATE
    domains: Tuple[DomainRule, ...] = ()
    if source_dir is not None:
        resolved_source = source_dir.resolve()
        template_file = resolved_source / "templates" / "AGENTS.md"
        if template_file.is_file():
            template_text = template_file.read_text(encoding="utf-8-sig")
        domains_dir = resolved_source / "rules" / "domains"
        if domains_dir.is_dir():
            domains = tuple(
                (p.name, p.read_text(encoding="utf-8-sig"))
                for p in sorted(domains_dir.glob("*.md"), key=lambda path: path.name)
            )

    agents_md = resolved_project / "AGENTS.md"
    if agents_md.exists():
        actions.append(f"{prefix}Keep existing: {agents_md}")
    else:
        actions.append(f"{prefix}Create: {agents_md}")
        if not dry_run:
            resolved_project.mkdir(parents=True, exist_ok=True)
            agents_md.write_text(template_text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")

    claude_md = resolved_project / "CLAUDE.md"
    if claude_md.exists():
        actions.append(f"{prefix}Keep existing: {claude_md}")
    else:
        actions.append(f"{prefix}Create thin pointer: {claude_md} (@AGENTS.md)")
        if not dry_run:
            resolved_project.mkdir(parents=True, exist_ok=True)
            claude_md.write_text("@AGENTS.md\n", encoding="utf-8", newline="\n")

    cursor_rules_dir = resolved_project / ".cursor" / "rules"
    for fname, raw in domains:
        mdc_name = Path(fname).with_suffix(".mdc").name
        mdc_path = cursor_rules_dir / mdc_name
        rendered = render_cursor_mdc(raw)
        if mdc_path.exists():
            try:
                existing = mdc_path.read_text(encoding="utf-8")
            except OSError:
                existing = ""
            if existing == rendered:
                actions.append(f"{prefix}Unchanged Cursor rule: {mdc_path}")
                continue
            if not is_managed_content(existing):
                actions.append(f"{prefix}Keep unmanaged Cursor rule: {mdc_path}")
                continue
        actions.append(f"{prefix}Write Cursor rule: {mdc_path}")
        if not dry_run:
            cursor_rules_dir.mkdir(parents=True, exist_ok=True)
            mdc_path.write_text(rendered, encoding="utf-8", newline="\n")

    return actions
