import json
from dataclasses import asdict
from time import perf_counter

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import TypeAdapter, ValidationError
from starlette.concurrency import run_in_threadpool

from app.config import OPENROUTER_MODEL
from app.schemas import Topic
from app.services.llm import (
    PROMPT_VERSION,
    LLMConfigurationError,
    LLMRequestError,
    discover_topics,
    generate_analysis,
)
from app.services.transcript import prepare_passages

app = FastAPI(title="Transcript Learning Assistant API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health() -> dict[str, str]:
    """Confirm that the local backend is running."""
    return {"status": "ok"}


MAX_UPLOAD_BYTES = 256 * 1024


async def read_transcript(file: UploadFile):
    """Validate and prepare passages identically for both requests."""
    filename = file.filename or ""
    if not filename.lower().endswith((".txt", ".srt")):
        raise HTTPException(
            status_code=400, detail="Please upload a .txt or .srt transcript file."
        )

    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413, detail="The transcript must be 256 KiB or smaller."
        )

    if not content:
        raise HTTPException(status_code=400, detail="The transcript file is empty.")

    try:
        transcript = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=400, detail="The transcript must be UTF-8 text."
        ) from exc

    passages = prepare_passages(transcript, filename.lower().endswith(".srt"))
    normalized_transcript = " ".join(p.text for p in passages)
    if not passages:
        raise HTTPException(
            status_code=400, detail="The transcript contains no readable text."
        )
    return filename, normalized_transcript, passages


@app.post("/api/topics")
async def topics(file: UploadFile = File(...)) -> dict[str, object]:
    _, _, passages = await read_transcript(file)
    try:
        result, usage = await run_in_threadpool(discover_topics, passages)
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except LLMRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {**result.model_dump(), "usage": usage}


@app.post("/api/analyze")
async def analyze(
    file: UploadFile = File(...),
    study_focus: str = Form(default="", max_length=300),
    discovered_topics: str = Form(default="[]", max_length=12000),
) -> dict[str, object]:
    """Analyze a transcript with optional, untrusted study hints."""
    filename, normalized_transcript, passages = await read_transcript(file)
    try:
        topic_list = TypeAdapter(list[Topic]).validate_python(
            json.loads(discovered_topics)
        )
        if len(topic_list) > 8:
            raise ValueError("Invalid topics")
    except (ValueError, ValidationError) as exc:
        raise HTTPException(
            status_code=400, detail="Invalid discovered topics."
        ) from exc

    started = perf_counter()
    try:
        analysis, usage = await run_in_threadpool(
            generate_analysis, passages, study_focus.strip(), topic_list
        )
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except LLMRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {
        "status": "completed",
        "filename": filename,
        "character_count": len(normalized_transcript),
        "word_count": len(normalized_transcript.split()),
        "prompt_version": PROMPT_VERSION,
        "model": OPENROUTER_MODEL,
        "latency_ms": round((perf_counter() - started) * 1000),
        "passages": {p.id: asdict(p) for p in passages},
        **analysis.model_dump(),
        "usage": usage,
    }
