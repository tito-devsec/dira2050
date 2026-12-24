"""Fast rule-based understanding of short messages (greetings, thanks, commands…)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..knowledge.text import normalize

COMMANDS = {
    "stop": {"stop", "acha", "sitisha", "simamisha", "unsubscribe", "stop vikumbusho", "acha vikumbusho", "usinitumie"},
    "start": {"anza", "start", "subscribe", "jiunge", "washa", "anza tena", "washa vikumbusho"},
    "delete": {"futa", "futa data", "futa taarifa", "futa taarifa zangu", "delete", "delete my data", "futa kila kitu"},
    "menu": {"menyu", "menu", "home", "mwanzo", "rudi", "nyumbani", "main menu", "orodha", "huduma"},
    "help": {"msaada", "help", "saidia", "nisaidie", "maelekezo", "jinsi ya kutumia", "commands"},
    "more": {"zaidi", "endelea", "more", "continue", "next", "ongeza", "eleza zaidi", "niambie zaidi", "zaidi tafadhali"},
    "ai": {"dira ai", "uliza", "swali"},
    "tracker": {"dira tracker", "tracker", "sekta", "fuatilia"},
    "poll": {"sauti yangu", "kura", "piga kura", "kura ya wiki", "poll", "vote"},
}

GREETINGS = {
    "habari": "habari", "hello": "en", "helo": "en", "hi": "en", "hey": "en", "mambo": "mambo", "vipi": "vipi",
    "niaje": "niaje", "oya": "niaje", "mzima": "habari", "shikamoo": "shikamoo", "shkamoo": "shikamoo", "hujambo": "hujambo",
    "hamjambo": "hujambo", "salama": "habari", "salam": "salam", "assalaam": "salam", "asalaam": "salam",
    "asalam": "salam", "salaam": "salam", "good": "en", "morning": "en", "sasa": "mambo", "sema": "niaje",
    "inakuaje": "mambo", "hallo": "en", "jambo": "hujambo",
}
GREETING_FILLER = {
    "za", "ya", "asubuhi", "mchana", "jioni", "usiku", "yako", "zako", "aleikum", "alaikum", "alykum", "morning",
    "afternoon", "evening", "there", "sauti", "2050", "dira", "ai", "bot", "rafiki", "kaka", "dada", "bro", "boss",
    "mkuu", "wakuu", "habari", "leo", "wewe", "vipi", "mambo", "poa", "sana", "the", "day",
}
THANKS = {"asante", "ahsante", "asanteni", "nashukuru", "shukran", "shukrani", "thanks", "thank", "thx", "asantee", "ahsanteni"}
BYE = {"kwaheri", "bye", "baadae", "baadaye", "tutaonana", "goodbye", "usiku mwema", "lala salama", "siku njema", "see you"}
ACK = {"sawa", "ok", "okay", "okey", "poa", "safi", "freshi", "nimeelewa", "nimekuelewa", "sawa sawa", "alright", "nice",
       "vizuri", "good", "fine", "ndio", "ndiyo", "yes", "yap", "eeh", "eh", "kabisa", "nzuri", "great", "cool", "poa sana"}
YES = {"ndiyo", "ndio", "yes", "y", "naam", "nakubali", "kubali", "sawa", "ok", "okay", "yeah", "yap", "eeh", "1"}
NO = {"hapana", "no", "n", "la", "sikubali", "sitaki", "hapana asante", "2"}
LAUGH = re.compile(r"^(ha){2,}h?$|^(he){2,}$|^lol+$|^lmao$|^(hihi)+$|^kwa kwa kwa$")
WHO = re.compile(r"\b(wewe ni nani|unaitwa nani|jina lako|who are you|are you (a )?(bot|human|robot)|wewe ni (bot|roboti|binadamu|mtu)|ni roboti|uko binadamu|unafanyaje kazi)\b")
POLITICS = re.compile(
    r"\b(ccm|chadema|act[ -]?wazalendo|cuf|nccr|chama (gani|tawala|cha upinzani)|vyama vya siasa|upinzani|wapinzani|"
    r"uchaguzi|mgombea|wagombea|kampeni|kumpigia kura|nimpigie kura|atashinda|ashinde uchaguzi|siasa)\b"
)

EMOJI_ONLY = re.compile(r"^[\W_]+$", re.UNICODE)


@dataclass(slots=True)
class Intent:
    name: str  # command:<x>|greeting|thanks|bye|ack|laugh|who|politics|emoji|question|empty
    detail: str | None = None


def _clean(text: str) -> str:
    return normalize(text)


def detect(text: str | None) -> Intent:
    raw = (text or "").strip()
    if not raw:
        return Intent("empty")
    t = _clean(raw)
    if not t:
        if EMOJI_ONLY.match(raw):
            return Intent("emoji", raw)
        return Intent("empty")
    words = t.split()

    for name, phrases in COMMANDS.items():
        if t in phrases:
            return Intent(f"command:{name}")
    if WHO.search(t):
        return Intent("who")
    if POLITICS.search(t):
        return Intent("politics")
    if LAUGH.match(t.replace(" ", "")):
        return Intent("laugh")
    if words[0] in THANKS or t in THANKS or (len(words) <= 4 and any(w in THANKS for w in words)):
        return Intent("thanks")
    if t in BYE or (len(words) <= 3 and any(" ".join(words[i:i + 2]) in BYE or words[i] in BYE for i in range(len(words)))):
        return Intent("bye")
    if words[0] in GREETINGS and len(words) <= 5 and all(w in GREETING_FILLER or w in GREETINGS for w in words[1:]):
        return Intent("greeting", GREETINGS[words[0]])
    if t in ACK:
        return Intent("ack")
    if len(t) <= 2 and not t.isdigit():
        return Intent("unclear")
    return Intent("question")


def leading_greeting(text: str | None) -> str | None:
    """Greeting at the start of a longer message ("Habari, naomba kujua…")."""
    t = _clean(text or "")
    words = t.split()
    if words and words[0] in GREETINGS and len(words) > 3:
        return GREETINGS[words[0]]
    return None


def is_yes(text: str | None) -> bool:
    return _clean(text or "") in YES


def is_no(text: str | None) -> bool:
    return _clean(text or "") in NO
