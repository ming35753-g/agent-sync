"""Unit tests for built-in agent adapters and installation detection."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from agent_sync.adapters import ADAPTERS, SUPPORTED_AGENTS, detect_installed_agents, get_adapter
from agent_sync.engine import SyncContext, load_rules

STARTER_DIR = Path(__file__).resolve().parent.parent / "examples" / "starter"


class TestAdapters(unittest.TestCase):
    def test_all_13_adapters_registered(self) -> None:
        self.assertEqual(len(SUPPORTED_AGENTS), 13)
        self.assertEqual(set(SUPPORTED_AGENTS), set(ADAPTERS.keys()))
        for name in SUPPORTED_AGENTS:
            adapter = get_adapter(name)
            self.assertEqual(adapter.name, name)
            self.assertTrue(adapter.display_name)

    def test_unknown_adapter_raises_value_error(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unsupported agent"):
            get_adapter("nonexistent-agent")

    def test_auto_detect_only_returns_installed_agents(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            (home / ".codex").mkdir()
            (home / ".grok").mkdir()

            with mock.patch("shutil.which", return_value=None):
                detected = detect_installed_agents(home)

            self.assertEqual(detected, ["common", "codex", "grok"])

    def test_sync_all_agents_preserves_client_personal_settings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            # Pre-populate client-specific config files and local-only skill
            agy_cfg = home / ".gemini" / "config" / "config.json"
            agy_cfg.parent.mkdir(parents=True)
            original_agy_cfg = json.dumps({"theme": "dark", "plugins": {"demo": "1.0.0"}})
            agy_cfg.write_text(original_agy_cfg, encoding="utf-8")

            codex_cfg = home / ".codex" / "config.toml"
            codex_cfg.parent.mkdir(parents=True)
            original_codex_cfg = 'model = "gpt-5"\n'
            codex_cfg.write_text(original_codex_cfg, encoding="utf-8")

            local_skill = home / ".codex" / "skills" / "company-private-skill" / "SKILL.md"
            local_skill.parent.mkdir(parents=True)
            local_skill.write_text("# Private skill\n", encoding="utf-8")

            rules = load_rules(STARTER_DIR)
            ctx = SyncContext(source_dir=STARTER_DIR, home=home, organize=False)
            for agent in SUPPORTED_AGENTS:
                ctx.sync_agent(agent, rules)

            # Client configs and unmanaged local skills stay untouched
            self.assertEqual(agy_cfg.read_text(encoding="utf-8"), original_agy_cfg)
            self.assertEqual(codex_cfg.read_text(encoding="utf-8"), original_codex_cfg)
            self.assertEqual(local_skill.read_text(encoding="utf-8"), "# Private skill\n")

            # Verify expected outputs across all agents
            expected_paths = [
                ".agents/AGENTS.md",
                ".agents/skills/code-review-checklist/SKILL.md",
                ".codex/AGENTS.md",
                ".codex/skills/code-review-checklist/SKILL.md",
                ".claude/CLAUDE.md",
                ".claude/skills/code-review-checklist/SKILL.md",
                ".gemini/config/rules/workflow.md",
                ".gemini/config/rules/python.md",
                ".gemini/config/rules/frontend.md",
                ".gemini/config/rules/sql-migration.md",
                ".gemini/config/skills/code-review-checklist/SKILL.md",
                ".gemini/GEMINI.md",
                ".config/opencode/AGENTS.md",
                ".grok/AGENTS.md",
                ".grok/rules/python.md",
                ".muse/AGENTS.md",
                ".codeium/windsurf/memories/global_rules.md",
                ".windsurf/rules/frontend.md",
                "Documents/Cline/Rules/workflow.md",
                "Documents/Cline/Rules/python.md",
                ".roo/rules/workflow.md",
                ".roo/rules/sql-migration.md",
                ".copilot/copilot-instructions.md",
            ]
            for rel in expected_paths:
                self.assertTrue((home / rel).is_file(), f"Expected synced file: {rel}")

            # Verify Antigravity frontmatter preservation
            wf = (home / ".gemini" / "config" / "rules" / "workflow.md").read_text(encoding="utf-8")
            self.assertTrue(wf.startswith("---\ntrigger: always_on\n---"))
            py_rule = (home / ".gemini" / "config" / "rules" / "python.md").read_text(encoding="utf-8")
            self.assertIn("trigger: glob", py_rule)
            self.assertIn('globs: "**/*.py"', py_rule)


if __name__ == "__main__":
    unittest.main()
