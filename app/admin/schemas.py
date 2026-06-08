from pydantic import BaseModel, Field


class RejectEventRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=2000)
