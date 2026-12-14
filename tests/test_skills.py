"""Unit tests for skill categorization and safety guards."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from agent_sync.skills import category_for_text, infer_skill_category, plan_skills


class TestSkillPlanning(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.skills = self.root / "skills"
        self.skills.mkdir()

    def add_skill(self, rel_path: str, description: str = "A helper") -> Path:
        folder = self.skills / rel_path
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text(
            f"---\nname: {folder.name}\ndescription: {description}\n---\nExample: game UI HUD\n",
            encoding="utf-8",
        )
        return folder

    def test_category_inference_prioritizes_folder_name_over_description(self) -> None:
        self.assertEqual(category_for_text("frontend-design"), "ui")
        self.assertEqual(category_for_text("game-ui-workflow"), "game-ui")
        self.assertEqual(category_for_text("hud-overlay"), "game-ui")
        self.assertEqual(category_for_text("little-game"), "game")
        self.assertIsNone(category_for_text("pdf-merge"))

        folder = self.add_skill("frontend-design", "Includes game marketing sites")
        self.assertEqual(infer_skill_category(folder), "ui")

        multiline = self.add_skill("panels", ">-\n  Build game UI\n  for multiple viewports")
        self.assertEqual(infer_skill_category(multiline), "game-ui")

        neutral = self.add_skill("pdf-merge", "Merge PDF files")
        self.assertEqual(infer_skill_category(neutral), "tools")

    def test_plan_skills_detects_case_insensitive_duplicates(self) -> None:
        self.add_skill("game/quiz")
        self.add_skill("tools/Quiz")
        with self.assertRaisesRegex(ValueError, "Duplicate skill directory"):
            plan_skills(self.skills)

    def test_plan_skills_rejects_existing_destination_conflict(self) -> None:
        self.add_skill("pdf-merge", "Merge PDFs")
        dest = self.skills / "tools" / "pdf-merge"
        dest.mkdir(parents=True)
        (dest / "notes.txt").write_text("keep", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "already exists"):
            plan_skills(self.skills)

    def test_plan_skills_rejects_invalid_category_with_skill_md(self) -> None:
        cat = self.skills / "ui"
        cat.mkdir()
        (cat / "SKILL.md").write_text("# Invalid\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Invalid category directory"):
            plan_skills(self.skills)

    def test_plan_skills_refuses_symlinks(self) -> None:
        if not hasattr(os, "symlink"):
            self.skipTest("Platform does not support symlinks")
        external = self.root / "external-skill"
        external.mkdir()
        (external / "SKILL.md").write_text("# External\n", encoding="utf-8")
        link = self.skills / "linked-skill"
        try:
            link.symlink_to(external, target_is_directory=True)
        except OSError:
            self.skipTest("Symlink creation requires elevated privileges on this host")
        with self.assertRaisesRegex(ValueError, "symlink refused"):
            plan_skills(self.skills)

    def test_plan_skills_includes_shared_underscore_directories(self) -> None:
        shared = self.skills / "_game-ui-shared"
        shared.mkdir()
        (shared / "config.yaml").write_text("k: v\n", encoding="utf-8")
        plan = plan_skills(self.skills)
        self.assertEqual(len(plan), 1)
        src, dst = plan[0]
        self.assertEqual(src, shared)
        self.assertEqual(dst, self.skills / "game-ui" / "_game-ui-shared")


if __name__ == "__main__":
    unittest.main()
