"""Split a long reply into (at most) two WhatsApp-sized messages that read naturally.

Rules, in order of preference:
1. never split inside *bold*, _italic_, ~strike~, ```code``` or a URL;
2. split at a paragraph break, then a line break, then a sentence end
   (ignoring abbreviations such as "uk." or "Dkt."), then ; : , and spaces;
3. keep both parts under the limit, as balanced as the boundaries allow;
4. anything that still does not fit is returned as `overflow`, so the bot can
   offer "andika *zaidi*" instead of sending a third wall of text.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

ABBREVIATIONS = {
    "uk", "kur", "dkt", "dk", "mhe", "prof", "dr", "mr", "mrs", "ms", "bw", "bi", "nk", "n.k", "k.m", "km", "mf",
    "e.g", "i.e", "etc", "vs", "no", "nos", "tsh", "sh", "st", "jan", "feb", "mac", "apr", "ago", "sep", "okt", "nov", "des",
}
_PROTECT = [
    re.compile(r"```.*?```", re.S),
    re.compile(r"https?://\S+"),
    re.compile(r"\*[^*\n]{1,240}\*"),
    re.compile(r"_[^_\n]{1,240}_"),
    re.compile(r"~[^~\n]{1,240}~"),
]
_SENTENCE_END = re.compile(r"([.!?…])([\"”’)\]]*)(\s+)")


@dataclass(slots=True)
class Split:
    parts: list[str]
    overflow: str | None = None


def tidy(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _protected(text: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    for pat in _PROTECT:
        spans.extend((m.start(), m.end()) for m in pat.finditer(text))
    return spans


def _candidates(text: str) -> dict[int, float]:
    """Map: index where the second part would start -> boundary quality."""
    spans = _protected(text)
    found: dict[int, float] = {}

    def add(pos: int, quality: float) -> None:
        if 0 < pos < len(text) and not any(a < pos < b for a, b in spans):
            found[pos] = max(found.get(pos, 0.0), quality)

    for m in re.finditer(r"\n[ \t]*\n", text):
        add(m.end(), 3.0)
    for m in re.finditer(r"\n", text):
        add(m.end(), 2.0)
    for m in _SENTENCE_END.finditer(text):
        if m.group(1) == ".":
            before = re.search(r"([\w.]+)$", text[: m.start()])
            if before and before.group(1).lower().rstrip(".") in ABBREVIATIONS:
                continue
            if before and re.fullmatch(r"\d+", before.group(1)) and m.end() < len(text) and text[m.end()].isdigit():
                continue
        add(m.end(), 1.5)
    for m in re.finditer(r"[;:]\s+", text):
        add(m.end(), 0.8)
    for m in re.finditer(r",\s+", text):
        add(m.end(), 0.4)
    for m in re.finditer(r"\s+", text):
        add(m.end(), 0.1)
    return found


def _cut_head(text: str, limit: int) -> tuple[str, str]:
    """Best cut with the head at most `limit` chars; returns (head, rest)."""
    best_pos, best_score = None, -1.0
    for pos, quality in _candidates(text).items():
        head = text[:pos].rstrip()
        if not head or len(head) > limit:
            continue
        score = quality * 2 + len(head) / limit
        if score > best_score:
            best_pos, best_score = pos, score
    if best_pos is None:  # one giant word
        return text[:limit].rstrip(), text[limit:].lstrip()
    return text[:best_pos].rstrip(), text[best_pos:].lstrip()


def split_message(text: str, max_chars: int = 520, *, last_extra: int = 0) -> Split:
    """Split `text` into one or two parts. `last_extra` reserves room in the last part
    for a tail the caller will append (e.g. the source line)."""
    text = tidy(text)
    if len(text) + last_extra <= max_chars:
        return Split([text])

    total = len(text)
    best: tuple[float, int] | None = None
    for pos, quality in _candidates(text).items():
        head, tail = text[:pos].rstrip(), text[pos:].lstrip()
        if not head or not tail or len(head) > max_chars:
            continue
        if len(tail) + last_extra <= max_chars:
            balance = 1 - abs(len(head) - len(tail)) / total
            score = quality * 2 + balance * 1.5
        else:  # tail will overflow: only chosen if nothing fits, prefer a long head
            score = quality * 2 + len(head) / max_chars - 10
        if best is None or score > best[0]:
            best = (score, pos)

    if best is None:
        head, tail = _cut_head(text, max_chars)
    else:
        head, tail = text[: best[1]].rstrip(), text[best[1] :].lstrip()

    overflow = None
    if len(tail) + last_extra > max_chars:
        tail, overflow = _cut_head(tail, max(80, max_chars - last_extra))
        overflow = overflow or None
    return Split([head, tail], overflow)
