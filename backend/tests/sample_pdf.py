"""Small synthetic documents for API and browser tests."""

from io import BytesIO

from pypdf import PdfWriter
from pypdf.actions import JavaScript
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

SAMPLE = """Sample Student
sample@example.com
+1 555 123 4567
Location: Example City
https://github.com/example
Summary
Builds test   fixtures.
Skills: SQL, Git
Programming languages: Python
Frameworks and tools: FastAPI
Other skills: Writing
Education
Example University | B.Tech | 2020 - 2024 | CGPA: 8.0
Branch: Computing
Experience
Intern at Sample Company | May 2023 - July 2023
Responsibilities: Wrote tests
Achievements: Passed audit
Projects
Title: Library
Description: Lists books
Technologies: SQLite
Contributions: Built index
Achievements: Won prize
Certifications
Name: Testing
Issuer: Demo
Date: 2024
Achievements
Example award"""


def pdf(*pages: str, encrypted: bool = False, active: bool = False) -> bytes:
    writer = PdfWriter()
    for text in pages or (SAMPLE,):
        page = writer.add_blank_page(width=612, height=792)
        if not text:
            continue
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
        )
        stream = DecodedStreamObject()
        stream.set_data(
            b"BT /F1 11 Tf 40 740 Td 14 TL "
            + b" ".join(
                b"<" + line.encode().hex().encode() + b"> Tj T*"
                for line in text.splitlines()
            )
            + b" ET"
        )
        page.replace_contents(stream)
    if encrypted:
        writer.encrypt("sample")
    if active:
        writer.add_open_action(JavaScript("void(0)"))
    output = BytesIO()
    writer.write(output)
    return output.getvalue()
