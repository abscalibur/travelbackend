from collections.abc import Callable
from uuid import UUID

from fastapi import Depends, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.enums import UserRole
from app.core.config import settings
from app.core.database import get_db
from app.core.errors import APIError
from app.core.security import decode_token
from app.users.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.api_prefix}/auth/token")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    payload = decode_token(token, expected_type="access")
    try:
        user_id = UUID(payload["sub"])
    except ValueError as exc:
        raise APIError("AUTH_REQUIRED", "Invalid token subject", status_code=status.HTTP_401_UNAUTHORIZED) from exc

    user = await db.scalar(select(User).where(User.id == user_id))
    if not user or not user.is_active:
        raise APIError("AUTH_REQUIRED", "User is not active or does not exist", status_code=status.HTTP_401_UNAUTHORIZED)
    return user


def require_roles(*roles: UserRole) -> Callable[[User], User]:
    async def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise APIError("FORBIDDEN", "User lacks permission", status_code=status.HTTP_403_FORBIDDEN)
        return current_user

    return dependency


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.ADMIN:
        raise APIError("FORBIDDEN", "Admin role required", status_code=status.HTTP_403_FORBIDDEN)
    return current_user
