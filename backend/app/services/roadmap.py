"""Shared constraints for generation, review, approval and progress."""

from collections import Counter, defaultdict
from datetime import date, datetime
from uuid import UUID, uuid4

from app.core.errors import PublicError
from app.schemas.learning import (
    Action,
    Add,
    Details,
    Edit,
    Preferences,
    Progress,
    Task,
    Week,
)
from app.services.gaps import invalid, today


def validate(tasks: list[Details], p: Preferences) -> None:
    if len(tasks) > 100:
        raise invalid("Limit a plan to 100 active tasks.")
    spent: Counter[date] = Counter()
    titles = set()
    seen: set[str] = set()
    previous = p.start
    for t in tasks:
        name = " ".join(t.title.casefold().split())
        if name in titles:
            raise invalid("Task titles must be unique.")
        titles.add(name)
        if not previous <= t.due <= p.target or t.due.weekday() not in p.days:
            raise invalid(
                "Use a selected study day in chronological order within this plan."
            )
        previous = t.due
        spent[t.due] += t.minutes
        if spent[t.due] > p.minutes:
            raise invalid(
                "This schedule exceeds your daily budget. Adjust effort, study days or the target date."
            )
        if not seen.issuperset(t.topic.prerequisites):
            raise invalid("Keep each prerequisite before its dependent topic.")
        seen.add(t.topic.skill)


def progress(tasks: list[Task]) -> Progress:
    current = [t for t in tasks if t.status != "dismissed"]
    counts = Counter(t.status for t in current)
    done = counts["completed"]
    return Progress(
        total=len(current),
        completed=done,
        in_progress=counts["in_progress"],
        percent=100 * done // len(current) if current else 0,
        minutes=sum(t.details.minutes for t in current),
        overdue=sum(
            t.status != "completed" and t.details.due < today() for t in current
        ),
    )


def milestones(tasks: list[Task], start: date) -> list[Week]:
    groups: dict[int, list[Task]] = defaultdict(list)
    for t in tasks:
        if t.status != "dismissed":
            groups[(t.details.due - start).days // 7 + 1].append(t)
    result = []
    for n, group in groups.items():
        skills = list(dict.fromkeys(t.details.topic.skill for t in group))
        result.append(
            Week(
                number=n,
                skills=skills,
                objective="Apply " + " and ".join(skills) + " in practice.",
                outcome=" ".join(dict.fromkeys(t.details.criteria for t in group))
                if len(group) <= 3
                else f"Collect {len(group)} examples and check each against its completion criteria.",
                tasks=group,
                progress=progress(group),
            )
        )
    return result


def apply(
    tasks: list[Task],
    status: str,
    change: Action | Edit | Add,
    tid: UUID | None,
    now: datetime,
) -> list[Task]:
    """Work on validated copies until the entire schedule passes review."""
    active = [t for t in tasks if t.status != "dismissed"]
    removed = [t for t in tasks if t.status == "dismissed"]
    key = change.related_task_id if isinstance(change, Add) else tid
    selected = next(
        (t for t in (tasks if isinstance(change, Add) else active) if t.id == key), None
    )
    if not selected:
        raise PublicError(404, "learning_missing", "Learning record unavailable.")
    if isinstance(change, Add):
        if status != "draft" or len(tasks) >= 100:
            raise invalid("Add tasks to a draft with fewer than 100 tasks.")
        fields = change.fields
        d = Details(
            **fields.model_dump(),
            topic=selected.details.topic,
            origin="student",
            objective=fields.title,
            activity=fields.description,
            criteria=change.criteria,
            resource_type=selected.details.resource_type,
            resource_id=selected.details.resource_id,
        )
        active.append(
            Task(
                id=uuid4(),
                details=d,
                status="not_started",
                created_at=now,
                updated_at=now,
                completed_at=None,
            )
        )
        active.sort(key=lambda t: t.details.due)
    elif isinstance(change, Edit):
        d = selected.details
        if status != "draft" and (
            status != "active"
            or selected.status == "completed"
            or change.fields.model_dump(exclude={"due"})
            != d.model_dump(include={"title", "description", "minutes"})
        ):
            raise invalid("Only pending task dates can change after approval.")
        for name, value in change.fields.model_dump().items():
            setattr(d, name, value)
        if d.origin == "student":
            d.objective, d.activity = d.title, d.description
        else:
            d.origin = "edited"
        active.sort(key=lambda t: t.details.due)
    elif change.action in ("up", "down", "dismiss"):
        if status != "draft":
            raise invalid("Review task order and dismissals in a draft.")
        if change.action == "dismiss":
            active.remove(selected)
            selected.status = "dismissed"
            removed.append(selected)
        else:
            i = active.index(selected)
            j = i + (1 if change.action == "down" else -1)
            if not 0 <= j < len(active):
                raise invalid("Task is already at the boundary.")
            other = active[j]
            selected.details.due, other.details.due = (
                other.details.due,
                selected.details.due,
            )
            active[i], active[j] = other, selected
            for task in (selected, other):
                if task.details.origin == "generated":
                    task.details.origin = "edited"
    else:
        if status not in ("active", "completed"):
            raise invalid("Approve the plan before recording progress.")
        if change.action == "start" and selected.status == "not_started":
            selected.status = "in_progress"
        elif change.action == "complete" and selected.status != "completed":
            selected.status = "completed"
            selected.completed_at = now
        elif change.action == "reopen" and selected.status in (
            "completed",
            "in_progress",
        ):
            selected.status = "not_started"
            selected.completed_at = None
        else:
            raise invalid("Check the current task status.")
    return active + removed
