"""Markdown, YAML frontmatter, and Cursor .mdc rendering helpers."""

from __future__ import annotations

import re
from typing import Dict, Optional, Tuple

MANAGED_MARKER = "<!-- managed-by: agent-sync -->"
KNOWN_MANAGED_MARKERS = (
    MANAGED_MARKER,
    "<!-- managed-by: agent-dotfiles -->",
)

_FRONTMATTER_RE = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n?", flags=re.DOTALL)


def is_managed_content(text: str) -> bool:
    """Return True if text carries any recognized managed-file marker."""
    return any(marker in text for marker in KNOWN_MANAGED_MARKERS)


def split_frontmatter(text: str) -> Tuple[Optional[str], str]:
    """Return (frontmatter_without_delims, body) if YAML frontmatter exists."""
    cleaned = text.lstrip("\ufeff")
    match = _FRONTMATTER_RE.match(cleaned)
    if not match:
        return None, cleaned
    return match.group(1), cleaned[match.end() :].lstrip("\r\n")


def parse_frontmatter_fields(frontmatter: Optional[str]) -> Dict[str, str]:
    """Parse simple top-level `key: value` lines from YAML frontmatter."""
    meta: Dict[str, str] = {}
    if not frontmatter:
        return meta
    for line in frontmatter.splitlines():
        if ":" in line and not line[0].isspace():
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip()
    return meta


def render_plain_markdown(content: str, include_marker: bool = True) -> str:
    """Strip any frontmatter and render normalized LF markdown."""
    _, body = split_frontmatter(content)
    normalized = body.replace("\r\n", "\n").strip() + "\n"
    if include_marker:
        return f"{MANAGED_MARKER}\n\n{normalized}"
    return normalized


def render_frontmatter_markdown(frontmatter: str, body: str) -> str:
    """Render markdown with preserved YAML frontmatter and managed marker."""
    fm = frontmatter.replace("\r\n", "\n").strip()
    clean_body = body.replace("\r\n", "\n").strip()
    return f"---\n{fm}\n---\n\n{MANAGED_MARKER}\n\n{clean_body}\n"


def render_cursor_mdc(content: str) -> str:
    """Convert a domain rule markdown file into Cursor `.mdc` format."""
    fm_raw, body = split_frontmatter(content)
    meta = parse_frontmatter_fields(fm_raw)
    lines = []
    if meta.get("description"):
        lines.append(f"description: {meta['description']}")
    if meta.get("globs"):
        lines.append(f"globs: {meta['globs']}")
    always_apply = "true" if meta.get("trigger") == "always_on" else "false"
    lines.append(f"alwaysApply: {always_apply}")
    return render_frontmatter_markdown("\n".join(lines), body)
