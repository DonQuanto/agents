"""Execute one Python function call in a Docker container."""

import json
import math
import os
import re
import selectors
import subprocess
import time
import uuid
from typing import Optional


class SandboxError(RuntimeError):
    """Docker could not safely complete the execution."""


class SubmissionError(RuntimeError):
    """The submission failed to produce a usable result within its limits."""


class _CommandLimit(RuntimeError):
    pass


_REQUEST_LIMIT = 256 * 1024
_STREAM_LIMIT = 64 * 1024
_DOCKER_TIMEOUT = 10.0
_PROXY_NAMES = ("http_proxy", "https_proxy", "ftp_proxy", "no_proxy", "all_proxy")
_DOCKER_OVERRIDES = (
    "DOCKER_CONTEXT", "DOCKER_HOST", "DOCKER_TLS", "DOCKER_TLS_VERIFY", "DOCKER_CERT_PATH",
    "DOCKER_CUSTOM_HEADERS", "DOCKER_DEFAULT_PLATFORM",
)

# Only the source and one set of arguments enter the container. The caller
# compares the resulting JSON value with the expected answer on the host.
_DRIVER = """
import contextlib
import json
import sys

request = json.load(sys.stdin)
namespace = {"__name__": "submission"}
with contextlib.redirect_stdout(sys.stderr):
    code = compile(request["source"], "submission.py", "exec")
    exec(code, namespace)
    result = namespace[request["function"]](*request["arguments"])
sys.stdout.write(json.dumps(result, allow_nan=False))
"""


def _exchange(process: subprocess.Popen, payload: bytes, deadline: float) -> tuple[bytes, bytes]:
    stdout = bytearray()
    stderr = bytearray()
    remaining = memoryview(payload)
    with selectors.DefaultSelector() as selector:
        for pipe, buffer in ((process.stdout, stdout), (process.stderr, stderr)):
            os.set_blocking(pipe.fileno(), False)
            selector.register(pipe, selectors.EVENT_READ, buffer)

        if remaining:
            os.set_blocking(process.stdin.fileno(), False)
            selector.register(process.stdin, selectors.EVENT_WRITE)
        else:
            process.stdin.close()

        while selector.get_map():
            seconds = deadline - time.monotonic()
            ready = selector.select(seconds) if seconds > 0 else []
            if not ready:
                raise _CommandLimit("exceeded the execution time limit")
            for key, event in ready:
                if event == selectors.EVENT_WRITE:
                    try:
                        remaining = remaining[os.write(key.fd, remaining):]
                    except BrokenPipeError:
                        remaining = remaining[len(remaining):]
                    if not remaining:
                        selector.unregister(key.fileobj)
                        key.fileobj.close()
                    continue

                chunk = os.read(key.fd, 8192)
                if not chunk:
                    selector.unregister(key.fileobj)
                    continue
                buffer = key.data
                if len(buffer) + len(chunk) > _STREAM_LIMIT:
                    raise _CommandLimit("exceeded the output limit")
                buffer.extend(chunk)

    return bytes(stdout), bytes(stderr)


def _capture(
    command: list[str], payload: bytes = b"", timeout: float = _DOCKER_TIMEOUT,
    *, env: Optional[dict[str, str]] = None,
) -> subprocess.CompletedProcess:
    deadline = time.monotonic() + timeout
    try:
        with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, bufsize=0, env=env) as process:
            try:
                stdout, stderr = _exchange(process, payload, deadline)
                status = process.wait(timeout=max(0, deadline - time.monotonic()))
                return subprocess.CompletedProcess(command, status, stdout, stderr)
            except subprocess.TimeoutExpired as exc:
                raise _CommandLimit("exceeded the execution time limit") from exc
            finally:
                if process.poll() is None:
                    process.kill()
    except OSError as exc:
        raise SandboxError("could not run the Docker command") from exc


