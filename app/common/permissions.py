from fastapi import status

from app.common.enums import UserRole
from app.core.errors import APIError
from app.events.models import Event
from app.users.models import User


def ensure_event_manager(user: User, event: Event) -> None:
    if user.role == UserRole.ADMIN:
        return
    if event.created_by_user_id == user.id:
        return
    raise APIError("FORBIDDEN", "Only event owner or admin can manage this event", status_code=status.HTTP_403_FORBIDDEN)
