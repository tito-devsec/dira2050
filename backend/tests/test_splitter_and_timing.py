"""Human feel: two-message splitting, reading/typing delays, and delivery order."""

from __future__ import annotations

import random

from app.bot.humanize import Humanizer
from app.bot.splitter import split_message
from app.whatsapp.types import Button, OutButtons, OutText

LONG = (
    "Dira 2050 inalenga Tanzania iwe nchi ya kipato cha kati ngazi ya juu ifikapo 2050, yenye uchumi wa viwanda wa "
    "dola za Marekani *trilioni moja* na wastani wa pato la mtu mmoja wa dola 7,000 kwa mwaka. Hii ni karibu mara sita "
    "ya pato la mwaka 2023, ambalo lilikuwa dola 1,277 (uk. 7).\n\nKwa vijana, lengo kubwa ni ajira zenye staha: angalau "
    "asilimia 50 ya Watanzania wawe na ajira rasmi. Sekta kama kilimo, utalii, viwanda, uchumi wa buluu na michezo na "
    "ubunifu zimepewa kipaumbele kwa sababu zina uwezo mkubwa wa kuzalisha ajira nyingi. Dkt. Samia alizindua Dira hii "
    "tarehe 17 Julai 2025 jijini Dodoma, na utekelezaji wake unafanyika kupitia mipango ya miaka mitano."
)


def test_short_reply_stays_one_message():
    assert split_message("Karibu sana! 😊", 520).parts == ["Karibu sana! 😊"]


def test_long_reply_becomes_two_balanced_messages_at_the_paragraph():
    split = split_message(LONG, 520, last_extra=40)
    assert len(split.parts) == 2
    assert split.overflow is None
    assert all(len(p) <= 520 for p in split.parts)
    assert split.parts[0].endswith("(uk. 7).")
    assert split.parts[1].startswith("Kwa vijana")


def test_never_splits_inside_bold_or_after_abbreviation():
    text = ("Neno " * 60) + "Mhe. *Dkt. Samia Suluhu Hassan* alizindua Dira 2050. " + ("Neno " * 60)
    for part in split_message(text, 300).parts:
        assert part.count("*") % 2 == 0, part
        assert not part.endswith("Mhe.")


def test_overflow_is_returned_for_zaidi():
    split = split_message("Sentensi ndefu kuhusu Dira 2050 na malengo yake. " * 40, 400)
    assert len(split.parts) == 2
    assert all(len(p) <= 400 for p in split.parts)
    assert split.overflow and len(split.overflow) > 100


def test_typing_time_scales_with_length_and_is_capped():
    h = Humanizer(rng=random.Random(1))
    short = h.typing_time(OutText("Poa! 😄"))
    medium = h.typing_time(OutText("x" * 150))
    long = h.typing_time(OutText("x" * 1200))
    assert 1.0 <= short < medium < long <= 6.5
    menu = h.typing_time(OutButtons("Chagua 👇", [Button("a", "A")]))
    assert 1.0 <= menu <= 4.0


def test_reading_delay_ranges_and_speed_zero_disables():
    h = Humanizer(rng=random.Random(2))
    assert 0.7 <= h.reading_delay(["Habari"]) <= 2.8
    assert 0.35 <= h.reading_delay([None], interactive=True) <= 0.9
    off = Humanizer(speed=0)
    assert off.reading_delay(["x" * 300]) == 0 and off.typing_time(OutText("x" * 300)) == 0


async def test_delivery_order_ticks_typing_and_second_part(bot, monkeypatch):
    """Blue ticks + typing first, the answer quoted, a fresh typing before part 2."""
    from tests.conftest import chat, onboard

    await onboard(bot)
    sleeps: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    bot.worker.humanizer = Humanizer(enabled=True, speed=1.0, rng=random.Random(5), sleep=fake_sleep, clock=lambda: 0.0)
    bot.settings.max_part_chars = 260  # force a two-part answer
    start = len(bot.transport.events)
    messages = await chat(bot, "Dira 2050 inasema nini kuhusu ajira, kilimo na nishati kwa vijana?")
    events = bot.transport.events[start:]

    assert events[0][0] == "read" and events[0][2] is True, "blue ticks + typing must come first"
    sends = [i for i, e in enumerate(events) if e[0] == "send"]
    assert len(sends) == 2, f"expected a two-part answer, got {messages}"
    assert events[sends[0]][2] is not None, "first part quotes the user's question"
    assert events[sends[1]][2] is None
    between = events[sends[0] + 1 : sends[1]]
    assert ("read" in [e[0] for e in between]) and all(e[2] for e in between if e[0] == "read"), "typing again before part 2"
    assert "Chanzo" in messages[-1].body and "Chanzo" not in messages[0].body
    assert sleeps and sleeps[0] >= 0.7, "a natural reading pause happens before the blue ticks"
