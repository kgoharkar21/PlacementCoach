"""Bounded, synchronous PDF work run outside FastAPI's event loop."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import BinaryIO
from uuid import UUID

from app.core.config import Settings
from app.core.errors import PublicError
from app.schemas.resume import Extraction, PageText, ResumeData
from app.services.resume_parser import Extractor, evidence, normalize
from app.storage.resumes import PrivateFiles

ERRORS = {
    "invalid_pdf": "This PDF is damaged or unreadable. Choose a different PDF.",
    "encrypted_pdf": "Remove password protection or encryption before uploading.",
    "active_content": "Export a plain PDF without embedded files or automatic actions.",
    "too_many_pages": "This PDF exceeds the page limit.",
    "too_much_text": "This PDF exceeds the text extraction limit.",
}


def display_name(name: str, mime: str | None) -> str:
    if (
        not name
        or len(name) > 180
        or re.search(r"[/\\:\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]", name)
        or name.startswith(".")
    ):
        raise PublicError(
            422, "invalid_filename", "Use a simple filename without directories."
        )
    if not name.lower().endswith(".pdf") or mime != "application/pdf":
        raise PublicError(415, "pdf_only", "Select a PDF file with a .pdf extension.")
    return name


def save_source(
    store: PrivateFiles, key: UUID, stream: BinaryIO, config: Settings
) -> int:
    if not re.fullmatch(rb"%PDF-[12]\.\d", stream.read(8)):
        raise PublicError(422, "invalid_pdf", ERRORS["invalid_pdf"])
    stream.seek(0, 2)
    stream.seek(max(0, stream.tell() - 1024))
    if not stream.read().rstrip().endswith(b"%%EOF"):
        raise PublicError(422, "invalid_pdf", ERRORS["invalid_pdf"])
    try:
        return store.save(key, stream, config.resume_max_bytes)
    except ValueError:
        raise PublicError(
            413, "file_too_large", "This PDF exceeds the size limit."
        ) from None


def read_source(store: PrivateFiles, key: UUID, config: Settings) -> list[PageText]:
    with store.open(key) as source:
        try:
            worker = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    str(Path(__file__).with_name("pdf_worker.py")),
                    str(config.resume_max_pages),
                    str(config.resume_max_chars),
                ],
                stdin=source,
                stdout=subprocess.PIPE,
                env={
                    key: os.environ[key]
                    for key in ("SystemRoot", "WINDIR", "TEMP", "TMP")
                    if key in os.environ
                },
                stderr=subprocess.DEVNULL,
                timeout=config.resume_timeout_seconds,
                check=True,
            )
            result = json.loads(worker.stdout)
        except (subprocess.SubprocessError, ValueError):
            raise PublicError(
                422,
                "parser_limit",
                "PDF processing stopped. Retry or choose a simpler PDF.",
            ) from None
    if "error" in result:
        code = result["error"]
        raise PublicError(422, code, ERRORS[code])
    return [
        PageText(page=i, text=text, normalized=normalize(text))
        for i, text in enumerate(result["pages"], 1)
    ]


def parse_fields(pages: list[PageText], extractor: Extractor) -> dict:
    chars = sum(len(page.normalized) for page in pages)
    insufficient = sum(c.isalnum() for page in pages for c in page.normalized) < 30
    status = "needs_review"
    try:
        data = ResumeData.model_validate(extractor.extract(pages))
        references = evidence(data, pages)
    except Exception:  # noqa: BLE001 - isolate failed extractors, including validation failures
        # Keep validated original text available without persisting a partial or invalid draft.
        data = ResumeData()
        references = {}
        status = "failed"
    meta = Extraction(
        parser="pypdf + sections v1",
        page_count=len(pages),
        character_count=chars,
        insufficient_text=insufficient,
        evidence=references,
    )
    return {
        "status": status,
        "parsed": data.model_dump(),
        "extraction": meta.model_dump(),
    }
