"""Construct five version-bound questions. Only Quiz crosses the pre-attempt boundary."""

from secrets import SystemRandom
from typing import get_args
from uuid import UUID, uuid4

from app.core.errors import PublicError
from app.schemas.jobs import Contract
from app.schemas.tailor import (
    Answer,
    Content,
    Feedback,
    Option,
    Question,
    Quiz,
    Section,
)
from app.services.tailor import Unsupported

LABELS = {
    "matched": "Matched",
    "partial": "Partially matched",
    "unverified": "Unverified",
    "missing": "Confirmed missing",
}


class Key(Contract):
    question_id: UUID
    correct_id: UUID
    explanation: str
    reference: str


def generate(content: Content) -> tuple[Quiz, list[Key]]:
    rng = SystemRandom()
    questions: list[Question] = []
    keys: list[Key] = []

    def ask(
        prompt: str, answer: str, alternatives: list[str], reason: str, reference: str
    ) -> None:
        pool = {
            s.casefold(): s
            for s in alternatives
            if s.casefold() != answer.casefold() and len(s) <= 220
        }
        if len(pool) < 3 or len(answer) > 220 or len(questions) >= 5:
            return
        correct = Option(id=uuid4(), text=answer)
        choices = [correct] + [
            Option(id=uuid4(), text=s) for s in rng.sample(list(pool.values()), 3)
        ]
        rng.shuffle(choices)
        q = Question(id=uuid4(), text=prompt, options=choices)
        questions.append(q)
        keys.append(
            Key(
                question_id=q.id,
                correct_id=correct.id,
                explanation=reason,
                reference=reference,
            )
        )

    blocks = [b for b in content.blocks if b.section != "Contact"]
    values = [c.text for b in blocks for c in b.claims]
    technologies = [
        c.text
        for b in blocks
        for c in b.claims
        if b.section == "Skills" or c.label == "Technologies"
    ]
    sections = [s for s in get_args(Section) if s != "Contact"]
    if not blocks:
        raise Unsupported
    for section in ("Projects", "Skills"):
        block = next((b for b in blocks if b.section == section), None)
        if not block:
            continue
        claim = next(
            (c for c in block.claims if c.label == "Technologies"), block.claims[0]
        )
        prompt = f"Which entry appears first under {section}?"
        alternatives = values
        reason = f"The {section} section records “{claim.text}” in that position."
        if claim.label == "Technologies" or section == "Skills":
            if claim.label == "Technologies":
                title = next(
                    (
                        c.text
                        for c in block.claims
                        if c.key.endswith(".title") and len(c.text) <= 80
                    ),
                    None,
                )
                project = (
                    f"the first project, “{title}”" if title else "the first project"
                )
                prompt = f"Which exact technology entry does this version list for {project}?"
            if len({t.casefold() for t in technologies if len(t) <= 220}) >= 4:
                alternatives = technologies
        if section == "Skills" and claim.requirements:
            rid = claim.requirements[0]
            linked = {c.text.casefold() for c in block.claims if rid in c.requirements}
            other = [
                c.text
                for c in block.claims
                if c.text.casefold() not in linked and len(c.text) <= 220
            ]
            if len({s.casefold() for s in other}) >= 3:
                prompt = f"Which entry under Skills is linked to {rid} in this version’s evidence?"
                alternatives = other
                reason = f"“{claim.text}” is cited for {rid}. A citation can support just part of a requirement."
        ask(
            prompt,
            claim.text,
            alternatives,
            reason,
            claim.key,
        )
    first = blocks[0]
    ask(
        "Which named section leads this version after any contact details and highlights?",
        first.section,
        sections,
        content.changes[0],
        first.claims[0].key,
    )
    supported = {rid for b in blocks for c in b.claims for rid in c.requirements}
    aligned = [r for r in content.requirements if r.id in supported]
    gaps = [
        r
        for r in content.requirements
        if r.classification in ("unverified", "missing") and r not in aligned
    ]
    pending = [*aligned[:1], *gaps[:1]]
    # Prefer a question about the student's own work to repeated status questions.
    if len(questions) + len(pending) < 5:
        for block in blocks:
            if block.section not in ("Projects", "Experience"):
                continue
            work = next(
                (
                    c
                    for c in block.claims
                    if c.label in ("Contributions", "Responsibilities")
                ),
                None,
            )
            if work:
                ask(
                    f"What does the first entry under {block.section} list under {work.label}?",
                    work.text,
                    values,
                    f"The reviewed entry says “{work.text}”.",
                    work.key,
                )
            break
    for req in [*pending, *(r for r in content.requirements if r not in pending)]:
        if len(questions) == 5:
            break
        reason = {
            "matched": "Reviewed evidence covers the requirement.",
            "partial": "Only part is established. Avoid claiming the entire requirement.",
            "unverified": "The evidence is inconclusive. This does not prove a skill gap.",
            "missing": "You explicitly confirmed this gap in the selected job report.",
        }[req.classification]
        ask(
            f"How does the selected match classify {req.id} — {req.text}?",
            LABELS[req.classification],
            list(LABELS.values()),
            LABELS[req.classification] + ". " + reason,
            req.id,
        )
    for b in blocks:
        for c in b.claims:
            if len(questions) == 5:
                break
            if (
                c.text != first.claims[0].text
                and len(c.text) <= 200
                and values.count(c.text) == 1
                and c.key not in {key.reference for key in keys}
            ):
                ask(
                    f"Where does this version list “{c.text}”?",
                    b.section,
                    sections,
                    f"This entry is grouped under {b.section}.",
                    c.key,
                )
    if len(questions) != 5 or len({q.text for q in questions}) != 5:
        raise Unsupported
    return Quiz(questions=questions), keys


def grade(
    quiz: Quiz, keys: list[Key], answers: list[Answer]
) -> tuple[int, list[Feedback]]:
    selected = {a.question_id: a.option_id for a in answers}
    if (
        len(answers) != 5
        or len(selected) != 5
        or set(selected) != {q.id for q in quiz.questions}
    ):
        raise invalid()
    if len(keys) != 5 or any(
        len({o.id for o in q.options}) != 4 for q in quiz.questions
    ):
        raise PublicError(
            503, "quiz_unavailable", "Quiz unavailable. Please try again."
        )
    feedback = []
    for q, key in zip(quiz.questions, keys, strict=True):
        choices = {o.id for o in q.options}
        if selected[q.id] not in choices:
            raise invalid()
        if key.question_id != q.id or key.correct_id not in choices:
            raise PublicError(
                503, "quiz_unavailable", "Quiz unavailable. Please try again."
            )
        feedback.append(
            Feedback(
                question_id=q.id,
                explanation=key.explanation,
                reference=key.reference,
                correct=selected[q.id] == key.correct_id,
            )
        )
    return sum(f.correct for f in feedback), feedback


def invalid() -> PublicError:
    return PublicError(
        422,
        "invalid_answers",
        "Choose one valid option for each of the five questions.",
    )
