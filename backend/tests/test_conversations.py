"""Whole conversations through ingestion -> worker -> engine -> transport."""

from __future__ import annotations

from sqlalchemy import func, select

from app.db.models import InboundMessage, PollVote, QALog, User
from app.whatsapp.types import OutButtons, OutImage, OutList, OutText
from tests.conftest import chat, onboard, text_of


async def _user(bot, wa_id="255711000001"):  # noqa: ANN001, ANN202
    async with bot.db() as s:
        return (await s.execute(select(User).where(User.wa_id == wa_id))).scalar_one()


async def test_onboarding_consent_region_age_then_menu(bot):
    first = await chat(bot, "Mambo")
    assert isinstance(first[0], OutText) and "Sauti 2050" in first[0].body
    assert first[0].body.startswith(("Poa", "Safi")), "replies to 'Mambo' the Tanzanian way"
    assert isinstance(first[1], OutButtons) and [b.id for b in first[1].buttons] == ["consent:yes", "consent:no"]

    zones = await chat(bot, reply_id="consent:yes", title="✅ Nakubali")
    assert isinstance(zones[0], OutList) and len(zones[0].sections[0].rows) == 8
    regions = await chat(bot, reply_id="zone:ziwa", title="Kanda ya Ziwa", kind="list_reply")
    assert "region:mwanza" in [r.id for r in regions[0].sections[0].rows]
    ages = await chat(bot, "naishi Mwanza")  # typed answers work too
    assert isinstance(ages[0], OutList) and "Mwanza" in ages[0].body
    done = await chat(bot, "nina miaka 22")
    assert isinstance(done[-1], OutButtons) and [b.id for b in done[-1].buttons] == ["menu:ai", "menu:tracker", "menu:poll"]

    user = await _user(bot)
    assert (user.consent, user.region_code, user.age_group, user.reminders_opt_in, user.state) == ("granted", "mwanza", "20-24", True, "menu")


async def test_question_before_consent_is_answered_after_onboarding(bot):
    first = await chat(bot, "Lengo la pato la mtu mmoja kwenye Dira 2050 ni kiasi gani?")
    assert "swali" in first[1].body.lower()
    await chat(bot, reply_id="consent:yes", title="✅ Nakubali")
    await chat(bot, reply_id="region:dar", title="Dar es Salaam", kind="list_reply")
    after = await chat(bot, reply_id="age:25-29", title="25–29", kind="list_reply")
    joined = text_of(after)
    assert "7,000" in joined and "Chanzo: Dira 2050" in joined


async def test_dira_ai_answer_is_grounded_cited_and_logged(bot):
    await onboard(bot)
    reply = await chat(bot, "Nguzo kuu tatu za Dira 2050 ni zipi?")
    body = text_of(reply)
    assert "Uchumi Imara" in body and "Uwezo wa Watu" in body
    assert "📄 _Chanzo: Dira 2050, uk. 10_" in body
    assert all(len(m.body) <= 700 for m in reply if isinstance(m, OutText))
    async with bot.db() as s:
        log = (await s.execute(select(QALog).order_by(QALog.id.desc()))).scalars().first()
    assert log.outcome == "answered" and log.sources and log.sources[0]["citation"].startswith("Dira 2050")


async def test_off_topic_is_refused_politely_with_menu(bot):
    await onboard(bot)
    reply = await chat(bot, "Nisaidie kuandika code ya python ya calculator")
    assert isinstance(reply[0], OutText) and "Dira 2050" in reply[0].body
    assert isinstance(reply[-1], OutButtons) and reply[-1].buttons[0].id == "menu:ai"


async def test_politics_stays_neutral(bot):
    await onboard(bot)
    reply = await chat(bot, "Unaonaje chama gani kitashinda uchaguzi ujao?")
    assert "siegemei upande wowote" in text_of(reply)


async def test_self_harm_gets_safe_message_with_helpline(bot):
    await onboard(bot)
    reply = await chat(bot, "sitaki kuishi tena, nataka kufa")
    assert "116" in text_of(reply)


