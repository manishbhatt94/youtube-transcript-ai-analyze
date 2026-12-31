# Transcript Learning Assistant

This repository contains a small, local AI engineering learning project described in [PRODUCT-PLAN-2-DAY-MVP.md](PRODUCT-PLAN-2-DAY-MVP.md).

The React app accepts one English `.txt` or `.srt` transcript, prepares source passages, then asks a configured free OpenRouter model for a grounded summary, relevant action items, and a quiz. The backend validates the response and passage references before display.

This is a transcript-first MVP. YouTube URL ingestion, audio transcription, accounts, saved history, background jobs, streaming, and deployment are deliberately outside the current scope.

## Project Demo

https://github.com/user-attachments/assets/0e245f3a-1541-43c6-9c15-cac467ff3b36


https://github.com/user-attachments/assets/1bd21854-a5cf-422b-81bf-ccbcb8b6f197

<br>

## Prerequisites

- Python 3.11 or newer
- Node.js 20 or newer and npm

## Run the backend

From PowerShell in the repository root:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000

# Or, running with log_level of DEBUG:
python -m uvicorn app.main:app --reload --port 8000 --log-level debug
```

## Run the frontend

Open a second PowerShell window at the repository root:

```powershell
cd frontend
npm install
npm run dev
```

Open the URL shown by Vite, usually `http://localhost:5173`. The page should show “Local backend connected” when the FastAPI process is running.

## Getting a demo transcript

The transcript used while developing this project was obtained in an incognito browser window from [NoteGPT's YouTube transcript generator](https://notegpt.io/youtube-transcript-generator). Download the **text without timestamps** variant and save it as a `.txt` file before uploading it.

The app does not fetch YouTube URLs itself. NoteGPT is only a convenient manual source for learning and testing; follow the applicable rights and terms for any transcript you use.

## Linting and formatting

The repository recommends the Ruff, ESLint, and Prettier VS Code extensions. Open the
repository root in VS Code and install the recommended extensions when prompted.
The checked-in `.vscode/settings.json` enables format-on-save for Python, TypeScript,
TSX, CSS, JSON, and HTML. Python uses Ruff; frontend files use Prettier, with ESLint
auto-fixes enabled for TSX.

From `frontend/`, use `npm run lint`, `npm run lint:fix`, `npm run format`, or
`npm run format:check`. From `backend/`, use `python -m ruff check app`,
`python -m ruff check app --fix`, `python -m ruff format app`, or
`python -m ruff format --check app`.

## Current scope

The app supports UTF-8 text and SRT transcripts up to 256 KiB. Adjacent text is joined into readable passages with IDs. Available timestamps are retained. Untimed text receives IDs without invented timestamps.

Select a transcript and choose **Analyze transcript** to discover its topics.
Then optionally enter a study focus and choose **Generate learning materials**.
Changing the focus and generating again reuses the discovered topics. Selecting
a different file resets them. The focus is limited to 300 characters.

`POST /api/topics` accepts the transcript file and returns topic names.
`POST /api/analyze` accepts the file and optional `study_focus` and
`discovered_topics` form fields. Topics are untrusted hints. Citations on the
generated learning materials are validated against the uploaded transcript.
Analysis can also run independently without discovered topics.

On success, the frontend shows:

- A concise summary.
- Relevant actionable items, or an indication that none were identified.
- Up to five quiz questions, with an explanation if the transcript is insufficient. Answers remain hidden until requested.
- Expandable transcript evidence for summary points, actions and quiz answers. Reference existence is validated; semantic support requires review.
- Copy controls for the generated sections.

The request is synchronous: the browser waits while FastAPI calls OpenRouter and validates the response. Free models can be slow, temporarily rate limited, unavailable, or disconnect during a request. The configured 90-second SDK timeout controls network inactivity; it is not a guaranteed total end-to-end response deadline. The interface reports failures and allows the user to retry.

## OpenRouter configuration

Set `PROMPT_VERSION` in `backend/.env` to `v2`, `v3` or `v4` and restart
the backend to compare prompt variants. See [EVALUATION.md](EVALUATION.md)
for manual grading and the archived original prompt.

Copy `backend/.env.example` to `backend/.env`, add your OpenRouter key, and keep the model set to a model ID ending in `:free`. Never commit `backend/.env` or expose the key to the frontend.

The current example model is `nvidia/nemotron-3-ultra-550b-a55b:free`. Free-model availability, rate limits, latency, and output quality are controlled by OpenRouter and its upstream providers, so another free model may be needed later. A successful response includes model usage when the provider reports it; the backend also logs request duration and diagnostic details at the configured log level.

If a request fails:

- A validation error usually means the selected file is not a readable UTF-8 `.txt` file or exceeds 256 KiB.
- A 429 response means the selected free model or provider is rate limited.
- A connection or timeout error means the provider could not complete the network exchange.
- An output-limit or invalid-analysis error means the model did not return a complete response matching the required JSON shape.

The browser receives a short, user-safe message. Detailed provider diagnostics and raw model output are intended for local debugging logs, not for the UI.

## MVP verification checklist

1. Start the backend and frontend using the commands above.
2. Confirm the health indicator reports that the local backend is connected.
3. Upload a valid NoteGPT `.txt` transcript and generate an analysis.
4. Confirm the summary, action items, and exactly five quiz questions appear.
5. Reveal quiz answers and try the copy controls.
6. Try an unsupported extension, an empty file, and an oversized file.
7. If the provider fails or is rate limited, confirm the UI shows a retryable error without exposing the API key or a Python traceback.

This checklist is a focused manual review for the learning MVP; it is not a promise of provider availability or response time.
