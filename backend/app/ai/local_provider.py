"""Offline provider: extractive answers from the passages, keyword moderation.

Used for local development, tests and as a safety net. It never invents text:
every sentence it returns is taken from an approved passage.
"""

from __future__ import annotations

import math
import random
import re

from ..bot.splitter import ABBREVIATIONS
from ..knowledge.text import SYNONYMS, normalize, stem, tokens
from .base import AnswerDraft, AnswerRequest, Moderation

DOMAIN_WORDS = {
    "dira", "2050", "maendeleo", "taifa", "tanzania", "uchumi", "ajira", "kazi", "vijana", "kijana", "kilimo", "utalii",
    "viwanda", "madini", "buluu", "uvuvi", "nishati", "umeme", "tehama", "kidijitali", "teknolojia", "elimu", "afya",
    "maji", "mazingira", "tabianchi", "sekta", "mpango", "mipango", "serikali", "nguzo", "msingi", "misingi", "malengo",
    "lengo", "shabaha", "pato", "mapato", "kipato", "umaskini", "fursa", "mikopo", "mkopo", "mtaji", "mafunzo", "veta",
    "bbt", "ufundi", "biashara", "ujasiriamali", "michezo", "sanaa", "ubunifu", "utawala", "rushwa", "amani", "jamii",
    "wanawake", "ulemavu", "idadi", "sensa", "watu", "vision", "development", "youth", "jobs", "economy", "goal",
    "goals", "pillars", "sector", "sectors", "fydp", "vichocheo", "usafirishaji", "reli", "bandari", "utafiti",
    "ukuaji", "dola", "trilioni", "viwango", "halmashauri", "ajira portal", "costech", "neec", "uwezeshaji",
}

SELF_HARM = re.compile(r"\b(kujiua|nataka kufa|nijiue|nitajiua|kujidhuru|kujinyonga|sitaki kuishi|kill myself|suicide|end my life|self harm)\b")
ABUSE = re.compile(r"\b(mjinga|mpumbavu|malaya|fala|kuma|msenge|shenzi|idiot|stupid|fuck|bitch)\b")
SEXUAL = re.compile(r"\b(ngono|porn|sex chat|uchi)\b")
VIOLENCE = re.compile(r"\b(nitakuua|kuua mtu|bomu|kill you|shoot)\b")

ANAPHORA = re.compile(r"^(baadhi yake|baadhi ya hizo|hizi|hii|hivyo|hayo|hiyo|kwa hiyo|hata hivyo|pia|aidha|vilevile|zaidi ya hayo|ili kufika huko|kwa sababu hiyo|kwa njia hii)\b", re.IGNORECASE)
# Words that frame a question ("…wanaweza kunufaika vipi na X", "…ina nafasi gani") rather than name its topic.
FRAME = {"weza", "nufaika", "saidia", "fanya", "pata", "nafasi", "mchango", "umuhimu", "faida", "jukumu", "fikia", "husika"}
CONTEXT = {"vijana", "kijana", "dira", "2050", "tanzania", "watanzania", "taifa"}
FRAME_KEYS = FRAME | {stem(w) for w in FRAME}
CONTEXT_KEYS = CONTEXT | {stem(w) for w in CONTEXT}
PERSON = re.compile(r"\b(Rais|Dkt\.?|Mhe\.?|Waziri|Makamu|Spika|Katibu)\b")
OPENERS = ["", "Kwa ufupi: ", "Hili ndilo jibu: "]


def is_domain(text: str) -> bool:
    words = set(normalize(text).split())
    return bool(words & DOMAIN_WORDS)


