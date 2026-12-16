from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.services.llm import LLMConfigurationError, LLMRequestError, generate_summary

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


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...)) -> dict[str, object]:
    """Validate and normalize one transcript for a later analysis sprint."""
    filename = file.filename or ""
    if not filename.lower().endswith(".txt"):
        raise HTTPException(
            status_code=400, detail="Please upload a .txt transcript file."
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

    normalized_transcript = " ".join(transcript.split())
    if not normalized_transcript:
        raise HTTPException(
            status_code=400, detail="The transcript contains no readable text."
        )

    try:
        summary, usage = generate_summary(normalized_transcript)
    except LLMConfigurationError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except LLMRequestError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {
        "status": "completed",
        "filename": filename,
        "character_count": len(normalized_transcript),
        "word_count": len(normalized_transcript.split()),
        "summary": summary,
        "usage": usage,
    }
