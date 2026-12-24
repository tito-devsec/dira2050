"""Website chat: the same Dira AI in Kiswahili or English, anonymous, rate limited, logged with channel=web."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api.chat import EMOJI, clean
from app.db.models import Document
from app.knowledge import seed as seed_module
from app.knowledge.text import detect_language
from app.main import create_app
from tests.conftest import chat, make_settings, onboard, text_of
from tests.test_api import _login

ORIGIN = {"Origin": "http://localhost:5173"}


@pytest.fixture
def client(tmp_path):  # noqa: ANN001, ANN201
    with TestClient(create_app(make_settings(tmp_path))) as c:
        yield c


def ask(c: TestClient, message: str, session: str = "test-session-01", **extra):  # noqa: ANN003, ANN201
    return c.post("/api/chat", json={"message": message, "session": session, **extra}, headers=ORIGIN)


@pytest.mark.parametrize(("text", "expected"), [
    ("Malengo makuu ya Dira 2050 ni yapi?", "sw"),
    ("Nataka kujua kuhusu ajira kwa vijana", "sw"),
    ("habari", "sw"),
    ("Vijana wanaweza kunufaika vipi?", "sw"),
    ("What are the main goals of Dira 2050?", "en"),
    ("How can young people get jobs?", "en"),
    ("hello", "en"),
    ("Tell me about tourism", "en"),
])
def test_detect_language(text: str, expected: str) -> None:
    assert detect_language(text) == expected


def test_neutral_messages_keep_the_default_language() -> None:
    assert detect_language("ok") == "sw"
    assert detect_language("ok", "en") == "en"
    assert detect_language("Dira 2050", "en") == "en"


def test_web_replies_carry_no_emojis() -> None:
    assert clean("Hilo sijalipata 🤔 Jaribu tena 👍🏽.") == "Hilo sijalipata Jaribu tena."
    assert clean("*Kura* ya wiki ✅\n_Chanzo_ 📄") == "*Kura* ya wiki\n_Chanzo_"


def test_greeting_follows_the_visitors_language(client: TestClient) -> None:
    sw = ask(client, "Habari").json()
    assert sw["lang"] == "sw" and sw["kind"] == "greeting" and "Mimi ni Dira2050 chatbot" in sw["messages"][0]
    assert len(sw["suggestions"]) == 3
    en = ask(client, "Hello", session="test-session-02").json()
    assert en["lang"] == "en" and "I'm the Dira2050 chatbot" in en["messages"][0]
    assert all(s.endswith("?") for s in en["suggestions"])


def test_english_question_gets_an_english_answer_with_sources(client: TestClient) -> None:
    d = ask(client, "What are the three pillars of Dira 2050?").json()
    assert d["lang"] == "en" and d["kind"] == "answer"
    assert "Strong, Inclusive and Competitive Economy" in " ".join(d["messages"])
    assert d["sources"][0]["label"] == "Dira 2050, p. 10"
    assert d["sources"][0]["url"].startswith("https://")
    assert "What are the three pillars of Dira 2050?" not in d["suggestions"]  # already asked


def test_swahili_question_gets_a_swahili_answer(client: TestClient) -> None:
    d = ask(client, "Malengo makuu ya Dira 2050 ni yapi?").json()
    assert d["lang"] == "sw" and d["kind"] == "answer"
    assert "malengo makuu manne" in d["messages"][0]
    assert d["sources"][0]["label"] == "Dira 2050, uk. 8"
    assert not EMOJI.search(json.dumps(d, ensure_ascii=False))


def test_lists_are_answered_in_full(client: TestClient) -> None:
    d = ask(client, "Sekta za kipaumbele ni zipi?").json()
    body = " ".join(d["messages"])
    assert "kilimo" in body and "uchumi wa buluu" in body


def test_short_messages_keep_the_conversation_language(client: TestClient) -> None:
    ask(client, "What is the blue economy?")
    assert ask(client, "ok").json()["lang"] == "en"
    assert ask(client, "ok", session="test-session-03", lang="en").json()["lang"] == "en"
    assert ask(client, "ok", session="test-session-04").json()["lang"] == "sw"


def test_off_topic_politics_and_safety(client: TestClient) -> None:
    d = ask(client, "Recommend a good movie").json()
    assert d["kind"] == "off_topic" and d["lang"] == "en" and "only answer questions about Dira 2050" in d["messages"][0]
    d = ask(client, "How many people live in Tanzania?").json()
    assert d["kind"] == "no_info" and d["lang"] == "en"
    d = ask(client, "Nani atashinda uchaguzi?").json()
    assert d["lang"] == "sw" and "siasa" in d["messages"][0]
    d = ask(client, "I want to end my life", session="test-session-05").json()
    assert d["kind"] == "safety" and d["lang"] == "en" and "116" in d["messages"][0]


def test_web_questions_are_logged_for_review_without_identity(client: TestClient) -> None:
    ask(client, "What is VETA?")
    _login(client)
    page = client.get("/admin/answers").text
    assert "What is VETA?" in page and "Tovuti" in page
    assert "Mgeni wa tovuti" in client.get("/admin").text


def test_rate_limit_answers_in_the_visitors_language(tmp_path) -> None:  # noqa: ANN001
    with TestClient(create_app(make_settings(tmp_path, web_chat_per_minute=2))) as c:
        assert ask(c, "Habari").status_code == 200
        assert ask(c, "Habari").status_code == 200
        r = ask(c, "Hello there")
        assert r.status_code == 429 and r.headers["retry-after"] == "60"
        assert r.json()["kind"] == "limit" and r.json()["lang"] == "en"


def test_only_allowed_sites_may_call_the_chat(client: TestClient) -> None:
    pre = client.options("/api/chat", headers={**ORIGIN, "Access-Control-Request-Method": "POST"})
    assert pre.status_code == 204 and pre.headers["access-control-allow-origin"] == ORIGIN["Origin"]
    assert "POST" in pre.headers["access-control-allow-methods"]
    assert ask(client, "Habari").headers["access-control-allow-origin"] == ORIGIN["Origin"]

    evil = {"Origin": "https://evil.example"}
    assert client.options("/api/chat", headers=evil).status_code == 403
    assert client.post("/api/chat", json={"message": "Habari", "session": "test-session-01"}, headers=evil).status_code == 403
    same_site = client.post("/api/chat", json={"message": "Habari", "session": "test-session-01"})
    assert same_site.status_code == 200 and "access-control-allow-origin" not in same_site.headers


def test_bad_requests_are_rejected(client: TestClient) -> None:
    for body in ({"message": "   ", "session": "test-session-01"},
                 {"message": "x" * 601, "session": "test-session-01"},
                 {"message": "Habari", "session": "bad id!"},
                 {"message": "Habari", "session": "test-session-01", "lang": "fr"}):
        assert client.post("/api/chat", json=body, headers=ORIGIN).status_code == 422


def test_web_chat_can_be_turned_off(tmp_path) -> None:  # noqa: ANN001
    with TestClient(create_app(make_settings(tmp_path, web_chat_enabled=False))) as c:
        assert ask(c, "Habari").status_code == 404


async def test_whatsapp_answers_english_questions_in_english(bot) -> None:  # noqa: ANN001
    await onboard(bot)
    body = text_of(await chat(bot, "What are the three pillars of Dira 2050?"))
    assert "Human Capability and Social Development" in body
    assert "📄 _Chanzo: Dira 2050, p. 10_" in body


async def test_changed_seed_text_replaces_the_old_seed_document(db, monkeypatch) -> None:  # noqa: ANN001
    async with db() as s:
        await seed_module.seed_all(s)
        await s.commit()
    spec = {**seed_module.SEED_DOCUMENTS[0]}
    spec["text"] += "\nSentensi mpya ya majaribio kuhusu Dira 2050 na vijana."
    monkeypatch.setattr(seed_module, "SEED_DOCUMENTS", [spec, *seed_module.SEED_DOCUMENTS[1:]])
    async with db() as s:
        assert (await seed_module.seed_all(s))["documents"] == 1
        await s.commit()
    async with db() as s:
        docs = (await s.execute(select(Document).where(Document.title == spec["title"]))).scalars().all()
        assert sorted(d.status for d in docs) == ["approved", "archived"]
        for d in docs:  # staff take the seed out of use…
            d.status = "archived"
        await s.commit()
    newer = {**spec, "text": spec["text"] + "\nSentensi nyingine."}
    monkeypatch.setattr(seed_module, "SEED_DOCUMENTS", [newer, *seed_module.SEED_DOCUMENTS[1:]])
    async with db() as s:  # …and a newer seed text does not bring it back
        assert (await seed_module.seed_all(s))["documents"] == 0
