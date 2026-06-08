from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.admin.router import router as admin_router
from app.analytics.router import router as analytics_router
from app.auth.router import router as auth_router
from app.core.config import settings
from app.core.errors import install_error_handlers
from app.events.router import router as events_router
from app.media.router import router as media_router
from app.organizers.router import router as organizers_router
from app.users.router import router as users_router
from app.web.router import BASE_DIR as WEB_BASE_DIR
from app.web.router import router as web_router


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )
    install_error_handlers(app)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/version", tags=["health"])
    async def version() -> dict[str, str]:
        return {
            "app": settings.app_name,
            "version": settings.app_version,
            "environment": settings.app_env,
        }

    app.mount(
        "/static/web",
        StaticFiles(directory=str(WEB_BASE_DIR / "static")),
        name="web_static",
    )

    app.include_router(web_router)
    app.include_router(auth_router, prefix=settings.api_prefix)
    app.include_router(users_router, prefix=settings.api_prefix)
    app.include_router(organizers_router, prefix=settings.api_prefix)
    app.include_router(events_router, prefix=settings.api_prefix)
    app.include_router(analytics_router, prefix=settings.api_prefix)
    app.include_router(media_router, prefix=settings.api_prefix)
    app.include_router(admin_router, prefix=settings.api_prefix)
    return app


app = create_app()
