"""
Prompt Gym
==========
A local-first prompt practice app backed by Google Gemini.

- The browser never sees the API key.
- Gemini is called from this server with GEMINI_API_KEY / GEMINI_MODEL from .env.
- Chats are stored in the browser's localStorage.

Run with:  python app.py
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

app = Flask(__name__)

GEMINI_ENDPOINT = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)
DEFAULT_MODEL = "gemini-3.5-flash-lite"
REQUEST_TIMEOUT = 90
MAX_PROMPT_CHARS = 20000
MAX_HISTORY_MESSAGES = 20
MAX_OUTPUT_TOKENS = 4096
MAX_ANALYSIS_TOKENS = 8192

MISSING_KEY_MESSAGE = (
    "Gemini API key is not configured. Add GEMINI_API_KEY to the .env file "
    "in the project folder and save it, then refresh this page. Use "
    ".env.example as a template."
)

DIMENSIONS = (
    ("clarity", "Clarity"),
    ("context", "Context"),
    ("specificity", "Specificity"),
    ("output_format", "Output format"),
    ("constraints", "Constraints"),
)

SCORE_INSTRUCTIONS = """You are an expert prompt engineer and writing coach.
Evaluate only the prompt inside <user_prompt>.

Score each dimension from 0 to 10:
- clarity: Is the goal unambiguous and easy to understand?
- context: Does it give the background the model needs?
- specificity: Are audience, tone, scope and details defined?
- output_format: Does it say what shape the answer should take?
- constraints: Does it state limits such as length, style, or things to avoid?

Also give:
- overall: an integer score from 0 to 10.
- summary: one encouraging sentence about the prompt.

Feedback for each dimension must be one or two short sentences and include a concrete fix.
Be honest but constructive.

Return only a single JSON object, with no markdown fences and no extra text, in exactly
this shape:

{
  "overall": <integer 0-10>,
  "summary": "<one encouraging sentence>",
  "clarity": {"score": <integer 0-10>, "feedback": "<short feedback>"},
  "context": {"score": <integer 0-10>, "feedback": "<short feedback>"},
  "specificity": {"score": <integer 0-10>, "feedback": "<short feedback>"},
  "output_format": {"score": <integer 0-10>, "feedback": "<short feedback>"},
  "constraints": {"score": <integer 0-10>, "feedback": "<short feedback>"}
}
"""

IMPROVE_INSTRUCTIONS = """You are an expert prompt engineer.
Rewrite the prompt inside <user_prompt> into a complete, high-quality prompt that the
user can paste into any AI assistant. Preserve the user's original goal and intent.

Rules:
- Start with a clear role or task instruction.
- Add audience, context, useful details, output format, tone and length constraints
  only when they genuinely make the result better.
- Use square-bracket placeholders such as [topic] or [audience] only when important
  information is missing. Never invent facts the user did not provide.
- Do not answer the prompt. Do not add commentary, labels, surrounding quotes or
  markdown fences.
- Make it specific and natural, not long just for the sake of length.

