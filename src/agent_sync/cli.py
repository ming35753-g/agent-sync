"""Command-line interface for agent-sync."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List, Optional, Sequence

from agent_sync import __version__
from agent_sync.adapters import ADAPTERS, SUPPORTED_AGENTS, detect_installed_agents
from agent_sync.engine import SyncContext, init_project, inspect_status, load_rules
from agent_sync.formats import render_plain_markdown


def _resolve_source(arg_source: Optional[str]) -> Path:
    raw = arg_source or os.environ.get("AGENT_SYNC_SOURCE") or "."
    return Path(raw).expanduser().resolve()


def _resolve_home(arg_home: Optional[str]) -> Path:
    return Path(arg_home).expanduser().resolve() if arg_home else Path.home().resolve()


def _resolve_targets(args: argparse.Namespace, home: Path) -> List[str]:
    if getattr(args, "all", False):
        return list(SUPPORTED_AGENTS)
    agents_arg = getattr(args, "agents", None)
    if agents_arg:
        targets = [item.strip().lower() for item in agents_arg.split(",") if item.strip()]
        unknown = [name for name in targets if name not in ADAPTERS]
        if unknown:
            raise ValueError(
                f"Unknown agent(s): {', '.join(unknown)}. Supported: {', '.join(SUPPORTED_AGENTS)}"
            )
        return targets
    return detect_installed_agents(home)


def _add_source_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--source",
        type=str,
        default=None,
        help="Path to the source rules/skills repository (defaults to $AGENT_SYNC_SOURCE or '.').",
    )


def _add_home_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--home",
        type=str,
        default=None,
        help="Override target home directory (useful for staging or tests).",
    )


def _add_target_selection(parser: argparse.ArgumentParser) -> None:
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--auto",
        action="store_true",
        help="Auto-detect installed agents on this machine (default).",
    )
    group.add_argument(
        "--all",
        action="store_true",
        help="Target all supported agents regardless of whether installed.",
    )
    group.add_argument(
        "--agents",
        type=str,
        help=f"Comma-separated list from: {', '.join(SUPPORTED_AGENTS)}",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-sync",
        description="Sync universal rules and skills across 13+ AI coding agents safely.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # sync
    sync_parser = subparsers.add_parser(
        "sync",
        help="Sync universal rules and skills to installed or selected agents.",
    )
    _add_source_option(sync_parser)
    _add_home_option(sync_parser)
    _add_target_selection(sync_parser)
    sync_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview planned actions without modifying any files.",
    )
    sync_parser.add_argument(
        "--no-organize",
        action="store_true",
        help="Install skills without reorganizing top-level folders in the source repo.",
    )
    sync_parser.add_argument(
        "--backup-dir",
        type=str,
        default=None,
        help="Directory for timestamped backups of pre-existing unmanaged files.",
    )

    # status
    status_parser = subparsers.add_parser(
        "status",
        help="Inspect installation and rule/skill drift across agents (read-only).",
    )
    _add_source_option(status_parser)
    _add_home_option(status_parser)
    _add_target_selection(status_parser)
    status_parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )

    # list-agents
    list_parser = subparsers.add_parser(
        "list-agents",
        help="List all built-in agent adapters and whether each is detected locally.",
    )
    _add_home_option(list_parser)
    list_parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )

    # organize
    org_parser = subparsers.add_parser(
        "organize",
        help="Classify top-level skill folders in the source repo without installing them.",
    )
    _add_source_option(org_parser)
    org_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview planned skill moves without modifying files.",
    )

    # init-project
    init_parser = subparsers.add_parser(
        "init-project",
        help="Bootstrap AGENTS.md, CLAUDE.md (@AGENTS.md), and .cursor/rules/*.mdc in a repo.",
    )
    init_parser.add_argument(
        "project_dir",
        type=str,
        help="Target repository directory to initialize.",
    )
    _add_source_option(init_parser)
    init_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview planned files without writing anything.",
    )

    # export-cursor
    cursor_parser = subparsers.add_parser(
        "export-cursor",
        help="Print normalized core rules (without markers) for pasting into Cursor User Rules.",
    )
    _add_source_option(cursor_parser)

    return parser


def _cmd_sync(args: argparse.Namespace) -> int:
    source = _resolve_source(args.source)
    home = _resolve_home(args.home)
    targets = _resolve_targets(args, home)
    backup_root = Path(args.backup_dir).expanduser().resolve() if args.backup_dir else None

    rules = load_rules(source)
    ctx = SyncContext(
        source_dir=source,
        home=home,
        dry_run=args.dry_run,
        backup_root=backup_root,
        organize=not args.no_organize,
    )

    needs_skills = any(ADAPTERS[name].skills_dir is not None for name in targets)
    if needs_skills:
        ctx.organize_skills()

    print(f"Source repo: {source}")
    print(f"Target home: {home}")
    print(f"Selected agents: {', '.join(targets)}")
    for agent in targets:
        ctx.sync_agent(agent, rules)

    for action in ctx.actions:
        print(f"  - {action}")
    if ctx.notes:
        print("\nNotes:")
        for note in ctx.notes:
            print(f"  * {note}")
    return 0


def _cmd_status(args: argparse.Namespace) -> int:
    source = _resolve_source(args.source)
    home = _resolve_home(args.home)
    targets = _resolve_targets(args, home)
    statuses = inspect_status(source, home, agents=targets)

    if args.json:
        payload = {
            "source": str(source),
            "home": str(home),
            "agents": [item.to_dict() for item in statuses],
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print(f"Source repo: {source}")
    print(f"Target home: {home}")
    for item in statuses:
        badge = "installed" if item.installed else "not detected"
        summary = f"[{item.overall.upper()}] {item.agent} ({item.display_name}, {badge})"
        if item.skills_dir is not None:
            summary += f" | skills: {item.installed_skills}/{item.expected_skills}"
        print(summary)
        for file_state in item.files:
            print(f"    {file_state.state:9s}  {file_state.path}")
        if item.missing_skills:
            print(f"    missing skills: {', '.join(item.missing_skills)}")
    return 0


def _cmd_list_agents(args: argparse.Namespace) -> int:
    home = _resolve_home(args.home)
    detected = set(detect_installed_agents(home))
    rows = []
    for name in SUPPORTED_AGENTS:
        adapter = ADAPTERS[name]
        rows.append(
            {
                "name": adapter.name,
                "display_name": adapter.display_name,
                "installed": adapter.name in detected,
                "supports_skills": adapter.supports_skills,
                "supports_domain_rules": adapter.supports_domain_rules,
                "description": adapter.description,
            }
        )
    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
        return 0

    print(f"{'AGENT':<12} {'DETECTED':<10} {'SKILLS':<8} {'DOMAINS':<9} DESCRIPTION")
    for row in rows:
        print(
            f"{row['name']:<12} "
            f"{('yes' if row['installed'] else 'no'):<10} "
            f"{('yes' if row['supports_skills'] else 'no'):<8} "
            f"{('yes' if row['supports_domain_rules'] else 'no'):<9} "
            f"{row['description']}"
        )
    return 0


def _cmd_organize(args: argparse.Namespace) -> int:
    source = _resolve_source(args.source)
    ctx = SyncContext(source_dir=source, home=Path.home(), dry_run=args.dry_run, organize=True)
    ctx.organize_skills()
    if not ctx.actions:
        print("All skills are already organized.")
    else:
        for action in ctx.actions:
            print(action)
    return 0


def _cmd_init_project(args: argparse.Namespace) -> int:
    project_dir = Path(args.project_dir).expanduser().resolve()
    source: Optional[Path] = None
    if args.source or os.environ.get("AGENT_SYNC_SOURCE"):
        source = _resolve_source(args.source)
    elif (Path.cwd() / "templates" / "AGENTS.md").is_file() or (Path.cwd() / "rules" / "domains").is_dir():
        source = Path.cwd().resolve()

    for line in init_project(project_dir, source_dir=source, dry_run=args.dry_run):
        print(line)
    return 0


def _cmd_export_cursor(args: argparse.Namespace) -> int:
    source = _resolve_source(args.source)
    rules = load_rules(source)
    sys.stdout.write(render_plain_markdown(rules.core, include_marker=False))
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    handlers = {
        "sync": _cmd_sync,
        "status": _cmd_status,
        "list-agents": _cmd_list_agents,
        "organize": _cmd_organize,
        "init-project": _cmd_init_project,
        "export-cursor": _cmd_export_cursor,
    }
    try:
        return handlers[args.command](args)
    except (ValueError, FileNotFoundError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
