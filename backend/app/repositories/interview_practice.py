"""Project completed interviews into feedback and student-approved Learning exercises."""

from datetime import UTC, datetime
from uuid import UUID

from app.models import InterviewPractice as Task
from app.models import InterviewSession as Interview
from app.models import LearningPlan, LearningTask
from app.rag import study
from app.rag.ingest import Indexer
from app.repositories import interviews as repo
from app.repositories import learning
from app.schemas.interviews import (
    Decision,
    Evaluation,
    Feedback,
    ReviewedAnswer,
    Run,
    Suggestion,
    Summary,
)
from app.services import interview_feedback as grading
from app.services import interview_questions as writer
from app.services.matching import terms
from sqlalchemy import Select, or_, select
from sqlalchemy.ext.asyncio import AsyncSession


def tasks(owner: UUID) -> Select:
    return select(Task).where(
        Task.user_id == owner,
        Task.session_id.in_(
            repo.visible(owner)
            .with_only_columns(Interview.id)
            .where(Interview.status == "completed")
        ),
    )


def library(owner: UUID) -> Select:
    return (
        tasks(owner)
        .where(Task.status != "dismissed")
        .order_by(Task.created_at.desc(), Task.answer_id)
    )


async def recommendations(
    db: AsyncSession, owner: UUID, sid: UUID, items: list[ReviewedAnswer]
) -> list[Suggestion]:
    # One recommendation for the weakest answer per topic.
    proposed: dict[str, Suggestion] = {}
    for item in sorted(items, key=lambda i: sum(i.review.scores.values())):
        if item.review.missing:
            topic = item.question.topic
            proposed.setdefault(
                terms(topic),
                Suggestion(
                    answer_id=item.review.answer_id,
                    topic=topic,
                    instruction=item.review.practice,
                    status="pending",
                ),
            )
    if not proposed:
        return []
    plans = (
        learning.library(owner)
        .where(
            LearningPlan.stage == "ready", LearningPlan.status.in_(("draft", "active"))
        )
        .with_only_columns(LearningPlan.id)
        .order_by(None)
    )
    skill = LearningTask.details["topic"]["skill"].astext
    open_topics = await db.execute(
        select(LearningTask.plan_id, skill)
        .distinct()
        .where(
            LearningTask.user_id == owner,
            LearningTask.plan_id.in_(plans),
            LearningTask.status.in_(("not_started", "in_progress")),
        )
    )
    for pid, label in open_topics:
        if label and (suggestion := proposed.get(terms(label))):
            suggestion.status = "existing"
            suggestion.plan_id = pid
    decisions = await db.scalars(
        tasks(owner).where(
            or_(
                Task.session_id == sid,
                (Task.canonical.in_(list(proposed))) & (Task.status == "accepted"),
            )
        )
    )
    for task in decisions:
        suggestion = proposed.get(task.canonical)
        if not suggestion:
            continue
        if task.answer_id == suggestion.answer_id:
            suggestion.status = task.status
            if task.status != "completed":
                suggestion.plan_id = None
        elif suggestion.status == "pending":
            suggestion.status = "existing"
    return list(proposed.values())


async def reviewed(
    db: AsyncSession, owner: UUID, row: Interview
) -> tuple[Evaluation, list[ReviewedAnswer]]:
    if row.status != "completed":
        raise repo.conflict()
    result = Evaluation.model_validate(row.result)
    pairs = await repo.transcript(db, owner, row)
    items = []
    for (q, a), r in zip(pairs, result.reviews, strict=True):
        if r.question_id != q.id or r.answer_id != a.id:
            raise repo.conflict()
        items.append(
            ReviewedAnswer(
                question=writer.public(q),
                body=a.body,
                created_at=a.created_at,
                review=r,
            )
        )
    return result, items


async def feedback(
    db: AsyncSession, engine: Indexer, owner: UUID, sid: UUID
) -> Feedback:
    row = await repo.get(db, owner, sid, plan=True, result=True)
    result, items = await reviewed(db, owner, row)
    plan = [writer.Planned.model_validate(v) for v in row.plan or []]
    refs = await study.citations(
        db, engine, owner, {q.resource_id for q in plan if q.resource_id}
    )
    for q, item in zip(plan, items, strict=True):
        ref = refs.get(q.resource_id) if q.resource_id else None
        if ref and study.relevant(ref, q.topic) and writer.safe(ref.excerpt):
            item.resource = ref.title
    previous = (
        await db.execute(
            repo.visible(owner)
            .with_only_columns(Interview.id, Interview.result["summary"])
            .where(
                Interview.comparison == row.comparison,
                Interview.status == "completed",
                Interview.completed_at < row.completed_at,
            )
            .order_by(Interview.completed_at.desc())
            .limit(1)
        )
    ).first()
    comparison = None
    if previous:
        comparison = grading.compare(
            result.summary, Summary.model_validate(previous[1]), previous[0]
        )
    return Feedback(
        run=Run.model_validate(row),
        summary=result.summary,
        answers=items,
        suggestions=await recommendations(db, owner, sid, items),
        comparison=comparison,
    )


async def decide(
    db: AsyncSession, owner: UUID, sid: UUID, aid: UUID, body: Decision
) -> Suggestion:
    await repo.profile_lock(db, owner)
    row = await repo.get(db, owner, sid, lock=True, plan=True, result=True)
    _, items = await reviewed(db, owner, row)
    suggestions = await recommendations(db, owner, sid, items)
    item = next((v for v in suggestions if v.answer_id == aid), None)
    if not item:
        raise repo.missing()
    target = {
        "accept": "accepted",
        "dismiss": "dismissed",
        "complete": "completed",
        "reopen": "accepted",
    }[body.action]
    if item.status == target:
        return item
    if body.action in ("accept", "dismiss"):
        if item.status != "pending" and not (
            item.status == "existing" and body.action == "dismiss"
        ):
            raise repo.conflict()
        db.add(
            Task(
                user_id=owner,
                session_id=sid,
                answer_id=aid,
                topic=item.topic,
                instruction=item.instruction,
                canonical=terms(item.topic),
                status=target,
            )
        )
    else:
        if (body.action == "reopen" and item.status != "completed") or (
            body.action == "complete" and item.status != "accepted"
        ):
            raise repo.conflict()
        task = await db.scalar(
            tasks(owner).where(Task.session_id == sid, Task.answer_id == aid)
        )
        if not task:
            raise repo.missing()
        if body.action == "reopen":
            other = await db.scalar(
                tasks(owner).where(
                    Task.status == "accepted", Task.canonical == task.canonical
                )
            )
            if other or item.plan_id:
                raise repo.conflict()
        task.status = target
        task.completed_at = datetime.now(UTC) if body.action == "complete" else None
    await db.commit()
    return item.model_copy(update={"status": target, "plan_id": None})
