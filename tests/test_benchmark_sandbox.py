import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from bench import sandbox


SOURCE = "def total(values):\n    return sum(values)\n"
ENDPOINT = "unix:///tmp/benchmark-docker-test.sock"
IMAGE_ID = "sha256:" + "a" * 64


def completed(status=0, stdout=b"", stderr=b""):
    return subprocess.CompletedProcess([], status, stdout, stderr)


def image_metadata(volumes=None, image_id=IMAGE_ID):
    metadata = {"id": image_id, "config": {} if volumes is None else {"Volumes": volumes}}
    return completed(stdout=json.dumps(metadata).encode())


def local_executor():
    with patch.dict("os.environ", {"DOCKER_HOST": ENDPOINT, "DOCKER_TLS_VERIFY": "1"}, clear=True):
        return sandbox.DockerSandbox()


class DockerSandboxTests(unittest.TestCase):
    def setUp(self):
        self.executor = local_executor()

    def test_passes_only_submission_and_input_and_cleans_up(self):
        responses = [image_metadata(), completed(), completed(stdout=b"3"), completed()]
        with patch.object(sandbox, "_capture", side_effect=responses) as run:
            self.assertEqual(self.executor.call(SOURCE, "total", [[1, 2]]), 3)

        for call in run.call_args_list:
            self.assertEqual(call.args[0][:3], ["docker", "--host", ENDPOINT])
            self.assertNotIn("DOCKER_HOST", call.kwargs["env"])
            self.assertNotIn("DOCKER_TLS_VERIFY", call.kwargs["env"])
        inspect, create, start, remove = [call.args for call in run.call_args_list]
        self.assertEqual(inspect[0][3:5], ["image", "inspect"])
        self.assertEqual(inspect[0][-1], "python:3.12-slim")
        self.assertEqual(create[0][3:5], ["container", "create"])
        for option in ("--interactive", "--pull=never", "--network=none", "--read-only",
                       "--user=65534:65534", "--cap-drop=ALL", "--security-opt=no-new-privileges",
                       "--cpus=1", "--memory=128m", "--pids-limit=32", "--log-driver=none",
                       "--env=HTTP_PROXY=", "--env=http_proxy=", IMAGE_ID):
            self.assertIn(option, create[0])
        self.assertNotIn("python:3.12-slim", create[0])
        self.assertFalse(any(arg.startswith(("--volume", "--mount", "--privileged", "--device"))
                             for arg in create[0]))
        name = create[0][create[0].index("--name") + 1]
        self.assertEqual(start[0][3:], ["container", "start", "--attach", "--interactive", name])
        self.assertEqual(json.loads(start[1]), {
            "source": SOURCE, "function": "total", "arguments": [[1, 2]],
        })
        self.assertEqual(remove[0][3:], ["container", "rm", "--force", "--volumes", name])

    def test_pins_the_image_across_calls(self):
        responses = [image_metadata()] + [completed(), completed(stdout=b"3"), completed()] * 2
        with patch.object(sandbox, "_capture", side_effect=responses) as run:
            self.assertEqual(self.executor.image_id(), IMAGE_ID)
            for _ in range(2):
                self.assertEqual(self.executor.call(SOURCE, "total", [[1, 2]]), 3)
        self.assertEqual([call.args[0][4] for call in run.call_args_list],
                         ["inspect", "create", "start", "rm", "create", "start", "rm"])
        self.assertTrue(all(IMAGE_ID in run.call_args_list[index].args[0] for index in (1, 4)))

    def test_context_takes_precedence_and_is_pinned(self):
        original = {"DOCKER_CONTEXT": "desktop", "DOCKER_HOST": "ssh://remote", "DOCKER_TLS": "1"}
        with patch.dict("os.environ", original, clear=True):
            executor = sandbox.DockerSandbox()
        responses = [completed(stdout=ENDPOINT.encode() + b"\n"), image_metadata()]
        with patch.object(sandbox, "_capture", side_effect=responses) as run:
            self.assertEqual(executor.image_id(), IMAGE_ID)
        context, inspect = run.call_args_list
        self.assertEqual(context.args[0][:3], ["docker", "context", "inspect"])
        self.assertEqual(context.args[0][-1], "desktop")
        self.assertEqual(inspect.args[0][:3], ["docker", "--host", ENDPOINT])
        for call in (context, inspect):
            self.assertTrue(set(original).isdisjoint(call.kwargs["env"]))

    def test_rejects_explicit_remote_host_without_running_docker(self):
        for endpoint in ("tcp://remote:2375", "ssh://remote", "unix://relative.sock"):
            with self.subTest(endpoint=endpoint), patch.dict("os.environ", {"DOCKER_HOST": endpoint}, clear=True):
                executor = sandbox.DockerSandbox()
                with patch.object(sandbox, "_capture") as run:
                    with self.assertRaisesRegex(sandbox.SandboxError, "local Docker Unix socket"):
                        executor.image_id()
                    run.assert_not_called()

    def test_rejects_remote_context_without_inspecting_images(self):
        with patch.dict("os.environ", {}, clear=True):
            executor = sandbox.DockerSandbox()
        with patch.object(sandbox, "_capture", return_value=completed(stdout=b"ssh://remote\n")) as run:
            with self.assertRaisesRegex(sandbox.SandboxError, "local Docker Unix socket"):
                executor.image_id()
        self.assertEqual(run.call_count, 1)
        self.assertEqual(run.call_args.args[0][:3], ["docker", "context", "inspect"])

    def test_rejects_implicit_volume_mounts_before_creating_container(self):
        with patch.object(sandbox, "_capture", return_value=image_metadata({"/work": {}})) as run:
            with self.assertRaisesRegex(sandbox.SandboxError, "must not declare volumes"):
                self.executor.call(SOURCE, "total", [[1, 2]])
        self.assertEqual(run.call_count, 1)

    def test_rejects_mutable_image_identifier(self):
        with patch.object(sandbox, "_capture", return_value=image_metadata(image_id="python:3.12")):
            with self.assertRaisesRegex(sandbox.SandboxError, "immutable image ID"):
                self.executor.image_id()

    def test_candidate_limits_still_remove_the_container(self):
        for limit in ("time limit", "output limit"):
            responses = [image_metadata(), completed(), sandbox._CommandLimit(f"exceeded the {limit}"), completed()]
            with self.subTest(limit=limit), patch.object(sandbox, "_capture", side_effect=responses) as run:
                with self.assertRaisesRegex(sandbox.SubmissionError, limit):
                    local_executor().call(SOURCE, "total", [[1, 2]])
            self.assertEqual(run.call_args.args[0][4], "rm")

    def test_startup_error_is_distinct_from_submission_exit(self):
        for state, exception in ((b"created 0", sandbox.SandboxError),
                                 (b"exited 1", sandbox.SubmissionError)):
            responses = [image_metadata(), completed(), completed(1), completed(stdout=state), completed()]
            with self.subTest(state=state), patch.object(sandbox, "_capture", side_effect=responses):
                with self.assertRaises(exception):
                    local_executor().call(SOURCE, "total", [[1, 2]])

    def test_cleanup_error_remains_an_infrastructure_failure(self):
        responses = [image_metadata(), completed(), completed(stdout=b"3"), completed(1)]
        with patch.object(sandbox, "_capture", side_effect=responses):
            with self.assertRaisesRegex(sandbox.SandboxError, "could not remove"):
                self.executor.call(SOURCE, "total", [[1, 2]])

    def test_missing_image_never_runs_submission(self):
        with patch.object(sandbox, "_capture", return_value=completed(1)) as run:
            with self.assertRaisesRegex(sandbox.SandboxError, "local Docker image"):
                self.executor.call(SOURCE, "total", [[1, 2]])
        self.assertEqual([call.args[0][4] for call in run.call_args_list], ["inspect"])

    def test_requires_one_finite_json_value(self):
        for output in (b"3\n4", b"invalid JSON", b"NaN", b"[1e999]"):
            responses = [image_metadata(), completed(), completed(stdout=output), completed()]
            with self.subTest(output=output), patch.object(sandbox, "_capture", side_effect=responses):
                with self.assertRaisesRegex(sandbox.SubmissionError, "one valid JSON value"):
                    local_executor().call(SOURCE, "total", [[1, 2]])


class ProcessCaptureTests(unittest.TestCase):
    def test_captures_both_streams_while_sending_a_payload(self):
        command = [sys.executable, "-c",
                   "import sys; print(len(sys.stdin.buffer.read())); print('err', file=sys.stderr)"]
        result = sandbox._capture(command, b"x" * (128 * 1024), timeout=5)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"131072\n", b"err\n"))

    def test_bounds_output_on_both_streams(self):
        for stream in ("stdout", "stderr"):
            command = [sys.executable, "-c", f"import sys; sys.{stream}.buffer.write(b'x' * 65537)"]
            with self.subTest(stream=stream), self.assertRaisesRegex(sandbox._CommandLimit, "output limit"):
                sandbox._capture(command, timeout=5)

    def test_bounds_execution_after_output_streams_close(self):
        command = [sys.executable, "-c", "import os, time; os.close(1); os.close(2); time.sleep(10)"]
        with self.assertRaisesRegex(sandbox._CommandLimit, "time limit"):
            sandbox._capture(command, timeout=0.25)


if __name__ == "__main__":
    unittest.main()