class DockerSandbox:
    def __init__(self, image: str = "python:3.12-slim", timeout: float = 10.0):
        if not image or image.startswith("-"):
            raise ValueError("invalid Docker image name")
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("sandbox timeout must be positive and finite")
        self.image = image
        self.timeout = timeout
        self._context = os.environ.get("DOCKER_CONTEXT")
        self._host = os.environ.get("DOCKER_HOST")
        self._env = {key: value for key, value in os.environ.items() if key not in _DOCKER_OVERRIDES}
        self._endpoint: Optional[str] = None
        self._image_id: Optional[str] = None

    def _local_endpoint(self) -> str:
        if self._endpoint is not None:
            return self._endpoint

        if self._context or not self._host:
            # Context inspection reads local metadata. It does not contact the daemon.
            command = ["docker", "context", "inspect", "--format={{.Endpoints.docker.Host}}"]
            if self._context:
                command.extend(["--", self._context])
            try:
                context = _capture(command, env=self._env)
                endpoint = context.stdout.decode("utf-8").rstrip("\r\n")
            except (_CommandLimit, UnicodeDecodeError) as exc:
                raise SandboxError("could not inspect the Docker context") from exc
            if context.returncode:
                raise SandboxError("could not inspect the Docker context")
        else:
            endpoint = self._host

        if not re.fullmatch(r"unix:///[^\r\n\x00]+", endpoint):
            raise SandboxError("benchmark sandbox requires a local Docker Unix socket")
        self._endpoint = endpoint
        return endpoint

    def _docker(
        self, arguments: list[str], payload: bytes = b"", timeout: float = _DOCKER_TIMEOUT,
    ) -> subprocess.CompletedProcess:
        return _capture(["docker", "--host", self._local_endpoint(), *arguments],
                        payload, timeout, env=self._env)

    def image_id(self) -> str:
        """Resolve a local image once so its tag cannot switch between trials."""
        if self._image_id is not None:
            return self._image_id

        try:
            inspect = self._docker([
                "image", "inspect", '--format={"id":{{json .Id}},"config":{{json .Config}}}',
                "--", self.image,
            ])
        except _CommandLimit as exc:
            raise SandboxError("could not inspect the local Docker image") from exc
        if inspect.returncode:
            raise SandboxError(f"could not inspect local Docker image {self.image}")

        try:
            metadata = json.loads(inspect.stdout)
        except (ValueError, RecursionError) as exc:
            raise SandboxError("Docker returned malformed image metadata") from exc
        if not isinstance(metadata, dict) or set(metadata) != {"id", "config"}:
            raise SandboxError("Docker returned malformed image metadata")
        image_id, config = metadata["id"], metadata["config"]
        if not isinstance(image_id, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", image_id):
            raise SandboxError("Docker did not return an immutable image ID")
        if not isinstance(config, dict):
            raise SandboxError("Docker returned malformed image configuration")
        volumes = config.get("Volumes")
        if volumes is not None and not isinstance(volumes, dict):
            raise SandboxError("Docker returned malformed image volumes")
        if volumes:
            raise SandboxError("benchmark sandbox images must not declare volumes")

        self._image_id = image_id
        return image_id

    def _create_arguments(self, name: str, image_id: str) -> list[str]:
        arguments = [
            "container", "create", "--name", name, "--interactive",
            "--pull=never", "--network=none", "--read-only", "--user=65534:65534",
            "--cap-drop=ALL", "--security-opt=no-new-privileges", "--no-healthcheck",
            "--cpus=1", "--memory=128m", "--memory-swap=128m", "--pids-limit=32",
            "--shm-size=16m", "--log-driver=none", "--workdir=/",
            "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=16m,mode=1777",
        ]
        # Docker normally injects proxies from its client config into containers.
        for proxy in _PROXY_NAMES:
            arguments.extend([f"--env={proxy}=", f"--env={proxy.upper()}="])
        arguments.extend(["--entrypoint=/usr/local/bin/python", image_id, "-I", "-B", "-c", _DRIVER])
        return arguments

    def call(self, source: str, function: str, arguments: list) -> object:
        payload = json.dumps({"source": source, "function": function, "arguments": arguments},
                             allow_nan=False).encode("utf-8")
        if len(payload) > _REQUEST_LIMIT:
            raise SubmissionError("submission request exceeds the input limit")

        image_id = self.image_id()
        name = f"agents-benchmark-{uuid.uuid4().hex}"
        created = False
        try:
            try:
                creation = self._docker(self._create_arguments(name, image_id))
            except _CommandLimit as exc:
                raise SandboxError(f"Docker could not create the benchmark container: {exc}") from exc
            if creation.returncode:
                raise SandboxError(f"Docker could not create a container from local image {self.image}")
            created = True

            try:
                result = self._docker(["container", "start", "--attach", "--interactive", name],
                                      payload, self.timeout)
            except _CommandLimit as exc:
                raise SubmissionError(str(exc)) from exc
            if result.returncode:
                self._raise_execution_error(name, result.returncode)

            try:
                value = json.loads(result.stdout)
                json.dumps(value, allow_nan=False)
            except (ValueError, RecursionError) as exc:
                raise SubmissionError("submission did not return one valid JSON value") from exc
            return value
        finally:
            self._remove(name, created)

    def _raise_execution_error(self, name: str, status: int) -> None:
        try:
            state = self._docker([
                "container", "inspect", "--format={{.State.Status}} {{.State.ExitCode}}", name,
            ])
        except _CommandLimit as exc:
            raise SandboxError("could not inspect the benchmark container") from exc
        if state.returncode or state.stdout.strip() != f"exited {status}".encode():
            raise SandboxError("Docker could not run or attach to the benchmark container")
        raise SubmissionError(f"submission exited with status {status}")

    def _remove(self, name: str, created: bool) -> None:
        try:
            removal = self._docker(["container", "rm", "--force", "--volumes", name])
        except (SandboxError, _CommandLimit) as exc:
            if created:
                raise SandboxError(f"could not remove benchmark container {name}") from exc
            return
        if created and removal.returncode:
            raise SandboxError(f"could not remove benchmark container {name}")
