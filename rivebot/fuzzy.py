"""Spelling tolerance for the deterministic router.

RiveScript matches a message against its triggers after lowercasing and stripping
punctuation, but an accent or a small typo ("estatí", "paramet" for "paramèt", "show my
talk") still misses, and the line then goes to the model for something a rule knows. This
module gives the router a second, still deterministic look: when nothing matched, the
message is compared, accents folded, with every *literal* trigger of the brain (alternations
and optionals expanded; wildcards left alone, their arguments cannot be guessed) and the
closest one, if close enough, is replayed through the engine exactly as written. Same
input, same answer, no model.
"""

import difflib
import re
import unicodedata

THRESHOLD = 0.88          # SequenceMatcher ratio on folded text
MIN_CHARS = 4             # shorter messages are too ambiguous to repair
MAX_VARIANTS = 64         # per trigger, after expanding (a|b) and [c]
_WILD = re.compile(r"[*_#@<>{}%^]")
_cache: dict[int, list[tuple[str, str]]] = {}


def fold(text: str) -> str:
    """Lowercase, accents removed, punctuation out, one space between words."""
    decomposed = unicodedata.normalize("NFKD", str(text or ""))
    plain = "".join(ch for ch in decomposed if not unicodedata.combining(ch)).casefold()
    plain = re.sub(r"[^\w\s]", " ", plain)
    return " ".join(plain.split())


def expand(trigger: str) -> list[str]:
    """The literal sentences a trigger stands for: "(status|estati)" → status, estati;
    "show [my] talks" → show my talks, show talks. A trigger with a wildcard yields nothing."""
    if _WILD.search(trigger):
        return []
    variants = [trigger]
    for _ in range(12):
        grown = []
        for v in variants:
            m = re.search(r"\(([^()]*)\)|\[([^\[\]]*)\]", v)
            if not m:
                grown.append(v)
                continue
            options = (m.group(1) if m.group(1) is not None else m.group(2)).split("|")
            if m.group(2) is not None:
                options.append("")
            for opt in options:
                grown.append(v[:m.start()] + opt + v[m.end():])
        variants = grown[:MAX_VARIANTS]
        if all("(" not in v and "[" not in v for v in variants):
            break
    out = []
    for v in variants:
        s = " ".join(v.split())
        if s and s not in out and "(" not in s and "[" not in s:
            out.append(s)
    return out


def candidates(rs) -> list[tuple[str, str]]:
    """(folded, as written) for every literal trigger of the engine, without %Previous."""
    key = id(rs)
    if key in _cache:
        return _cache[key]
    out, seen = [], set()
    for info in rs.trigger_info() or []:
        if info.get("previous"):
            continue
        for variant in expand(info["trigger"]):
            f = fold(variant)
            if f and f not in seen:
                seen.add(f)
                out.append((f, variant))
    _cache[key] = out
    return out


def forget(rs=None) -> None:
    """Drop the cached triggers (after a brain reload)."""
    if rs is None:
        _cache.clear()
    else:
        _cache.pop(id(rs), None)


def best(rs, message: str) -> str | None:
    """The trigger text to replay for a message nothing matched, or None."""
    folded = fold(message)
    if len(folded) < MIN_CHARS:
        return None
    top, top_ratio = None, 0.0
    for f, original in candidates(rs):
        if f == folded:
            return original                          # accents or punctuation only
        if abs(len(f) - len(folded)) > max(3, len(folded) // 3):
            continue
        ratio = difflib.SequenceMatcher(None, folded, f).ratio()
        if ratio > top_ratio:
            top, top_ratio = original, ratio
    return top if top_ratio >= THRESHOLD else None
