"""Text normalisation and tokenisation for Kiswahili + English search."""

from __future__ import annotations

import re
import unicodedata

STOPWORDS = {
    # Kiswahili function words
    "na", "ya", "wa", "za", "la", "kwa", "ni", "katika", "kwenye", "au", "hii", "hiyo", "huu", "huo", "hizi", "hizo",
    "cha", "vya", "kama", "pia", "lakini", "ili", "hadi", "mpaka", "kwamba", "ambao", "ambayo", "ambapo", "ambalo",
    "ambazo", "yake", "wake", "zake", "lake", "chake", "yao", "wao", "sisi", "mimi", "wewe", "yeye", "nini", "je",
    "gani", "vipi", "kuna", "kuwa", "hata", "tu", "sana", "baada", "kabla", "bila", "kila", "pamoja", "kutoka",
    "juu", "chini", "ndani", "nje", "hivyo", "hilo", "hili", "ile", "yale", "kile", "ule", "huyo", "wale", "zile",
    "ndiyo", "ndio", "hapana", "sio", "si", "siyo", "naomba", "tafadhali", "nataka", "ningependa", "kujua", "niambie",
    "eleza", "nieleze", "kuhusu", "inasema", "inasemaje", "inahusu", "yetu", "wetu", "zetu", "letu", "kwanini",
    "lini", "wapi", "nani", "kiasi", "zaidi", "mara", "hapa", "pale", "huko", "kule", "sasa", "bado", "tena",
    "una", "ina", "ipo", "iko", "upo", "uko", "nina", "tuna", "wana", "imesema", "inaeleza", "yana", "zina", "lina",
    "kina", "vina", "ana",
    # English
    "the", "a", "an", "of", "to", "in", "on", "for", "and", "or", "is", "are", "was", "be", "what", "which", "how",
    "does", "do", "about", "me", "my", "i", "you", "it", "this", "that", "with", "by", "as", "at", "from", "tell",
    "will", "can", "could", "would", "should", "there", "their", "they", "them", "we", "our", "us", "your", "its",
    "has", "have", "had", "been", "being", "were", "who", "whom", "why", "when", "where", "some", "any", "into",
    "than", "then", "so", "such", "also", "not", "please", "explain", "say", "says", "said", "know", "want", "give",
    "get", "am", "he", "she", "his", "her", "if", "but", "these", "those", "here", "very", "just", "did", "let",
}

# Common noun-class / verb prefixes; stripping them lets "vijana" meet "kijana",
# "wakulima" meet "mkulima" without a full Swahili stemmer.
PREFIXES = ("wana", "mwa", "wa", "mw", "m", "vi", "ki", "ma", "mi", "u", "ku", "n")

SYNONYMS = {
    "kazi": ["ajira"], "ajira": ["kazi"], "jobs": ["ajira"], "job": ["ajira"], "employment": ["ajira"],
    "youth": ["vijana"], "young": ["vijana"], "kijana": ["vijana"],
    "agriculture": ["kilimo"], "farming": ["kilimo"], "wakulima": ["kilimo"], "mkulima": ["kilimo"], "shamba": ["kilimo"],
    "electricity": ["umeme", "nishati"], "umeme": ["nishati"], "energy": ["nishati"],
    "tehama": ["teknolojia", "kidijitali"], "ict": ["tehama", "teknolojia"], "digital": ["kidijitali", "tehama"],
    "technology": ["teknolojia"], "tech": ["teknolojia"], "intaneti": ["kidijitali"],
    "economy": ["uchumi"], "income": ["pato"], "gdp": ["pato", "taifa"], "mapato": ["pato"], "kipato": ["pato"],
    "education": ["elimu"], "shule": ["elimu"], "chuo": ["elimu"], "health": ["afya"], "hospitali": ["afya"],
    "tourism": ["utalii"], "watalii": ["utalii"], "fishing": ["uvuvi"], "samaki": ["uvuvi"], "bahari": ["buluu"],
    "blue": ["buluu"], "sports": ["michezo"], "arts": ["sanaa", "ubunifu"], "music": ["muziki", "sanaa"],
    "mining": ["madini"], "industry": ["viwanda"], "kiwanda": ["viwanda"], "loan": ["mikopo"], "mkopo": ["mikopo"],
    "mtaji": ["mikopo", "fedha"], "capital": ["mtaji"], "vision": ["dira"], "plan": ["mpango"], "pillars": ["nguzo"],
    "pillar": ["nguzo"], "environment": ["mazingira"], "climate": ["tabianchi"], "women": ["wanawake"],
}


def strip_accents(text: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch))


