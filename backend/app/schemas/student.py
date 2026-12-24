import re
from datetime import datetime
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    ValidationInfo,
    field_validator,
    model_validator,
)

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
]
Item = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=80, pattern=r"^[^,\r\n]+$"
    ),
]
Entries = Annotated[list[Item], Field(max_length=40)]
Year = Annotated[int, Field(strict=True, ge=1900, le=2100)]


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    email: EmailStr
    password: str = Field(min_length=1, max_length=128, repr=False)

    @field_validator("email")
    @classmethod
    def canonical_email(cls, email: str) -> str:
        return email.lower()


class Registration(Credentials):
    full_name: Name
    password: str = Field(min_length=12, max_length=128, repr=False)
    confirm_password: str = Field(max_length=128, repr=False)

    @model_validator(mode="after")
    def passwords_match(self) -> Self:
        if self.password != self.confirm_password or not self.password.strip():
            raise ValueError("Passwords must match and cannot be blank")
        return self


class ProfileUpdate(BaseModel):
    """Omitted fields stay unchanged. Null or empty arrays explicitly clear optional values."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    full_name: Name | None = None
    phone: str | None = Field(default=None, pattern=r"^\+?[0-9 ()-]+$", max_length=25)
    college: str | None = Field(default=None, min_length=1, max_length=180)
    degree: Name | None = None
    branch: Name | None = None
    graduation_year: Year | None = None
    technical_skills: Entries = Field(default_factory=list)
    career_interests: Entries = Field(default_factory=list)
    target_roles: Entries = Field(default_factory=list)
    preferred_locations: Entries = Field(default_factory=list)

    @field_validator("full_name", "phone")
    @classmethod
    def validate_personal(cls, value: str | None, info: ValidationInfo) -> str | None:
        if info.field_name == "full_name" and value is None:
            raise ValueError("Name cannot be cleared")
        if (
            info.field_name == "phone"
            and value
            and not 7 <= len(re.sub(r"\D", "", value)) <= 15
        ):
            raise ValueError("Phone must contain 7 to 15 digits")
        return value

    @field_validator(
        "technical_skills", "career_interests", "target_roles", "preferred_locations"
    )
    @classmethod
    def unique_items(cls, values: list[str]) -> list[str]:
        return list(dict.fromkeys(values))


class Completion(BaseModel):
    completed: int
    total: int
    percent: int


class Profile(BaseModel):
    full_name: str
    email: EmailStr
    phone: str | None
    college: str | None
    degree: str | None
    branch: str | None
    graduation_year: int | None
    technical_skills: list[str]
    career_interests: list[str]
    target_roles: list[str]
    preferred_locations: list[str]
    created_at: datetime
    updated_at: datetime
    completion: Completion
