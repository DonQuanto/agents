"""One-shot, text-only model calls for the benchmark controller."""

from dataclasses import dataclass
from http.client import HTTPException
import json
import math
import os
from typing import Optional
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener


RESPONSES_URL = "https://api.openai.com/v1/responses"
MAX_RESPONSE_BYTES = 1024 * 1024
MAX_OUTPUT_TOKENS = 4096


class ModelError(RuntimeError):
    """The model call did not return a usable response."""


class ModelRefusal(ModelError):
    """The model returned a refusal instead of attempting the task."""


@dataclass(frozen=True)
class ModelResponse:
    text: str
    model: str
    usage: Optional[dict[str, object]]


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class OpenAIModel:
    def __init__(self, model: str, timeout: float = 60):
        if not model.strip() or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("A model and a positive finite timeout are required.")
        self.model = model
        self.timeout = timeout

    def respond(
        self, instructions: str, prompt: str, *, schema: Optional[dict[str, object]] = None
    ) -> ModelResponse:
        api_key = os.environ.get("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise ModelError("Set OPENAI_API_KEY to run live OpenAI benchmarks.")
        if not api_key.isascii() or not api_key.isprintable() or " " in api_key:
            raise ModelError("OPENAI_API_KEY contains invalid characters.")

        payload = {
            "model": self.model,
            "instructions": instructions,
            "input": prompt,
            "store": False,
            "tools": [],
            "tool_choice": "none",
            "max_output_tokens": MAX_OUTPUT_TOKENS,
        }
        if schema is not None:
            payload["text"] = {"format": {
                "type": "json_schema",
                "name": "benchmark_grade",
                "strict": True,
                "schema": schema,
            }}
        try:
            body = json.dumps(payload, allow_nan=False).encode("utf-8")
        except (TypeError, ValueError):
            raise ModelError("The OpenAI request is not valid JSON.") from None

        request = Request(
            RESPONSES_URL, data=body, method="POST",
            headers={"Content-Type": "application/json", "Accept": "application/json"},
        )
        request.add_unredirected_header("Authorization", f"Bearer {api_key}")
        opener = build_opener(ProxyHandler({}), _NoRedirect())
        try:
            with opener.open(request, timeout=self.timeout) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
        except HTTPError as exc:
            exc.close()
            raise ModelError(f"OpenAI returned HTTP {exc.code}.") from None
        except TimeoutError:
            raise ModelError("The OpenAI request timed out.") from None
        except URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise ModelError("The OpenAI request timed out.") from None
            raise ModelError("The OpenAI request could not be completed.") from None
        except (OSError, HTTPException):
            raise ModelError("The OpenAI request could not be completed.") from None

        if len(raw) > MAX_RESPONSE_BYTES:
            raise ModelError("The OpenAI response exceeded the size limit.")
        return _read_response(raw, schema is not None)


def _read_response(raw: bytes, structured: bool) -> ModelResponse:
    try:
        response = json.loads(raw)
    except (ValueError, RecursionError):
        raise ModelError("OpenAI returned an invalid JSON response.") from None

    if not isinstance(response, dict) or response.get("status") != "completed":
        raise ModelError("The OpenAI response did not complete.")

    model = response.get("model")
    usage = response.get("usage")
    output = response.get("output")
    if (not isinstance(model, str) or not model.strip() or not isinstance(output, list)
            or (usage is not None and not isinstance(usage, dict))):
        raise ModelError("The OpenAI response had unexpected fields.")

    parts = []
    for item in output:
        if not isinstance(item, dict):
            raise ModelError("The OpenAI response contained an invalid output item.")
        if item.get("type") == "reasoning":
            continue
        contents = item.get("content")
        if item.get("type") != "message" or not isinstance(contents, list):
            raise ModelError("The OpenAI response contained a non-text output item.")
        for content in contents:
            if not isinstance(content, dict):
                raise ModelError("The OpenAI response contained invalid message content.")
            if content.get("type") == "refusal":
                raise ModelRefusal("The model declined the benchmark request.")
            if content.get("type") != "output_text" or not isinstance(content.get("text"), str):
                raise ModelError("The OpenAI response contained invalid text output.")
            parts.append(content["text"])

    text = "".join(parts)
    if not text.strip():
        raise ModelError("The OpenAI response did not contain text output.")
    if structured:
        try:
            result = json.loads(text)
        except (ValueError, RecursionError):
            raise ModelError("The structured model output was not valid JSON.") from None
        if not isinstance(result, dict):
            raise ModelError("The structured model output was not a JSON object.")
    return ModelResponse(text=text, model=model, usage=usage)
