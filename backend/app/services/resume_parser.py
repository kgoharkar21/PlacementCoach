"""Conservative extraction of explicitly written resume facts. All suggestions need review."""

import re
from typing import Protocol

from pydantic import EmailStr, TypeAdapter, ValidationError

from app.schemas.resume import PageText, ResumeData

HEADINGS = {
    "summary": (
        "summary",
        "professional summary",
        "career objective",
        "objective",
        "profile",
    ),
    "technical_skills": ("skills", "technical skills", "technical competencies"),
    "programming_languages": ("programming languages",),
    "frameworks_tools": (
        "frameworks",
        "tools",
        "frameworks and tools",
        "frameworks & tools",
        "technologies",
    ),
    "other_skills": ("other skills", "soft skills", "languages"),
    "education": (
        "education",
        "academic qualifications",
        "educational qualifications",
        "academics",
    ),
    "experience": (
        "work experience",
        "professional experience",
        "experience",
        "employment",
        "internships",
        "employment history",
    ),
    "projects": (
        "projects",
        "personal projects",
        "academic projects",
        "selected projects",
    ),
    "certifications": ("certifications", "certificates", "licenses and certifications"),
    "achievements": ("achievements", "awards", "honors and awards"),
}
LABELS = {label: key for key, labels in HEADINGS.items() for label in labels}
FIELDS = {
    "education": {
        "institution": "institution",
        "university": "institution",
        "college": "institution",
        "degree": "degree",
        "branch": "branch",
        "specialization": "branch",
        "cgpa": "grade",
        "percentage": "grade",
        "grade": "grade",
        "gpa": "grade",
    },
    "experience": {
        "organization": "organization",
        "employer": "organization",
        "company": "organization",
        "role": "role",
        "position": "role",
        "job title": "role",
        "responsibilities": "responsibilities",
        "achievements": "achievements",
    },
    "projects": {
        "project": "title",
        "title": "title",
        "project title": "title",
        "description": "description",
        "technologies": "technologies",
        "tech stack": "technologies",
        "technologies used": "technologies",
        "contributions": "contributions",
        "achievements": "achievements",
    },
    "certifications": {
        "name": "name",
        "certification": "name",
        "certificate": "name",
        "issuer": "issuer",
        "issued by": "issuer",
        "date": "date",
        "issue date": "date",
    },
}
PERIOD = re.compile(
    r"^((?:[A-Za-z]{3,9} +)?(?:19|20)\d{2})\s*(?:-|–|—|to)\s*((?:[A-Za-z]{3,9} +)?(?:19|20)\d{2}|present|current)$",
    re.IGNORECASE,
)


class Extractor(Protocol):
    def extract(self, pages: list[PageText]) -> dict: ...


