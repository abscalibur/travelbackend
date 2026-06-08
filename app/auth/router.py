from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user
from app.auth.schemas import AuthResponse, LoginRequest, OAuthTokenResponse, RefreshRequest, TokenResponse
from app.common.responses import message_response
from app.core.database import get_db
from app.core.errors import APIError
from app.core.security import create_access_token, create_refresh_token, decode_token, hash_password, verify_password
from app.users.models import User
from app.users.schemas import UserCompact, UserCreate, UserPublic

router = APIRouter(prefix="/auth", tags=["auth"])


async def authenticate_user(email: str, password: str, db: AsyncSession) -> User:
    user = await db.scalar(select(User).where(User.email == email.lower()))
    if not user or not verify_password(password, user.password_hash):
        raise APIError("INVALID_CREDENTIALS", "Wrong email or password", status_code=401)
    if not user.is_active:
        raise APIError("AUTH_REQUIRED", "User account is inactive", status_code=401)
    return user


@router.post("/register", response_model=AuthResponse)
async def register(payload: UserCreate, db: AsyncSession = Depends(get_db)) -> AuthResponse:
    email = payload.email.lower()
    existing = await db.scalar(select(User).where(User.email == email))
    if existing:
        raise APIError("VALIDATION_ERROR", "Email is already registered", status_code=409)

    user = User(email=email, password_hash=hash_password(payload.password), full_name=payload.full_name)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return AuthResponse(
        user=UserPublic.model_validate(user),
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> AuthResponse:
    user = await authenticate_user(payload.email, payload.password, db)
    return AuthResponse(
        user=UserCompact.model_validate(user),
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post("/token", response_model=OAuthTokenResponse, include_in_schema=False)
async def swagger_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
) -> OAuthTokenResponse:
    user = await authenticate_user(form_data.username, form_data.password, db)
    return OAuthTokenResponse(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(payload: RefreshRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    token_payload = decode_token(payload.refresh_token, expected_type="refresh")
    user = await db.scalar(select(User).where(User.id == UUID(token_payload["sub"]), User.is_active.is_(True)))
    if not user:
        raise APIError("AUTH_REQUIRED", "User is not active or does not exist", status_code=401)
    return TokenResponse(access_token=create_access_token(user.id))


@router.post("/logout")
async def logout(_: User = Depends(get_current_user)) -> dict[str, str]:
    return message_response("Logged out successfully")
