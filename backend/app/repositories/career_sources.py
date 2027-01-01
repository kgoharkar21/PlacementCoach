"""Bounded projections and batched live authorization for chat citations."""

import re
from uuid import UUID

from app.models import (
    Application,
    ApplicationEvent,
    DocumentChunk,
    InterviewSession,
    JobDescription,
    JobMatch,
    LearningPlan,
    LearningTask,
    Resume,
    ResumeVersion,
    SkillGap,
    StudentProfile,
)
from app.rag import retrieval, study
from app.rag.ingest import Indexer
from app.rag.providers import invoke, vectors
from app.rag.sources import eligible
from app.repositories import applications, interviews, learning
from app.schemas.applications import Record
from app.schemas.career import Citation, Kind
from app.schemas.jobs import Report
from app.schemas.learning import Confirmation
from app.schemas.resume import ResumeData
from app.services.applications import suggest
from app.services.career import Fact, intents, safe
from app.services.gaps import analyze, today
from app.services.matching import SKILLS
from sqlalchemy import Select, literal, select, union_all
from sqlalchemy.ext.asyncio import AsyncSession


async def documents(
    db: AsyncSession, engine: Indexer, owner: UUID, q: str, scope: set[str]
) -> list[Fact]:
    embed = engine.providers.embedding
    if not scope.intersection({"resume", "study"}):
        return []
    # Existence only gates inference. Ranking still rechecks live authorization.
    vector = None
    if embed:
        available = [
            source.candidates(engine, owner).exists()
            for kind, source in (("resume", retrieval), ("study", study))
            if kind in scope
        ]
        if any((await db.execute(select(*available))).one()):
            await db.commit()
            prefix = getattr(embed, "prefix_length", None)
            query = q[: await invoke(prefix, q)] if prefix else q
            vector = vectors([await invoke(embed.embed_query, query)], 1, engine.dim)[0]
    facts = []
    if "resume" in scope:
        candidates = (
            retrieval.candidates(engine, owner)
            .cte("authorized")
            .prefix_with("MATERIALIZED")
        )
        hits = (
            (
                (await db.execute(retrieval.rank(engine, candidates, vector, k=4)))
                .mappings()
                .all()
            )
            if vector
            else []
        )
        # Corrected records supersede the original PDF. Only use original lines
        # when the text still occurs in the reviewed fields.
        versions = await db.execute(
            select(
                ResumeVersion.id,
                ResumeVersion.number,
                ResumeVersion.parsed,
                ResumeVersion.corrections,
            )
            .join(Resume)
            .where(*eligible(owner))
            .order_by(ResumeVersion.confirmed_at.desc(), ResumeVersion.id)
            .limit(4)
        )
        for vid, number, parsed, corrections in versions:
            data = ResumeData.model_validate(corrections or parsed)
            label = f"Reviewed resume v{number} · {str(vid)[:6]}"
            source = Citation(kind="resume", id=vid, label=label)
            skills = [x for k in SKILLS for x in getattr(data, k)]
            if skills and re.search(
                "skill|strong|language|tool|technolog|profile|resume", q, re.IGNORECASE
            ):
                facts.append(Fact("Listed skills · " + ", ".join(skills[:16]), source))
            if re.search("educat|graduat|degree|college", q, re.IGNORECASE):
                for ed in data.education[:2]:
                    line = " · ".join(
                        x
                        for x in (ed.institution, ed.degree, ed.branch, ed.end_date)
                        if x
                    )
                    year = re.search(r"\b(?:19|20)\d{2}\b", ed.end_date or "")
                    if line:
                        facts.append(
                            Fact(
                                "Education · " + line,
                                source,
                                "graduation" if year else "",
                                year[0] if year else "",
                            )
                        )
            reviewed = [*skills, *data.achievements]
            for group in (
                data.projects,
                data.experience,
                data.certifications,
                data.education,
            ):
                for item in group:
                    reviewed.extend(v for v in item.model_dump().values() if v)
            if data.summary:
                reviewed.append(data.summary)
            for hit in hits:
                if hit["source_version_id"] != vid:
                    continue
                lines = [
                    v
                    for v in reviewed
                    if len(v.strip()) >= 2 and v.casefold() in hit["text"].casefold()
                ]
                if lines:
                    ref = Citation(
                        kind="resume",
                        id=vid,
                        label=label,
                        document_id=hit["document_id"],
                        chunk_id=hit["chunk_id"],
                        page=hit["page_number"],
                    )
                    facts.append(
                        Fact(
                            "Reviewed PDF evidence · "
                            + " · ".join(dict.fromkeys(lines[:10])),
                            ref,
                        )
                    )
            for project in data.projects[:2]:
                if project.title and re.search("project|experience", q, re.IGNORECASE):
                    facts.append(
                        Fact(
                            "Project · "
                            + " · ".join(
                                x
                                for x in (
                                    project.title,
                                    project.technologies,
                                    project.contributions,
                                )
                                if x
                            ),
                            source,
                        )
                    )
    if "study" in scope and vector:
        notes = (
            study.candidates(engine, owner)
            .add_columns(DocumentChunk.embedding)
            .cte("approved")
            .prefix_with("MATERIALIZED")
        )
        for hit in (
            await db.execute(retrieval.rank(engine, notes, vector, k=2))
        ).mappings():
            if safe(hit["title"]):
                facts.append(
                    Fact(
                        "Study note · " + hit["excerpt"],
                        Citation(
                            kind="study",
                            id=hit["document_id"],
                            label=hit["title"],
                            document_id=hit["document_id"],
                            chunk_id=hit["chunk_id"],
                        ),
                    )
                )
    return facts