def normalize(text: str) -> str:
    lines = [re.sub(r"[^\S\n]+", " ", line).strip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def contact(lines: list[str]) -> dict:
    data: dict[str, str | list[str]] = {}
    text = "\n".join(lines)
    email = re.search(
        r"(?<![\w.+-])[\w.+-]{1,64}@[\w.-]{1,253}\.[a-zA-Z]{2,63}\b", text
    )
    if email:
        try:
            data["email"] = TypeAdapter(EmailStr).validate_python(email.group())
        except ValidationError:
            pass
    phone = re.search(r"(?<!\w)\+?\d[\d ().-]{6,22}\d(?!\w)", text)
    if (
        phone
        and 7 <= sum(c.isdigit() for c in phone.group()) <= 15
        and not PERIOD.match(phone.group())
    ):
        data["phone"] = phone.group()
    data["professional_links"] = [
        s.rstrip(".,)")
        for s in re.findall(
            r"(?:https?://|(?:www\.)?(?:linkedin\.com/|github\.com/))[^\s|]+",
            text,
            re.IGNORECASE,
        )
        if len(s) <= 300
    ]
    for line in lines:
        label, sep, value = line.partition(":")
        field = {
            "full name": "full_name",
            "name": "full_name",
            "location": "location",
            "city": "location",
        }.get(label.lower())
        if field and sep and value.strip():
            data[field] = value.strip()
    if lines and "full_name" not in data:
        first = lines[0]
        if (
            2 <= len(first.split()) <= 5
            and all(c.isalpha() or c in " .'-" for c in first)
            and first.lower() not in {"curriculum vitae", "my resume"}
            and not re.search(
                r"\b(engineer|intern|developer|analyst|manager|designer|assistant)\b",
                first,
                re.IGNORECASE,
            )
        ):
            data["full_name"] = first
    return data


def record(section: str, lines: list[str]) -> list[dict]:
    records = []
    row: dict[str, str] = {}
    for line in lines:
        if not line:
            if row:
                records.append(row)
                row = {}
            continue
        label, sep, value = line.partition(":")
        field = FIELDS[section].get(label.lower()) if sep else None
        if section in {"education", "experience"}:
            field = {"start date": "start_date", "end date": "end_date"}.get(
                label.lower(), field
            )
        if field and value.strip():
            if field in row and field in {
                "title",
                "institution",
                "organization",
                "name",
            }:
                records.append(row)
                row = {}
            row[field] = line if field == "grade" else value.strip()
            continue
        for part in line.split("|"):
            part = part.strip()
            if not part:
                continue
            if (
                len(row.get("description", "")) > 12000
                or len(row.get("responsibilities", "")) > 12000
            ):
                raise ValueError("Review long entries manually")
            dates = PERIOD.fullmatch(part)
            if dates and section in {"education", "experience"}:
                row.update(start_date=dates[1], end_date=dates[2])
            elif section == "education":
                if re.search(
                    r"\b(university|college|institute|school|academy)\b",
                    part,
                    re.IGNORECASE,
                ):
                    if "institution" in row:
                        records.append(row)
                        row = {}
                    row["institution"] = part
                elif re.search(r"\b(cgpa|gpa)\b|\d\s*%", part, re.IGNORECASE):
                    row["grade"] = part
                elif re.search(
                    r"\b(bachelor|master|ph\.?d|[bm]\.?\s?(tech|sc|eng|e|ca|ba)|diploma)\b",
                    part,
                    re.IGNORECASE,
                ):
                    row["degree"] = part
            elif section == "projects":
                if "title" not in row:
                    row["title"] = part
                else:
                    row["description"] = (
                        row.get("description", "") + "\n" + part
                    ).strip()
            elif section == "experience":
                if re.search(r"\s+at\s+", part, re.IGNORECASE) and "role" not in row:
                    role, company = re.split(r"\s+at\s+", part, 1, flags=re.IGNORECASE)
                    row.update(role=role, organization=company)
                elif (
                    re.search(
                        r"\b(intern|engineer|developer|analyst|manager|designer|assistant)\b",
                        part,
                        re.IGNORECASE,
                    )
                    and "role" not in row
                ):
                    row["role"] = part
                elif "organization" not in row and re.search(
                    r"\b(ltd|inc|llc|corporation|company)\b", part, re.IGNORECASE
                ):
                    row["organization"] = part
                else:
                    row["responsibilities"] = (
                        row.get("responsibilities", "") + "\n" + part
                    ).strip()
            elif section == "certifications":
                if "name" in row:
                    records.append(row)
                row = {"name": part}
    return records + ([row] if row else [])


class SectionExtractor:
    def extract(self, pages: list[PageText]) -> dict:
        sections: dict[str, list[str]] = {"contact": []}
        current = "contact"
        for page in pages:
            for raw in page.normalized.splitlines():
                line = raw.strip(" •●▪\t")
                if len(line) > 12000:
                    raise ValueError("Review long lines manually")
                label, sep, value = line.partition(":")
                key = LABELS.get(label.lower().strip())
                if key and not (
                    sep and value.strip() and label.lower() in FIELDS.get(current, {})
                ):
                    current = key
                    sections.setdefault(key, [])
                    line = value.strip()
                    if not line:
                        continue
                if (
                    not sep
                    and line.isupper()
                    and line
                    in {
                        "REFERENCES",
                        "HOBBIES",
                        "INTERESTS",
                        "EXTRACURRICULAR ACTIVITIES",
                    }
                ):
                    current = "ignored"
                sections.setdefault(current, []).append(line)
        data = contact(sections.pop("contact"))
        for key, lines in sections.items():
            if key in FIELDS:
                data[key] = record(key, lines)
            elif key == "summary":
                data[key] = "\n".join(lines).strip() or None
            elif key in {
                "other_skills",
                "technical_skills",
                "programming_languages",
                "frameworks_tools",
                "achievements",
            }:
                values: list[str] = []
                for line in lines:
                    items = (
                        [line] if key == "achievements" else re.split(r"[,;•|]", line)
                    )
                    values.extend(x.strip() for x in items if x.strip())
                data[key] = list(dict.fromkeys(values))
        return data


def evidence(data: ResumeData, pages: list[PageText]) -> dict[str, list[int]]:
    """Map extracted field paths to exact text matches, never to guessed locations."""
    result = {}

    def visit(value: object, key: str) -> None:
        if isinstance(value, dict):
            for field, item in value.items():
                visit(item, f"{key}.{field}" if key else field)
        elif isinstance(value, list):
            for index, item in enumerate(value):
                visit(item, f"{key}.{index}")
        elif isinstance(value, str):
            matches = [p.page for p in pages if value in p.normalized]
            if matches:
                result[key] = matches

    visit(data.model_dump(), "")
    return result