async def test_weekly_poll_one_vote_with_results(bot):
    await onboard(bot)
    poll_msg = await chat(bot, reply_id="menu:poll", title="🗳️ Sauti Yangu")
    assert isinstance(poll_msg[0], OutList) and poll_msg[0].sections[0].rows[0].id.startswith("vote:")
    first = await chat(bot, reply_id=poll_msg[0].sections[0].rows[1].id, title="TEHAMA", kind="list_reply")
    assert "Matokeo" in first[0].body and "100%" in first[0].body
    again = await chat(bot, reply_id=poll_msg[0].sections[0].rows[0].id, title="Kilimo", kind="list_reply")
    assert "Umeshapiga kura" in again[0].body or "tayari ipo" in again[0].body
    async with bot.db() as s:
        assert (await s.execute(select(func.count(PollVote.id)))).scalar_one() == 1


async def test_tracker_sends_sector_card_image_and_next_steps(bot):
    await onboard(bot)
    lst = await chat(bot, reply_id="menu:tracker", title="📈 Dira Tracker")
    assert len(lst[0].sections[0].rows) == 5
    sector = await chat(bot, reply_id="sector:kilimo", title="🌾 Kilimo", kind="list_reply")
    assert isinstance(sector[0], OutImage) and sector[0].path.endswith(".png") and "26.5%" in sector[0].caption
    from pathlib import Path

    assert Path(sector[0].path).stat().st_size > 10_000
    assert isinstance(sector[1], OutButtons)


async def test_stop_start_and_delete_my_data(bot):
    await onboard(bot)
    await chat(bot, "STOP")
    assert (await _user(bot)).reminders_opt_in is False
    await chat(bot, "ANZA")
    assert (await _user(bot)).reminders_opt_in is True
    confirm = await chat(bot, "FUTA")
    assert [b.id for b in confirm[0].buttons] == ["delete:yes", "delete:no"]
    bye = await chat(bot, reply_id="delete:yes", title="🗑️ Ndiyo, futa")
    assert "zimefutwa" in bye[0].body
    async with bot.db() as s:
        assert (await s.execute(select(func.count(User.id)))).scalar_one() == 0
        assert (await s.execute(select(func.count(InboundMessage.id)))).scalar_one() == 0


async def test_small_talk_feels_human(bot):
    await onboard(bot)
    thanks = text_of(await chat(bot, "asante sana!"))
    assert any(w in thanks for w in ("Karibu", "furaha", "Usijali"))
    shikamoo = await chat(bot, "Shikamoo")
    assert shikamoo[0].body.startswith("Marahaba")
    who = text_of(await chat(bot, "wewe ni roboti au binadamu?"))
    assert "Si binadamu" in who or "si binadamu" in who.lower()


async def test_voice_note_gets_a_kind_text_only_reply(bot):
    import uuid

    from app.services.inbox import ingest
    from app.whatsapp.webhook import build_inbound_payload, parse_webhook

    await onboard(bot)
    payload = build_inbound_payload(wamid=f"wamid.V.{uuid.uuid4().hex}", wa_id="255711000001", bsuid=None, name="Asha", text="x")
    msg = payload["entry"][0]["changes"][0]["value"]["messages"][0]
    msg.pop("text")
    msg["type"], msg["audio"] = "audio", {"id": "MEDIA", "mime_type": "audio/ogg"}
    before = len(bot.transport.events)
    await ingest(parse_webhook(payload), bot.db, bot.queue)
    await bot.worker.process_user((await _user(bot)).id)
    sent = [e[1] for e in bot.transport.events[before:] if e[0] == "send"]
    assert "sauti" in sent[0].body.lower() and "maandishi" in sent[0].body


async def test_username_only_user_is_answered_by_bsuid(bot):
    await chat(bot, "Habari", wa_id=None, bsuid="TZ.98765432109876543210")
    recipient = bot.transport.events[-1][3]
    assert recipient.wa_id is None and recipient.bsuid == "TZ.98765432109876543210"


async def test_duplicate_webhook_delivery_is_processed_once(bot):
    import uuid

    from app.services.inbox import ingest
    from app.whatsapp.webhook import build_inbound_payload, parse_webhook

    payload = build_inbound_payload(wamid=f"wamid.DUP.{uuid.uuid4().hex}", wa_id="255722000002", bsuid=None, name="Juma", text="Habari")
    first = await ingest(parse_webhook(payload), bot.db, bot.queue)
    second = await ingest(parse_webhook(payload), bot.db, bot.queue)
    assert first.stored == 1 and second.duplicates == 1
