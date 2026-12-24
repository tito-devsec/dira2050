"""Public web chat for the landing page: the same Dira AI as WhatsApp, in Kiswahili or English.

POST /api/chat  {"message": "...", "session": "<random id kept by the browser>", "lang": "sw" | "en" | null}
-> {"lang": "sw", "kind": "answer", "messages": ["…", "…"], "sources": [{"label": "Dira 2050, uk. 9", "url": "…"}],
    "follow_up": "…?", "suggestions": ["…", "…"]}

Visitors stay anonymous: no name or phone number, and the session id and IP address live only in memory (the IP
for rate limiting). Questions and answers are logged for staff review with qa_logs.channel = "web".
The reply follows the language the visitor writes in; short messages such as "ok" keep the conversation's language.
"""

from __future__ import annotations

import logging
import re
import time
from collections import OrderedDict, deque
from dataclasses import asdict, dataclass, field
from datetime import date

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field, field_validator

from ..ai.base import AIError, AnswerRequest, Turn
from ..bot import intents
from ..bot.copy import local_now
from ..bot.dira_ai import citation_groups, search_language, to_source_passages
from ..bot.splitter import split_message
from ..db.models import CuratedAnswer, QALog
from ..knowledge.text import detect_language, normalize

log = logging.getLogger("sauti.web_chat")
router = APIRouter(tags=["web chat"])

EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D\u20E3]")

COPY: dict[str, dict[str, str]] = {
    "greeting": {
        "sw": "Habari! Mimi ni Dira2050 chatbot. Ungependa kujua nini kuhusu Dira ya Taifa ya Maendeleo 2050?",
        "en": "Hello! I'm the Dira2050 chatbot. What would you like to know about Tanzania's Development Vision 2050?",
    },
    "thanks": {
        "sw": "Karibu sana! Uliza swali lingine wakati wowote.",
        "en": "You're welcome! Ask me anything else about Dira 2050 at any time.",
    },
    "bye": {
        "sw": "Kwaheri! Karibu tena wakati wowote ukitaka kujua zaidi kuhusu Dira 2050.",
        "en": "Goodbye! Come back any time you want to know more about Dira 2050.",
    },
    "who": {
        "sw": ("Mimi ni Dira2050 chatbot, msaidizi wa kidijitali wa Sauti 2050. Ninajibu maswali kuhusu Dira ya Taifa ya "
               "Maendeleo 2050 na fursa za vijana, kwa kutumia nyaraka rasmi. Mimi si binadamu na ninaweza kukosea, kwa hiyo "
               "hakiki taarifa muhimu kwenye chanzo."),
        "en": ("I'm the Dira2050 chatbot, the digital assistant of Sauti 2050. I answer questions about Tanzania's Development "
               "Vision 2050 and opportunities for young people, using official documents. I'm not a human and I can make "
               "mistakes, so check important facts in the source."),
    },
    "politics": {
        "sw": "Siwezi kuzungumzia siasa, vyama au uchaguzi. Lakini naweza kukueleza Dira 2050 inasema nini kuhusu mada yoyote.",
        "en": "I can't discuss politics, parties or elections. But I can tell you what Dira 2050 says about any topic.",
    },
    "help": {
        "sw": ("Niulize chochote kuhusu Dira 2050: malengo yake, nguzo kuu tatu, sekta za kipaumbele, ajira na fursa kwa "
               "vijana, au jinsi itakavyotekelezwa."),
        "en": ("Ask me anything about Dira 2050: its goals, the three main pillars, the priority sectors, jobs and "
               "opportunities for young people, or how it will be carried out."),
    },
    "nudge": {
        "sw": "Sawa! Ungependa kujua nini kuhusu Dira 2050?",
        "en": "Okay! What would you like to know about Dira 2050?",
    },
    "whatsapp_only": {
        "sw": ("Kura ya wiki na Dira Tracker zinapatikana kwenye WhatsApp ya Sauti 2050. Hapa naweza kujibu maswali yako "
               "kuhusu Dira 2050."),
        "en": "The weekly poll and Dira Tracker are on Sauti 2050's WhatsApp. Here I can answer your questions about Dira 2050.",
    },
    "privacy": {
        "sw": ("Kwenye tovuti hii huhitaji jina wala namba ya simu. Maswali yako huhifadhiwa bila kukutambulisha, ili timu "
               "ya Sauti 2050 iboreshe majibu."),
        "en": ("On this website you don't need a name or a phone number. Your questions are stored without identifying "
               "you, so that the Sauti 2050 team can improve the answers."),
    },
    "self_harm": {
        "sw": ("Pole sana kwa unachopitia. Hauko peke yako.\n\nTafadhali ongea na mtu unayemwamini sasa hivi: rafiki, mzazi, "
               "mwalimu au mhudumu wa afya. Kama uko chini ya miaka 18, piga *116* (Huduma ya Simu kwa Mtoto, bure, saa 24)."
               "\n\nKama uko hatarini sasa hivi, nenda kituo cha afya kilicho karibu nawe."),
        "en": ("I'm so sorry you're going through this. You are not alone.\n\nPlease talk to someone you trust right now: a "
               "friend, a parent, a teacher or a health worker. If you are under 18, call *116* (the free 24-hour Child "
               "Helpline).\n\nIf you are in danger right now, go to the nearest health facility."),
    },
    "abuse": {
        "sw": "Naelewa huenda umechukizwa na jambo. Niko hapa kukusaidia kuhusu Dira 2050, tuendelee kwa heshima?",
        "en": "I understand something may have upset you. I'm here to help with Dira 2050, so let's keep it respectful.",
    },
    "flagged": {
        "sw": "Samahani, siwezi kusaidia na hilo. Niulize kuhusu Dira 2050 au fursa za vijana.",
        "en": "Sorry, I can't help with that. Ask me about Dira 2050 or opportunities for young people.",
    },
    "error": {
        "sw": "Samahani, kuna hitilafu ndogo upande wetu. Tafadhali jaribu tena baada ya muda mfupi.",
        "en": "Sorry, something went wrong on our side. Please try again in a moment.",
    },
    "limit": {
        "sw": "Umetuma maswali mengi kwa muda mfupi. Pumzika kidogo, kisha uulize tena.",
        "en": "You've sent a lot of questions in a short time. Take a short break, then ask again.",
    },
}

