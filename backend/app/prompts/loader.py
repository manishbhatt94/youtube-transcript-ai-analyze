"""Load and compose prompt text files used by the LLM service."""

from pathlib import Path

PROMPTS_DIR = Path(__file__).parent
SUPPORTED_PROMPT_VERSIONS = ("v2", "v3", "v4")


class PromptConfigurationError(RuntimeError):
    """A required prompt file is missing or the prompt version is unsupported."""


def load_prompt(filename: str) -> str:
    path = PROMPTS_DIR / filename
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise PromptConfigurationError(f"Prompt file not found: {path}") from exc


def assemble_analysis_prompt(version: str) -> str:
    if version not in SUPPORTED_PROMPT_VERSIONS:
        raise PromptConfigurationError(
            f"Unsupported prompt version '{version}'. "
            f"Expected one of {', '.join(SUPPORTED_PROMPT_VERSIONS)}."
        )

    filenames = ["analysis.txt"]
    if version in {"v3", "v4"}:
        filenames.append("v3_examples.txt")
    if version == "v4":
        filenames.append("v4_review.txt")
    filenames.append("focus.txt")
    return "".join(load_prompt(filename) for filename in filenames)
