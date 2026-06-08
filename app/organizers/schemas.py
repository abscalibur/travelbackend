from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class OrganizerProfileCreate(BaseModel):
    display_name: str = Field(min_length=2, max_length=255)
    bio: str | None = Field(default=None, max_length=2000)
    contact_email: EmailStr | None = None
    contact_phone: str | None = Field(default=None, max_length=50)
    instagram_url: str | None = Field(default=None, max_length=2048)
    website_url: str | None = Field(default=None, max_length=2048)


class OrganizerProfileOut(BaseModel):
    id: UUID
    user_id: UUID
    display_name: str
    bio: str | None = None
    contact_email: EmailStr | None = None
    contact_phone: str | None = None
    instagram_url: str | None = None
    website_url: str | None = None
    is_verified: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class OrganizerProfileCreated(BaseModel):
    id: UUID
    message: str
    is_verified: bool