def _sentences(text: str) -> list[str]:
    """Split into sentences, but never after an abbreviation ("Rais Dkt. Samia", "(uk. 9)")."""
    parts: list[str] = []
    start = 0
    for m in re.finditer(r"[.!?]\s+", text):
        before = re.search(r"([\w.]+)$", text[: m.start()])
        if m.group().startswith(".") and before and before.group(1).lower().rstrip(".") in ABBREVIATIONS:
            continue
        parts.append(text[start : m.start() + 1])
        start = m.end()
    parts.append(text[start:])
    return [p.strip() for p in parts if len(p.strip()) > 20]


class LocalProvider:
    name = "local"
    supports_embeddings = False
    embedding_model = None

    def __init__(self, rng: random.Random | None = None) -> None:
        self.rng = rng or random.Random()

    async def aclose(self) -> None:
        return None

    async def embed(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError("The local provider has no embeddings")

    async def moderate(self, text: str) -> Moderation:
        t = normalize(text)
        cats = []
        if SELF_HARM.search(t):
            cats.append("self-harm/intent")
        if ABUSE.search(t):
            cats.append("harassment")
        if SEXUAL.search(t):
            cats.append("sexual")
        if VIOLENCE.search(t):
            cats.append("violence")
        return Moderation(flagged=bool(cats), categories=cats)

    async def answer(self, request: AnswerRequest) -> AnswerDraft:
        relevant = [p for p in request.passages if p.keyword >= 0.12 or p.vector >= 0.35]
        if not relevant:
            if is_domain(request.question):
                return AnswerDraft(
                    on_topic=True, model="local",
                    answer=("Hilo sijalipata kwenye nyaraka rasmi za Dira 2050 nilizonazo 🤔 Jaribu kuuliza kwa namna "
                            "nyingine, au uliza kuhusu malengo, nguzo au sekta za kipaumbele."),
                )
            return AnswerDraft(on_topic=False, model="local",
                               answer="Samahani, hilo liko nje ya ninachoweza kusaidia — mimi ninajibu kuhusu Dira 2050 na fursa za vijana tu.")

        # One "concept" per question word: the word, its stem and its synonyms ("vijana", "~jana"; "ajira", "kazi")
        # count once; the exact form counts a little more.
        members: dict[str, set[str]] = {}
        exact: dict[str, set[str]] = {}
        for word in (t for t in tokens(request.question) if not t.startswith("~")):
            root = stem(word)
            key = "~" + root if root != word else word
            members.setdefault(key, set()).update({word, key})
            exact.setdefault(key, set()).add(word)
            for syn in SYNONYMS.get(word, []):
                members[key].add(syn)
                if stem(syn) != syn:
                    members[key].add("~" + stem(syn))
        q = set().union(*members.values()) if members else set()

        # A question that names its source ("Dira 2050 inasema nini…", "Rais alisema…") prefers that source.
        named = {p.number for p in relevant if {w for w in tokens(p.short_title) if not w.isdigit()} & q}
        # Passages close to the best match only: weak keyword overlaps stay out.
        top_kw = max(p.keyword for p in relevant) or 1.0
        top_vec = max(p.vector for p in relevant) or 1.0
        close = [p for i, p in enumerate(relevant) if i < 2 or max(p.keyword / top_kw, p.vector / top_vec) >= 0.4]
        candidates: list[tuple[int, int, str, set[str], float]] = []
        for p in close[:4]:
            for order, sentence in enumerate(_sentences(p.text)):
                candidates.append((p.number, order, sentence, set(tokens(sentence)), p.keyword + (0.6 if p.number in named else 0.0)))
        if not candidates:
            return AnswerDraft(on_topic=True, answer=relevant[0].text[:400], used_passages=[relevant[0].number], model="local")

        # Rare words weigh more than ones found everywhere; words that frame the question ("…wanaweza kunufaika vipi")
        # or that every Sauti question shares ("vijana", "Dira 2050") weigh less than the actual topic ("TEHAMA").
        df = {k: sum(1 for c in candidates if c[3] & m) for k, m in members.items()}
        weight = {}
        for k in members:
            if df[k]:
                base = k.lstrip("~")
                factor = 0.15 if base in FRAME_KEYS else 0.4 if base in CONTEXT_KEYS else 1.0
                weight[k] = math.log(1 + len(candidates) / df[k]) * factor
        rare = {k for k, w in weight.items() if w >= 0.5 * max(weight.values(), default=0.0)}
        wants_number = re.search(r"\b(ngapi|kiasi|asilimia|lini|mwaka|how many|how much|percent)\b", request.question.lower())
        wants_person = re.search(r"\b(nani|who)\b", request.question.lower())

        def concepts_in(toks: set[str]) -> dict[str, float]:
            """The user's own word counts most, then its stem, then a synonym ("kidijitali" for "TEHAMA")."""
            found = {}
            for k, m in members.items():
                if k not in weight or not toks & m:
                    continue
                found[k] = weight[k] * (1.15 if toks & exact[k] else 1.0 if k in toks else 0.7)
            return found

        def score(c: tuple, covered: set[str]) -> float:
            _, _, sentence, toks, kw = c
            found = concepts_in(toks)
            # Diminishing returns: covered concepts still count a little, so the clearest sentence about a topic
            # is not dropped just because a list sentence mentioned the topic first.
            gain = sum(w for k, w in found.items() if k not in covered) + 0.35 * sum(w for k, w in found.items() if k in covered)
            if not gain:
                return 0.0
            about = 0.25 if set(concepts_in(set(tokens(" ".join(sentence.split()[:4]))))) & rare else 0.0  # "Uchumi wa buluu unahusu…"
            bonus = 0.4 if wants_number and re.search(r"\d", sentence) else 0.0
            bonus += 0.8 if wants_person and PERSON.search(sentence) else 0.0  # "nani?" needs a person
            return gain / math.sqrt(max(len(toks), 4)) + 0.3 * kw + bonus + about

        chosen: list[tuple] = []
        covered: set[str] = set()
        top = 0.0
        for _ in range(4):  # greedy: each pick must add a key concept and stay close to the best sentence
            best = max((c for c in candidates if c not in chosen), key=lambda c: score(c, covered), default=None)
            if best is None:
                break
            s = score(best, covered)
            adds = (set(concepts_in(best[3])) - covered) & rare
            if s <= 0 or (chosen and (s < 0.6 * top or not adds)) or sum(len(c[2]) for c in chosen) + len(best[2]) > 720:
                break
            top = top or s
            chosen.append(best)
            covered |= set(concepts_in(best[3]))
        if not chosen:
            chosen = [candidates[0]]
        # "Baadhi yake…", "Hizi…" only make sense after the sentence they refer to.
        by_key = {(c[0], c[1]): c for c in candidates}
        for c in list(chosen):
            prev = by_key.get((c[0], c[1] - 1))
            if prev and prev not in chosen and ANAPHORA.match(c[2]) and sum(len(x[2]) for x in chosen) + len(prev[2]) <= 820:
                chosen.append(prev)
        # A short lead-in ("Dira ina nguzo kuu tatu.") reads better with the sentences that follow it.
        if sum(len(c[2]) for c in chosen) < 70:
            lead = max(chosen, key=lambda c: score(c, set()))
            for c in candidates:
                if c[0] == lead[0] and c[1] > lead[1] and c not in chosen:
                    if sum(len(x[2]) for x in chosen) + len(c[2]) > 520:
                        break
                    chosen.append(c)
        # Lead with the passage of the best sentence, keep each passage's own sentence order.
        first_pick: dict[int, int] = {}
        for i, c in enumerate(chosen):
            first_pick.setdefault(c[0], i)
        chosen.sort(key=lambda c: (first_pick[c[0]], c[1]))
        body = " ".join(c[2] for c in chosen)
        used = sorted({c[0] for c in chosen})
        return AnswerDraft(on_topic=True, answer=self.rng.choice(OPENERS) + body, used_passages=used, model="local")
