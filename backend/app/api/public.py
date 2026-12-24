"""Health checks, media files and the public privacy notice."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from sqlalchemy import text

from .. import __version__
from ..admin.templating import templates

FAVICON = Path(__file__).resolve().parent.parent / "admin" / "static" / "favicon.svg"

router = APIRouter()


@router.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
async def root() -> dict:
    return {"service": "Sauti 2050 backend", "version": __version__, "admin": "/admin", "health": "/health"}


@router.api_route("/health", methods=["GET", "HEAD"], tags=["ops"])  # uptime monitors often send HEAD
async def health() -> dict:
    return {"status": "ok"}


@router.get("/ready", tags=["ops"])
async def ready(request: Request) -> dict:
    rt = request.app.state.rt
    checks = {}
    try:
        async with rt.sessions() as session:
            await session.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as exc:  # noqa: BLE001
        checks["database"] = f"error: {exc}"
    if rt.settings.redis_url:
        try:
            await rt.queue.r.ping()  # type: ignore[attr-defined]
            checks["redis"] = "ok"
        except Exception as exc:  # noqa: BLE001
            checks["redis"] = f"error: {exc}"
    ok = all(v == "ok" for v in checks.values())
    if not ok:
        raise HTTPException(status_code=503, detail=checks)
    return {"status": "ready", **checks, "whatsapp": rt.settings.whatsapp_mode, "ai": rt.ai.name}


@router.get("/favicon.ico", include_in_schema=False)
async def favicon() -> FileResponse:
    return FileResponse(FAVICON, media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=604800"})


@router.get("/media/{path:path}", include_in_schema=False)
async def media(path: str, request: Request) -> FileResponse:
    root = request.app.state.rt.settings.media_dir.resolve()
    target = (root / path).resolve()
    if not target.is_relative_to(root) or not target.is_file() or target.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
        raise HTTPException(status_code=404)
    return FileResponse(Path(target), headers={"Cache-Control": "public, max-age=86400"})


@router.get("/faragha", response_class=HTMLResponse, include_in_schema=False)
async def privacy(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "privacy.html", {"app_name": request.app.state.rt.settings.app_name})
