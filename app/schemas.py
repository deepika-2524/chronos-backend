from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EventCreate(BaseModel):
    entity_id: UUID
    event_type: str = Field(min_length=1, max_length=100)
    payload: dict[str, Any]

    @field_validator("event_type")
    @classmethod
    def event_type_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("event_type must not be blank")
        return value.strip()


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    entity_id: UUID
    event_type: str
    payload: dict[str, Any]
    timestamp: datetime
    version: int