"""One structured, single-column layout for both private artifacts."""

from collections.abc import Iterator
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from threading import Lock
from uuid import UUID, uuid4
from xml.sax.saxutils import escape

from docx import Document
from docx.shared import Pt, RGBColor
from pypdf import PdfReader
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate

from app.core.errors import PublicError
from app.schemas.tailor import Content, Format
from app.storage.resumes import LocalFiles

LIMIT = 5 * 1024 * 1024
MIME: dict[Format, str] = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
LOCK = Lock()


def paragraphs(content: Content) -> Iterator[tuple[str, str]]:
    previous = ""
    intro = True
    for block in content.blocks:
        section = block.section
        if section != "Contact" and intro:
            for h in content.highlights:
                yield "Normal", h.lead + " — " + h.text
            intro = False
        if section != previous and section != "Contact":
            yield "Heading 1", section
        previous = section
        if section == "Skills":
            yield "Normal", ", ".join(c.text for c in block.claims)
            continue
        if section == "Contact":
            contact = [c.text for c in block.claims if c.key != "full_name"]
            if block.claims[0].key == "full_name":
                yield "Title", block.claims[0].text
            if contact:
                yield "Normal", "  /  ".join(contact)
            continue
        for i, c in enumerate(block.claims):
            title = (
                i == 0
                and len(block.claims) > 1
                and section in ("Experience", "Projects", "Education", "Certifications")
            )
            yield (
                "Heading 2" if title else "Normal",
                (c.label + " — " if c.label else "") + c.text,
            )


def pdf(lines: list[tuple[str, str]]) -> bytes:
    # ReportLab shares its font registry between documents.
    with LOCK:
        if "Pilot" not in pdfmetrics.getRegisteredFontNames():
            for name, file in [("Pilot", "Vera.ttf"), ("PilotBold", "VeraBd.ttf")]:
                pdfmetrics.registerFont(TTFont(name, file))
        stream = BytesIO()
        doc = SimpleDocTemplate(
            stream,
            pagesize=letter,
            leftMargin=50,
            rightMargin=50,
            topMargin=42,
            bottomMargin=42,
            title="Resume",
            author="",
        )
        story = []
        for style, value in lines:
            font = "Pilot" if style == "Normal" else "PilotBold"
            if any(
                ord(ch) not in pdfmetrics.getFont(font).face.charToGlyph for ch in value
            ):
                raise ValueError("Unsupported glyph")
            size = {"Normal": 10, "Title": 20, "Heading 1": 13, "Heading 2": 11}[style]
            fmt = ParagraphStyle(
                style,
                fontName=font,
                fontSize=size,
                leading=size + 4,
                spaceBefore=8 if style == "Heading 1" else 0,
                spaceAfter=3,
                keepWithNext=style != "Normal",
            )
            story.append(Paragraph(escape(value), fmt))
        doc.build(story)
        return stream.getvalue()


def docx(lines: list[tuple[str, str]]) -> bytes:
    document = Document()
    document.core_properties.author = ""
    document.core_properties.comments = ""
    for key, size in [
        ("Title", 19),
        ("Normal", 12),
        ("Heading 1", 15),
        ("Heading 2", 13),
    ]:
        style = document.styles[key]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.font.bold = key != "Normal"
        style.paragraph_format.space_after = Pt(4)
        style.paragraph_format.space_before = Pt(8 if key == "Heading 1" else 0)
        style.paragraph_format.keep_with_next = key != "Normal"
    for node in document.styles["Title"].element.xpath("./w:pPr/w:pBdr"):
        node.getparent().remove(node)
    for key, value in lines:
        document.add_paragraph(value, style=key)
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


def render(content: Content) -> dict[str, bytes]:
    lines = list(paragraphs(content))
    data = {"pdf": pdf(lines), "docx": docx(lines)}
    if any(not 0 < len(blob) <= LIMIT for blob in data.values()):
        raise ValueError("Export size")
    reader = PdfReader(BytesIO(data["pdf"]), strict=True)
    if not 1 <= len(reader.pages) <= 30:
        raise ValueError("Export pages")
    expected = "".join(t for _, t in lines)
    actual = "".join(page.extract_text() for page in reader.pages)
    if "".join(actual.split()) != "".join(expected.split()):
        raise ValueError("PDF text mismatch")
    if [p.text for p in Document(BytesIO(data["docx"])).paragraphs] != [
        t for _, t in lines
    ]:
        raise ValueError("Word text mismatch")
    return data


class Store:
    def __init__(self, root: Path):
        self.formats = {
            fmt: LocalFiles(root / "tailored", extension="." + fmt) for fmt in MIME
        }

    def save(self, data: dict[str, bytes], manifest: dict) -> None:
        for fmt in MIME:
            blob = data[fmt]
            key = uuid4()
            self.formats[fmt].save(key, BytesIO(blob), LIMIT)
            manifest[fmt] = {"key": str(key), "sha256": sha256(blob).hexdigest()}
            self.read(manifest, fmt)

    def discard(self, manifest: dict) -> None:
        for fmt, item in manifest.items():
            self.formats[fmt].discard_incomplete(UUID(item["key"]))

    def read(self, manifest: dict, fmt: Format) -> bytes:
        try:
            item = manifest[fmt]
            with self.formats[fmt].open(UUID(item["key"])) as stream:
                blob = stream.read(LIMIT + 1)
            if 0 < len(blob) <= LIMIT and sha256(blob).hexdigest() == item["sha256"]:
                return blob
        except (OSError, KeyError, ValueError, TypeError):
            pass
        raise PublicError(
            503,
            "export_unavailable",
            "File unavailable. Retry or generate a new version.",
        )
