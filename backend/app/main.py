"""FastAPI application: webhook, admin dashboard, simulator, health checks."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from . import __version__
from .admin import routes as admin_routes
from .admin import simulator as admin_simulator
from .admin.auth import LoginRequired
from .api import chat, public, webhook
from .config import Settings, get_settings
from .db import dispose_engine, get_engine, init_engine, session_factory
from .logging_setup import setup_logging
from .runtime import build_runtime, close_runtime, migrate, should_run_worker_in_api

log = logging.getLogger("sauti.app")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):  # noqa: ANN202
        setup_logging(settings.log_level, json_logs=settings.json_logs)
        problems = settings.problems()
        if problems:
            raise RuntimeError("Configuration problems:\n- " + "\n- ".join(problems))
        settings.data_dir.mkdir(parents=True, exist_ok=True)
        settings.media_dir.mkdir(parents=True, exist_ok=True)
        init_engine(settings.database_url, echo=settings.db_echo, pool_size=settings.db_pool_size)
        if settings.auto_migrate:
            await migrate(get_engine())
        if settings.seed_on_startup:
            from .knowledge.seed import seed_all

            async with session_factory()() as session:
                created = await seed_all(session, demo_poll=settings.seed_demo_poll)
                await session.commit()
            if any(created.values()):
                log.info("seeded starter content: %s", created)
        await admin_routes.ensure_admin(session_factory(), settings.admin_username, settings.secret("admin_password"))
        app.state.rt = await build_runtime(settings, start_worker=should_run_worker_in_api(settings))
        log.info("Sauti 2050 backend %s ready on %s (admin: %s/admin)", __version__, settings.public_base_url, settings.public_base_url)
        try:
            yield
        finally:
            await close_runtime(app.state.rt)
            await dispose_engine()

    app = FastAPI(
        title="Sauti 2050 backend",
        version=__version__,
        lifespan=lifespan,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/openapi.json",
    )
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.secret("secret_key") or "",
        session_cookie="sauti_admin",
        max_age=int(timedelta(hours=12).total_seconds()),
        same_site="lax",
        https_only=settings.is_production,
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):  # noqa: ANN001, ANN202
        response = await call_next(request)
        if request.url.path.startswith("/admin"):
            response.headers.setdefault("X-Frame-Options", "DENY")
            response.headers.setdefault("X-Content-Type-Options", "nosniff")
            response.headers.setdefault("Referrer-Policy", "same-origin")
            if request.url.path.startswith("/admin/static/"):
                # Templates link assets with a content hash (?v=…), so those copies never change.
                versioned = "v" in request.query_params
                response.headers.setdefault("Cache-Control", "public, max-age=31536000, immutable" if versioned else "no-cache")
            else:
                response.headers.setdefault("Cache-Control", "no-store")
        return response

    @app.exception_handler(LoginRequired)
    async def _login_required(request: Request, exc: LoginRequired) -> RedirectResponse:
        return RedirectResponse("/admin/login", status_code=303)

    app.include_router(webhook.router)
    app.include_router(public.router)
    app.include_router(chat.router)
    app.include_router(admin_simulator.router)
    app.include_router(admin_routes.router)
    app.mount("/admin/static", StaticFiles(directory=str(Path(__file__).parent / "admin" / "static")), name="admin-static")
    return app


app = create_app()
