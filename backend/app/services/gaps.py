"""Skill gap analysis uses only the match snapshot and the latest explicit answers."""

from datetime import UTC, date, datetime, timedelta
from heapq import heappop, heappush

from app.core.errors import PublicError
from app.schemas.jobs import Report
from app.schemas.learning import Confirmation, Preferences, Topic
from app.services.matching import criteria, supports, terms

# Exact canonical names only. Never add an absent requirement to the plan.
REQUIRES: dict[str, tuple[str, ...]] = {
    "react": ("javascript",),
    "typescript": ("javascript",),
    "pandas": ("python",),
    "django": ("python",),
    "flask": ("python",),
    "sql joins": ("sql",),
}


def today() -> date:
    return datetime.now(UTC).date()


def invalid(message: str) -> PublicError:
    return PublicError(422, "invalid_plan", message)


def slots(p: Preferences) -> list[date]:
    return [
        day
        for n in range((p.target - p.start).days + 1)
        if (day := p.start + timedelta(days=n)).weekday() in p.days
    ]


def analyze(report: Report, answers: dict[str, Confirmation]) -> list[Topic]:
    found: dict[str, Topic] = {}
    covered: set[str] = set()
    for f in report.findings:
        r = f.requirement
        parts = criteria(r) or [r.text]
        answer = answers.get(r.id)
        for part in parts:
            key = terms(part)
            if (
                (answer and answer.answer == "have")
                or f.classification == "matched"
                or any(supports(e, part, r) for e in f.evidence)
            ):
                covered.add(key)
                continue
            if f.classification == "unverified" and (
                not answer or answer.answer != "learn"
            ):
                continue
            if r.category in ("education", "experience", "certification"):
                continue
            t = Topic(
                skill=part,
                requirement_id=r.id,
                importance=r.importance,
                confirmed=f.classification != "partial",
            )
            if key and (key not in found or weight(t) > weight(found[key])):
                found[key] = t
    return [t for key, t in found.items() if key not in covered]


def weight(t: Topic) -> int:
    return {"required": 6, "unspecified": 3, "preferred": 0}[t.importance] + (
        2 if t.confirmed else 1
    )


def prioritize(
    topics: list[Topic],
    goal: str,
    p: Preferences | None = None,
    dependencies: dict[str, tuple[str, ...]] = REQUIRES,
) -> list[Topic]:
    items = {terms(t.skill): t.model_copy(deep=True) for t in topics}
    children: dict[str, list[str]] = {k: [] for k in items}
    degrees: dict[str, int] = {}
    scarce = bool(p and len(slots(p)) * p.minutes < 60 * len(items))
    ready: list[tuple[int, str]] = []
    for key, t in items.items():
        parents = [x for x in dependencies.get(key, ()) if x in items]
        degrees[key] = len(parents)
        for parent in parents:
            children[parent].append(key)
        t.prerequisites = [items[x].skill for x in parents]
    for key, t in items.items():
        aligned = f" {key} " in f" {terms(goal)} "
        t.score = (
            weight(t)
            + int(aligned)
            + 2 * bool(children[key])
            + int(scarce and t.importance == "required")
        )
        t.priority = "high" if t.score >= 7 else "medium" if t.score >= 4 else "low"
        if not degrees[key]:
            heappush(ready, (-t.score, key))
    ordered = []
    while ready:
        _, key = heappop(ready)
        ordered.append(items[key])
        for child in children[key]:
            degrees[child] -= 1
            if not degrees[child]:
                heappush(ready, (-items[child].score, child))
    if len(ordered) != len(items):
        raise invalid("Circular prerequisites. Review the dependency rules.")
    return ordered


def check_budget(p: Preferences, count: int) -> None:
    if p.start < today():
        raise invalid("Choose today or a future start date (UTC).")
    if not count:
        raise invalid("No eligible skill gaps. Review unverified skills first.")
    if count > 48:
        raise invalid("More than 48 topics. Use a narrower job report.")
    if len(slots(p)) * (p.minutes // 15) < count:
        raise invalid(
            "Allow at least 15 minutes per topic. Add study days or extend your target date."
        )
