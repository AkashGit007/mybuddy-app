from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings
from app.db import create_session_factory
from app.ratelimit import FailureLimiter
from app.routers import auth, costing, design, launch, research, suppliers, workspaces


def create_app(
    settings: Settings | None = None,
    session_factory: sessionmaker[Session] | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    if session_factory is None and settings.database_url:
        session_factory = create_session_factory(settings.database_url)

    app = FastAPI(title=settings.app_name, version=settings.app_version)
    app.state.settings = settings
    app.state.login_limiter = FailureLimiter()
    app.state.session_factory = session_factory

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        # PUT is needed for saving a brand brief from the browser (CORS preflight).
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        """Liveness check. Database and Redis checks come later."""
        return {
            "status": "ok",
            "service": settings.app_name,
            "version": settings.app_version,
            "environment": settings.environment,
        }

    app.include_router(auth.router)
    app.include_router(workspaces.router)
    app.include_router(research.router)
    app.include_router(costing.router)
    app.include_router(suppliers.router)
    app.include_router(launch.router)
    app.include_router(design.router)
    return app


app = create_app()
