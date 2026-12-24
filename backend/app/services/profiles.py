from uuid import UUID

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import PublicError
from app.models import StudentProfile
from app.schemas.student import Completion, Profile, ProfileUpdate

# Phone is optional and has no effect on the score.
COMPLETION_FIELDS = (
    "full_name",
    "email",
    "college",
    "degree",
    "branch",
    "graduation_year",
    "technical_skills",
    "career_interests",
    "target_roles",
    "preferred_locations",
)


async def owned_profile(
    session: AsyncSession, user_id: UUID, changes: ProfileUpdate | None = None
) -> StudentProfile:
    fields = changes.model_dump(exclude_unset=True) if changes else {}
    if fields:
        statement = (
            update(StudentProfile)
            .where(StudentProfile.user_id == user_id)
            .values(**fields)
            .returning(StudentProfile)
        )
        row = await session.scalar(statement)
        await session.commit()
    else:
        row = await session.get(StudentProfile, user_id)
    if row is None:
        raise PublicError(404, "profile_missing", "Student profile unavailable.")
    return row


def profile_response(row: StudentProfile, email: str) -> Profile:
    fields = {key: getattr(row, key) for key in ProfileUpdate.model_fields}
    fields["email"] = email
    completed = sum(bool(fields[key]) for key in COMPLETION_FIELDS)
    total = len(COMPLETION_FIELDS)
    return Profile(
        **fields,
        created_at=row.created_at,
        updated_at=row.updated_at,
        completion=Completion(
            completed=completed, total=total, percent=100 * completed // total
        ),
    )
