from typing import Literal

from pydantic import BaseModel, ConfigDict


class Health(BaseModel):
    model_config = ConfigDict(extra="forbid")
    backend: Literal["running"]
    database: Literal["connected", "unavailable"]


class ApiError(BaseModel):
    code: str
    message: str
