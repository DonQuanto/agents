import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from bench.model import ModelError, OpenAIModel


def complete_response(*parts):
    return {
        "status": "completed",
        "model": "requested-engine-release",
        "usage": {"input_tokens": 3, "output_tokens": 2},
        "output": [
            {"type": "reasoning", "summary": []},
            {"type": "message", "role": "assistant", "content": list(parts)},
        ],
    }


class OpenAIModelTests(unittest.TestCase):
    def setUp(self):
        api_key = patch.dict("os.environ", {
            "OPENAI_API_KEY": "unit-test-key",
            "OPENAI_BASE_URL": "https://example.invalid",
        })
        api_key.start()
        self.addCleanup(api_key.stop)
        transport = patch("bench.model.build_opener")
        self.opener = transport.start().return_value
        self.addCleanup(transport.stop)
        self.model = OpenAIModel("requested-engine", timeout=7)

    def use_response(self, value):
        stream = io.BytesIO(json.dumps(value).encode("utf-8"))
        self.opener.open.return_value = stream
        return stream

    def test_text_response_uses_fixed_endpoint_without_tools_or_storage(self):
        self.use_response(complete_response(
            {"type": "output_text", "text": "def solution():\n"},
            {"type": "output_text", "text": "    return 1\n"},
        ))
        response = self.model.respond("System instructions", "Task input")

        request = self.opener.open.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.openai.com/v1/responses")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.unredirected_hdrs["Authorization"], "Bearer unit-test-key")
        self.assertEqual(self.opener.open.call_args.kwargs, {"timeout": 7})
        payload = json.loads(request.data)
        self.assertEqual(payload["instructions"], "System instructions")
        self.assertEqual(payload["input"], "Task input")
        self.assertEqual(payload["model"], "requested-engine")
        self.assertEqual(payload["tools"], [])
        self.assertEqual(payload["tool_choice"], "none")
        self.assertIs(payload["store"], False)
        self.assertNotIn("text", payload)
        self.assertEqual(response.text, "def solution():\n    return 1\n")
        self.assertEqual(response.model, "requested-engine-release")
        self.assertEqual(response.usage, {"input_tokens": 3, "output_tokens": 2})

    def test_judge_response_uses_strict_structured_output(self):
        schema = {
            "type": "object",
            "properties": {"score": {"type": "integer"}},
            "required": ["score"],
            "additionalProperties": False,
        }
        value = complete_response({"type": "output_text", "text": '{"score": 2}'})
        del value["usage"]
        self.use_response(value)
        response = self.model.respond("Rubric", "Submission", schema=schema)

        request = self.opener.open.call_args.args[0]
        self.assertEqual(json.loads(request.data)["text"]["format"], {
            "type": "json_schema", "name": "benchmark_grade", "strict": True, "schema": schema,
        })
        self.assertEqual(json.loads(response.text), {"score": 2})
        self.assertIsNone(response.usage)

    def test_absent_or_invalid_credentials_do_not_send_a_request(self):
        for key in ("", "bad key", "key\nwith-control"):
            with self.subTest(key=key), patch.dict("os.environ", {"OPENAI_API_KEY": key}):
                with self.assertRaisesRegex(ModelError, "OPENAI_API_KEY"):
                    self.model.respond("Instructions", "Prompt")
        self.opener.open.assert_not_called()

    def test_response_failures_do_not_echo_private_provider_content(self):
        for value, message in (
            ({"status": "incomplete", "incomplete_details": {"reason": "provider-private"}},
             "did not complete"),
            (complete_response({"type": "refusal", "refusal": "provider-private"}), "declined"),
            ({"status": "completed", "model": "model", "output": [{"type": "function_call"}]},
             "non-text output item"),
            (complete_response({"type": "output_text", "text": "   "}), "did not contain text"),
        ):
            with self.subTest(message=message):
                self.use_response(value)
                with self.assertRaisesRegex(ModelError, message) as captured:
                    self.model.respond("Instructions", "Prompt")
                self.assertNotIn("provider-private", str(captured.exception))

    def test_invalid_json_and_oversized_body_are_rejected(self):
        for body, message in ((b"not-json", "invalid JSON"), (b"x" * 11, "size limit")):
            with self.subTest(message=message), patch("bench.model.MAX_RESPONSE_BYTES", 10):
                self.opener.open.return_value = io.BytesIO(body)
                with self.assertRaisesRegex(ModelError, message):
                    self.model.respond("Instructions", "Prompt")
        self.use_response(complete_response({"type": "output_text", "text": "unstructured"}))
        with self.assertRaisesRegex(ModelError, "structured model output was not valid JSON"):
            self.model.respond("Rubric", "Submission", schema={"type": "object"})

    def test_transport_errors_are_sanitized_and_http_body_is_closed(self):
        body = io.BytesIO(b"provider-private-response")
        self.opener.open.side_effect = HTTPError(
            "https://api.openai.com/v1/responses", 429, "provider-private", {}, body,
        )
        with self.assertRaisesRegex(ModelError, r"^OpenAI returned HTTP 429\.$"):
            self.model.respond("Instructions", "Prompt")
        self.assertTrue(body.closed)

        self.opener.open.side_effect = URLError(TimeoutError("provider-private"))
        with self.assertRaisesRegex(ModelError, r"^The OpenAI request timed out\.$"):
            self.model.respond("Instructions", "Prompt")
