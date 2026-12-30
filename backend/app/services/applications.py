"""Reversible UTC rules. Dates are student-entered, never estimates."""

from datetime import date, timedelta

from app.schemas.applications import Fields, Record, Suggestion
from app.schemas.learning import Priority

CLOSED = ("Offer", "Rejected")
WINDOW = timedelta(days=7)
STALE = timedelta(days=14)


def changes(old: Fields, new: Fields) -> list[str]:
    details = []
    for key in Fields.model_fields:
        before, after = getattr(old, key), getattr(new, key)
        if before == after:
            continue
        if key in ("job_id", "version_id", "notes"):
            details.append(
                {"job_id": "Job link", "version_id": "Resume link", "notes": "Notes"}[
                    key
                ]
                + " updated"
            )
        elif key == "rounds":
            details.append("Interview rounds updated")
            details.extend(
                f"{r.name} · {r.scheduled or 'Unscheduled'}" for r in new.rounds
            )
        else:
            label = {
                "applied_at": "Application date",
                "next_date": "Next action date",
            }.get(key, key.replace("_", " ").capitalize())
            details.append(f"{label} · {before or 'Unset'} → {after or 'Unset'}")
    return details


def suggest(row: Record, today: date) -> Suggestion | None:
    if row.status in CLOSED:
        return None
    last = row.updated_at.date()
    facts = [row.status, f"Last activity · {last}"]
    due = row.deadline
    meeting = min(
        (r.scheduled for r in row.rounds if r.scheduled and r.scheduled >= today),
        default=None,
    )
    if due:
        facts.append(f"Deadline · {due}")
    if meeting:
        facts.append(f"Scheduled round · {meeting}")
    if row.next_date:
        facts.append(f"Next action · {row.next_date}")
    priority: Priority = "medium"
    module = None
    relevant = None
    if due and due < today:
        title = "Check a past deadline"
        reason = "The saved deadline has passed. Your outcome is unknown."
        action = "Verify the deadline and update the application status."
        relevant, priority = due, "high"
    elif meeting and meeting <= today + WINDOW:
        title = "Get ready for your round"
        reason = "Your next recorded interview round is within seven days."
        action = "Practise role-specific questions in Interview Coach."
        relevant, priority, module = meeting, "high", "interviews"
    elif due and due <= today + WINDOW:
        title = "Review the approaching deadline"
        reason = "The deadline is within seven days, including today."
        action = "Check remaining requirements and prepare the requested materials."
        relevant, priority = due, "high"
    elif row.next_date and row.next_date <= today:
        title = "Review your next action"
        reason = "Your recorded next action is due."
        action = "Check progress on the previous action and set a new date."
        relevant, priority = row.next_date, "high"
    elif today - last >= STALE:
        title = "Check for updates"
        reason = "This application has had no recorded activity for at least 14 days."
        action = "Review the status and decide whether a follow-up is appropriate."
        relevant = last
    elif row.status == "Online Assessment":
        title = "Prepare for the assessment"
        reason = "Your current stage calls for assessment practice."
        action = "Schedule a timed practice set and review weak topics."
        module = "learning"
    elif row.status == "Interview" or meeting:
        title = "Prepare for interviews"
        reason = "Your record indicates interview preparation is relevant."
        action = "Rehearse a project example and a role-specific question."
        relevant, module = meeting, "interviews"
    elif row.status == "Applied":
        title = "Keep track of responses"
        reason = "You recorded an application, so a future status check may help."
        action = "Set a date to review the application for updates."
        priority = "low"
    else:
        title = "Check your preparation"
        reason = "Compare the role requirements with your reviewed experience."
        action = (
            "Review the saved job description and match report if available."
            if row.job_id
            else "Review the role requirements and identify gaps to practise."
        )
        priority, module = "low", "jobs"
    return Suggestion(
        application_id=row.id,
        revision=row.revision,
        title=title,
        explanation=reason,
        action=action,
        priority=priority,
        relevant_date=relevant,
        facts=facts,
        module=module,
    )
