import logging
from pathlib import Path

from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI

from app.config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL, OPENROUTER_MODEL

logger = logging.getLogger(__name__)

SUMMARY_PROMPT = (Path(__file__).parents[1] / "prompts" / "summary.txt").read_text(
    encoding="utf-8"
)


class LLMConfigurationError(RuntimeError):
    """The local OpenRouter configuration is incomplete or unsafe."""


class LLMRequestError(RuntimeError):
    """The OpenRouter request could not produce a summary."""


def generate_summary(transcript: str) -> tuple[str, dict[str, int] | None]:
    if not OPENROUTER_API_KEY:
        raise LLMConfigurationError(
            "OpenRouter is not configured. Add OPENROUTER_API_KEY to backend/.env."
        )
    if not OPENROUTER_MODEL.endswith(":free"):
        raise LLMConfigurationError(
            "This MVP only allows a free OpenRouter model ending in ':free'."
        )

    client = OpenAI(
        api_key=OPENROUTER_API_KEY,
        base_url=OPENROUTER_BASE_URL,
        timeout=90.0,
        max_retries=0,
        default_headers={
            "HTTP-Referer": "http://localhost:5173",
            "X-Title": "Transcript Learning Assistant",
        },
    )

    logger.info(
        "Starting OpenRouter summary request: model=%s transcript_characters=%d transcript_words=%d",
        OPENROUTER_MODEL,
        len(transcript),
        len(transcript.split()),
    )

    try:
        response = client.chat.completions.create(
            model=OPENROUTER_MODEL,
            messages=[
                {"role": "system", "content": SUMMARY_PROMPT},
                {
                    "role": "user",
                    "content": f"Analyze this transcript:\n\n<transcript>\n{transcript}\n</transcript>",
                },
            ],
            temperature=0.2,
            max_tokens=700,
        )
    except APITimeoutError as exc:
        logger.warning(
            "OpenRouter summary request timed out: model=%s timeout_seconds=90",
            OPENROUTER_MODEL,
        )
        raise LLMRequestError("OpenRouter timed out. Please try again.") from exc
    except APIConnectionError as exc:
        logger.warning(
            "Could not connect to OpenRouter: model=%s error_type=%s",
            OPENROUTER_MODEL,
            type(exc).__name__,
        )
        raise LLMRequestError(
            "OpenRouter could not be reached. Please try again."
        ) from exc
    except APIStatusError as exc:
        error_body = exc.body if isinstance(exc.body, dict) else {}
        error_detail = error_body.get("error", error_body)
        if not isinstance(error_detail, dict):
            error_detail = {}
        metadata = error_detail.get("metadata", {})
        if not isinstance(metadata, dict):
            metadata = {}

        response_headers = exc.response.headers
        diagnostic_headers = {
            header: response_headers.get(header)
            for header in (
                "retry-after",
                "x-ratelimit-limit-requests",
                "x-ratelimit-remaining-requests",
                "x-ratelimit-reset-requests",
                "x-ratelimit-limit-tokens",
                "x-ratelimit-remaining-tokens",
                "x-ratelimit-reset-tokens",
            )
            if response_headers.get(header) is not None
        }
        logger.warning(
            "OpenRouter summary request failed: model=%s status=%d request_id=%s error_code=%s error_type=%s provider_name=%s provider_id=%s limit_source=%s headers=%s",
            OPENROUTER_MODEL,
            exc.status_code,
            exc.response.headers.get("x-request-id"),
            error_detail.get("code"),
            error_detail.get("type"),
            metadata.get("provider_name"),
            metadata.get("provider_id"),
            metadata.get("limit_source"),
            diagnostic_headers,
        )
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

    summary = response.choices[0].message.content if response.choices else None
    if not summary or not summary.strip():
        logger.warning(
            "OpenRouter returned an empty summary: model=%s request_id=%s",
            OPENROUTER_MODEL,
            getattr(response, "_request_id", None),
        )
        raise LLMRequestError("OpenRouter returned an empty summary.")

    usage = None
    if response.usage:
        usage = {
            "input_tokens": response.usage.prompt_tokens,
            "output_tokens": response.usage.completion_tokens,
            "total_tokens": response.usage.total_tokens,
        }
    logger.info(
        "OpenRouter summary request succeeded: requested_model=%s returned_model=%s request_id=%s usage=%s",
        OPENROUTER_MODEL,
        response.model,
        getattr(response, "_request_id", None),
        usage,
    )
    return summary.strip(), usage
