"""Admin dashboard: live figures, search, versioned assets, and Flaticon icons instead of emojis."""

from __future__ import annotations

import re
import time
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.admin import insights
from app.main import create_app
from tests.conftest import make_settings
from tests.test_api import _login

ADMIN = Path(__file__).resolve().parents[1] / "app" / "admin"
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B50\u2B55\uFE0F]")
SPRITE_IDS = set(re.findall(r'<symbol[^>]* id="([\w-]+)"', (ADMIN / "static" / "icons.svg").read_text(encoding="utf-8")))
LEO_ROW = re.compile(r'<tr><td>Leo</td><td class="num">([\d,]+)</td><td class="num">([\d,]+)</td></tr>')


@pytest.fixture
def client(tmp_path):  # noqa: ANN001, ANN201
    with TestClient(create_app(make_settings(tmp_path))) as c:
        yield c


def _icons_used(html: str) -> set[str]:
    return set(re.findall(r'icons\.svg\?v=[0-9a-f]+#([\w-]+)"', html))


def test_dashboard_reflects_simulator_conversation(client):
    csrf = _login(client)
    key, question = "255744000111", "Dira 2050 inasema nini kuhusu ajira kwa vijana?"
    for payload in ({"text": "Habari"}, {"reply_id": "consent:yes", "reply_title": "Nakubali"},
                    {"reply_id": "region:dodoma", "reply_title": "Dodoma", "reply_kind": "list_reply"},
                    {"reply_id": "age:20-24", "reply_title": "20–24", "reply_kind": "list_reply"},
                    {"text": question}):
        r = client.post("/admin/simulator/api/send", json={"user_key": key, "name": "Asha Juma", **payload}, headers={"X-CSRF-Token": csrf})
        assert r.status_code == 200
    deadline = time.time() + 25
    while time.time() < deadline and question not in client.get("/admin/answers").text:
        time.sleep(0.25)
    assert question in client.get("/admin/answers").text, "the bot logged the question"

    html = client.get("/admin").text
    assert "Utendaji wa Dira AI" in html and "Hali ya majibu" in html and "Hali ya mfumo" in html
    assert "bado hakuna watumiaji halisi" in html, "with no real users yet, simulator traffic is shown and labelled"
    assert "Asha (Dodoma)" in html and "Asha Juma" not in html, "the feed shows a first name and region only"
    messages, questions = (int(x.replace(",", "")) for x in LEO_ROW.search(html).groups())
    assert messages >= 5 and questions >= 1
    assert "Dodoma" in html  # users by region

    real_only = client.get("/admin", params={"majaribio": "0"}).text
    assert LEO_ROW.search(real_only).groups() == ("0", "0"), "test traffic is excluded on request"
    month = client.get("/admin", params={"siku": "30"})
    assert month.status_code == 200 and "Siku 30" in month.text
    assert client.get("/admin", params={"siku": "abc"}).status_code == 200

    # Every icon any page asks for exists in the Flaticon sprite.
    used: set[str] = set()
    for path in ("/admin", "/admin/answers", "/admin/documents", "/admin/curated", "/admin/polls", "/admin/polls/1",
                 "/admin/tracker", "/admin/reminders", "/admin/audit", "/admin/simulator", "/admin/search?q=Dira"):
        page = client.get(path)
        assert page.status_code == 200, path
        used |= _icons_used(page.text)
    used |= _icons_used(client.get("/admin/login").text)
    assert used and used <= SPRITE_IDS, used - SPRITE_IDS


def test_search_highlights_and_escapes(client):
    _login(client)
    r = client.get("/admin/search", params={"q": "Dira"})
    assert r.status_code == 200 and "<mark>Dira</mark>" in r.text
    assert client.get("/admin/search", params={"q": "100%_x"}).status_code == 200  # LIKE wildcards are literal
    xss = client.get("/admin/search", params={"q": "<script>alert(1)</script>"}).text
    assert "<script>alert(1)</script>" not in xss and "&lt;script&gt;" in xss
    assert "Hakuna kilichopatikana" in client.get("/admin/search", params={"q": "zzqqxx"}).text


def test_static_assets_are_versioned_and_cached(client):
    html = client.get("/admin/login").text
    css = re.search(r'href="(/admin/static/admin\.css\?v=[0-9a-f]{10})"', html).group(1)
    r = client.get(css)
    assert r.status_code == 200 and r.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert client.get("/admin/static/admin.css").headers["cache-control"] == "no-cache"
    assert client.get("/admin/login").headers["cache-control"] == "no-store"
    sprite = client.get("/admin/static/icons.svg")
    assert sprite.status_code == 200 and "Flaticon" in sprite.text and len(SPRITE_IDS) >= 80


def test_admin_ui_has_no_emoji(client):
    files = [*sorted((ADMIN / "templates").glob("*.html")), *(ADMIN / "static" / n for n in ("admin.js", "simulator.js", "admin.css", "simulator.css"))]
    offenders = [f"{f.name}:{i}" for f in files for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1) if EMOJI.search(line)]
    assert not offenders
    assert not EMOJI.search(client.get("/admin/login").text)
    js = (ADMIN / "static" / "simulator.js").read_text(encoding="utf-8") + (ADMIN / "static" / "admin.js").read_text(encoding="utf-8")
    assert {"check", "ticks", "menu", "vote", "eye", "eye-off"} <= SPRITE_IDS
    assert "ic('ticks')" in js and "'eye-off'" in js


def test_insight_helpers():
    assert insights.delta(12, 10) == {"kind": "good", "dir": "up", "text": "20%"}
    assert insights.delta(8, 10)["kind"] == "bad"
    assert insights.delta(8, 10, up_is_good=False)["kind"] == "good", "a faster reply time is good news"
    assert insights.delta(5, 0)["kind"] == "new" and insights.delta(0, 0)["kind"] == "flat"
    assert insights.delta(None, 3) is None

    now = insights.local_now()
    assert insights.time_ago(now - timedelta(seconds=20), now) == "sasa hivi"
    assert insights.time_ago(now - timedelta(minutes=1, seconds=5), now) == "dakika moja iliyopita"
    assert insights.time_ago(now - timedelta(hours=3), now) == "saa 3 zilizopita"
    assert insights.time_ago(now - timedelta(days=1, hours=2), now) == "jana"

    assert insights.nice_ticks(0) == (1, [0, 1])
    assert insights.nice_ticks(37) == (40, [0, 10, 20, 30, 40])
    week, month = insights.make_window(7, now), insights.make_window(30, now)
    assert len(week.buckets) == 7 and week.buckets[-1][2] == "Leo"
    assert len(month.buckets) == 6 and month.buckets[-1][1] > now
    assert insights.initials("asha juma") == "AJ" and insights.initials(None) == "M"
