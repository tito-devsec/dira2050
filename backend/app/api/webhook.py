"""Meta webhook endpoint: GET = subscription handshake, POST = messages & statuses."""

from __future__ import annotations

import hmac
import json
import logging

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

from ..services.inbox import ingest
from ..whatsapp.webhook import parse_webhook, verify_signature

log = logging.getLogger("sauti.webhook")
router = APIRouter(tags=["webhook"])


@router.get("/webhook", response_class=PlainTextResponse)
async def verify(
    request: Request,
    mode: str | None = Query(None, alias="hub.mode"),
    token: str | None = Query(None, alias="hub.verify_token"),
    challenge: str | None = Query(None, alias="hub.challenge"),
) -> str:
    expected = request.app.state.rt.settings.secret("meta_verify_token") or ""
    if mode == "subscribe" and expected and token and hmac.compare_digest(token, expected) and challenge is not None:
        return challenge
    raise HTTPException(status_code=403, detail="verification failed")


@router.post("/webhook")
async def receive(request: Request) -> dict:
    rt = request.app.state.rt
    settings = rt.settings
    body = await request.body()
    if settings.verify_webhook_signature:
        secret = settings.secret("meta_app_secret") or ""
        if not verify_signature(secret, body, request.headers.get("x-hub-signature-256")):
            log.warning("webhook rejected: bad signature")
            raise HTTPException(status_code=401, detail="invalid signature")
    try:
        payload = json.loads(body or b"{}")
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail="invalid JSON") from exc
    batch = parse_webhook(payload)
    for err in batch.errors:
        log.warning("webhook error from Meta: %s", err)
    # Store + queue only; a 5xx here makes Meta retry, so failures are never silently lost.
    result = await ingest(batch, rt.sessions, rt.queue)
    return {"received": result.stored, "duplicates": result.duplicates, "statuses": result.statuses}
