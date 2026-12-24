"""The conversation engine: turns a batch of user messages into the bot's replies.

It is transport-agnostic and has no delays of its own — the worker adds the
human timing (blue ticks, typing, pauses) when it delivers the plan.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..ai.base import AIProvider
from ..config import Settings
from ..db import utcnow
from ..db.models import InboundMessage, User
from ..knowledge.index import KnowledgeIndex
from ..whatsapp.types import (
    Button,
    ListRow,
    ListSection,
    OutButtons,
    OutList,
    OutMessage,
    OutText,
)
from . import copy as C
from . import dira_ai, polls, tracker
from .context import Ctx
from .intents import detect, is_no, is_yes, leading_greeting
from .regions import (
    AGE_GROUPS,
    REGIONS,
    ZONES,
    age_group_for,
    match_region,
    match_zone,
    region_name,
    zone_description,
)

CONSENT_VERSION = "2026-12"
SILENT_TYPES = {"reaction", "system", "unsupported", "ephemeral", "order", "unknown", "contacts"}
ONBOARDING_STATES = {"await_zone", "await_region", "await_age"}
SESSION_STATES = {"ai", "tracker", "poll"}


@dataclass
class Plan:
    messages: list[OutMessage] = field(default_factory=list)
    after: list[str] = field(default_factory=list)


@dataclass
class TurnIn:
    kind: str  # text|reply|voice|media|sticker|location|hello
    text: str | None = None
    reply_id: str | None = None


def group_turns(batch: list[InboundMessage]) -> list[TurnIn]:
    """Merge consecutive text messages ("Habari" + "naomba msaada" -> one turn)."""
    turns: list[TurnIn] = []
    for m in batch:
        if m.reply_id:
            turns.append(TurnIn("reply", text=m.text, reply_id=m.reply_id))
        elif m.msg_type == "text":
            if turns and turns[-1].kind == "text":
                turns[-1].text = f"{turns[-1].text} {m.text or ''}".strip()
            else:
                turns.append(TurnIn("text", text=m.text or ""))
        elif m.msg_type == "audio":
            turns.append(TurnIn("voice"))
        elif m.msg_type in ("image", "video", "document"):
            turns.append(TurnIn("media"))
            if m.text:
                turns.append(TurnIn("text", text=m.text))
        elif m.msg_type == "sticker":
            turns.append(TurnIn("sticker"))
        elif m.msg_type == "location":
            turns.append(TurnIn("location"))
        elif m.msg_type == "request_welcome":
            turns.append(TurnIn("hello"))
    return turns


class Engine:
    def __init__(self, settings: Settings, ai: AIProvider, knowledge: KnowledgeIndex, rng: random.Random | None = None) -> None:
        self.settings = settings
        self.ai = ai
        self.knowledge = knowledge
        self.rng = rng or random.Random()

    @staticmethod
    def expects_reply(batch: list[InboundMessage]) -> bool:
        return any(m.msg_type not in SILENT_TYPES for m in batch)

    async def handle(self, session: AsyncSession, user: User, batch: list[InboundMessage]) -> Plan:
        ctx = Ctx(settings=self.settings, session=session, user=user, ai=self.ai, knowledge=self.knowledge, rng=self.rng,
                  now=utcnow(), data=dict(user.state_data or {}))
        try:
            if await self._rate_limited(ctx, batch):
                return Plan(ctx.out, ctx.after)
            self._expire_session(ctx)
            for turn in group_turns(batch):
                await self._turn(ctx, turn)
        finally:
            user.state_data = ctx.data
        return Plan(ctx.out, ctx.after)

    # ----------------------------------------------------------- plumbing

    async def _rate_limited(self, ctx: Ctx, batch: list[InboundMessage]) -> bool:
        since = ctx.now - timedelta(seconds=60)
        recent = (
            await ctx.session.execute(
                select(func.count(InboundMessage.id)).where(InboundMessage.user_id == ctx.user.id, InboundMessage.received_at >= since)
            )
        ).scalar_one()
        if recent <= self.settings.rate_limit_per_minute:
            return False
        notified = ctx.data.get("rl_at")
        if not notified or ctx.now.timestamp() - notified > 60:
            ctx.data["rl_at"] = ctx.now.timestamp()
            ctx.say(OutText(ctx.pick("rate_limited")))
        return True

    def _expire_session(self, ctx: Ctx) -> None:
        last = ctx.user.last_outbound_at
        idle = last is None or ctx.now - last > timedelta(minutes=self.settings.session_idle_minutes)
        ctx.data["_idle_long"] = bool(last and ctx.now - last > timedelta(hours=12))
        if idle and ctx.user.state in SESSION_STATES:
            ctx.set_state("menu")
            ctx.data.pop("more", None)
            ctx.data.pop("poll_id", None)

    # ------------------------------------------------------------- routing

    async def _turn(self, ctx: Ctx, turn: TurnIn) -> None:
        user = ctx.user
        if turn.kind == "reply":
            await self._reply(ctx, turn.reply_id or "", turn.text)
        elif turn.kind == "text":
            await self._text(ctx, turn.text or "")
        elif turn.kind == "hello":
            if user.consent == "pending":
                await self._welcome(ctx, greeting=None, question=None)
        elif turn.kind == "voice":
            ctx.say(OutText(ctx.pick("voice")))
        elif turn.kind == "media":
            ctx.say(OutText(ctx.pick("media")))
        elif turn.kind == "sticker":
            last = ctx.data.get("sticker_at", 0)
            if ctx.now.timestamp() - last > 60:
                ctx.data["sticker_at"] = ctx.now.timestamp()
                ctx.say(OutText(ctx.pick("sticker")))
        elif turn.kind == "location":
            if user.state in ("await_zone", "await_region"):
                ctx.say(self._zones_list(ctx, ctx.pick("location")))
                ctx.set_state("await_zone")
            else:
                ctx.say(OutText(ctx.pick("location")))

    async def _reply(self, ctx: Ctx, reply_id: str, title: str | None) -> None:
        kind, _, value = reply_id.partition(":")
        user = ctx.user
        if kind == "consent":
            if value in ("yes", "now"):
                await self._consent_granted(ctx)
            else:
                await self._consent_declined(ctx)
        elif kind == "zone":
            if value == "back" or value not in ZONES:
                ctx.say(self._zones_list(ctx, ctx.pick("ask_region")))
                ctx.set_state("await_zone")
            else:
                ctx.data["zone"] = value
                ctx.say(self._regions_list(ctx, value))
                ctx.set_state("await_region")
        elif kind == "region" and value in REGIONS:
            await self._region_chosen(ctx, value)
        elif kind == "age" and value in AGE_GROUPS:
            await self._age_chosen(ctx, value)
        elif kind == "menu":
            if user.consent == "pending":
                await self._welcome(ctx, greeting=None, question=None)
            elif value == "ai":
                dira_ai.intro(ctx)
            elif value == "tracker":
                await tracker.show_list(ctx)
            elif value == "poll":
                await polls.show(ctx)
            else:
                ctx.menu()
        elif kind == "sector":
            await tracker.show_sector(ctx, value)
        elif kind == "vote":
            poll_id, _, option = value.partition(":")
            if poll_id.isdigit():
                await polls.vote(ctx, int(poll_id), option)
        elif kind == "poll":  # quick-reply button on the weekly reminder template
            await polls.show(ctx)
        elif kind == "delete":
            if value == "yes":
                ctx.say(OutText(ctx.pick("deleted")))
                ctx.after.append("delete_user")
            else:
                ctx.say(OutText(ctx.pick("delete_cancel")))
                ctx.set_state("menu")
        elif kind == "more":
            await dira_ai.continue_more(ctx)
        else:
            await self._text(ctx, title or "")

    async def _text(self, ctx: Ctx, text: str) -> None:
        user = ctx.user
        intent = detect(text)
        name = intent.name

        if user.state == "confirm_delete":
            if is_yes(text):
                await self._reply(ctx, "delete:yes", None)
                return
            ctx.set_state("menu")
            if is_no(text):
                ctx.say(OutText(ctx.pick("delete_cancel")))
                return

        # Commands work everywhere.
        if name == "command:stop":
            user.reminders_opt_in = False
            ctx.say(OutText(ctx.pick("stop")))
            return
        if name == "command:delete":
            ctx.say(OutButtons(body=ctx.pick("delete_confirm"),
                               buttons=[Button("delete:yes", C.BUTTONS["delete_yes"]), Button("delete:no", C.BUTTONS["delete_no"])]))
            ctx.set_state("confirm_delete")
            return
        if name == "command:help":
            ctx.say(OutText(ctx.pick("help")))
            return

        # Onboarding: consent first.
        if user.consent == "pending":
            await self._onboarding_text(ctx, text, intent.name, intent.detail)
            return
        if name == "command:start":
            if user.consent == "granted":
                user.reminders_opt_in = True
                ctx.say(OutText(ctx.pick("start")))
            else:
                user.consent = "pending"
                await self._welcome(ctx, greeting=None, question=None)
            return

        if user.state in ONBOARDING_STATES:
            if name == "command:menu":  # never trap anyone in onboarding
                ctx.data.pop("pending_question", None)
                ctx.menu()
                return
            if await self._onboarding_answer(ctx, text, name):
                return

        if name == "command:menu":
            ctx.menu()
            return
        if name == "command:more":
            await dira_ai.continue_more(ctx)
            return
        if name == "command:ai":
            dira_ai.intro(ctx)
            return
        if name == "command:tracker":
            await tracker.show_list(ctx)
            return
        if name == "command:poll":
            await polls.show(ctx)
            return

        # State-specific shortcuts: a typed poll option or sector name.
        if user.state == "poll" and ctx.data.get("poll_id"):
            poll = await polls.active_poll(ctx.session)
            if poll and poll.id == ctx.data["poll_id"]:
                option = polls.match_option(poll, text)
                if option:
                    await polls.vote(ctx, poll.id, option)
                    return
        if user.state == "tracker":
            slug = await tracker.match_sector(ctx, text)
            if slug:
                await tracker.show_sector(ctx, slug)
                return

        await self._small_talk_or_question(ctx, text, name, intent.detail)

    async def _small_talk_or_question(self, ctx: Ctx, text: str, name: str, detail: str | None) -> None:
        if name == "greeting":
            hello = ctx.pick(f"hello_reply.{detail}" if f"hello_reply.{detail}" in C.V else "hello_reply.default")
            if ctx.data.get("_idle_long"):
                hello = f"{hello} {ctx.pick('returning', name_comma=ctx.name_comma())}"
            ctx.menu(hello)
        elif name == "thanks":
            ctx.say(OutText(ctx.pick("thanks")))
        elif name == "bye":
            ctx.say(OutText(ctx.pick("bye")))
        elif name == "ack":
            ctx.say(OutText(ctx.pick("ack")))
        elif name == "laugh":
            ctx.say(OutText(ctx.pick("laugh")))
        elif name == "who":
            ctx.say(OutText(ctx.pick("who_am_i")))
        elif name == "politics":
            ctx.say(OutText(ctx.pick("politics")))
        elif name == "emoji":
            ctx.say(OutText(self._emoji_reply(ctx, detail or "")))
        elif name in ("unclear", "empty"):
            ctx.menu(ctx.pick("unclear"))
        else:
            greet = leading_greeting(text)
            prefix = ctx.pick(f"hello_reply.{greet}") if greet and f"hello_reply.{greet}" in C.V else None
            await dira_ai.answer(ctx, text, prefix=prefix)

    @staticmethod
    def _emoji_reply(ctx: Ctx, emoji: str) -> str:
        if any(e in emoji for e in "🙏"):
            return ctx.pick("thanks")
        if any(e in emoji for e in "😂🤣😅😆😁"):
            return ctx.pick("laugh")
        if any(e in emoji for e in "👍👌✅💯🔥"):
            return ctx.pick("ack")
        if any(e in emoji for e in "❤️😍🥰💚💛"):
            return "😊🙏"
        return "🙂"

    # ----------------------------------------------------------- onboarding

    async def _welcome(self, ctx: Ctx, *, greeting: str | None, question: str | None) -> None:
        if greeting and f"hello_reply.{greeting}" in C.V:
            hello = ctx.pick(f"hello_reply.{greeting}")
        else:
            hello = f"{C.daytime_greeting()}{ctx.name_comma()}! 👋"
        ctx.say(OutText(ctx.pick("welcome", hello=hello)))
        body = ctx.pick("consent", privacy=self.settings.privacy_link)
        if question:
            ctx.data["pending_question"] = question
            body = f"{ctx.pick('consent_hold_question')}\n\n{body}"
        ctx.say(self._consent_buttons(body))
        ctx.set_state("await_consent")

    @staticmethod
    def _consent_buttons(body: str) -> OutButtons:
        return OutButtons(body=body, buttons=[Button("consent:yes", C.BUTTONS["consent_yes"]), Button("consent:no", C.BUTTONS["consent_no"])])

    async def _onboarding_text(self, ctx: Ctx, text: str, intent: str, detail: str | None) -> None:
        user = ctx.user
        if user.state != "await_consent":
            question = text if intent == "question" and len(text.split()) >= 3 else None
            await self._welcome(ctx, greeting=detail if intent == "greeting" else leading_greeting(text), question=question)
            return
        if is_yes(text):
            await self._consent_granted(ctx)
        elif is_no(text):
            await self._consent_declined(ctx)
        elif intent == "question" and len(text.split()) >= 3:
            ctx.data["pending_question"] = text
            ctx.say(self._consent_buttons(ctx.pick("consent_hold_question")))
        else:
            ctx.say(self._consent_buttons(ctx.pick("consent_nudge")))

    async def _consent_granted(self, ctx: Ctx) -> None:
        user = ctx.user
        already = user.consent == "granted"
        user.consent, user.consent_version = "granted", CONSENT_VERSION
        user.consent_at = user.consent_at or ctx.now
        user.reminders_opt_in = True
        if already and user.region_code and user.age_group:
            ctx.menu(ctx.pick("consent_thanks"))
            return
        ctx.say(self._zones_list(ctx, f"{ctx.pick('consent_thanks')} {ctx.pick('ask_region')}"))
        ctx.set_state("await_zone")

    async def _consent_declined(self, ctx: Ctx) -> None:
        user = ctx.user
        user.consent, user.reminders_opt_in = "declined", False
        ctx.say(OutText(ctx.pick("consent_declined")))
        question = ctx.data.pop("pending_question", None)
        ctx.set_state("menu")
        if question:
            await dira_ai.answer(ctx, question, quote=False)
        else:
            ctx.menu()

    async def _onboarding_answer(self, ctx: Ctx, text: str, intent: str) -> bool:
        """Handle typed answers during region/age questions. False = not an answer."""
        user = ctx.user
        if user.state in ("await_zone", "await_region"):
            code = match_region(text)
            if code:
                await self._region_chosen(ctx, code)
                return True
            zone = match_zone(text)
            if zone:
                ctx.data["zone"] = zone
                ctx.say(self._regions_list(ctx, zone))
                ctx.set_state("await_region")
                return True
        if user.state == "await_age":
            group = age_group_for(text)
            if group:
                await self._age_chosen(ctx, group)
                return True
        if intent == "question" and len(text.split()) >= 3:
            ctx.data["pending_question"] = text
            hold = ctx.pick("consent_hold_question").split("!")[0] + "! 😊"
        else:
            hold = None
        if user.state == "await_age":
            body = ctx.pick("age_unknown") if not hold else f"{hold} Kwanza, una umri gani?"
            ctx.say(self._ages_list(body))
        else:
            body = ctx.pick("region_unknown") if not hold else f"{hold} Kwanza, uko mkoa gani?"
            ctx.say(self._zones_list(ctx, body))
            ctx.set_state("await_zone")
        return True

    async def _region_chosen(self, ctx: Ctx, code: str) -> None:
        ctx.user.region_code = code
        ctx.data.pop("zone", None)
        if ctx.user.age_group:
            await self._finish_onboarding(ctx)
            return
        ctx.say(self._ages_list(ctx.pick("ask_age", region=region_name(code) or code)))
        ctx.set_state("await_age")

    async def _age_chosen(self, ctx: Ctx, code: str) -> None:
        ctx.user.age_group = code
        await self._finish_onboarding(ctx)

    async def _finish_onboarding(self, ctx: Ctx) -> None:
        done = ctx.pick("onboarded", name_comma=ctx.name_comma())
        question = ctx.data.pop("pending_question", None)
        ctx.set_state("menu")
        if question:
            ctx.say(OutText(f"{done} Sasa, kuhusu swali lako 👇"))
            await dira_ai.answer(ctx, question, quote=False)
        else:
            ctx.menu(done)

    # ------------------------------------------------------------- lists

    @staticmethod
    def _zones_list(ctx: Ctx, body: str) -> OutList:
        rows = [ListRow(id=f"zone:{z.code}", title=z.name, description=zone_description(z)) for z in ZONES.values()]
        return OutList(body=body, button="Chagua kanda", sections=[ListSection(rows=rows)])

    @staticmethod
    def _regions_list(ctx: Ctx, zone_code: str) -> OutList:
        zone = ZONES[zone_code]
        rows = [ListRow(id=f"region:{c}", title=REGIONS[c].name) for c in zone.regions]
        rows.append(ListRow(id="zone:back", title="⬅️ Kanda nyingine"))
        return OutList(body=ctx.pick("ask_region_in_zone"), button="Chagua mkoa", sections=[ListSection(rows=rows, title=zone.name)])

    @staticmethod
    def _ages_list(body: str) -> OutList:
        rows = [ListRow(id=f"age:{code}", title=label) for code, label in AGE_GROUPS.items()]
        return OutList(body=body, button="Chagua umri", sections=[ListSection(rows=rows)])