SUGGESTIONS: dict[str, list[str]] = {
    "sw": [
        "Malengo makuu ya Dira 2050 ni yapi?",
        "Nguzo kuu tatu za Dira 2050 ni zipi?",
        "Dira 2050 inasema nini kuhusu ajira kwa vijana?",
        "Sekta za kipaumbele ni zipi?",
        "Dira 2050 ilizinduliwa lini?",
        "Uchumi wa buluu ni nini?",
    ],
    "en": [
        "What are the main goals of Dira 2050?",
        "What are the three pillars of Dira 2050?",
        "What does Dira 2050 say about jobs for young people?",
        "Which sectors are priorities?",
        "When was Dira 2050 launched?",
        "What is the blue economy?",
    ],
}

SMALL_TALK = {
    "greeting": "greeting", "thanks": "thanks", "bye": "bye", "who": "who", "politics": "politics",
    "command:help": "help", "command:menu": "help", "command:ai": "help", "command:more": "help",
    "command:poll": "whatsapp_only", "command:tracker": "whatsapp_only",
    "command:stop": "privacy", "command:start": "privacy", "command:delete": "privacy",
    "ack": "nudge", "laugh": "nudge", "emoji": "nudge", "unclear": "nudge", "empty": "nudge",
}


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=600)
    session: str = Field(pattern=r"^[A-Za-z0-9_-]{8,64}$")
    lang: str | None = Field(default=None, pattern=r"^(sw|en)$")

    @field_validator("message")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("message is empty")
        return v


@dataclass(slots=True)
class Reply:
    lang: str
    kind: str  # greeting|smalltalk|answer|curated|no_info|off_topic|safety|refused|limit|error
    messages: list[str]
    sources: list[dict] = field(default_factory=list)
    follow_up: str | None = None
    suggestions: list[str] = field(default_factory=list)


@dataclass(slots=True)
class WebSession:
    lang: str | None = None
    turns: deque = field(default_factory=lambda: deque(maxlen=3))
    asked: set[str] = field(default_factory=set)
    seen: float = field(default_factory=time.monotonic)


