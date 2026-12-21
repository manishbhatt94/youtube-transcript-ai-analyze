"""Prepare readable source passages while retaining available time ranges."""

import re
from dataclasses import dataclass

TIME = r"\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d{3})?"
CUE = re.compile(rf"^\s*({TIME})\s*-->\s*({TIME})(?:\s.*)?$")
RANGE = re.compile(rf"^\s*({TIME})\s+-\s+({TIME})\s*$")
STAMP = re.compile(rf"^\s*\[?({TIME})\]?\s+(.*)$")


@dataclass
class Passage:
    id: str
    text: str
    start_seconds: float | None = None
    end_seconds: float | None = None


def seconds(value: str) -> float:
    parts = value.replace(",", ".").split(":")
    total = 0.0
    for part in parts:
        total = total * 60 + float(part)
    return total


def prepare_passages(text: str, is_srt: bool = False) -> list[Passage]:
    """Join adjacent cues into approximately 600-character passages."""
    lines = text.splitlines()
    pieces: list[tuple[str, float | None, float | None]] = []
    start = end = None
    buffer: list[str] = []

    def flush() -> None:
        if buffer:
            pieces.append((" ".join(buffer), start, end))
            buffer.clear()

    for line in lines:
        line = line.strip()
        match = CUE.match(line)
        time_range = RANGE.match(line) if not is_srt else None
        stamp = STAMP.match(line) if not match else None
        if match:
            flush()
            start, end = seconds(match[1]), seconds(match[2])
        elif time_range:
            flush()
            start, end = seconds(time_range[1]), seconds(time_range[2])
        elif stamp and not is_srt:
            flush()
            start, end = seconds(stamp[1]), None
            if stamp[2].strip():
                buffer.append(stamp[2].strip())
        elif not line:
            flush()
            start = end = None
        elif is_srt and line.isdigit() and not buffer:
            continue
        else:
            buffer.append(line)
    flush()

    passages: list[Passage] = []
    for piece, start, end in pieces:
        # Split unusually long untimed lines without fabricating timestamps.
        words = piece.split()
        fragments: list[str] = []
        current = ""
        for word in words:
            if current and len(current) + len(word) + 1 > 600:
                fragments.append(current)
                current = ""
            current = f"{current} {word}".strip()
        if current:
            fragments.append(current)
        for fragment in fragments:
            previous = passages[-1] if passages else None
            if (
                previous
                and len(previous.text) + len(fragment) + 1 <= 600
                and (previous.start_seconds is None) == (start is None)
            ):
                previous.text += " " + fragment
                new_end = end if end is not None else start
                if new_end is not None:
                    previous.end_seconds = max(previous.end_seconds or 0, new_end)
            else:
                passages.append(Passage(f"P{len(passages) + 1}", fragment, start, end))
    return passages


def format_passages(passages: list[Passage]) -> str:
    return "\n".join(f"[{p.id}] {p.text}" for p in passages)
