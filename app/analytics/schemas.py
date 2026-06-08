from typing import Any

from pydantic import BaseModel, Field

from app.common.enums import EventViewSource, InteractionType


class TrackViewRequest(BaseModel):
    source: EventViewSource | None = None


class TrackInteractionRequest(BaseModel):
    interaction_type: InteractionType
    metadata: dict[str, Any] | None = Field(default=None)