def normalize(text: str) -> str:
    text = strip_accents(text.lower())
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)  # "asanteeee" -> "asantee"
    text = re.sub(r"[^a-z0-9%$]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


# Verbs: subject + tense marker ("ali-", "ili-", "ina-", "ita-", "ume-"…) and the passive ("-liwa"), so that
# "alizindua", "ilizinduliwa" and "kuzindua" meet at the root "zindua".
VERB = re.compile(r"^(?:a|u|i|li|ki|vi|zi|ya|wa|tu|m|ni)(?:li|na|ta|me|nge|sha)(?=[a-z]{4,}$)")
PASSIVE = re.compile(r"(?:liwa|lewa|iwa|ewa)$")


def stem(token: str) -> str:
    if len(token) < 6 or token.isdigit():
        return token
    m = VERB.match(token)
    if m:
        root = token[m.end():]
        return PASSIVE.sub("a", root) if len(root) >= 7 else root
    if token.startswith("ku") and len(token) >= 7:
        root = token[2:]
        return PASSIVE.sub("a", root) if len(root) >= 7 else root
    for prefix in PREFIXES:
        if token.startswith(prefix) and len(token) - len(prefix) >= 4:
            return token[len(prefix):]
    return token


def singular(token: str) -> str:
    """English plural -> singular ("goals" -> "goal", "industries" -> "industry"). Kiswahili words end in a
    vowel, so they are never touched."""
    if len(token) < 4 or not token.endswith("s") or token.endswith(("ss", "us", "is")) or not token.isalpha():
        return token
    if token.endswith("ies") and len(token) > 4:
        return token[:-3] + "y"
    if token.endswith(("sses", "shes", "ches", "xes", "zes")):
        return token[:-2]
    return token[:-1]


def tokens(text: str, *, expand: bool = False) -> list[str]:
    out: list[str] = []
    for raw in normalize(text).split():
        if len(raw) < 2 and not raw.isdigit():
            continue
        if raw in STOPWORDS:
            continue
        tok = singular(raw)
        out.append(tok)
        s = stem(tok)
        if s != tok:
            out.append("~" + s)
        if expand:
            out.extend(SYNONYMS.get(raw) or SYNONYMS.get(tok, []))
    return out


# ------------------------------------------------------------------ language

# Words that only one of the two languages uses (names such as "Dira", "Tanzania" or "VETA" count for neither).
SW_WORDS = {
    "ni", "na", "ya", "wa", "za", "la", "kwa", "katika", "kwenye", "je", "nini", "gani", "vipi", "kuhusu", "nataka",
    "naomba", "tafadhali", "habari", "mambo", "asante", "ahsante", "sana", "hii", "hiyo", "hizi", "kama", "lakini",
    "pia", "ili", "nchi", "watu", "vijana", "kijana", "elimu", "ajira", "kazi", "kilimo", "maendeleo", "taifa",
    "uchumi", "serikali", "lini", "wapi", "nani", "kwanini", "ngapi", "kiasi", "inasema", "nieleze", "niambie",
    "eleza", "ina", "una", "kuna", "ndio", "ndiyo", "hapana", "sawa", "mimi", "wewe", "sisi", "hapa", "sasa", "sekta",
    "malengo", "lengo", "nguzo", "fursa", "mikopo", "mkopo", "afya", "maji", "mazingira", "utalii", "viwanda",
    "madini", "buluu", "uvuvi", "nishati", "umeme", "tehama", "kidijitali", "mafunzo", "biashara", "michezo",
    "sanaa", "wanawake", "mpango", "ilizinduliwa", "itatekelezwa", "inalenga", "kujua", "kufanya", "kupata",
    "ningependa", "naweza", "nawezaje", "wangu", "yangu", "yetu", "zetu", "hujambo", "shikamoo", "niaje",
    "poa", "safi", "karibu", "kwaheri", "vizuri", "nzuri", "mzuri", "ukweli", "kweli", "kwamba", "hadi",
}
EN_WORDS = {
    "the", "is", "are", "was", "were", "what", "how", "why", "when", "where", "who", "which", "does", "do", "about",
    "tell", "me", "my", "you", "your", "please", "thanks", "thank", "hello", "hi", "hey", "can", "could", "would",
    "will", "should", "of", "to", "in", "for", "and", "or", "with", "this", "that", "there", "their", "they", "we",
    "our", "jobs", "job", "youth", "young", "people", "vision", "development", "goals", "goal", "pillars", "pillar",
    "plan", "economy", "education", "health", "agriculture", "tourism", "income", "opportunities", "explain", "much",
    "many", "want", "know", "it", "a", "an", "be", "has", "have", "get", "say", "says", "main", "country", "sectors",
    "sector", "targets", "target", "launched", "good", "morning", "afternoon", "evening", "bye", "goodbye", "help",
    "whats", "i", "am", "im", "need", "looking", "find", "show",
}  # "ok", "yes", "no", "nice"… are everyday words in Kiswahili chats too, so they count for neither.
# Kiswahili verbs: subject + tense marker + root ending in a vowel ("inalenga", "ilizinduliwa", "nitapata").
SW_VERB = re.compile(r"^(?:ni|u|a|tu|m|wa|i|li|ki|vi|zi|ya|ku)(?:na|li|ta|me|nge|ka|sha)[a-z]{2,}[aeiou]$")
EN_SUFFIX = re.compile(r"[a-z]{3,}(?:ing|tion|sion|ment|ness|ed|ly)$")


def detect_language(text: str, default: str = "sw") -> str:
    """"sw" or "en" for a message. Short or mixed messages fall back to `default` (the conversation so far)."""
    words = [w for w in normalize(text).split() if w.isalpha()]
    if not words:
        return default
    sw = en = 0.0
    for w in words:
        if w in SW_WORDS or (len(w) >= 6 and SW_VERB.match(w)):
            sw += 2
        if w in EN_WORDS:
            en += 2
        elif EN_SUFFIX.match(w):
            en += 1
    # Kiswahili words almost always end in a vowel; English words often do not.
    longer = [w for w in words if len(w) >= 3]
    if len(longer) >= 2:
        vowel = sum(1 for w in longer if w[-1] in "aeiou") / len(longer)
        sw += 1.5 * vowel
        en += 1.5 * (1 - vowel)
    if abs(sw - en) < 0.5:
        return default
    return "sw" if sw > en else "en"