async def retrieve(
    db: AsyncSession, engine: Indexer, owner: UUID, q: str
) -> list[Fact]:
    scope = intents(q)
    facts: list[Fact] = []

    def add(
        kind: Kind, rid: UUID, label: str, line: str, group: str = "", value: str = ""
    ) -> None:
        facts.append(Fact(line, Citation(kind=kind, id=rid, label=label), group, value))

    if "profile" in scope:
        profile = await db.scalar(
            select(StudentProfile).where(StudentProfile.user_id == owner)
        )
        if profile:
            for key in (
                "technical_skills",
                "target_roles",
                "career_interests",
                "preferred_locations",
                "college",
                "degree",
                "branch",
                "graduation_year",
            ):
                value = getattr(profile, key)
                if value:
                    detail = ", ".join(value) if isinstance(value, list) else str(value)
                    add(
                        "profile",
                        owner,
                        "Student profile",
                        key.replace("_", " ").capitalize() + " · " + detail,
                        "graduation" if key == "graduation_year" else "",
                        detail,
                    )
    if "application" in scope:
        stats = await applications.totals(db, owner)
        if stats.total:
            add(
                "summary",
                owner,
                "Application dashboard",
                f"{stats.total} applications, {stats.active} active, {stats.interviews} in interview, {stats.offers} offers, {stats.rejected} rejected, {stats.overdue} overdue and {stats.upcoming} deadlines within seven days.",
            )
        stmt = (
            select(Application)
            .where(Application.user_id == owner)
            .order_by(
                *applications.priority(), Application.updated_at.desc(), Application.id
            )
        )
        for row in await db.scalars(stmt.limit(5)):
            data = Record.model_validate(row)
            advice = suggest(data, today())
            line = f"{row.company} · {row.role} · {row.status}"
            if row.deadline and not advice:
                line += f" · deadline {row.deadline}"
            if row.next_action:
                line += f" · next action {row.next_action} {row.next_date or ''}"
            if advice:
                line += (
                    " · "
                    + " · ".join(advice.facts[1:])
                    + f" · Suggested next action · {advice.action}"
                )
            group = (
                f"{row.company} {row.role}".casefold() if "status" in q.lower() else ""
            )
            add("application", row.id, "Application", line, group, row.status)
        if "event" in scope:
            for e, company in await db.execute(
                select(ApplicationEvent, Application.company)
                .join(Application)
                .where(ApplicationEvent.user_id == owner, Application.user_id == owner)
                .order_by(ApplicationEvent.created_at.desc())
                .limit(4)
            ):
                add(
                    "event",
                    e.id,
                    "Application history",
                    f"{company} · {e.created_at.date()} · {e.event_type} · "
                    + " ".join(e.details),
                )
    if "match" in scope:
        matches = (
            learning.sources(owner)
            .with_only_columns(JobMatch.id, JobMatch.result)
            .limit(5)
        )
        reports = (await db.execute(matches)).all()
        clarifications: dict[UUID, dict[str, Confirmation]] = {}
        if reports:
            answers = (
                select(SkillGap)
                .where(
                    SkillGap.user_id == owner,
                    SkillGap.job_match_id.in_([row[0] for row in reports]),
                )
                .distinct(SkillGap.job_match_id, SkillGap.requirement_id)
                .order_by(
                    SkillGap.job_match_id, SkillGap.requirement_id, SkillGap.id.desc()
                )
            )
            for answer in await db.scalars(answers):
                clarifications.setdefault(answer.job_match_id, {})[
                    answer.requirement_id
                ] = Confirmation.model_validate(answer)
        for mid, result in reports:
            report = Report.model_validate(result)
            topics = analyze(report, clarifications.get(mid, {}))
            gaps = [
                f.requirement.text + " (" + f.classification + ")"
                for f in report.findings
                if f.classification != "matched"
            ]
            total = len(report.findings)
            add(
                "match",
                mid,
                "Saved match report",
                f"{report.overview.company or ''} {report.overview.role or 'Saved role'} · {total - len(gaps)} of {total} requirements matched. "
                + (
                    "Practice topics from gap analysis · "
                    + ", ".join(t.skill for t in topics[:3])
                    + ". "
                    if topics
                    else ""
                )
                + (
                    "Review " + " · ".join(gaps[:4])
                    if gaps
                    else "All listed requirements matched."
                ),
            )
    if "job" in scope:
        for job in await db.scalars(
            applications.jobs(owner).order_by(JobDescription.updated_at.desc()).limit(4)
        ):
            add(
                "job",
                job.id,
                "Saved job description",
                f"{job.company or ''} {job.role or ''} · {job.description_text[:300]}",
            )
    if "interview" in scope:
        stmt = (
            interviews.visible(owner)
            .where(InterviewSession.status == "completed")
            .with_only_columns(
                InterviewSession.id,
                InterviewSession.role,
                InterviewSession.result["summary"],
            )
            .order_by(InterviewSession.completed_at.desc())
        )
        for sid, role, summary in await db.execute(stmt.limit(2)):
            add(
                "interview",
                sid,
                "Interview practice feedback",
                f"Interview feedback · {role} · Practice score {summary['score']}/100. Improvement areas · "
                + ", ".join(summary["improve"] + summary["recurring"]),
            )
    if "plan" in scope:
        plans = (
            learning.library(owner)
            .where(LearningPlan.status == "active")
            .with_only_columns(LearningPlan.id)
            .order_by(None)
        )
        for pid, details in await db.execute(
            select(LearningTask.plan_id, LearningTask.details)
            .where(
                LearningTask.user_id == owner,
                LearningTask.plan_id.in_(plans),
                LearningTask.status.in_(("not_started", "in_progress")),
            )
            .order_by(LearningTask.details["due"].astext, LearningTask.position)
            .limit(4)
        ):
            add(
                "plan",
                pid,
                "Approved learning plan",
                f"Task · {details['title']} · due {details['due']}",
            )
    if "match" in scope and re.search(
        r"\b(best match|match report|gaps?|best.matches)\b", q, re.IGNORECASE
    ):
        facts = [f for f in facts if f.citation.kind == "match"]
    else:
        facts.extend(await documents(db, engine, owner, q, scope))
    budget = min(engine.cfg.rag_context_tokens, 2700)
    result = []
    keywords = set(re.findall(r"\w{3,}", q.lower()))

    def relevance(f: Fact) -> int:
        if f.citation.kind == "summary" and re.search(
            "progress|summar|how many|overview", q, re.IGNORECASE
        ):
            return 100
        return len(
            keywords.intersection(re.findall(r"\w{3,}", f.text.lower()))
        ) + 3 * int(bool(f.citation.chunk_id))

    for f in sorted(facts, key=relevance, reverse=True):
        if not safe(f.text):
            continue
        line = " ".join(f.text.split())
        if len(line) > 360:
            line = line[:357] + "…"
        cost = len(line.encode()) + 16
        if cost <= budget and len(result) < 14:
            budget -= cost
            result.append(Fact(line, f.citation, f.group, f.value))
    return result


