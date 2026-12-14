"""Skill discovery, automatic categorization, and safety validation."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from agent_sync.formats import split_frontmatter

DEFAULT_SKILL_CATEGORIES: Tuple[str, ...] = ("ui", "game", "game-ui", "tools")

_GAME_RE = re.compile(
    r"\b(games?|gaming|gamedev|gameplay|unity|godot|cocos|unreal|phaser|level design)\b|游戏|玩法|关卡",
    re.ASCII,
)
_UI_RE = re.compile(
    r"\b(ui|ux|gui|frontend|front end|web design|landing page|design system|css|tailwind)\b"
    r"|界面|前端|网页设计|交互设计|落地页|设计系统",
    re.ASCII,
)
_HUD_RE = re.compile(r"\bhud\b", re.ASCII)
_DESC_RE = re.compile(r"^description:[ \t]*(.*(?:\n[ \t]+.*)*)", re.MULTILINE)


def category_for_text(text: str) -> Optional[str]:
    """Infer a skill category from normalized folder name or short description."""
    normalized = text.casefold().replace("-", " ").replace("_", " ")
    has_game = bool(_GAME_RE.search(normalized))
    has_ui = bool(_UI_RE.search(normalized))
    if (has_game and has_ui) or _HUD_RE.search(normalized):
        return "game-ui"
    if has_game:
        return "game"
    if has_ui:
        return "ui"
    return None


def infer_skill_category(folder: Path) -> str:
    """Use the folder name first, then YAML description; never inspect body examples."""
    category = category_for_text(folder.name)
    if category:
        return category
    skill_file = folder / "SKILL.md"
    if skill_file.is_file():
        header, _ = split_frontmatter(skill_file.read_text(encoding="utf-8-sig"))
        description = _DESC_RE.search(header or "")
        if description:
            return category_for_text(description.group(1)) or "tools"
    return "tools"


def _is_within(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def plan_skills(
    root: Path,
    categories: Sequence[str] = DEFAULT_SKILL_CATEGORIES,
) -> List[Tuple[Path, Path]]:
    """Validate all skills and compute (source_dir, target_dir) classification pairs.

    Raises ValueError on symlinks, path escapes, duplicate case-insensitive skill
    names, invalid category directories, or pre-existing destination conflicts.
    """
    if root.is_symlink():
        raise ValueError(f"Expected a local skills directory (symlink refused): {root}")
    if not root.is_dir():
        return []

    root_resolved = root.resolve()
    category_set = set(categories)
    plan: List[Tuple[Path, Path]] = []
    seen_names: Dict[str, Path] = {}

    for entry in sorted(root.iterdir(), key=lambda p: p.name):
        grouped = entry.name in category_set
        if grouped:
            if (
                entry.is_symlink()
                or not entry.is_dir()
                or not _is_within(entry, root_resolved)
                or (entry / "SKILL.md").exists()
            ):
                raise ValueError(f"Invalid category directory: {entry}")
            candidates = sorted(entry.iterdir(), key=lambda p: p.name)
        else:
            candidates = [entry]

        for folder in candidates:
            if folder.name.startswith(".") or folder.name.startswith("__"):
                continue
            if folder.is_symlink():
                # Reject symlinks that look like skills or shared directories.
                if folder.name.startswith("_") or (folder.is_dir() and (folder / "SKILL.md").is_file()):
                    raise ValueError(f"Expected a local skill directory (symlink refused): {folder}")
                continue
            if not folder.is_dir():
                continue
            if not (folder / "SKILL.md").is_file() and not folder.name.startswith("_"):
                continue
            if not _is_within(folder, root_resolved):
                raise ValueError(f"Skill directory escapes skills root: {folder}")

            key = folder.name.casefold()
            if key in seen_names:
                raise ValueError(f"Duplicate skill directory: {seen_names[key]} and {folder}")
            seen_names[key] = folder

            target = folder if grouped else root / infer_skill_category(folder) / folder.name
            if target != folder and (target.exists() or target.is_symlink()):
                raise ValueError(f"Skill destination already exists: {target}")
            plan.append((folder, target))

    return plan
