"""End-to-end CLI tests for agent-sync subcommands."""

from __future__ import annotations

import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from agent_sync.cli import main
from agent_sync.formats import MANAGED_MARKER

STARTER_DIR = Path(__file__).resolve().parent.parent / "examples" / "starter"


class TestCLI(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.source = self.root / "source"
        shutil.copytree(STARTER_DIR, self.source)
        self.home = self.root / "home"
        self.home.mkdir()

    def run_cli(self, *args: str, expected_rc: int = 0) -> tuple[str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = main(list(args))
        self.assertEqual(rc, expected_rc, f"stdout={out.getvalue()}\nstderr={err.getvalue()}")
        return out.getvalue(), err.getvalue()

    def test_sync_and_status_json_roundtrip(self) -> None:
        self.run_cli("sync", "--source", str(self.source), "--home", str(self.home), "--agents", "common,codex")
        out, _ = self.run_cli(
            "status", "--source", str(self.source), "--home", str(self.home), "--agents", "common,codex", "--json"
        )
        payload = json.loads(out)
        self.assertEqual(len(payload["agents"]), 2)
        for item in payload["agents"]:
            self.assertEqual(item["overall"], "synced")
            self.assertEqual(item["skills"]["installed"], 1)

    def test_list_agents_json(self) -> None:
        (self.home / ".codex").mkdir()
        with mock.patch("shutil.which", return_value=None):
            out, _ = self.run_cli("list-agents", "--home", str(self.home), "--json")
        rows = json.loads(out)
        self.assertEqual(len(rows), 13)
        by_name = {row["name"]: row for row in rows}
        self.assertTrue(by_name["common"]["installed"])
        self.assertTrue(by_name["codex"]["installed"])
        self.assertFalse(by_name["claude"]["installed"])

    def test_organize_subcommand_classifies_skills_without_installing(self) -> None:
        incoming = self.source / "skills" / "landing-page"
        incoming.mkdir(parents=True)
        (incoming / "SKILL.md").write_text("---\nname: landing-page\ndescription: Web UI\n---\n", encoding="utf-8")

        out, _ = self.run_cli("organize", "--source", str(self.source), "--dry-run")
        self.assertIn("Classify:", out)
        self.assertTrue(incoming.is_dir())

        self.run_cli("organize", "--source", str(self.source))
        self.assertTrue((self.source / "skills" / "ui" / "landing-page" / "SKILL.md").is_file())

    def test_export_cursor_strips_marker(self) -> None:
        out, _ = self.run_cli("export-cursor", "--source", str(self.source))
        self.assertIn("Engineering & Collaboration Guidelines", out)
        self.assertNotIn(MANAGED_MARKER, out)

    def test_init_project_cli(self) -> None:
        repo = self.root / "demo-project"
        self.run_cli("init-project", str(repo), "--source", str(self.source))
        self.assertTrue((repo / "AGENTS.md").is_file())
        self.assertTrue((repo / "CLAUDE.md").is_file())
        self.assertTrue((repo / ".cursor" / "rules" / "python.mdc").is_file())

    def test_unknown_agent_returns_exit_code_2(self) -> None:
        _, err = self.run_cli(
            "sync", "--source", str(self.source), "--home", str(self.home), "--agents", "invalid-tool", expected_rc=2
        )
        self.assertIn("Unknown agent(s): invalid-tool", err)


if __name__ == "__main__":
    unittest.main()
