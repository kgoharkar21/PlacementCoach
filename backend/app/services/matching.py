"""Evidence rules. A nearby vector can locate a fact, never certify one."""

import re
from datetime import UTC, datetime

from app.models import ResumeVersion, StudentProfile
from app.rag.grounding import INJECTION, context
from app.schemas.jobs import (
    Evidence,
    Extraction,
    Fact,
    Finding,
    Report,
    Requirement,
    Snapshot,
)
from app.schemas.rag import Citation, Hit
from app.schemas.resume import ResumeData
from app.services.resume_parser import LABELS

SKILLS = (
    "technical_skills",
    "other_skills",
    "programming_languages",
    "frameworks_tools",
)
FIELDS = {
    "projects": ("description", "technologies", "contributions", "achievements"),
    "experience": ("responsibilities", "achievements"),
    "education": ("degree", "branch"),
    "certifications": ("name",),
}
UNCERTAIN = re.compile(
    r"\b(no|not|never|without|unverified|limited|unrelated|exposure|watching|observed|others|colleague|teammate|lack\w*|learning|learn|plan\w*|want\w*|aspiring|exploring|interested|unfamiliar|beginner|ignore|pretend|should|would|might|future|avoid|except|haven't|don't|cannot|can't)\b",
    re.IGNORECASE,
)
ALIASES = {
    "js": "javascript",
    "ts": "typescript",
    "postgres": "postgresql",
    "k8s": "kubernetes",
    "nodejs": "node.js",
    "reactjs": "react",
    "built": "build",
    "developed": "develop",
    "created": "create",
    "wrote": "write",
    "tested": "test",
    "maintained": "maintain",
    "designed": "design",
    "implemented": "implement",
    "managed": "manage",
    "deployed": "deploy",
}
ACTION = re.compile(
    r"\b(build|use|used|using|with|via|in|develop|create|write|test|maintain|design|implement|manage|deploy|integrated|automated|configured|analyzed|led|delivered|programmed|migrated|optimized)\b"
)
VAGUE = re.compile(
    r"^(?:good|great|strong|excellent|various|relevant|some|modern|advanced|basic|solid|proven|other|appropriate|similar|related)\b|\b(?:etc|something|preferred candidate|or equivalent|nice person|team player|experience required|skills required)\b"
)


def snapshot(version: ResumeVersion, profile: StudentProfile | None) -> Snapshot:
    if not version.confirmed_at or version.status != "ready":
        raise ValueError("Review required")
    entries: list[Fact] = []
    data = ResumeData.model_validate(version.corrections or version.parsed).model_dump()
    for section in (*SKILLS, *FIELDS):
        for i, row in enumerate(data[section]):
            original = row in version.parsed.get(section, [])
            entry = None
            if section in FIELDS:
                entry = (
                    row.get("title")
                    or row.get("organization")
                    or row.get("institution")
                )
                values = {field: row[field] for field in FIELDS[section] if row[field]}
            else:
                values = {"item": row}
            for field, value in values.items():
                entries.append(
                    Fact(
                        key=f"{section}.{i}.{field}",
                        section=section,
                        text=value,
                        entry=entry,
                        origin="confirmed extraction"
                        if original
                        else "confirmed correction",
                    )
                )
    if profile:
        for i, value in enumerate(profile.technical_skills):
            entries.append(
                Fact(
                    key=f"profile.technical_skills.{i}",
                    text=value,
                    section="technical_skills",
                    origin="confirmed profile",
                )
            )
        if profile.degree:
            entries.append(
                Fact(
                    key="profile.degree",
                    text=" ".join(filter(None, [profile.degree, profile.branch])),
                    section="education",
                    origin="confirmed profile",
                )
            )
    return Snapshot(
        confirmed_at=version.confirmed_at,
        profile_updated_at=profile.updated_at if profile else None,
        entries=entries,
    )


def terms(text: str) -> str:
    words = re.findall(r"\.?[\w]+(?:\.[\w]+)*(?:\+\+|#)?", text.casefold())
    return " ".join(ALIASES.get(w, w) for w in words)


def query_for(req: Requirement) -> str:
    return f"{req.category} {req.normalized}"[:500]


def criteria(req: Requirement) -> list[str]:
    text = re.sub(
        r"^(?:you will |you are expected to |(?:candidates? )?must (?:have |be proficient in )?|(?:proficiency|proficient|knowledge|experience|familiarity) (?:in|with|of) |required skills?:? )",
        "",
        req.normalized,
    )
    text = re.sub(r" (?:is |are )?(?:required|preferred|mandatory|a plus)$", "", text)
    if re.search(
        r"\bor\b|/|\b(?:more than|less than|at least)\b", text
    ) or VAGUE.search(text):
        return []
    parts = [terms(x) for x in re.split(r"\s+(?:and|&)\s+|,\s*", text)]
    if (
        not all(parts)
        or len(parts) > 6
        or any(
            p
            in {
                "skills",
                "experience",
                "degree",
                "tools",
                "technology",
                "teamwork",
                "communication skills",
                "coding",
                "knowledge",
                "it",
                "a",
                "and",
            }
            for p in parts
        )
    ):
        return []
    return parts


