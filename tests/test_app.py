"""Unit tests for Prompt Gym's server-side logic.

These tests never call the real Gemini API. They patch the Gemini request
function so the routing, validation, parsing and error handling can be checked
without credentials.
"""

import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import app as app_module  # noqa: E402


def gemini_text(text):
    return {"candidates": [{"content": {"parts": [{"text": text}]}}]}


class PromptGymTests(unittest.TestCase):
    def setUp(self):
        app_module.app.config.update(TESTING=True)
        # Never let the real .env file (which may hold a live key) leak into
        # tests. Tests control the environment explicitly.
        dotenv_patch = mock.patch.object(app_module, "load_dotenv")
        dotenv_patch.start()
        self.addCleanup(dotenv_patch.stop)
        self.client = app_module.app.test_client()

    def test_key_saved_after_start_is_picked_up(self):
        def fake_load(*_args, **_kwargs):
            os.environ["GEMINI_API_KEY"] = "key-added-later"

        with mock.patch.dict(
            os.environ, {"GEMINI_API_KEY": ""}
        ), mock.patch.object(app_module, "load_dotenv", side_effect=fake_load):
            response = self.client.get("/api/config")
        self.assertTrue(response.get_json()["hasKey"])

    def test_config_reports_missing_key(self):
        with mock.patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "", "GEMINI_MODEL": "gemini-test", "PUBLIC_URL": ""},
        ):
            response = self.client.get("/api/config")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json(),
            {"hasKey": False, "model": "gemini-test", "publicUrl": ""},
        )

    def test_config_reports_public_url(self):
        with mock.patch.dict(
            os.environ,
            {
                "GEMINI_API_KEY": "test-key",
                "PUBLIC_URL": "https://example.trycloudflare.com/",
            },
        ):
            response = self.client.get("/api/config")
        self.assertEqual(
            response.get_json()["publicUrl"],
            "https://example.trycloudflare.com",
        )

    def test_placeholder_key_counts_as_missing(self):
        with mock.patch.dict(
            os.environ, {"GEMINI_API_KEY": "your_gemini_api_key_here"}
        ):
            response = self.client.get("/api/config")
        self.assertEqual(response.get_json()["hasKey"], False)

    def test_config_reports_key_without_leaking_it(self):
        with mock.patch.dict(
            os.environ,
            {"GEMINI_API_KEY": "super-secret-key", "GEMINI_MODEL": "gemini-test"},
        ):
            response = self.client.get("/api/config")
        payload = response.get_json()
        self.assertTrue(payload["hasKey"])
        self.assertNotIn("super-secret-key", json.dumps(payload))

    def test_run_missing_key_returns_clear_error(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            response = self.client.post("/api/run", json={"prompt": "Say hello"})
        self.assertEqual(response.status_code, 503)
        payload = response.get_json()
        self.assertEqual(payload["error"], "missing_api_key")
        self.assertIn("GEMINI_API_KEY", payload["message"])
        self.assertIn(".env", payload["message"])

    def test_empty_prompt_is_rejected(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}):
            response = self.client.post("/api/run", json={"prompt": "   "})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error"], "empty_prompt")

    def test_run_returns_gemini_text(self):
        with mock.patch.dict(
            os.environ, {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "gemini-test"}
        ), mock.patch.object(
            app_module, "_gemini_request", return_value=gemini_text("Hello from Gemini")
        ):
            response = self.client.post(
                "/api/run", json={"prompt": "Say hello", "history": []}
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["text"], "Hello from Gemini")

    def test_run_builds_history_and_prompt(self):
        captured = {}

        def fake_request(payload):
            captured["payload"] = payload
            return gemini_text("ok")

        history = [
            {"role": "user", "content": "First question"},
            {"role": "assistant", "content": "First answer"},
        ]
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), mock.patch.object(
            app_module, "_gemini_request", side_effect=fake_request
        ):
            response = self.client.post(
                "/api/run", json={"prompt": "Second question", "history": history}
            )

        self.assertEqual(response.status_code, 200)
        contents = captured["payload"]["contents"]
        self.assertEqual([c["role"] for c in contents], ["user", "model", "user"])
        self.assertEqual(contents[0]["parts"][0]["text"], "First question")
        self.assertEqual(contents[2]["parts"][0]["text"], "Second question")

    def test_run_ignores_thought_parts(self):
        payload = {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {"text": "internal reasoning", "thought": True},
                            {"text": "Visible answer"},
                        ]
                    }
                }
            ]
        }
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), mock.patch.object(
            app_module, "_gemini_request", return_value=payload
        ):
            response = self.client.post("/api/run", json={"prompt": "Say hello"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["text"], "Visible answer")

    def test_score_normalises_and_clamps(self):
        score_payload = {
            "overall": 8,
            "summary": "A clear prompt with a little room to grow.",
            "clarity": {"score": 9, "feedback": "The goal is obvious."},
            "context": {"score": 7, "feedback": "Add the audience."},
            "specificity": {"score": 6, "feedback": "Name the tone."},
            "output_format": {"score": 99, "feedback": "Say what to return."},
            "constraints": {"score": -4, "feedback": "Add a length limit."},
        }
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), mock.patch.object(
            app_module, "_gemini_request", return_value=gemini_text(json.dumps(score_payload))
        ):
            response = self.client.post("/api/score", json={"prompt": "Test prompt"})

        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["overall"], 8)
        self.assertEqual(len(data["dimensions"]), 5)
        by_key = {item["key"]: item for item in data["dimensions"]}
        self.assertEqual(by_key["output_format"]["score"], 10)
        self.assertEqual(by_key["constraints"]["score"], 0)
        self.assertEqual(by_key["clarity"]["label"], "Clarity")

    def test_score_bad_json_returns_clean_error(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), mock.patch.object(
            app_module, "_gemini_request", return_value=gemini_text("not json at all")
        ):
            response = self.client.post("/api/score", json={"prompt": "Test prompt"})
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.get_json()["error"], "score_parse_error")

    def test_improve_returns_cleaned_prompt(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}), mock.patch.object(
            app_module,
            "_gemini_request",
            return_value=gemini_text('```text\n"Write a concise haiku about rain."\n```'),
        ):
            response = self.client.post("/api/improve", json={"prompt": "haiku"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["improved"], "Write a concise haiku about rain."
        )

    def test_improve_missing_key_is_honest(self):
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            response = self.client.post("/api/improve", json={"prompt": "haiku"})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json()["error"], "missing_api_key")

    def test_upstream_error_messages(self):
        class FakeResponse:
            def __init__(self, status, message):
                self.status_code = status
                self._message = message

            def json(self):
                return {"error": {"message": self._message}}

        with mock.patch.dict(os.environ, {"GEMINI_MODEL": "gemini-test"}):
            bad_key = app_module._upstream_error(FakeResponse(403, "forbidden"))
            missing_model = app_module._upstream_error(FakeResponse(404, "not found"))
            rate_limited = app_module._upstream_error(FakeResponse(429, "too many"))

        self.assertEqual(bad_key.code, "invalid_api_key")
        self.assertIn("GEMINI_API_KEY", bad_key.message)
        self.assertIn("gemini-test", missing_model.message)
        self.assertIn("GEMINI_MODEL", missing_model.message)
        self.assertEqual(rate_limited.status, 429)


if __name__ == "__main__":
    unittest.main(verbosity=2)
