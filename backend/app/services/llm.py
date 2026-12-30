import json
import logging
import os
import time
from urllib.parse import urlsplit

from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI
from pydantic import ValidationError

from app.config import (
    ALLOW_PAID_MODELS,
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    OPENROUTER_MODEL,
)
from app.prompts.loader import (
    SUPPORTED_PROMPT_VERSIONS,
    PromptConfigurationError,
    assemble_analysis_prompt,
    load_prompt,
)
from app.schemas import AnalysisResult, Topic, TopicsResult
from app.services.transcript import Passage, format_passages

logger = logging.getLogger("uvicorn.error")
OPENROUTER_TIMEOUT_SECONDS = 90
MAX_OUTPUT_TOKENS = 8000

PROMPT_VERSION = os.getenv("PROMPT_VERSION", "v2").strip()


class LLMConfigurationError(RuntimeError):
    """The local OpenRouter configuration is incomplete or unsafe."""


class LLMRequestError(RuntimeError):
    """The OpenRouter request could not produce a valid analysis."""


def _log_openai_exception(exc: Exception, duration_ms: int) -> None:
    """Log useful SDK failure details without request headers or transcript data."""
    request = getattr(exc, "request", None)
    request_url = getattr(request, "url", None)
    if request_url:
        parsed_url = urlsplit(str(request_url))
        safe_url = f"{parsed_url.scheme}://{parsed_url.netloc}{parsed_url.path}"
    else:
        safe_url = None

    response = getattr(exc, "response", None)
    response_headers = getattr(response, "headers", {})
    diagnostic_headers = {
        header: response_headers.get(header)
        for header in (
            "retry-after",
            "x-request-id",
            "x-ratelimit-limit-requests",
            "x-ratelimit-remaining-requests",
            "x-ratelimit-reset-requests",
            "x-ratelimit-limit-tokens",
            "x-ratelimit-remaining-tokens",
            "x-ratelimit-reset-tokens",
        )
        if response_headers.get(header) is not None
    }
    cause = exc.__cause__ or exc.__context__
    error_body = getattr(exc, "body", None)
    error_detail = (
        error_body.get("error", error_body) if isinstance(error_body, dict) else {}
    )
    if not isinstance(error_detail, dict):
        error_detail = {}
    metadata = error_detail.get("metadata", {})
    if not isinstance(metadata, dict):
        metadata = {}

    logger.debug(
        "OpenRouter SDK exception details: model=%s duration_ms=%d exception_type=%s message=%s "
        "status_code=%s request_id=%s method=%s url=%s provider_name=%s "
        "provider_id=%s limit_source=%s response_headers=%s cause_type=%s cause=%s",
        OPENROUTER_MODEL,
        duration_ms,
        type(exc).__name__,
        str(exc),
        getattr(exc, "status_code", None),
        response_headers.get("x-request-id"),
        getattr(request, "method", None),
        safe_url,
        metadata.get("provider_name"),
        metadata.get("provider_id"),
        metadata.get("limit_source"),
        diagnostic_headers,
        type(cause).__name__ if cause else None,
        str(cause) if cause else None,
        exc_info=(type(exc), exc, exc.__traceback__),
    )


def _log_analysis_parse_error(
    exc: Exception,
    content: str,
    request_id: str | None,
    finish_reason: str | None,
) -> None:
    """Log JSON or schema validation details and a small local output excerpt."""
    if isinstance(exc, json.JSONDecodeError):
        excerpt_start = max(0, exc.pos - 100)
        excerpt_end = min(len(content), exc.pos + 100)
        logger.debug(
            "Analysis JSON decode failure: model=%s request_id=%s "
            "finish_reason=%s error=%s line=%d column=%d position=%d "
            "content_characters=%d excerpt=%r",
            OPENROUTER_MODEL,
            request_id,
            finish_reason,
            exc.msg,
            exc.lineno,
            exc.colno,
            exc.pos,
            len(content),
            content[excerpt_start:excerpt_end],
            exc_info=(type(exc), exc, exc.__traceback__),
        )
        return

    validation_errors = (
        exc.errors(include_input=False)
        if isinstance(exc, ValidationError)
        else str(exc)
    )
    logger.debug(
        "Analysis schema validation failure: model=%s request_id=%s "
        "finish_reason=%s error_type=%s content_characters=%d errors=%s",
        OPENROUTER_MODEL,
        request_id,
        finish_reason,
        type(exc).__name__,
        len(content),
        validation_errors,
        exc_info=(type(exc), exc, exc.__traceback__),
    )