Return only the improved prompt text.
"""


class AppError(Exception):
    """An error that should be shown to the user as a clean JSON response."""

    def __init__(self, message: str, status: int = 500, code: str = "error"):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code


class MissingKeyError(AppError):
    def __init__(self) -> None:
        super().__init__(MISSING_KEY_MESSAGE, status=503, code="missing_api_key")


def api_key() -> str | None:
    key = _clean_key(os.getenv("GEMINI_API_KEY", ""))
    if key is None:
        # Pick up a key saved after the server started, so the user does not
        # have to restart the app after editing .env. If a real key is already
        # present, we never touch disk here.
        load_dotenv(BASE_DIR / ".env", override=True)
        key = _clean_key(os.getenv("GEMINI_API_KEY", ""))
    return key


def _clean_key(raw: str) -> str | None:
    key = (raw or "").strip()
    if not key:
        return None
    # Treat the example placeholders as "not configured" so the app shows setup
    # instructions instead of sending a bogus key to Gemini.
    lowered = key.lower()
    if lowered.startswith("your_") or lowered in {
        "replace_me",
        "changeme",
        "insert_key_here",
        "api_key_here",
    }:
        return None
    return key


def model_name() -> str:
    model = os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_MODEL
    # Accept either "gemini-3.5-flash-lite" or "models/gemini-3.5-flash-lite".
    return model[len("models/") :] if model.startswith("models/") else model


LOCAL_HOSTS = {"127.0.0.1", "localhost", "0.0.0.0", "::1", "[::1]"}


def public_url() -> str:
    """Share link shown in the UI.

    PUBLIC_URL wins when set (tunnels, custom domains). Otherwise, when the
    request arrives on a public host — a cloud deploy such as Hugging Face
    Spaces or Render — that origin is used. Localhost resolves to "".
    """
    url = os.getenv("PUBLIC_URL", "").strip().rstrip("/")
    if url.startswith("https://") or url.startswith("http://"):
        return url

    try:
        host = (request.host or "").strip()
        scheme = (
            request.headers.get("X-Forwarded-Proto")
            or request.scheme
            or "http"
        ).split(",")[0].strip().lower()
    except RuntimeError:
        return ""

    hostname = host.rsplit(":", 1)[0].strip("[]").lower() if host else ""
    if not hostname or hostname in LOCAL_HOSTS:
        return ""
    if scheme not in {"http", "https"}:
        scheme = "https"
    return f"{scheme}://{host}"


def public_config() -> dict[str, Any]:
    return {
        "hasKey": api_key() is not None,
        "model": model_name(),
        "publicUrl": public_url(),
    }


@app.get("/")
def index() -> str:
    return render_template("index.html")


@app.get("/api/config")
def config() -> Any:
    return jsonify(public_config())


@app.get("/api/health")
def health() -> Any:
    return jsonify({"ok": True, **public_config()})


@app.post("/api/run")
def run_prompt() -> Any:
    payload = _json_body()
    prompt = _clean_prompt(payload.get("prompt"))
    history = payload.get("history") or []
    contents = _build_contents(prompt, history)

    data = _gemini_request(
        {
            "contents": contents,
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": MAX_OUTPUT_TOKENS,
            },
        }
    )
    return jsonify({"text": _extract_text(data), "model": model_name()})


@app.post("/api/score")
def score_prompt() -> Any:
    payload = _json_body()
    prompt = _clean_prompt(payload.get("prompt"))

    data = _gemini_request(
        {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": SCORE_INSTRUCTIONS
                            + "\n<user_prompt>\n"
                            + prompt
                            + "\n</user_prompt>"
                        }
                    ],
                }
            ],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": MAX_ANALYSIS_TOKENS,
                "responseMimeType": "application/json",
            },
        }
    )
    raw = _extract_text(data)
    return jsonify(_normalise_score(raw))


@app.post("/api/improve")
def improve_prompt() -> Any:
    payload = _json_body()
    prompt = _clean_prompt(payload.get("prompt"))

    data = _gemini_request(
        {
            "contents": [
                {
                    "role": "user",
                    "parts": [
                        {
                            "text": IMPROVE_INSTRUCTIONS
                            + "\n<user_prompt>\n"
                            + prompt
                            + "\n</user_prompt>"
                        }
                    ],
                }
            ],
            "generationConfig": {
                "temperature": 0.4,
                "maxOutputTokens": MAX_ANALYSIS_TOKENS,
            },
        }
    )
    improved = _clean_improved(_extract_text(data))
    if not improved:
        raise AppError(
            "Gemini returned an empty improved prompt. Please try again.",
            status=502,
            code="empty_improvement",
        )
    return jsonify({"improved": improved, "model": model_name()})


@app.errorhandler(AppError)
def handle_app_error(error: AppError) -> Any:
    response = jsonify({"error": error.code, "message": error.message})
    response.status_code = error.status
    return response


@app.errorhandler(404)
def not_found(_error: Any) -> Any:
    if request.path.startswith("/api/"):
        return jsonify({"error": "not_found", "message": "API route not found."}), 404
    return render_template("index.html"), 404


# ---------------------------------------------------------------------------
# Gemini helpers
# ---------------------------------------------------------------------------
def _gemini_request(payload: dict[str, Any]) -> dict[str, Any]:
    key = api_key()
    if not key:
        raise MissingKeyError()

    model = model_name()
    url = GEMINI_ENDPOINT.format(model=model)

    try:
        response = requests.post(
            url,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": key,
            },
            json=payload,
            timeout=REQUEST_TIMEOUT,
        )
    except requests.Timeout as exc:
        raise AppError(
            "Gemini took too long to respond. Please try again.",
            status=504,
            code="gemini_timeout",
        ) from exc
    except requests.RequestException as exc:
        raise AppError(
            "Could not reach Gemini. Check your internet connection and try again.",
            status=502,
            code="gemini_unreachable",
        ) from exc

    if response.status_code != 200:
        raise _upstream_error(response)

    try:
        data = response.json()
    except ValueError as exc:
        raise AppError(
            "Gemini returned a response that could not be read. Please try again.",
            status=502,
            code="gemini_bad_response",
        ) from exc

    if not isinstance(data, dict):
        raise AppError(
            "Gemini returned an unexpected response. Please try again.",
            status=502,
            code="gemini_bad_response",
        )
    return data


def _upstream_error(response: requests.Response) -> AppError:
    status = response.status_code
    try:
        payload = response.json()
    except ValueError:
        payload = {}
    api_message = ""
    if isinstance(payload, dict):
        error_obj = payload.get("error")
        if isinstance(error_obj, dict):
            api_message = str(error_obj.get("message") or "").strip()

    if status == 404:
        message = (
            f"Gemini model '{model_name()}' was not found. "
            "Check GEMINI_MODEL in your .env file and restart the app."
        )
        code = "model_not_found"
    elif status in (401, 403):
        message = (
            "Gemini rejected the API key. Check GEMINI_API_KEY in your .env file "
            "and restart the app."
        )
        code = "invalid_api_key"
    elif status == 429:
        message = "Gemini's rate limit was reached. Wait a moment and try again."
        code = "rate_limited"
    elif status == 400:
        message = api_message or "Gemini rejected that request. Please rephrase it."
        code = "gemini_bad_request"
    elif status >= 500:
        message = "Gemini is having trouble right now. Please try again shortly."
        code = "gemini_unavailable"
    else:
        message = api_message or f"Gemini request failed (HTTP {status})."
        code = "gemini_error"

    client_status = 502
    if status == 429:
        client_status = 429
    elif status == 400:
        client_status = 400
    return AppError(message, status=client_status, code=code)


def _extract_text(data: dict[str, Any]) -> str:
    candidates = data.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        feedback = data.get("promptFeedback")
        reason = ""
        if isinstance(feedback, dict):
            reason = str(feedback.get("blockReason") or "").strip()
        if reason:
            raise AppError(
                f"Gemini blocked that request ({reason}). Try rewording your prompt.",
                status=422,
                code="blocked",
            )
        raise AppError(
            "Gemini returned an empty response. Please try again.",
            status=502,
            code="empty_response",
        )

    candidate = candidates[0] if isinstance(candidates[0], dict) else {}
    content = candidate.get("content")
    parts = content.get("parts") if isinstance(content, dict) else None
    text = ""
    if isinstance(parts, list):
        chunks = [
            str(part.get("text"))
            for part in parts
            if isinstance(part, dict)
            and part.get("text")
            and not part.get("thought")
        ]
        text = "".join(chunks).strip()

    if text:
        return text

    finish_reason = str(candidate.get("finishReason") or "").strip()
    if finish_reason in {"SAFETY", "RECITATION", "BLOCKLIST", "PROHIBITED_CONTENT"}:
        raise AppError(
            "Gemini stopped that response for safety reasons. Try a different prompt.",
            status=422,
            code="blocked",
        )
    if finish_reason == "MAX_TOKENS":
        raise AppError(
            "Gemini hit its length limit before writing an answer. Try a shorter prompt.",
            status=502,
            code="max_tokens",
        )
    raise AppError(
        "Gemini returned an empty response. Please try again.",
        status=502,
        code="empty_response",
    )


def _json_body() -> dict[str, Any]:
    if not request.is_json:
        raise AppError(
            "Send a JSON body with a 'prompt' field.", status=400, code="bad_request"
        )
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise AppError("Invalid JSON body.", status=400, code="bad_request")
    return data


def _clean_prompt(value: Any) -> str:
    if not isinstance(value, str):
        raise AppError("Please enter a prompt first.", status=400, code="empty_prompt")
    prompt = value.strip()
    if not prompt:
        raise AppError("Please enter a prompt first.", status=400, code="empty_prompt")
    if len(prompt) > MAX_PROMPT_CHARS:
        raise AppError(
            f"That prompt is too long. Keep it under {MAX_PROMPT_CHARS:,} characters.",
            status=400,
            code="prompt_too_long",
        )
    return prompt


def _build_contents(prompt: str, history: Any) -> list[dict[str, Any]]:
    contents: list[dict[str, Any]] = []

    def append(role: str, text: str) -> None:
        if contents and contents[-1]["role"] == role:
            contents[-1]["parts"][0]["text"] += "\n\n" + text
        else:
            contents.append({"role": role, "parts": [{"text": text}]})

    if isinstance(history, list):
        for item in history[-MAX_HISTORY_MESSAGES:]:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            content = item.get("content")
            if role not in {"user", "assistant"} or not isinstance(content, str):
                continue
            text = content.strip()
            if not text:
                continue
            append("user" if role == "user" else "model", text[:8000])

    append("user", prompt)
    return contents


def _normalise_score(raw: str) -> dict[str, Any]:
    try:
        obj = _parse_json_object(raw)
    except (ValueError, TypeError) as exc:
        raise AppError(
            "Gemini returned feedback in an unexpected format. Please try again.",
            status=502,
            code="score_parse_error",
        ) from exc

    scores: list[int] = []
    dimensions: list[dict[str, Any]] = []
    for key, label in DIMENSIONS:
        item = obj.get(key)
        if not isinstance(item, dict):
            item = {}
        score = _score_int(item.get("score"), default=0)
        feedback = _clean_text(item.get("feedback")) or "No specific feedback returned."
        scores.append(score)
        dimensions.append(
            {"key": key, "label": label, "score": score, "feedback": feedback}
        )

    overall_raw = obj.get("overall")
    if overall_raw is None:
        overall = round(sum(scores) / len(scores)) if scores else 0
    else:
        overall = _score_int(overall_raw, default=0)

    return {
        "overall": overall,
        "summary": _clean_text(obj.get("summary"))
        or "Here is how your prompt scored across five dimensions.",
        "dimensions": dimensions,
        "model": model_name(),
    }


def _parse_json_object(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object found")
    parsed = json.loads(text[start : end + 1])
    if not isinstance(parsed, dict):
        raise ValueError("JSON value is not an object")
    return parsed


def _score_int(value: Any, default: int = 0) -> int:
    try:
        number = int(round(float(value)))
    except (TypeError, ValueError):
        return default
    return max(0, min(10, number))


def _clean_text(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", value).strip()[:500]


def _clean_improved(value: str) -> str:
    text = value.strip()
    if text.startswith("```"):
        text = re.sub(
            r"^```(?:[a-zA-Z0-9_-]+)?\s*", "", text, flags=re.IGNORECASE
        )
        text = re.sub(r"\s*```$", "", text)
    if len(text) >= 2 and text[0] == text[-1] and text[0] in {'"', "'"}:
        text = text[1:-1].strip()
    return text[:8000]


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    host = os.getenv("HOST", "127.0.0.1")
    app.run(host=host, port=port, debug=False)
