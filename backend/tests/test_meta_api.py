"""Exact Meta Cloud API payloads, webhook parsing (incl. BSUID-only users) and retries."""

from __future__ import annotations

import json

import httpx
import pytest

from app.whatsapp.meta import MetaCloudTransport, build_message_payload, build_read_payload
from app.whatsapp.transport import TransportError
from app.whatsapp.types import Button, ListRow, ListSection, OutButtons, OutList, OutTemplate, OutText, Recipient
from app.whatsapp.webhook import parse_webhook, sign, verify_signature


def test_read_receipt_with_typing_indicator_payload():
    assert build_read_payload("wamid.A", typing=True) == {
        "messaging_product": "whatsapp", "status": "read", "message_id": "wamid.A", "typing_indicator": {"type": "text"},
    }
    assert "typing_indicator" not in build_read_payload("wamid.A", typing=False)


def test_text_reply_quotes_and_uses_phone_or_bsuid():
    by_phone = build_message_payload(Recipient(wa_id="255711000001"), OutText("Habari"), reply_to="wamid.Q")
    assert by_phone["to"] == "255711000001" and "recipient" not in by_phone
    assert by_phone["context"] == {"message_id": "wamid.Q"}
    assert by_phone["text"] == {"body": "Habari", "preview_url": False}
    by_bsuid = build_message_payload(Recipient(bsuid="TZ.13491208655302741918"), OutText("Habari"))
    assert by_bsuid["recipient"] == "TZ.13491208655302741918" and "to" not in by_bsuid


def test_buttons_and_list_respect_whatsapp_limits():
    buttons = build_message_payload(
        Recipient(wa_id="1"),
        OutButtons("Chagua", [Button("a", "Kitufe chenye jina refu sana kupita kiasi"), Button("b", "B"), Button("c", "C"), Button("d", "D")]),
    )
    action = buttons["interactive"]["action"]["buttons"]
    assert len(action) == 3 and len(action[0]["reply"]["title"]) <= 20
    rows = [ListRow(id=f"r{i}", title=f"Mkoa {i} wenye jina refu kidogo", description="x" * 100) for i in range(14)]
    lst = build_message_payload(Recipient(wa_id="1"), OutList("Chagua", "Chagua mkoa", [ListSection(rows=rows, title="Kanda")]))
    sent_rows = lst["interactive"]["action"]["sections"][0]["rows"]
    assert len(sent_rows) == 10 and all(len(r["title"]) <= 24 and len(r["description"]) <= 72 for r in sent_rows)


def test_template_payload():
    tpl = OutTemplate(name="sauti_kura_ya_wiki", language="sw", preview="x",
                      components=[{"type": "body", "parameters": [{"type": "text", "text": "Swali?"}]}])
    body = build_message_payload(Recipient(wa_id="1"), tpl)
    assert body["type"] == "template" and body["template"]["language"] == {"code": "sw"}


def test_signature_check():
    raw = b'{"object":"whatsapp_business_account"}'
    assert verify_signature("secret", raw, sign("secret", raw))
    assert not verify_signature("secret", raw, sign("other", raw))
    assert not verify_signature("secret", raw, None)


def test_parse_username_user_without_phone_number():
    payload = {
        "object": "whatsapp_business_account",
        "entry": [{"id": "WABA", "changes": [{"field": "messages", "value": {
            "messaging_product": "whatsapp",
            "metadata": {"phone_number_id": "PN"},
            "contacts": [{"profile": {"name": "Neema", "username": "neema.tz"}, "user_id": "TZ.13491208655302741918"}],
            "messages": [{"from_user_id": "TZ.13491208655302741918", "id": "wamid.X", "timestamp": "1767000000",
                          "type": "interactive", "interactive": {"type": "list_reply", "list_reply": {"id": "region:dar", "title": "Dar es Salaam"}}}],
            "statuses": [{"id": "wamid.OUT", "status": "read", "timestamp": "1767000001", "recipient_user_id": "TZ.13491208655302741918"}],
        }}]}],
    }
    batch = parse_webhook(payload)
    m = batch.messages[0]
    assert m.wa_id is None and m.bsuid == "TZ.13491208655302741918"
    assert m.reply_id == "region:dar" and m.profile_name == "Neema" and m.username == "neema.tz"
    assert batch.statuses[0].recipient_bsuid == "TZ.13491208655302741918" and batch.statuses[0].status == "read"


async def test_transport_retries_rate_limits_then_succeeds():
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(json.loads(request.content))
        if len(calls) == 1:
            return httpx.Response(429, json={"error": {"code": 130429, "message": "Rate limit hit"}})
        return httpx.Response(200, json={"messaging_product": "whatsapp", "messages": [{"id": "wamid.SENT"}]})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    t = MetaCloudTransport(access_token="tok", phone_number_id="123", client=client, backoff_base=0.001)
    assert await t.send(Recipient(wa_id="255711000001"), OutText("Habari")) == "wamid.SENT"
    assert len(calls) == 2


async def test_transport_does_not_retry_outside_24h_window():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"error": {"code": 131047, "message": "Re-engagement message",
                                                   "error_data": {"details": "more than 24 hours"}}})

    t = MetaCloudTransport(access_token="tok", phone_number_id="123", client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    with pytest.raises(TransportError) as exc:
        await t.send(Recipient(wa_id="1"), OutText("Habari"))
    assert exc.value.code == 131047 and not exc.value.retryable


async def test_mark_read_hits_messages_endpoint_and_never_raises():
    seen: list[tuple[str, dict]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.url.path, json.loads(request.content)))
        return httpx.Response(400, json={"error": {"code": 131009, "message": "Parameter value is not valid"}})

    t = MetaCloudTransport(access_token="tok", phone_number_id="123", graph_version="v27.0",
                           client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    assert await t.mark_read(Recipient(wa_id="1"), "wamid.A", typing=True) is False
    assert seen[0][0] == "/v27.0/123/messages" and seen[0][1]["typing_indicator"] == {"type": "text"}
