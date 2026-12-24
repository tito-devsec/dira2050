"""The real FastAPI app: migrations at startup, webhook security, admin and simulator."""

from __future__ import annotations

import json
import re
import time

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.whatsapp.webhook import build_inbound_payload, sign
from tests.conftest import make_settings


@pytest.fixture
def client(tmp_path):  # noqa: ANN001, ANN201
    settings = make_settings(tmp_path)
    with TestClient(create_app(settings)) as c:
        yield c


def _login(c: TestClient) -> str:
    page = c.get("/admin/login").text
    csrf = re.search(r'name="csrf" value="([^"]+)"', page).group(1)
    r = c.post("/admin/login", data={"username": "staff", "password": "correct horse battery", "csrf": csrf}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/admin"
    return re.search(r'name="csrf-token" content="([^"]+)"', c.get("/admin").text).group(1)


def test_health_and_ready(client):
    assert client.get("/health").json() == {"status": "ok"}
    ready = client.get("/ready").json()
    assert ready["database"] == "ok" and ready["whatsapp"] == "simulator"
    assert client.head("/").status_code == 200 and client.head("/health").status_code == 200  # uptime monitors
    icon = client.get("/favicon.ico")
    assert icon.status_code == 200 and icon.headers["content-type"].startswith("image/svg+xml")


def test_webhook_verification_handshake(client):
    ok = client.get("/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "verify-me", "hub.challenge": "12345"})
    assert ok.status_code == 200 and ok.text == "12345"
    bad = client.get("/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "wrong", "hub.challenge": "1"})
    assert bad.status_code == 403


def test_webhook_rejects_unsigned_and_accepts_signed(client):
    body = json.dumps(build_inbound_payload(wamid="wamid.API.1", wa_id="255733000003", bsuid=None, name="Neema", text="Habari")).encode()
    assert client.post("/webhook", content=body, headers={"Content-Type": "application/json"}).status_code == 401
    r = client.post("/webhook", content=body, headers={"Content-Type": "application/json", "X-Hub-Signature-256": sign("test-app-secret", body)})
    assert r.status_code == 200 and r.json()["received"] == 1
    again = client.post("/webhook", content=body, headers={"Content-Type": "application/json", "X-Hub-Signature-256": sign("test-app-secret", body)})
    assert again.json()["duplicates"] == 1


def test_admin_requires_login_and_rejects_bad_password(client):
    r = client.get("/admin", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/admin/login"
    page = client.get("/admin/login").text
    csrf = re.search(r'name="csrf" value="([^"]+)"', page).group(1)
    bad = client.post("/admin/login", data={"username": "staff", "password": "nope", "csrf": csrf}, follow_redirects=False)
    assert bad.headers["location"] == "/admin/login"


def test_admin_pages_render(client):
    _login(client)
    for path in ("/admin", "/admin/documents", "/admin/polls", "/admin/answers", "/admin/curated", "/admin/tracker",
                 "/admin/reminders", "/admin/audit", "/admin/simulator", "/admin/polls/1"):
        r = client.get(path)
        assert r.status_code == 200, (path, r.text[:300])
    assert "Dira 2050" in client.get("/admin/documents").text


def test_document_upload_approve_and_answer(client):
    csrf = _login(client)
    text = "=== uk. 3 ===\nMpango wa majaribio wa Sauti utaanza katika vyuo vikuu vitano vya Dar es Salaam, Dodoma na Mwanza.\n"
    r = client.post("/admin/documents", data={"csrf": csrf, "title": "Mpango wa majaribio", "short_title": "Mpango wa Sauti",
                                               "language": "sw", "page_offset": "0"},
                    files={"file": ("mpango.txt", text.encode(), "text/plain")}, follow_redirects=False)
    assert r.status_code == 303
    page = client.get("/admin/documents").text
    doc_id = re.search(r'/admin/documents/(\d+)/approve', page).group(1)
    client.post(f"/admin/documents/{doc_id}/approve", data={"csrf": csrf}, follow_redirects=False)
    assert "Imeidhinishwa" in client.get("/admin/documents").text

    key = "255744000004"
    H = {"X-CSRF-Token": csrf}
    for payload in ({"text": "Habari"}, {"reply_id": "consent:yes", "reply_title": "Nakubali"},
                    {"reply_id": "region:dodoma", "reply_title": "Dodoma", "reply_kind": "list_reply"},
                    {"reply_id": "age:20-24", "reply_title": "20–24", "reply_kind": "list_reply"},
                    {"text": "Majaribio ya Sauti yataanza katika vyuo vikuu vipi?"}):
        assert client.post("/admin/simulator/api/send", json={"user_key": key, "name": "Neema", **payload}, headers=H).status_code == 200
    deadline, events = time.time() + 20, []
    while time.time() < deadline:
        events = client.get("/admin/simulator/api/events", params={"user_key": key}).json()["events"]
        if any("Mpango wa Sauti" in json.dumps(e["data"], ensure_ascii=False) for e in events if e["kind"] == "out"):
            break
        time.sleep(0.2)
    kinds = [e["kind"] for e in events]
    assert kinds.count("read") >= 5, "every message got blue ticks"
    answer = [e for e in events if e["kind"] == "out"][-1]["data"]["message"]["body"]
    assert "vyuo vikuu" in answer and "Chanzo: Mpango wa Sauti, uk. 3" in answer


def test_simulator_requires_csrf(client):
    _login(client)
    r = client.post("/admin/simulator/api/send", json={"user_key": "255700000009", "text": "Habari"})
    assert r.status_code == 403


def test_poll_lifecycle_and_reminders_dry_run(client):
    csrf = _login(client)
    client.post("/admin/polls", data={"csrf": csrf, "question": "Unapenda sekta ipi zaidi?", "options": "Kilimo\nTEHAMA\nUtalii"})
    page = client.get("/admin/polls").text
    poll_id = max(int(x) for x in re.findall(r"/admin/polls/(\d+)/approve", page))
    client.post(f"/admin/polls/{poll_id}/approve", data={"csrf": csrf})
    client.post(f"/admin/polls/{poll_id}/activate", data={"csrf": csrf})
    assert "Hai" in client.get("/admin/polls").text
    assert client.get(f"/admin/polls/{poll_id}/export.csv").status_code == 200
    assert "Watakaopokea sasa" in client.get("/admin/reminders").text


def test_privacy_page_and_media_guard(client):
    assert "Sera ya faragha" in client.get("/faragha").text
    assert client.get("/media/../../.env").status_code == 404
