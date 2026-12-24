"""Stable page-local offsets into normalized source text. Never parse the file here."""

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from hashlib import sha256
from uuid import UUID, uuid5

from app.services.resume_parser import LABELS, normalize


@dataclass(frozen=True)
class Page:
    text: str
    number: int | None = None


@dataclass(frozen=True)
class Span:
    id: UUID
    index: int
    page_number: int | None
    section: str | None
    start: int
    end: int
    text: str
    digest: str


def digest(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


def sections(text: str) -> Iterator[tuple[int, int, str | None]]:
    start = 0
    heading = None
    for match in re.finditer(r"(?m)^([^:\n]{1,80})(?::|$)", text):
        label = match[1].strip()
        if label.casefold() in LABELS:
            if match.start() > start:
                yield start, match.start(), heading
            start, heading = match.start(), label
    yield start, len(text), heading


def split(
    document_id: UUID,
    pages: list[Page],
    size: int,
    overlap: int,
    token_limit: Callable[[str], int] | None = None,
) -> list[Span]:
    if size < 1 or overlap < 0 or overlap * 2 >= size:
        raise ValueError("Invalid overlap")
    spans: list[Span] = []
    seen = set()
    for page in pages:
        text = normalize(page.text)
        for begin, stop, section in sections(text):
            pos = begin
            previous_end = begin
            while pos < stop:
                end = min(stop, pos + size)
                if token_limit:
                    end = min(end, pos + max(1, token_limit(text[pos:end])))
                if end < stop:
                    # Prefer complete lines, then sentences or words near the window end.
                    low = pos + (end - pos) // 2
                    for boundary in ("\n", ". ", " "):
                        cut = text.rfind(boundary, low, end)
                        if cut >= low:
                            end = cut + len(boundary)
                            break
                raw = text[pos:end]
                part = raw.strip()
                left = pos + len(raw) - len(raw.lstrip())
                fingerprint = digest(part)
                if part and end > previous_end and fingerprint not in seen:
                    seen.add(fingerprint)
                    key = f"{page.number}/{left}/{fingerprint}"
                    spans.append(
                        Span(
                            uuid5(document_id, key),
                            len(spans),
                            page.number,
                            section,
                            left,
                            left + len(part),
                            part,
                            fingerprint,
                        )
                    )
                if end >= stop:
                    break
                previous_end = end
                pos = end - min(overlap, (end - pos) // 3)
                if pos > begin and text[pos - 1].isalnum() and text[pos].isalnum():
                    space = text.find(" ", pos, end)
                    if space >= 0:
                        pos = space + 1
    return spans