def validate_analysis_citations(
    result: AnalysisResult, passages: list[Passage]
) -> None:
    """Reject learning items that reference passages absent from the transcript."""
    known_ids = {passage.id for passage in passages}
    for item in [*result.summary_points, *result.action_items, *result.quiz]:
        if not set(item.passage_ids) <= known_ids:
            raise ValueError("Unknown passage reference")


def _generate(
    passages: list[Passage],
    system_prompt: str,
    user_data: str,
    result_type: type[AnalysisResult] | type[TopicsResult],
) -> tuple[AnalysisResult | TopicsResult, dict[str, int] | None]:
    if PROMPT_VERSION not in SUPPORTED_PROMPT_VERSIONS:
        raise LLMConfigurationError("PROMPT_VERSION must be v2, v3 or v4.")
    transcript = format_passages(passages)
    if not OPENROUTER_API_KEY:
        raise LLMConfigurationError(
            "OpenRouter is not configured. Add OPENROUTER_API_KEY to backend/.env."
        )
    if ALLOW_PAID_MODELS == "false" and not OPENROUTER_MODEL.endswith(":free"):
        raise LLMConfigurationError(
            "This MVP only allows a free OpenRouter model ending in ':free'."
        )

    client = OpenAI(
        api_key=OPENROUTER_API_KEY,
        base_url=OPENROUTER_BASE_URL,
        timeout=float(OPENROUTER_TIMEOUT_SECONDS),
        max_retries=0,
        default_headers={
            "HTTP-Referer": "http://localhost:5173",
            "X-Title": "Transcript Learning Assistant",
        },
    )

    logger.info(
        "Starting OpenRouter analysis request: model=%s transcript_characters=%d transcript_words=%d timeout_seconds=%d max_output_tokens=%d",
        OPENROUTER_MODEL,
        len(transcript),
        len(transcript.split()),
        OPENROUTER_TIMEOUT_SECONDS,
        MAX_OUTPUT_TOKENS,
    )

    request_started_at = time.perf_counter()
    try:
        response = client.chat.completions.create(
            model=OPENROUTER_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_data,
                },
            ],
            temperature=0.2,
            max_tokens=MAX_OUTPUT_TOKENS,
        )
    except APITimeoutError as exc:
        elapsed_ms = round((time.perf_counter() - request_started_at) * 1000)
        _log_openai_exception(exc, elapsed_ms)
        logger.warning("OpenRouter analysis request timed out.")
        raise LLMRequestError("OpenRouter timed out. Please try again.") from exc
    except APIConnectionError as exc:
        elapsed_ms = round((time.perf_counter() - request_started_at) * 1000)
        _log_openai_exception(exc, elapsed_ms)
        logger.warning("Could not connect to OpenRouter.")
        raise LLMRequestError(
            "OpenRouter could not be reached. Please try again."
        ) from exc
    except APIStatusError as exc:
        elapsed_ms = round((time.perf_counter() - request_started_at) * 1000)
        _log_openai_exception(exc, elapsed_ms)
        logger.warning("OpenRouter analysis request failed: status=%d", exc.status_code)
        if exc.status_code == 429:
            raise LLMRequestError(
                "The selected free model is rate limited. Please try again later or choose another free model."
            ) from exc
        if exc.status_code in {401, 403}:
            raise LLMRequestError(
                "OpenRouter rejected the API key or model access."
            ) from exc
        raise LLMRequestError(
            f"OpenRouter returned an error ({exc.status_code})."
        ) from exc

    choice = response.choices[0] if response.choices else None
    content = choice.message.content if choice else None
    finish_reason = choice.finish_reason if choice else None
    request_duration_ms = round((time.perf_counter() - request_started_at) * 1000)

    logger.debug(
        "OpenRouter raw analysis response: model=%s request_id=%s completion_id=%s duration_ms=%d finish_reason=%s content=%s",
        OPENROUTER_MODEL,
        getattr(response, "_request_id", None),
        response.id,
        request_duration_ms,
        finish_reason,
        content,
    )

    if not content or not content.strip():
        logger.warning(
            "OpenRouter returned an empty analysis: model=%s request_id=%s",
            OPENROUTER_MODEL,
            getattr(response, "_request_id", None),
        )
        raise LLMRequestError("OpenRouter returned an empty analysis.")

    if finish_reason == "length":
        # The API call succeeded, but the model stopped before completing our JSON contract.
        logger.warning(
            "OpenRouter returned an incomplete analysis at its output token limit: "
            "model=%s completion_id=%s duration_ms=%d finish_reason=%s "
            "output_tokens=%s max_output_tokens=%d",
            OPENROUTER_MODEL,
            response.id,
            request_duration_ms,
            finish_reason,
            response.usage.completion_tokens if response.usage else None,
            MAX_OUTPUT_TOKENS,
        )
        raise LLMRequestError(
            "The model response hit its output limit before it could finish. Please try again."
        )

    try:
        parsed = json.loads(content.strip())
        result = result_type.model_validate(parsed)
        if isinstance(result, AnalysisResult):
            validate_analysis_citations(result, passages)
            if len(result.quiz) < 5 and not result.quiz_insufficient_reason:
                raise ValueError("Missing explanation for an incomplete quiz")
            if len(result.quiz) == 5 and result.quiz_insufficient_reason:
                raise ValueError("Unexpected insufficient-content explanation")
            applied = result.focus_status in {"applied", "partially_applied"}
            if applied != bool(result.focus_sentence and result.focus_sentence.strip()):
                raise ValueError("Inconsistent focus metadata")
    except (json.JSONDecodeError, TypeError, ValueError) as exc:
        _log_analysis_parse_error(
            exc,
            content,
            getattr(response, "_request_id", None),
            finish_reason,
        )
        logger.warning("OpenRouter returned an invalid analysis response.")
        raise LLMRequestError(
            "The model returned an invalid analysis. Please try again."
        ) from exc

    usage = None
    if response.usage:
        usage = {
            "input_tokens": response.usage.prompt_tokens,
            "output_tokens": response.usage.completion_tokens,
            "total_tokens": response.usage.total_tokens,
        }
    logger.info(
        "OpenRouter analysis request succeeded: requested_model=%s returned_model=%s request_id=%s completion_id=%s duration_ms=%d finish_reason=%s usage=%s",
        OPENROUTER_MODEL,
        response.model,
        getattr(response, "_request_id", None),
        response.id,
        request_duration_ms,
        finish_reason,
        usage,
    )
    return result, usage


