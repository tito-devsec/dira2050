"""WhatsApp simulator for staff: chat with the real bot pipeline before Meta approval.

Messages typed here become Meta-shaped webhook payloads and go through the
exact same ingestion -> queue -> worker -> humanised delivery path as real
WhatsApp traffic. Replies come back through the simulator transport.
"""

from __future__ import annotations

import random
import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, select

from ..db.models import AdminUser, SimEvent, User
from ..services.inbox import SIMULATOR_PHONE_ID, find_user, ingest
from ..whatsapp.webhook import build_inbound_payload, parse_webhook
from ..worker.runner import delete_user_data
from .auth import check_csrf, current_admin
from .routes import page

router = APIRouter(prefix="/admin/simulator", include_in_schema=False)


class SendBody(BaseModel):
    user_key: str = Field(min_length=3, max_length=60)
    name: str | None = Field(default=None, max_length=60)
    text: str | None = Field(default=None, max_length=4000)
    reply_id: str | None = Field(default=None, max_length=200)
    reply_title: str | None = Field(default=None, max_length=100)
    reply_kind: str = "button_reply"


class ResetBody(BaseModel):
    user_key: str


def _split_key(user_key: str) -> tuple[str | None, str | None]:
    """Phone-number users look like 2557…, BSUID users like TZ.SIM…"""
    return (None, user_key) if "." in user_key else (user_key, None)


@router.get("", response_class=HTMLResponse)
async def simulator(request: Request, admin: AdminUser = Depends(current_admin)) -> HTMLResponse:
    async with request.app.state.rt.sessions() as s:
        users = (await s.execute(select(User).where(User.is_test.is_(True)).order_by(User.updated_at.desc()).limit(30))).scalars().all()
    return await page(request, "simulator.html", admin, "simulator", users=users,
                new_phone=f"2557{random.randint(10_000_000, 99_999_999)}",
                new_bsuid=f"TZ.SIM{random.randint(10**11, 10**12 - 1)}")


@router.post("/api/send")
async def send(request: Request, body: SendBody, admin: AdminUser = Depends(current_admin),
               x_csrf_token: str | None = Header(None)) -> dict:
    check_csrf(request, x_csrf_token)
    rt = request.app.state.rt
    if not (body.text and body.text.strip()) and not body.reply_id:
        raise HTTPException(400, "empty message")
    wa_id, bsuid = _split_key(body.user_key)
    wamid = f"wamid.SIMIN.{uuid.uuid4().hex}"
    payload = build_inbound_payload(wamid=wamid, wa_id=wa_id, bsuid=bsuid, name=body.name or "Mgeni", text=body.text,
                                    reply_id=body.reply_id, reply_title=body.reply_title, reply_kind=body.reply_kind,
                                    phone_number_id=SIMULATOR_PHONE_ID)
    async with rt.sessions() as s:
        s.add(SimEvent(sim_user=body.user_key, kind="in",
                       data={"wamid": wamid, "text": body.text, "reply_title": body.reply_title, "reply_id": body.reply_id}))
        await s.commit()
    await ingest(parse_webhook(payload), rt.sessions, rt.queue)
    return {"wamid": wamid}


@router.get("/api/events")
async def events(request: Request, user_key: str, after: int = 0, admin: AdminUser = Depends(current_admin)) -> dict:
    async with request.app.state.rt.sessions() as s:
        rows = (await s.execute(select(SimEvent).where(SimEvent.sim_user == user_key, SimEvent.id > after)
                                .order_by(SimEvent.id).limit(200))).scalars().all()
    return {"events": [{"id": r.id, "kind": r.kind, "data": r.data, "at": r.created_at.isoformat()} for r in rows]}


@router.post("/api/reset")
async def reset(request: Request, body: ResetBody, admin: AdminUser = Depends(current_admin),
                x_csrf_token: str | None = Header(None)) -> dict:
    check_csrf(request, x_csrf_token)
    wa_id, bsuid = _split_key(body.user_key)
    async with request.app.state.rt.sessions() as s:
        user = await find_user(s, wa_id=wa_id, bsuid=bsuid)
        if user is not None and user.is_test:
            await delete_user_data(s, user.id)
        await s.execute(delete(SimEvent).where(SimEvent.sim_user == body.user_key))
        await s.commit()
    return {"ok": True}