async def authorized(
    db: AsyncSession, engine: Indexer, owner: UUID, refs: list[Citation]
) -> set[tuple]:
    """At publication and history reads, verify every kind and exact document lineage in batches."""
    checks: list[Select] = []
    for kind, stmt, col in (
        (
            "profile",
            select(StudentProfile).where(StudentProfile.user_id == owner),
            StudentProfile.user_id,
        ),
        (
            "summary",
            select(StudentProfile).where(StudentProfile.user_id == owner),
            StudentProfile.user_id,
        ),
        (
            "resume",
            select(ResumeVersion).join(Resume).where(*eligible(owner)),
            ResumeVersion.id,
        ),
        ("job", applications.jobs(owner), JobDescription.id),
        ("match", learning.sources(owner), JobMatch.id),
        ("plan", learning.library(owner), LearningPlan.id),
        ("interview", interviews.visible(owner), InterviewSession.id),
        (
            "application",
            select(Application).where(Application.user_id == owner),
            Application.id,
        ),
        (
            "event",
            select(ApplicationEvent).where(ApplicationEvent.user_id == owner),
            ApplicationEvent.id,
        ),
    ):
        ids = {r.id for r in refs if r.kind == kind and not r.chunk_id}
        if ids:
            checks.append(
                stmt.where(col.in_(ids))
                .order_by(None)
                .with_only_columns(literal(kind), col)
            )
    valid: set[tuple] = set()
    if checks:
        valid.update(
            (kind, rid, None, None, None)
            for kind, rid in await db.execute(union_all(*checks))
        )
    ids = {r.chunk_id for r in refs if r.chunk_id}
    if ids:
        for row in (
            await db.execute(
                retrieval.candidates(engine, owner)
                .where(DocumentChunk.id.in_(ids))
                .with_only_columns(
                    ResumeVersion.id,
                    DocumentChunk.document_id,
                    DocumentChunk.id,
                    DocumentChunk.page_number,
                )
            )
        ).all():
            valid.add(("resume", *row))
        for ref in (await study.citations(db, engine, owner, ids)).values():
            valid.add(("study", ref.document_id, ref.document_id, ref.chunk_id, None))
    return valid


def allowed(ref: Citation, valid: set[tuple]) -> bool:
    return (ref.kind, ref.id, ref.document_id, ref.chunk_id, ref.page) in valid
