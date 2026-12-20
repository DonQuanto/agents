import hashlib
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
        for name in ("README.md", "LICENSE", "CHANGELOG.md", "version.txt", "todo.md"):
            shutil.copy2(SOURCE / name, self.repo / name)
        if (SOURCE / "VERSION").is_file():
            shutil.copy2(SOURCE / "VERSION", self.repo / "VERSION")
        for name in ("delegate", "executive", "maintenance"):
            shutil.copytree(SOURCE / "skills" / name, self.repo / "skills" / name)
        shutil.copy2(SOURCE / "install.sh", self.repo / "install.sh")
        self.config = root / "configuration" / "agents"
        self.installed = root / "data/agents/framework"
        self.receipt = self.installed / "install.json"
        self.launcher = self.home / ".local/bin/agents"
        self.env = dict(os.environ, HOME=str(self.home),
                        XDG_CONFIG_HOME=str(self.config.parent),
                        XDG_DATA_HOME=str(root / "data"),
                        XDG_STATE_HOME=str(root / "state"))

    def install(self):
        return subprocess.run(["bash", str(self.repo / "install.sh")],
                              env=self.env, capture_output=True, text=True)

    def prompt(self, request=None, command=None):
        if request is None:
            request = {"role": "scout", "brief": {
                "question": "Locate the API", "scope": "Project only",
                "deliverable": "File evidence", "allowed_actions": "Read only"}}
        return subprocess.run(
            command or [str(self.launcher), "build-subagent-prompt"],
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
        packaged = self.repo / "VERSION"
        expected_version = (packaged.read_text().strip() if packaged.is_file()
                            else self.repo.joinpath("version.txt").read_text().strip() + "-dev")
        self.assertEqual((self.installed / "VERSION").read_text().strip(), expected_version)
        self.assertEqual(json.loads(self.receipt.read_text()), {
            "install_dir": str(self.installed),
            "bin_dir": str(self.launcher.parent),
        })
        self.assertFalse((self.installed / ".install-manifest.json").exists())
        for prefix in (".codex/skills", ".pi/agent/skills"):
            self.assertEqual((self.home / prefix / "personal").resolve(),
                             self.config / "skills")
            self.assertEqual((self.home / prefix / "framework").resolve(),
                             self.installed / "skills")
        self.assertEqual((self.home / ".claude/skills/custom").resolve(), personal)
        self.assertEqual((personal / "SKILL.md").read_text(), "Personal skill\n")
        self.assertEqual(list(self.launcher.parent.iterdir()), [self.launcher])
        self.assertEqual(self.launcher.resolve(), self.installed / "bin/agents")
        result = subprocess.run([str(self.launcher), "sync-skills", "--dry-run"], env=self.env,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Dry run: no files changed.", result.stdout)
        direct = subprocess.run(
            [str(self.home / ".claude/skills/maintenance/scripts/agents"), "sync-skills", "--dry-run"],
            env=self.env, capture_output=True, text=True,
        )
        self.assertEqual(direct.returncode, 0, direct.stderr)
        self.assertEqual(direct.stdout, result.stdout)
        catalog = subprocess.run([str(self.launcher), "roles", "list"], env=self.env,
                                 capture_output=True, text=True)
        self.assertEqual(catalog.returncode, 0, catalog.stderr)
        self.assertIn("scout", [entry["id"] for entry in json.loads(catalog.stdout)])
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
        result = subprocess.run([str(self.launcher), "sync-skills", "--dry-run"],
                                env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_changed_installed_builder_is_replaced(self):
        self.assertEqual(self.install().returncode, 0)
        script = "skills/delegate/scripts/build-subagent-prompt"
        builder = self.installed / script
        builder.write_text("User builder\n")
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(builder.read_bytes(), (self.repo / script).read_bytes())
        public = self.prompt()
        self.assertEqual(public.returncode, 0, public.stderr)
        for skill in (".codex/skills/framework/delegate", ".claude/skills/delegate",
                      ".pi/agent/skills/framework/delegate"):
            with self.subTest(skill=skill):
                direct = self.prompt(command=[str(self.home / skill / "scripts/build-subagent-prompt")])
                self.assertEqual(direct.returncode, 0, direct.stderr)
                self.assertEqual(direct.stdout, public.stdout)

    def test_upgrade_preserves_unrelated_entry_points(self):
        self.assertEqual(self.install().returncode, 0)
        command = self.launcher.parent / "build-subagent-prompt"
        command.write_text("Personal command\n")
        link = self.launcher.parent / "sync-agent-skills"
        link.symlink_to(command)
        self.assertEqual(self.install().returncode, 0)
        self.assertEqual(command.read_text(), "Personal command\n")
        self.assertEqual(link.resolve(), command)

    def test_existing_agents_command_blocks_installation(self):
        self.launcher.parent.mkdir(parents=True)
        self.launcher.write_text("Personal command\n")
        result = self.install()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Conflicting command entry point", result.stderr)
        self.assertEqual(self.launcher.read_text(), "Personal command\n")
        self.assertFalse(self.installed.exists())

    def test_launcher_help_and_unknown_command(self):
        self.assertEqual(self.install().returncode, 0)
        help_result = subprocess.run([str(self.launcher), "--help"], env=self.env,
                                     capture_output=True, text=True)
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn("Usage: agents", help_result.stdout)
        rejected = subprocess.run([str(self.launcher), "../install-agent-framework"],
                                  env=self.env, capture_output=True, text=True)
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("Unknown command", rejected.stderr)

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

    def test_untracked_installed_files_are_removed_without_following_symlinks(self):
        self.assertEqual(self.install().returncode, 0)
        untracked = self.installed / "personal.txt"
        untracked.write_text("Local framework edit\n")
        personal = self.config / "policies/approvals.md"
        personal.write_text("Keep me\n")
        link = self.installed / "policies"
        link.symlink_to(personal.parent, target_is_directory=True)
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(untracked.exists())
        self.assertFalse(link.is_symlink())
        self.assertEqual(personal.read_text(), "Keep me\n")

    def test_unmanaged_installation_directory_is_preserved(self):
        self.installed.mkdir(parents=True)
        untracked = self.installed / "personal.txt"
        untracked.write_text("Keep me\n")
        self.assertNotEqual(self.install().returncode, 0)
        self.assertEqual(untracked.read_text(), "Keep me\n")

    def test_installation_refuses_personal_paths_inside_framework(self):
        self.assertEqual(self.install().returncode, 0)
        for variable in ("XDG_CONFIG_HOME", "XDG_STATE_HOME"):
            with self.subTest(variable=variable):
                previous = self.env[variable]
                inside = self.installed / "personal"
                inside.mkdir(exist_ok=True)
                personal = inside / "keep.txt"
                personal.write_text("Keep me\n")
                self.env[variable] = str(inside)
                try:
                    result = self.install()
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("Personal path must be outside", result.stderr)
                    self.assertEqual(personal.read_text(), "Keep me\n")
                finally:
                    self.env[variable] = previous

    def test_previous_manifest_does_not_grant_ownership(self):
        self.assertEqual(self.install().returncode, 0)
        self.receipt.unlink()
        unrelated = self.installed / "docs/local.txt"
        unrelated.write_text("Keep me\n")
        files = {
            path.relative_to(self.installed).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in self.installed.rglob("*") if path.is_file()
        }
        manifest = self.installed / ".install-manifest.json"
        snapshot = {"version": 1, "files": files}
        manifest.write_text(json.dumps(snapshot))
        result = self.install()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not managed by this installer", result.stderr)
        self.assertEqual(unrelated.read_text(), "Keep me\n")
        self.assertEqual(json.loads(manifest.read_text()), snapshot)

    def test_corrupted_receipt_prevents_replacement(self):
        self.assertEqual(self.install().returncode, 0)
        duplicate = self.receipt.read_text().replace("{", '{"bin_dir": "/elsewhere",', 1)
        for contents in ("{", duplicate):
            with self.subTest(contents=contents):
                self.receipt.write_text(contents)
                result = self.install()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Invalid installation receipt", result.stderr)
                self.assertEqual(self.receipt.read_text(), contents)

    def test_wrong_receipt_paths_prevent_replacement(self):
        self.assertEqual(self.install().returncode, 0)
        contents = json.loads(self.receipt.read_text())
        for key in ("install_dir", "bin_dir"):
            with self.subTest(key=key):
                mismatched = {**contents, key: str(self.home / "elsewhere")}
                self.receipt.write_text(json.dumps(mismatched))
                result = self.install()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Invalid installation receipt", result.stderr)
                self.assertEqual(json.loads(self.receipt.read_text()), mismatched)

    def test_installation_refuses_harness_skills_linked_inside_framework(self):
        self.assertEqual(self.install().returncode, 0)
        skills = self.home / ".claude/skills"
        skills.rename(skills.with_name("previous-skills"))
        target = self.installed / "personal-skills"
        target.mkdir()
        custom = target / "custom.md"
        custom.write_text("Keep me\n")
        skills.symlink_to(target, target_is_directory=True)
        result = self.install()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Personal path must be outside", result.stderr)
        self.assertEqual(custom.read_text(), "Keep me\n")

    def test_installation_refuses_case_alias_of_framework_for_state(self):
        self.assertEqual(self.install().returncode, 0)
        alias = self.installed.with_name("FRAMEWORK")
        if not alias.exists():
            self.skipTest("Requires a case-insensitive filesystem")
        personal = alias / "personal"
        personal.mkdir()
        self.env["XDG_STATE_HOME"] = str(personal)
        result = self.install()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Personal path must be outside", result.stderr)
        self.assertTrue(personal.is_dir())

    def test_installation_refuses_checkout_inside_framework(self):
        self.assertEqual(self.install().returncode, 0)
        self.repo = self.repo.rename(self.installed / "checkout")
        result = self.install()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Run install.sh from outside the installed framework", result.stderr)
        self.assertTrue((self.repo / "install.sh").is_file())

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
