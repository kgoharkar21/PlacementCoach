from fastapi import APIRouter, Depends

from app.core.identity import Session, Student, check_origin
from app.schemas.student import Completion, Profile, ProfileUpdate
from app.services.profiles import owned_profile, profile_response

router = APIRouter(
    prefix="/profile", tags=["student profile"], dependencies=[Depends(check_origin)]
)


@router.get("/me")
async def read_profile(session: Session, user: Student) -> Profile:
    return profile_response(await owned_profile(session, user.id), user.email)


@router.put("/me")
async def update_profile(
    changes: ProfileUpdate, session: Session, user: Student
) -> Profile:
    return profile_response(await owned_profile(session, user.id, changes), user.email)


@router.get("/completion")
async def completion(session: Session, user: Student) -> Completion:
    return (await read_profile(session, user)).completion
