import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1]
BRIEFS = {
    "orchestrator": {
        "objective": "Coordinate a release review",
        "scope": "Release fixture only",
        "deliverable": "Release findings",
        "domains": '["software-design", "aws-infrastructure"]',
    },
    "scout": {
        "question": "Where is the public API?",
        "scope": "Release fixture only",
        "deliverable": "File evidence",
    },
    "coder": {
        "change": "Draft a patch",
        "scope": "Release fixture only",
        "acceptance_criteria": "Cover the failing case",
    },
    "reviewer": {
        "artifact": "Proposed patch",
        "requirements": "Preserve public behavior",
        "review_scope": "Release fixture only",
    },
}


class PromptBuilderTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="prompt-builder-")
        self.addCleanup(temporary.cleanup)
        data = Path(temporary.name)
        shutil.copytree(SOURCE / "roles", data / "agents/framework/roles")
        self.env = dict(os.environ, XDG_DATA_HOME=str(data))

    def invoke(self, raw):
        return subprocess.run(
            [sys.executable, "-B", str(SOURCE / "bin/build-subagent-prompt")],
            input=raw, env=self.env, capture_output=True, text=True,
        )

    def request(self, role):
        return {
            "role": role,
            "brief": dict(BRIEFS[role], allowed_actions="Read fixture files only."),
        }

    def assert_rejected(self, raw, message):
        result = self.invoke(raw)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn(message, result.stderr)

    def test_each_role_renders_its_assignment_and_authority(self):
        fields = {
            "orchestrator": "### Objective\n\nCoordinate a release review",
            "scout": "### Question\n\nWhere is the public API?",
            "coder": "### Requested change\n\nDraft a patch",
            "reviewer": "### Artifact to review\n\nProposed patch",
        }
        for role, expected in fields.items():
            with self.subTest(role=role):
                result = self.invoke(json.dumps(self.request(role)))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(result.stdout.startswith(f"# {role.title()}\n"))
                self.assertIn(expected, result.stdout)
                self.assertIn("### Allowed actions\n\nRead fixture files only.", result.stdout)

    def test_every_role_requires_explicit_authority(self):
        for role in BRIEFS:
            with self.subTest(role=role):
                request = self.request(role)
                del request["brief"]["allowed_actions"]
                self.assert_rejected(json.dumps(request), "Missing required brief field: allowed_actions")

    def test_invalid_json_and_invalid_briefs_fail_without_rendering(self):
        self.assert_rejected("{", "Cannot build subagent prompt:")
        for key, value, message in (
            ("extra", "value", "Unknown brief fields: extra"),
            ("question", 1, "Brief field question must be a nonempty string"),
            ("scope", " ", "Brief field scope must be a nonempty string"),
        ):
            with self.subTest(key=key):
                request = self.request("scout")
                request["brief"][key] = value
                self.assert_rejected(json.dumps(request), message)

    def test_orchestrator_requires_encoded_domain_names(self):
        request = self.request("orchestrator")
        for domains in ("malformed", "{}", '["Software Design"]', "[7]", '[""]'):
            with self.subTest(domains=domains):
                request["brief"]["domains"] = domains
                self.assert_rejected(json.dumps(request), "domains must be a JSON-encoded array")
        request["brief"]["domains"] = "[]"
        result = self.invoke(json.dumps(request))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("### Domains\n\n[]", result.stdout)