class WebChatState:
    """Per-process memory: short conversation history per browser session, and per-IP rate limits."""

    max_sessions = 5000
    ttl_seconds = 2 * 3600

    def __init__(self, per_minute: int, per_day: int) -> None:
        self.per_minute, self.per_day = per_minute, per_day
        self.sessions: OrderedDict[str, WebSession] = OrderedDict()
        self.recent: dict[str, deque[float]] = {}
        self.daily: dict[str, tuple[date, int]] = {}

    def session(self, sid: str) -> WebSession:
        now = time.monotonic()
        while self.sessions:
            oldest = next(iter(self.sessions.values()))
            if len(self.sessions) < self.max_sessions and now - oldest.seen <= self.ttl_seconds:
                break
            self.sessions.popitem(last=False)
        sess = self.sessions.get(sid)
        if sess is None:
            sess = self.sessions[sid] = WebSession()
        else:
            self.sessions.move_to_end(sid)
        sess.seen = now
        return sess

    def allow(self, ip: str, today: date) -> bool:
        now = time.monotonic()
        window = self.recent.setdefault(ip, deque())
        while window and now - window[0] > 60:
            window.popleft()
        day, count = self.daily.get(ip, (today, 0))
        if day != today:
            count = 0
        if len(window) >= self.per_minute or count >= self.per_day:
            return False
        window.append(now)
        self.daily[ip] = (today, count + 1)
        if len(self.recent) > 20000:  # forget idle visitors
            self.recent = {k: v for k, v in self.recent.items() if v and now - v[-1] <= 60}
            self.daily = {k: v for k, v in self.daily.items() if v[0] == today}
        return True


def clean(text: str) -> str:
    """Web replies carry no emojis (the page has its own icons); WhatsApp copy keeps them."""
    text = EMOJI.sub("", text or "")
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r" +([.,!?;:])", r"\1", text)
    return "\n".join(line.strip() for line in text.split("\n")).strip()


def _key(question: str) -> str:
    return normalize(question)


def _suggest(lang: str, sess: WebSession, *, first: str | None = None, n: int = 3) -> list[str]:
    out = [first] if first else []
    for q in SUGGESTIONS[lang]:
        if len(out) >= n:
            break
        if _key(q) not in sess.asked and q not in out:
            out.append(q)
    return out


def _parts(text: str, max_chars: int) -> list[str]:
    split = split_message(text, max_chars)
    return [*split.parts, *([split.overflow] if split.overflow else [])]


def _state(request: Request) -> WebChatState:
    state = getattr(request.app.state, "web_chat", None)
    if state is None:
        s = request.app.state.rt.settings
        state = request.app.state.web_chat = WebChatState(s.web_chat_per_minute, s.web_chat_per_day)
    return state


def _origin_allowed(settings, origin: str | None) -> bool:  # noqa: ANN001
    if not origin:
        return True  # not a cross-site browser request (curl, a server, the same site)
    allowed = settings.web_chat_origin_list
    return "*" in allowed or origin.rstrip("/") in allowed


def _cors(settings, origin: str | None) -> dict[str, str]:  # noqa: ANN001
    if not origin:
        return {}
    return {"Access-Control-Allow-Origin": "*" if "*" in settings.web_chat_origin_list else origin, "Vary": "Origin"}


async def _log(rt, *, question: str, answer: str, outcome: str, started: float, parts: int = 1,  # noqa: ANN001
               sources: list | None = None, model: str | None = None, curated_id: int | None = None) -> None:
    try:
        async with rt.sessions() as s:
            s.add(QALog(user_id=None, channel="web", question=question[:4000], answer=answer[:8000], parts=parts,
                        sources=sources or [], outcome=outcome, provider=rt.ai.name, model=model,
                        latency_ms=int((time.monotonic() - started) * 1000)))
            if curated_id:
                row = await s.get(CuratedAnswer, curated_id)
                if row:
                    row.times_used += 1
            await s.commit()
    except Exception:  # noqa: BLE001  (a logging failure must never cost the visitor their answer)
        log.exception("could not log a web chat answer")


