# Prompt Gym

A local-first prompt practice web app powered by **Google Gemini**.

Write a prompt → run it → get a response → score it out of 10 → improve it → run the better version.
No sign-in. Chats are stored in your browser.

> Design concept deck from the earlier exploration: [`prompt_gym_demo.html`](prompt_gym_demo.html)

---

## Features

- **Chat with Gemini** — prompts go through a Flask server; the API key never reaches the browser.
- **Prompt score** — an overall score out of 10 plus feedback for:
  - Clarity
  - Context
  - Specificity
  - Output format
  - Constraints
- **Improve prompt** — Gemini rewrites your prompt while keeping your original goal. The suggestion is editable before you run it.
- **Chat history** — New Chat button, recent chats, local persistence via `localStorage`.
- **Copy buttons** for prompts and responses.
- **Clear states** — empty state, loading indicator, error messages, and a setup banner when the API key is missing.
- **Responsive** desktop and mobile layout with an off-canvas sidebar on small screens.
- **Accessible** labels, keyboard support (`Enter` to run, `Shift + Enter` for a new line, `Ctrl/Cmd + K` for a new chat), native dialogs, and live regions.

---

## Setup

### 1. Install dependencies

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

On macOS/Linux, activate with `source .venv/bin/activate` instead.

### 2. Add your Gemini API key

The project already contains a `.env` file created from `.env.example`. Open it and
replace the placeholder:

```env
GEMINI_API_KEY=your_real_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

If `.env` is missing, copy `.env.example` to `.env` first.

Get a key from <https://aistudio.google.com/apikey>.

- `GEMINI_API_KEY` stays on the server. It is never sent to the frontend and `.env` is ignored by Git.
- Save `.env`, then refresh the browser tab. The app picks up a newly added key without a server restart.
- `GEMINI_MODEL` is read at request time, but changing it needs a restart (`python app.py`) so the new value is loaded.
- `PUBLIC_URL` is optional. Set it to a public tunnel URL to show a **Copy link** button in the app header. Leave it empty for local-only use.

### 3. Run the app

```powershell
python app.py
```

Open <http://127.0.0.1:5000>.

If the key is missing, the app still starts and clearly shows a setup banner. Run / score / improve will return an honest “API key not configured” error — no fake AI responses are generated.

---

## How it works

```
Browser (HTML/CSS/JS)
   │  fetch /api/run | /api/score | /api/improve
   ▼
Flask server (app.py)
   │  x-goog-api-key: GEMINI_API_KEY
   ▼
Google Gemini API (model from GEMINI_MODEL)
```

| Route | Purpose |
| --- | --- |
| `GET /` | App shell |
| `GET /api/config` | Safe config: whether a key exists + model name |
| `POST /api/run` | Sends the prompt + recent conversation to Gemini |
| `POST /api/score` | Asks Gemini for structured JSON scores and feedback |
| `POST /api/improve` | Asks Gemini for a rewritten prompt |

Scoring asks Gemini for JSON (`responseMimeType: application/json`) and then the server parses, validates and clamps every score to `0–10`, so a malformed reply never breaks the UI.

---

## Project structure

```
app.py                     Flask server + Gemini integration
templates/index.html       App shell
static/styles.css          Responsive UI styles
static/app.js              Chat state, rendering, API calls, localStorage
tests/test_app.py          Server tests (Gemini is mocked, no key needed)
requirements.txt           Python dependencies
.env.example               Safe placeholder env file
.gitignore                 Keeps .env and virtualenv out of Git
README.md                  This file
```

The earlier presentation files (`prompt_gym_demo.html`, `Prompt_Gym_Demo.pptx`, `build_prompt_gym_ppt.py`) are still in the folder and are not part of the web app.

---

## Tests

The tests never call Gemini and never need an API key:

```powershell
python -m unittest discover -s tests -v
```

They cover validation, the missing-key message, history building, score normalisation/clamping, malformed score JSON, prompt cleanup, and upstream error mapping.

---

## Troubleshooting

| Message | What to do |
| --- | --- |
| “Gemini API key is not configured” | Add `GEMINI_API_KEY` to `.env`, save it, and refresh the browser tab. |
| “Gemini rejected the API key” | Check that the key is copied correctly and is active in Google AI Studio. |
| “Gemini model ‘…’ was not found” | Set `GEMINI_MODEL` in `.env` to a model your key can use, then restart. |
| “Gemini’s rate limit was reached” | Wait a moment and try again, or check your Gemini quota. |
| “Gemini is having trouble right now” | That model is busy (HTTP 503). Set `GEMINI_MODEL=gemini-3.5-flash-lite` in `.env` and restart. |
| “Could not reach Gemini” | Check your internet connection and try again. |
| “Could not reach the app server” | Make sure `python app.py` is still running. |

---

## Notes

- Chats live in `localStorage` under `promptgym.chats.v1`. Clearing browser data removes them.
- The app is intentionally local-only (binds to `127.0.0.1`). For deployment, put it behind a production WSGI server and add authentication/rate limiting.
- Score and improve consume Gemini tokens just like a normal chat request.
