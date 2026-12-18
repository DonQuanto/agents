import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1]


class InstallationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="agents-test-")
        self.addCleanup(self.temporary.cleanup)
        root = Path(self.temporary.name).resolve()
        self.home = root / "home"
        self.home.mkdir()
        self.repo = root / "checkout with spaces"
        self.repo.mkdir()
        for name in ("framework", "roles", "bin", "domains", "docs"):
            shutil.copytree(SOURCE / name, self.repo / name)
        for name in ("README.md", "LICENSE", "todo.md"):
            shutil.copy2(SOURCE / name, self.repo / name)
        for name in ("delegate", "executive"):
            shutil.copytree(SOURCE / "skills" / name, self.repo / "skills" / name)
        shutil.copy2(SOURCE / "install.sh", self.repo / "install.sh")
        self.config = root / "configuration" / "agents"
        self.installed = root / "data/agents/framework"
        self.env = dict(os.environ, HOME=str(self.home),
                        XDG_CONFIG_HOME=str(self.config.parent),
                        XDG_DATA_HOME=str(root / "data"),
                        XDG_STATE_HOME=str(root / "state"))

    def install(self):
        return subprocess.run(["bash", str(self.repo / "install.sh")],
                              env=self.env, capture_output=True, text=True)

    def prompt(self, request=None):
        if request is None:
            request = {"role": "scout", "brief": {
                "question": "Locate the API", "scope": "Project only",
                "deliverable": "File evidence", "allowed_actions": "Read only"}}
        return subprocess.run(
            [str(self.home / ".local/bin/build-subagent-prompt")],
            input=json.dumps(request), env=self.env, capture_output=True, text=True)

    def test_install_and_repeat_preserve_personal_files(self):
        personal = self.config / "skills" / "custom"
        personal.mkdir(parents=True)
        (personal / "SKILL.md").write_text("Personal skill\n")
        policies = self.config / "policies"
        policies.mkdir()
        (policies / "approvals.md").write_text("My approvals\n")
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(self.install().returncode, 0)
        self.assertFalse(self.config.is_symlink())
        self.assertFalse((self.config / "config.json").exists())
        self.assertTrue((self.installed / "roles/scout.md").is_file())
        for prefix in (".codex/skills", ".pi/agent/skills"):
            self.assertEqual((self.home / prefix / "personal").resolve(),
                             self.config / "skills")
            self.assertEqual((self.home / prefix / "framework").resolve(),
                             self.installed / "skills")
        self.assertEqual((self.home / ".claude/skills/custom").resolve(), personal)
        self.assertEqual((personal / "SKILL.md").read_text(), "Personal skill\n")
        sync = self.home / ".local/bin/sync-agent-skills"
        result = subprocess.run([str(sync), "--dry-run"], env=self.env,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((policies / "approvals.md").read_text(), "My approvals\n")
        result = self.prompt()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("### Allowed actions\n\nRead only", result.stdout)

    def test_existing_startup_file_is_preserved(self):
        startup = self.home / ".codex/AGENTS.md"
        startup.parent.mkdir()
        startup.write_text("User startup\n")
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Preserved personal startup instructions", result.stdout)
        self.assertEqual(startup.read_text(), "User startup\n")

    def test_skill_name_collision_is_rejected(self):
        collision = self.config / "skills/delegate"
        collision.mkdir(parents=True)
        (collision / "SKILL.md").write_text("Personal delegate\n")
        result = self.install()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Conflicting personal and framework skill", result.stderr)
        self.assertFalse((self.home / ".codex").exists())

    def test_legacy_config_symlink_is_preserved_and_rejected(self):
        self.config.parent.mkdir()
        self.config.symlink_to(self.repo, target_is_directory=True)
        result = self.install()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Configuration must be a real directory", result.stderr)
        self.assertTrue(self.config.is_symlink())

    def test_claude_conflicting_link_is_preserved(self):
        link = self.home / ".claude/skills/delegate"
        link.parent.mkdir(parents=True)
        link.symlink_to("/unrelated/user/skill")
        result = self.install()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(os.readlink(link), "/unrelated/user/skill")

    def test_relative_xdg_config_uses_default(self):
        self.env["XDG_CONFIG_HOME"] = "relative"
        self.assertEqual(self.install().returncode, 0)
        self.assertTrue((self.home / ".config/agents/policies").is_dir())
        self.assertFalse((self.home / ".config/agents/config.json").exists())
        self.assertEqual(self.prompt().returncode, 0)

    def test_obsolete_config_does_not_select_framework(self):
        self.assertEqual(self.install().returncode, 0)
        (self.config / "config.json").write_text('{"framework_path": "/missing"}')
        self.assertEqual(self.prompt().returncode, 0)
        self.assertEqual(self.install().returncode, 0)

    def test_tools_work_without_development_checkout(self):
        self.assertEqual(self.install().returncode, 0)
        self.repo.rename(self.repo.with_name("moved checkout"))
        self.assertEqual(self.prompt().returncode, 0)
        result = subprocess.run([str(self.home / ".local/bin/sync-agent-skills"), "--dry-run"],
                                env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_changed_installed_builder_is_preserved(self):
        self.assertEqual(self.install().returncode, 0)
        builder = self.home / ".local/bin/build-subagent-prompt"
        builder.write_text("User builder\n")
        result = self.install()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Modified or untracked installed framework files", result.stderr)
        self.assertEqual(builder.read_text(), "User builder\n")

    def test_reinstall_updates_and_removes_assets_without_changing_personal_data(self):
        self.assertEqual(self.install().returncode, 0)
        personal = self.config / "policies/approvals.md"
        personal.write_text("Personal policy\n")
        memory = Path(self.env["XDG_DATA_HOME"]) / "agents/memory.txt"
        memory.write_text("Durable knowledge\n")
        state = Path(self.env["XDG_STATE_HOME"]) / "agents/session.txt"
        state.write_text("Session state\n")
        skill = self.repo / "skills/delegate/SKILL.md"
        skill.write_text(skill.read_text() + "\nUpdated skill\n")
        obsolete = self.repo / "roles/reviewer.md"
        obsolete.unlink()
        self.assertEqual(self.install().returncode, 0)
        self.assertIn("Updated skill", (self.installed / "skills/delegate/SKILL.md").read_text())
        self.assertFalse((self.installed / "roles/reviewer.md").exists())
        self.assertEqual(personal.read_text(), "Personal policy\n")
        self.assertEqual(memory.read_text(), "Durable knowledge\n")
        self.assertEqual(state.read_text(), "Session state\n")

    def test_untracked_installed_files_are_preserved(self):
        self.assertEqual(self.install().returncode, 0)
        untracked = self.installed / "personal.txt"
        untracked.write_text("Keep me\n")
        self.assertNotEqual(self.install().returncode, 0)
        self.assertEqual(untracked.read_text(), "Keep me\n")

    def test_unmanaged_installation_directory_is_preserved(self):
        self.installed.mkdir(parents=True)
        untracked = self.installed / "personal.txt"
        untracked.write_text("Keep me\n")
        self.assertNotEqual(self.install().returncode, 0)
        self.assertEqual(untracked.read_text(), "Keep me\n")

    def test_retry_recovers_after_old_installation_was_moved_aside(self):
        initial = self.install()
        self.assertEqual(initial.returncode, 0, initial.stderr)
        backup = self.installed.with_name(".framework-old-interrupted")
        self.installed.rename(backup)
        retry = self.install()
        self.assertEqual(retry.returncode, 0, retry.stderr)
        self.assertTrue((backup / "roles/scout.md").is_file())
        self.assertEqual(self.prompt().returncode, 0)

    def test_relative_xdg_data_and_state_use_defaults(self):
        self.env["XDG_DATA_HOME"] = "relative"
        self.env["XDG_STATE_HOME"] = "relative"
        self.assertEqual(self.install().returncode, 0)
        self.assertTrue((self.home / ".local/share/agents/framework/roles/scout.md").is_file())
        self.assertTrue((self.home / ".local/state/agents/skill-links.json").is_file())
        self.assertEqual(self.prompt().returncode, 0)


if __name__ == "__main__":
    unittest.main()
