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


def tokens(text: str, *, expand: bool = False) -> list[str]:
    out: list[str] = []
    for tok in normalize(text).split():
        if len(tok) < 2 and not tok.isdigit():
            continue
        if tok in STOPWORDS:
            continue
        out.append(tok)
        s = stem(tok)
        if s != tok:
            out.append("~" + s)
        if expand:
            out.extend(SYNONYMS.get(tok, []))
    return out
