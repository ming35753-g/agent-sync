"""Unit tests for markdown, frontmatter, and Cursor .mdc rendering."""

from __future__ import annotations

import unittest

from agent_sync.formats import (
    MANAGED_MARKER,
    is_managed_content,
    parse_frontmatter_fields,
    render_cursor_mdc,
    render_frontmatter_markdown,
    render_plain_markdown,
    split_frontmatter,
)


class TestFormats(unittest.TestCase):
    def test_split_frontmatter_handles_bom_and_crlf(self) -> None:
        raw = "\ufeff---\r\ntrigger: glob\r\nglobs: \"**/*.py\"\r\n---\r\n\r\n# Body\r\nLine 2\r\n"
        fm, body = split_frontmatter(raw)
        self.assertEqual(fm, 'trigger: glob\r\nglobs: "**/*.py"')
        self.assertEqual(body, "# Body\r\nLine 2\r\n")

    def test_split_frontmatter_returns_none_when_absent(self) -> None:
        fm, body = split_frontmatter("# Heading\nText\n")
        self.assertIsNone(fm)
        self.assertEqual(body, "# Heading\nText\n")

    def test_render_plain_markdown_normalizes_line_endings_and_marker(self) -> None:
        raw = "---\ntrigger: always_on\n---\n\n# Core\r\nRule 1\r\n"
        rendered = render_plain_markdown(raw)
        self.assertEqual(rendered, f"{MANAGED_MARKER}\n\n# Core\nRule 1\n")
        self.assertEqual(render_plain_markdown(raw, include_marker=False), "# Core\nRule 1\n")

    def test_render_cursor_mdc_maps_trigger_and_globs(self) -> None:
        domain = (
            "---\n"
            "trigger: glob\n"
            'globs: "**/*.py"\n'
            "description: Python rules\n"
            "---\n\n"
            "# Python\n"
        )
        mdc = render_cursor_mdc(domain)
        self.assertIn("description: Python rules", mdc)
        self.assertIn('globs: "**/*.py"', mdc)
        self.assertIn("alwaysApply: false", mdc)
        self.assertIn(MANAGED_MARKER, mdc)

        always_on = "---\ntrigger: always_on\ndescription: Global\n---\n\n# Always\n"
        self.assertIn("alwaysApply: true", render_cursor_mdc(always_on))

    def test_parse_frontmatter_ignores_indented_continuation_lines(self) -> None:
        meta = parse_frontmatter_fields("description: >-\n  indented: value\ntrigger: glob")
        self.assertEqual(meta["trigger"], "glob")
        self.assertNotIn("indented", meta)

    def test_is_managed_content_recognizes_current_and_legacy_markers(self) -> None:
        self.assertTrue(is_managed_content(f"{MANAGED_MARKER}\n# Rules\n"))
        self.assertTrue(is_managed_content("<!-- managed-by: agent-dotfiles -->\n# Rules\n"))
        self.assertFalse(is_managed_content("# Hand-written rules\n"))

    def test_render_frontmatter_markdown_wraps_cleanly(self) -> None:
        out = render_frontmatter_markdown("trigger: model_decision", "# SQL")
        self.assertTrue(out.startswith("---\ntrigger: model_decision\n---\n\n"))
        self.assertTrue(out.endswith("# SQL\n"))


if __name__ == "__main__":
    unittest.main()
