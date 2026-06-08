from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.enums import UserRole
from app.common.types import enum_type
from app.core.database import Base

if TYPE_CHECKING:
    from app.analytics.models import EventInteraction, EventView
    from app.events.models import Event, ReportedEvent
    from app.organizers.models import OrganizerProfile


def utc_now() -> datetime:
    return datetime.now(UTC)


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    role: Mapped[UserRole] = mapped_column(enum_type(UserRole, "user_role"), nullable=False, default=UserRole.USER)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    organizer_profile: Mapped[OrganizerProfile | None] = relationship(back_populates="user", uselist=False)
    submitted_events: Mapped[list[Event]] = relationship(
        back_populates="created_by",
        foreign_keys="Event.created_by_user_id",
    )
    favorites: Mapped[list[FavoriteEvent]] = relationship(back_populates="user", cascade="all, delete-orphan")
    views: Mapped[list[EventView]] = relationship(back_populates="user", cascade="all, delete-orphan")
    interactions: Mapped[list[EventInteraction]] = relationship(back_populates="user", cascade="all, delete-orphan")
    reports: Mapped[list[ReportedEvent]] = relationship(back_populates="user", cascade="all, delete-orphan")


class FavoriteEvent(Base):
    __tablename__ = "favorite_events"
    __table_args__ = (
        UniqueConstraint("user_id", "event_id", name="uq_favorite_events_user_event"),
        Index("idx_favorite_events_user_id", "user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    event_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("events.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    user: Mapped[User] = relationship(back_populates="favorites")
    event: Mapped[Event] = relationship(back_populates="favorites")