def discover_topics(
    passages: list[Passage],
) -> tuple[TopicsResult, dict[str, int] | None]:
    try:
        topics_prompt = load_prompt("topics.txt")
    except PromptConfigurationError as exc:
        raise LLMConfigurationError(str(exc)) from exc
    result, usage = _generate(
        passages,
        topics_prompt,
        json.dumps({"transcript": format_passages(passages)}, ensure_ascii=False),
        TopicsResult,
    )
    assert isinstance(result, TopicsResult)
    return result, usage


def generate_analysis(
    passages: list[Passage],
    study_focus: str = "",
    topics: list[Topic] | None = None,
) -> tuple[AnalysisResult, dict[str, int] | None]:
    try:
        analysis_prompt = assemble_analysis_prompt(PROMPT_VERSION)
    except PromptConfigurationError as exc:
        raise LLMConfigurationError(str(exc)) from exc
    result, usage = _generate(
        passages,
        analysis_prompt,
        json.dumps(
            {
                "transcript": format_passages(passages),
                "study_focus": study_focus,
                "topics": [topic.model_dump() for topic in topics or []],
            },
            ensure_ascii=False,
        ),
        AnalysisResult,
    )
    assert isinstance(result, AnalysisResult)
    if bool(study_focus) == (result.focus_status == "not_requested"):
        raise LLMRequestError(
            "The model returned inconsistent focus information. Please try again."
        )
    return result, usage
