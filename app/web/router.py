from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.common.enums import EventCategory, EventStatus, InteractionType, ReportReason
from app.core.config import settings

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

router = APIRouter(tags=["web"])


@router.get("/", include_in_schema=False)
async def home() -> RedirectResponse:
    return RedirectResponse(url="/app")


@router.get("/app", response_class=HTMLResponse, include_in_schema=False)
async def web_app(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "api_prefix": settings.api_prefix,
            "app_name": settings.app_name,
            "app_version": settings.app_version,
            "categories": [category.value for category in EventCategory],
            "event_statuses": [status.value for status in EventStatus],
            "interaction_types": [interaction.value for interaction in InteractionType],
            "report_reasons": [reason.value for reason in ReportReason],
            "seed_accounts": [
                {"label": "User", "email": "user@example.com", "password": "UserPassword123"},
                {"label": "Organizer", "email": "organizer@example.com", "password": "OrganizerPassword123"},
                {"label": "Admin", "email": "admin@example.com", "password": "AdminPassword123"},
            ],
        },
    )
