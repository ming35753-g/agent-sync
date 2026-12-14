"""Unit tests for SyncContext, backups, drift inspection, and project init."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from agent_sync.engine import SyncContext, init_project, inspect_status, load_rules

STARTER_DIR = Path(__file__).resolve().parent.parent / "examples" / "starter"


class TestEngine(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.source = self.root / "source"
        shutil.copytree(STARTER_DIR, self.source)
        self.home = self.root / "home"
        self.home.mkdir()

    def test_backup_unmanaged_and_idempotent_rerun(self) -> None:
        target = self.home / ".codex" / "AGENTS.md"
        target.parent.mkdir(parents=True)
        target.write_text("# Old custom rules\n", encoding="utf-8")

        rules = load_rules(self.source)
        ctx = SyncContext(source_dir=self.source, home=self.home)
        ctx.sync_agent("codex", rules)

        backups = list((self.home / ".agent-sync-backups").glob("*/.codex/AGENTS.md"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(encoding="utf-8"), "# Old custom rules\n")

        # Second run is idempotent and does not produce another backup
        ctx2 = SyncContext(source_dir=self.source, home=self.home)
        ctx2.sync_agent("codex", rules)
        self.assertTrue(any("Unchanged:" in line for line in ctx2.actions))
        self.assertEqual(len(list((self.home / ".agent-sync-backups").glob("*/.codex/AGENTS.md"))), 1)

    def test_legacy_marker_is_upgraded_without_backup(self) -> None:
        target = self.home / ".codex" / "AGENTS.md"
        target.parent.mkdir(parents=True)
        target.write_text("<!-- managed-by: agent-dotfiles -->\n\n# Old managed\n", encoding="utf-8")

        rules = load_rules(self.source)
        ctx = SyncContext(source_dir=self.source, home=self.home)
        ctx.sync_agent("codex", rules)

        self.assertFalse((self.home / ".agent-sync-backups").exists())
        self.assertIn("<!-- managed-by: agent-sync -->", target.read_text(encoding="utf-8"))

    def test_dry_run_makes_zero_writes(self) -> None:
        incoming = self.source / "skills" / "landing-page"
        incoming.mkdir(parents=True)
        (incoming / "SKILL.md").write_text("---\nname: landing-page\ndescription: Web UI\n---\n", encoding="utf-8")

        rules = load_rules(self.source)
        ctx = SyncContext(source_dir=self.source, home=self.home, dry_run=True)
        ctx.sync_agent("codex", rules)

        self.assertEqual(list(self.home.iterdir()), [])
        self.assertTrue(incoming.is_dir())
        self.assertFalse((self.source / "skills" / "ui").exists())

    def test_inspect_status_reports_missing_synced_drifted_unmanaged(self) -> None:
        # Initially missing
        st_missing = inspect_status(self.source, self.home, agents=["codex"])[0]
        self.assertEqual(st_missing.overall, "missing")
        self.assertEqual(st_missing.missing_skills, ["code-review-checklist"])

        # After sync -> synced
        rules = load_rules(self.source)
        ctx = SyncContext(source_dir=self.source, home=self.home)
        ctx.sync_agent("codex", rules)
        st_synced = inspect_status(self.source, self.home, agents=["codex"])[0]
        self.assertEqual(st_synced.overall, "synced")
        self.assertEqual(st_synced.installed_skills, 1)

        # Modify managed file -> drifted
        codex_rules = self.home / ".codex" / "AGENTS.md"
        codex_rules.write_text(codex_rules.read_text(encoding="utf-8") + "\n# extra\n", encoding="utf-8")
        st_drifted = inspect_status(self.source, self.home, agents=["codex"])[0]
        self.assertEqual(st_drifted.overall, "drifted")

        # Replace with unmanaged content -> unmanaged
        codex_rules.write_text("# Hand-written\n", encoding="utf-8")
        st_unmanaged = inspect_status(self.source, self.home, agents=["codex"])[0]
        self.assertEqual(st_unmanaged.overall, "unmanaged")

    def test_init_project_preserves_existing_agents_and_unmanaged_mdc(self) -> None:
        proj = self.root / "my-repo"
        proj.mkdir()
        (proj / "AGENTS.md").write_text("# Existing Repo Rules\n", encoding="utf-8")
        custom_mdc = proj / ".cursor" / "rules" / "python.mdc"
        custom_mdc.parent.mkdir(parents=True)
        custom_mdc.write_text("# Team custom Cursor rule\n", encoding="utf-8")

        actions = init_project(proj, source_dir=self.source)
        self.assertTrue(any("Keep existing:" in a for a in actions))
        self.assertTrue(any("Keep unmanaged Cursor rule:" in a for a in actions))
        self.assertEqual((proj / "AGENTS.md").read_text(encoding="utf-8"), "# Existing Repo Rules\n")
        self.assertEqual((proj / "CLAUDE.md").read_text(encoding="utf-8"), "@AGENTS.md\n")
        self.assertEqual(custom_mdc.read_text(encoding="utf-8"), "# Team custom Cursor rule\n")
        self.assertTrue((proj / ".cursor" / "rules" / "frontend.mdc").is_file())

    def test_init_project_works_without_source_dir(self) -> None:
        proj = self.root / "standalone-repo"
        actions = init_project(proj, source_dir=None)
        self.assertEqual(len(actions), 2)
        self.assertTrue((proj / "AGENTS.md").is_file())
        self.assertEqual((proj / "CLAUDE.md").read_text(encoding="utf-8"), "@AGENTS.md\n")

    def test_missing_core_rules_raises_helpful_error(self) -> None:
        empty = self.root / "empty-source"
        empty.mkdir()
        with self.assertRaisesRegex(FileNotFoundError, "Missing core rules file"):
            load_rules(empty)


if __name__ == "__main__":
    unittest.main()
