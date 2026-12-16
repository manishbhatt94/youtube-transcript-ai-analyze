# Transcript Learning Assistant

This repository contains the two-day AI engineering learning project described in [PRODUCT-PLAN-2-DAY-MVP.md](PRODUCT-PLAN-2-DAY-MVP.md).

Sprint 2 adds a `.txt` transcript upload flow. The backend validates and normalizes the file, then returns its normalized word and character counts. LLM analysis is intentionally deferred to the next sprint.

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
```

## Run the frontend

Open a second PowerShell window at the repository root:

```powershell
cd frontend
npm install
npm run dev
```

Open the URL shown by Vite, usually `http://localhost:5173`. The page should show “Local backend connected” when the FastAPI process is running.

## Current scope

The app currently supports NoteGPT text transcripts without timestamps in `.txt` format, up to 256 KiB. Input normalization collapses line breaks and repeated whitespace so sentences split across transcript lines are sent as continuous text. Sprint 3 adds a summary call through the pinned free OpenRouter model configured in `backend/.env`.

## OpenRouter configuration

Copy `backend/.env.example` to `backend/.env`, add your OpenRouter key, and keep the model set to a model ID ending in `:free`. Never commit `backend/.env` or expose the key to the frontend.
