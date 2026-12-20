import json
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


COMMAND = Path(__file__).resolve().parents[1] / "skills/maintenance/scripts/sync-agent-skills"


class SkillSyncTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="skill-sync-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.home = self.root / "home"
        self.home.mkdir()
        self.config = self.root / "config/agents"
        self.config.mkdir(parents=True)
        self.framework = self.root / "data/agents/framework"
        self.skill(self.framework / "skills", "delegate")
        self.skill(self.config / "skills", "custom")
        self.state = self.root / "state/agents"
        self.manifest = self.state / "skill-links.json"
        self.env = dict(os.environ, HOME=str(self.home),
                        XDG_CONFIG_HOME=str(self.config.parent),
                        XDG_DATA_HOME=str(self.framework.parents[1]),
                        XDG_STATE_HOME=str(self.state.parent))

    def skill(self, directory, name):
        path = directory / name
        path.mkdir(parents=True)
        (path / "SKILL.md").write_text(f"Skill {name}\n")
        return path

    def sync(self, *args, success=True):
        result = subprocess.run([sys.executable, "-B", str(COMMAND), *args],
                                env=self.env, capture_output=True, text=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def claude(self, name):
        return self.home / ".claude/skills" / name

    def test_dry_run_writes_nothing(self):
        result = self.sync("--dry-run")
        self.assertIn("add:", result.stdout)
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertFalse(self.state.exists())

    def test_add_repeat_and_remove_owned_skill(self):
        self.sync()
        link = self.claude("custom")
        self.assertEqual(link.resolve(), self.config / "skills/custom")
        first = self.manifest.read_bytes()
        self.sync()
        self.assertEqual(self.manifest.read_bytes(), first)
        shutil.rmtree(self.config / "skills/custom")
        self.sync("--dry-run")
        self.assertTrue(link.is_symlink())
        self.sync()
        self.assertFalse(os.path.lexists(link))
        self.assertNotIn(str(link), json.loads(self.manifest.read_text())["links"])

    def test_existing_matching_links_are_not_adopted(self):
        link = self.claude("custom")
        link.parent.mkdir(parents=True)
        link.symlink_to(self.config / "skills/custom")
        self.sync()
        self.assertNotIn(str(link), json.loads(self.manifest.read_text())["links"])
        shutil.rmtree(self.config / "skills/custom")
        self.sync()
        self.assertTrue(link.is_symlink())

    def test_retry_keeps_ownership_of_links_created_before_failure(self):
        module = runpy.run_path(str(COMMAND))
        create_link = Path.symlink_to

        def fail_second_link(path, *args, **kwargs):
            if path == self.claude("delegate"):
                raise OSError("simulated link creation failure")
            return create_link(path, *args, **kwargs)

        user_link = self.claude("independent")
        user_link.parent.mkdir(parents=True)
        user_link.symlink_to(self.config / "skills/custom")
        with patch.dict(os.environ, self.env), patch.object(Path, "symlink_to", fail_second_link):
            with patch("builtins.print"):
                with self.assertRaisesRegex(OSError, "simulated link creation failure"):
                    module["sync"](False)

        first = self.claude("custom")
        owned = json.loads(self.manifest.read_text())["links"]
        self.assertEqual(owned, {str(first): str(self.config / "skills/custom")})
        self.sync()
        shutil.rmtree(self.config / "skills/custom")
        self.sync()
        self.assertFalse(os.path.lexists(first))
        self.assertTrue(user_link.is_symlink())

    def test_replaced_stale_link_is_preserved(self):
        self.sync()
        link = self.claude("custom")
        link.unlink()
        link.write_text("User replacement\n")
        shutil.rmtree(self.config / "skills/custom")
        self.sync()
        self.assertEqual(link.read_text(), "User replacement\n")
        self.assertNotIn(str(link), json.loads(self.manifest.read_text())["links"])

    def test_conflict_prevents_all_link_changes(self):
        link = self.claude("custom")
        link.parent.mkdir(parents=True)
        link.write_text("User file\n")
        result = self.sync(success=False)
        self.assertIn("no links changed", result.stderr)
        self.assertEqual(link.read_text(), "User file\n")
        self.assertFalse(self.claude("delegate").exists())
        self.assertFalse((self.home / ".codex").exists())

    def test_moving_framework_updates_owned_links(self):
        self.sync()
        old_framework = self.framework
        self.framework = self.root / "moved data/agents/framework"
        self.framework.parent.mkdir(parents=True)
        old_framework.rename(self.framework)
        self.env["XDG_DATA_HOME"] = str(self.framework.parents[1])
        self.sync()
        self.assertEqual(self.claude("delegate").resolve(), self.framework / "skills/delegate")
        for prefix in (".codex/skills", ".pi/agent/skills"):
            self.assertEqual((self.home / prefix / "framework").resolve(),
                             self.framework / "skills")

    def test_modified_owned_link_is_a_conflict_when_still_desired(self):
        self.sync()
        link = self.claude("custom")
        link.unlink()
        link.symlink_to("/unrelated/skill")
        self.sync(success=False)
        self.assertEqual(os.readlink(link), "/unrelated/skill")

    def test_manifest_cannot_claim_paths_outside_harness_destinations(self):
        self.state.mkdir(parents=True)
        unrelated = self.root / "unrelated"
        unrelated.symlink_to("/somewhere")
        self.manifest.write_text(json.dumps({"version": 1, "links": {
            str(unrelated): "/somewhere"}}))
        self.sync(success=False)
        self.assertTrue(unrelated.is_symlink())

    def test_duplicate_names_and_reserved_claude_directory_are_rejected(self):
        self.skill(self.config / "skills", "delegate")
        self.sync(success=False)
        shutil.rmtree(self.config / "skills/delegate")
        self.skill(self.config / "skills", "synced")
        self.sync(success=False)
        self.assertFalse((self.home / ".claude").exists())

    def test_unrelated_claude_skills_are_preserved(self):
        unrelated = self.claude("synced")
        unrelated.mkdir(parents=True)
        marker = unrelated / "user.md"
        marker.write_text("Managed by Claude\n")
        self.sync()
        self.assertEqual(marker.read_text(), "Managed by Claude\n")


if __name__ == "__main__":
    unittest.main()