def supports(fact: Fact, part: str, req: Requirement) -> bool:
    if INJECTION.search(fact.text) or UNCERTAIN.search(fact.text):
        return False
    allowed = {
        "education": {"education"},
        "certification": {"certifications"},
        "experience": {"experience"},
        "responsibility": {"projects", "experience"},
    }
    if fact.section not in allowed.get(
        req.category, {*SKILLS, "projects", "experience"}
    ):
        return False
    normalized = terms(fact.text)
    if f" {part} " not in f" {normalized} ":
        return False
    if (
        fact.section in ("projects", "experience")
        and not fact.key.endswith(".technologies")
        and not ACTION.search(normalized)
        and (normalized != part or req.category in ("skill", "tool", "technical"))
    ):
        return False
    return not (
        req.category in ("experience", "responsibility")
        and fact.key.endswith(".technologies")
    )


def quoted(text: str, chunk: str) -> bool:
    """Keep short skill names distinct from longer names and punctuation variants."""
    return bool(
        re.search(r"(?<![\w+#.])" + re.escape(text) + r"(?![\w+#]|\.\w)", chunk)
    )


def classify(
    req: Requirement, facts: list[Fact], hits: list[Hit], budget: int
) -> Finding:
    permitted = {item.chunk_id for item in context(hits, budget)}
    safe = [h for h in hits if h.chunk_id in permitted]
    parts = criteria(req)
    supported = []
    evidence: dict[str, Evidence] = {}
    for part in parts:
        choices = []
        for fact in facts:
            if not supports(fact, part, req):
                continue
            hit = next(
                (
                    h
                    for h in safe
                    if fact.origin == "confirmed extraction"
                    and quoted(fact.text, h.text)
                    and (not h.section or LABELS.get(h.section.lower()) == fact.section)
                ),
                None,
            )
            choices.append((hit, fact))
        if not choices:
            continue
        supported.append(part)
        # Cite only the exact, unchanged field on the selected indexed page.
        choices.sort(
            key=lambda pair: (
                pair[0].score if pair[0] else -1,
                pair[1].section in ("experience", "projects"),
            ),
            reverse=True,
        )
        for hit, fact in choices[:2]:
            evidence[fact.key] = Evidence(
                **fact.model_dump(),
                citation=Citation.model_validate(hit.model_dump()) if hit else None,
            )
    common = {"requirement": req, "evidence": list(evidence.values())}
    if not supported:
        return Finding(
            **common,
            classification="unverified",
            clarification_required=True,
            explanation="The wording needs clarification."
            if not parts
            else "No reviewed evidence establishes this requirement. A search miss does not establish a gap.",
            recommendation="Clarify the wording or confirm relevant details in your resume and run again.",
        )
    if len(supported) < len(parts):
        return Finding(
            **common,
            classification="partial",
            clarification_required=True,
            explanation="Supported by reviewed facts — "
            + ", ".join(supported)
            + ". Still unverified — "
            + ", ".join(p for p in parts if p not in supported)
            + ".",
            recommendation="Add a specific example for the unverified part only if you have one.",
        )
    return Finding(
        **common,
        classification="matched",
        clarification_required=False,
        explanation="Reviewed evidence explicitly supports "
        + ", ".join(supported)
        + ".",
        recommendation="Be ready to explain where you demonstrated this and your own contribution.",
    )


def compare(
    extraction: Extraction, facts: Snapshot, hits: dict[str, list[Hit]], budget: int
) -> Report:
    return Report(
        overview=extraction,
        findings=[
            classify(req, facts.entries, hits[query_for(req)], budget)
            for req in extraction.requirements
        ],
    )


def mark_gap(report: Report, requirement_id: str) -> Report:
    findings = list(report.findings)
    for i, f in enumerate(findings):
        if f.requirement.id == requirement_id and f.classification in (
            "unverified",
            "partial",
        ):
            findings[i] = Finding(
                requirement=f.requirement,
                evidence=f.evidence,
                classification="missing",
                confirmed_missing_at=datetime.now(UTC),
                clarification_required=False,
                explanation="You confirmed that you do not currently meet the full requirement.",
                recommendation="Consider practising this requirement before claiming it.",
            )
            return Report(overview=report.overview, findings=findings)
    raise ValueError("Invalid confirmation")