async def respond(rt, text: str, lang: str, sess: WebSession) -> Reply:  # noqa: ANN001
    started = time.monotonic()
    settings, ai, knowledge = rt.settings, rt.ai, rt.knowledge

    small = SMALL_TALK.get(intents.detect(text).name)
    if small:
        kind = "greeting" if small == "greeting" else "smalltalk"
        return Reply(lang, kind, [COPY[small][lang]], suggestions=_suggest(lang, sess) if small != "bye" else [])

    moderation = await ai.moderate(text)
    if moderation.self_harm:
        await _log(rt, question=text, answer="(ujumbe wa usalama)", outcome="refused", started=started)
        return Reply(lang, "safety", [COPY["self_harm"][lang]])
    if moderation.flagged:
        key = "abuse" if any(c.startswith("harassment") for c in moderation.categories) else "flagged"
        await _log(rt, question=text, answer=f"(imezuiwa: {', '.join(moderation.categories)})", outcome="refused",
                   started=started)
        return Reply(lang, "refused", [COPY[key][lang]], suggestions=_suggest(lang, sess))

    await knowledge.refresh(rt.sessions)
    vector = None
    if getattr(ai, "supports_embeddings", False) and knowledge.has_vectors:
        try:
            vector = (await ai.embed([text]))[0]
        except (AIError, NotImplementedError) as exc:
            log.warning("query embedding failed: %s", exc)

    sess.asked.add(_key(text))
    if lang == "sw":  # approved answers are written in Kiswahili
        curated = knowledge.match_curated(text, vector)
        if curated:
            answer = clean(curated.answer)
            note = curated.source_note
            sources = [{"label": note, "url": None}] if note and note != "Sauti 2050" else []
            messages = _parts(answer, settings.max_part_chars)
            sess.turns.append(Turn(question=text, answer=answer))
            await _log(rt, question=text, answer=answer, outcome="curated", parts=len(messages), started=started,
                       sources=[{"curated_id": curated.id}], curated_id=curated.id)
            return Reply(lang, "curated", messages, sources, suggestions=_suggest(lang, sess))

    hits = knowledge.search(text, vector, k=settings.retrieval_top_k, lang=search_language(ai, lang))
    passages = to_source_passages(hits)
    request = AnswerRequest(question=text, passages=passages, history=list(sess.turns), language=lang)
    try:
        draft = await ai.answer(request)
    except AIError as exc:
        log.error("AI module failed (web chat): %s", exc)
        await _log(rt, question=text, answer=str(exc)[:500], outcome="error", started=started)
        return Reply(lang, "error", [COPY["error"][lang]])

    if not draft.on_topic:
        refusal = clean(draft.answer) or COPY["flagged"][lang]
        await _log(rt, question=text, answer=refusal, outcome="off_topic", model=draft.model, started=started)
        return Reply(lang, "off_topic", [refusal], suggestions=_suggest(lang, sess))

    used = [p for p in passages if p.number in set(draft.used_passages)]
    answer = clean(draft.answer)
    messages = _parts(answer, settings.max_part_chars)
    follow_up = clean(draft.follow_up).rstrip("?") + "?" if draft.follow_up and draft.follow_up.strip() else None
    sources = [{"label": label, "url": url} for label, url in citation_groups(used, lang)]
    sess.turns.append(Turn(question=text, answer=answer))
    await _log(rt, question=text, answer=answer, outcome="answered" if used else "no_info", parts=len(messages),
               model=draft.model, started=started, sources=[{"chunk_id": p.chunk_id, "citation": p.citation} for p in used])
    return Reply(lang, "answer" if used else "no_info", messages, sources, follow_up,
                 _suggest(lang, sess, first=follow_up))


@router.options("/api/chat", include_in_schema=False)
async def chat_preflight(request: Request) -> Response:
    settings = request.app.state.rt.settings
    origin = request.headers.get("origin")
    if not settings.web_chat_enabled or not origin or not _origin_allowed(settings, origin):
        return Response(status_code=403)
    return Response(status_code=204, headers=_cors(settings, origin) | {
        "Access-Control-Allow-Methods": "POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
        "Access-Control-Max-Age": "600",
    })


@router.post("/api/chat")
async def chat(body: ChatIn, request: Request) -> JSONResponse:
    rt = request.app.state.rt
    settings = rt.settings
    origin = request.headers.get("origin")
    if not settings.web_chat_enabled:
        return JSONResponse({"detail": "The web chat is turned off."}, status_code=404)
    if not _origin_allowed(settings, origin):
        return JSONResponse({"detail": "This site may not use the Sauti 2050 chat."}, status_code=403)
    headers = _cors(settings, origin)

    state = _state(request)
    sess = state.session(body.session)
    # Short or mixed messages keep the language on screen (the visitor may have switched it by hand).
    lang = detect_language(body.message, body.lang or sess.lang or "sw")
    ip = request.client.host if request.client else "unknown"
    if not state.allow(ip, local_now().date()):
        reply = Reply(lang, "limit", [COPY["limit"][lang]])
        return JSONResponse(asdict(reply), status_code=429, headers=headers | {"Retry-After": "60"})

    reply = await respond(rt, body.message, lang, sess)
    sess.lang = reply.lang
    return JSONResponse(asdict(reply), headers=headers)
