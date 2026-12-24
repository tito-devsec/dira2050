"""Tanzania's 31 regions grouped into zones (WhatsApp lists hold at most 10 rows)."""

from __future__ import annotations

import difflib
from dataclasses import dataclass

from ..knowledge.text import normalize


@dataclass(frozen=True, slots=True)
class Region:
    code: str
    name: str
    zone: str
    aliases: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Zone:
    code: str
    name: str
    regions: tuple[str, ...]


REGIONS: dict[str, Region] = {
    r.code: r
    for r in [
        Region("arusha", "Arusha", "kaskazini"),
        Region("kilimanjaro", "Kilimanjaro", "kaskazini", ("kili", "moshi")),
        Region("manyara", "Manyara", "kaskazini", ("babati",)),
        Region("tanga", "Tanga", "kaskazini"),
        Region("mwanza", "Mwanza", "ziwa"),
        Region("kagera", "Kagera", "ziwa", ("bukoba",)),
        Region("geita", "Geita", "ziwa"),
        Region("mara", "Mara", "ziwa", ("musoma",)),
        Region("shinyanga", "Shinyanga", "ziwa", ("kahama",)),
        Region("simiyu", "Simiyu", "ziwa", ("bariadi",)),
        Region("dodoma", "Dodoma", "kati"),
        Region("singida", "Singida", "kati"),
        Region("dar", "Dar es Salaam", "mashariki", ("dar", "dsm", "daressalaam", "dar es salam", "bongo")),
        Region("pwani", "Pwani", "mashariki", ("kibaha", "coast")),
        Region("morogoro", "Morogoro", "mashariki", ("moro",)),
        Region("lindi", "Lindi", "kusini"),
        Region("mtwara", "Mtwara", "kusini"),
        Region("ruvuma", "Ruvuma", "kusini", ("songea",)),
        Region("mbeya", "Mbeya", "nyanda"),
        Region("iringa", "Iringa", "nyanda"),
        Region("njombe", "Njombe", "nyanda"),
        Region("songwe", "Songwe", "nyanda", ("vwawa", "tunduma")),
        Region("rukwa", "Rukwa", "nyanda", ("sumbawanga",)),
        Region("kigoma", "Kigoma", "magharibi"),
        Region("tabora", "Tabora", "magharibi"),
        Region("katavi", "Katavi", "magharibi", ("mpanda",)),
        Region("mjini-magharibi", "Mjini Magharibi", "zanzibar", ("zanzibar", "unguja", "stone town", "mjini")),
        Region("kaskazini-unguja", "Kaskazini Unguja", "zanzibar"),
        Region("kusini-unguja", "Kusini Unguja", "zanzibar"),
        Region("kaskazini-pemba", "Kaskazini Pemba", "zanzibar", ("wete",)),
        Region("kusini-pemba", "Kusini Pemba", "zanzibar", ("chake chake", "pemba")),
    ]
}

ZONES: dict[str, Zone] = {
    z.code: z
    for z in [
        Zone("kaskazini", "Kanda ya Kaskazini", ("arusha", "kilimanjaro", "manyara", "tanga")),
        Zone("ziwa", "Kanda ya Ziwa", ("mwanza", "kagera", "geita", "mara", "shinyanga", "simiyu")),
        Zone("kati", "Kanda ya Kati", ("dodoma", "singida")),
        Zone("mashariki", "Mashariki na Pwani", ("dar", "pwani", "morogoro")),
        Zone("kusini", "Kanda ya Kusini", ("lindi", "mtwara", "ruvuma")),
        Zone("nyanda", "Nyanda za Juu Kusini", ("mbeya", "iringa", "njombe", "songwe", "rukwa")),
        Zone("magharibi", "Kanda ya Magharibi", ("kigoma", "tabora", "katavi")),
        Zone("zanzibar", "Zanzibar", ("mjini-magharibi", "kaskazini-unguja", "kusini-unguja", "kaskazini-pemba", "kusini-pemba")),
    ]
}

AGE_GROUPS: dict[str, str] = {
    "15-19": "15–19",
    "20-24": "20–24",
    "25-29": "25–29",
    "30-35": "30–35",
    "36+": "Zaidi ya 35",
    "na": "Sipendi kusema",
}


def region_name(code: str | None) -> str | None:
    return REGIONS[code].name if code in REGIONS else None


def zone_description(zone: Zone) -> str:
    return ", ".join(REGIONS[c].name for c in zone.regions)


_LOOKUP: dict[str, str] = {}
for _r in REGIONS.values():
    _LOOKUP[normalize(_r.name)] = _r.code
    _LOOKUP[normalize(_r.name).replace(" ", "")] = _r.code
    for _a in _r.aliases:
        _LOOKUP[normalize(_a)] = _r.code


def match_region(text: str) -> str | None:
    """Find a region in free text ("naishi Moshi", "Dar", "mwanzaa")."""
    t = normalize(text)
    if not t:
        return None
    if t in _LOOKUP:
        return _LOOKUP[t]
    for key, code in sorted(_LOOKUP.items(), key=lambda kv: -len(kv[0])):
        if len(key) >= 4 and f" {key} " in f" {t} ":
            return code
    words = t.split()
    candidates = words + [" ".join(words[i : i + 2]) for i in range(len(words) - 1)]
    for cand in candidates:
        close = difflib.get_close_matches(cand, list(_LOOKUP), n=1, cutoff=0.84)
        if close:
            return _LOOKUP[close[0]]
    return None


def match_zone(text: str) -> str | None:
    t = normalize(text)
    for z in ZONES.values():
        if t in (normalize(z.name), z.code) or normalize(z.name).endswith(t) and len(t) >= 4:
            return z.code
    return None


def age_group_for(text: str) -> str | None:
    """Map "22", "nina miaka 22", "20-24" or "zaidi ya 35" to an age-group code."""
    t = normalize(text)
    for code, label in AGE_GROUPS.items():
        if t in (normalize(code), normalize(label)):
            return code
    import re

    m = re.search(r"\b(\d{1,2})\b", t)
    if m:
        age = int(m.group(1))
        if age < 15:
            return None
        if age <= 19:
            return "15-19"
        if age <= 24:
            return "20-24"
        if age <= 29:
            return "25-29"
        if age <= 35:
            return "30-35"
        return "36+"
    return None
