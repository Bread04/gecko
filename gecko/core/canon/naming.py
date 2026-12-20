"""Canonical titles and aliases (docs/design/knowledge-graph-v2.md, "Quality control and canonical naming").

    clean_title(text)      -> Title   the title without conversation context, formula moved out, flags
    check_title(text)      -> list    the rules a proposed title still breaks (empty when fine)
    alias_key(text)        -> str     the form two names must share to name the same thing
    same_name(a, b)        -> bool    alias_key match, or an acronym of the other's initials
    plain(text)            -> str     typesetting removed, for search and similarity

A title is a label, never an identity: ids are separate and survive renaming.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

MAX_WORDS = 9
MAX_CHARS = 64
INLINE_MAX = 24  # characters of inline maths a title may keep

# Openers that only make sense inside the conversation they came from.
CONTEXT = [re.compile(p, re.I) for p in (
    r"^(?:read|see|look at|from)\s+(?:line|step|page|part|slide|equation|eq\.?)\s*\d+[a-z]?\s*[:,.\-–—]\s*",
    r"^as\s+(?:mentioned|shown|discussed|we saw|we found|noted)(?:\s+(?:earlier|above|before|previously))?\s*[,:]?\s*",
    r"^(?:now|next|then)\s*,?\s*(?:consider|look at|let'?s (?:look at|consider))\s*",
    r"^let'?s\s+(?:look at|consider|see|try|use)\s*",
    r"^in\s+this\s+(?:example|question|problem|case|lesson)\s*[,:]?\s*",
    r"^(?:using|with|from)\s+the\s+previous\s+(?:answer|result|step|line)\s*[,:]?\s*",
    r"^recall\s+(?:what|that)\s+we\s+(?:discussed|saw|showed|found)\s*[,:]?\s*",
    r"^the\s+next\s+step\s*(?:is)?\s*[,:]?\s*",
    r"^this\s+(?:question|problem|example)\s*[,:]?\s*",
    r"^(?:step|line|part)\s*\d+[a-z]?\s*[:.\-–—]\s*",
)]
CONTEXT_ANYWHERE = re.compile(r"\b(?:line|step|slide|page)\s+\d+\b|\b(?:above|earlier|previous answer|this question)\b",
                              re.I)
OVERVIEW = re.compile(r"^why\s+(.+?)\s+(?:matters|is important|is useful)\s*[.?!]?$", re.I)
TRAILING_ASIDE = re.compile(r"\s*\((?:and|or|plus|with|including)\b[^)]*\)?\s*$", re.I)
MATH_CHARS = set("=∫∑Σ√≤≥≠≈|^_\\/+*()[]{}<>")


@dataclass
class Title:
    title: str
    formula: str = ""
    flags: list = field(default_factory=list)  # context, overview, formula_title, long, empty
    changed: bool = False


def _mathy(text: str) -> bool:
    t = text.strip()
    if not t:
        return False
    if "$" in t or "\\" in t:
        return True
    symbols = sum(ch in MATH_CHARS for ch in t)
    return "=" in t or symbols >= 3 or symbols / max(len(t), 1) > 0.15


def _sentence_case(text: str) -> str:
    text = text.strip(" .,:;-–—")
    first = text.split(" ", 1)[0] if text else ""
    if len(first) == 1 or any(ch in first for ch in "^_{}\\$()"):
        return text  # a leading variable (u, x, e^{-st}) keeps its case: case means something in maths
    return text[:1].upper() + text[1:] if text else text


def clean_title(text: str) -> Title:
    original = re.sub(r"\s+", " ", str(text or "")).strip()
    title, formula, flags = original, "", []
    for pattern in CONTEXT:
        stripped = pattern.sub("", title)
        if stripped != title:
            title = stripped
            if "context" not in flags:
                flags.append("context")
    if TRAILING_ASIDE.search(title):
        title = TRAILING_ASIDE.sub("", title)
    if ":" in title:
        head, tail = title.split(":", 1)
        if _mathy(tail) and head.strip() and not _mathy(head):
            title, formula = head, tail.strip()
    inline = re.findall(r"\$[^$]+\$", title)
    rest = re.sub(r"\$[^$]+\$", " ", title).split()
    if inline and max(len(m) for m in inline) > INLINE_MAX and len(rest) >= 3:
        # a long expression leaves the label; a short symbol the phrase needs ("equation in $x_1$") stays
        formula = formula or " ".join(m.strip("$") for m in inline)
        title = re.sub(r"\s*\$[^$]+\$\s*", " ", title)
    title = re.sub(r"\s+", " ", title)
    if OVERVIEW.match(title):
        flags.append("overview")  # "Why the CLT matters" is a topic, not one assessable idea: rewrite it
    if CONTEXT_ANYWHERE.search(title) and "context" not in flags:
        flags.append("context")
    if _mathy(title) and len(re.findall(r"[A-Za-z]{4,}", title)) < 2:
        flags.append("formula_title")
    title = _sentence_case(title)
    if not title:
        flags.append("empty")
        title = _sentence_case(original)
    if len(title.split()) > MAX_WORDS or len(title) > MAX_CHARS:
        flags.append("long")
    return Title(title, formula, flags, title != original)


def check_title(text: str) -> list[str]:
    """The rules a proposed title breaks: what code refuses from a model before it keeps a title."""
    t = clean_title(text)
    problems = [f for f in t.flags if f in ("context", "overview", "formula_title", "empty", "long")]
    if t.formula:
        problems.append("formula_in_title")
    return problems


_APOS = re.compile(r"['’`]s\b|['’`]")


def alias_key(text: str) -> str:
    t = plain(text).casefold()
    t = _APOS.sub("", t)
    t = re.sub(r"[^\w\s]", " ", t)
    t = re.sub(r"^(?:the|a|an)\s+", "", re.sub(r"\s+", " ", t).strip())
    return t


def _initials(text: str) -> str:
    words = [w for w in re.findall(r"[A-Za-z]+", plain(text)) if w.casefold() not in ("of", "the", "and", "a", "an")]
    return "".join(w[0] for w in words).upper()


def same_name(a: str, b: str) -> bool:
    if not a or not b:
        return False
    if alias_key(a) == alias_key(b):
        return True
    for short, long in ((a, b), (b, a)):
        s = short.strip()
        if s.isupper() and 2 <= len(s) <= 6 and s.isalpha() and len(long.split()) >= 2 and _initials(long) == s:
            return True
    return False


_TEX = [(re.compile(r"\\(?:text|mathrm|operatorname|mathbf|mathit)\{([^}]*)\}"), r"\1"),
        (re.compile(r"\\[dt]?frac\{([^}]*)\}\{([^}]*)\}"), r"\1/\2"),
        (re.compile(r"\\(left|right|[,;:! ])"), ""), (re.compile(r"\\bar\s*\{?([A-Za-z])\}?"), r"\1bar")]


def plain(text: str) -> str:
    t = str(text or "")
    for pattern, repl in _TEX:
        t = pattern.sub(repl, t)
    t = t.replace("$", "")
    t = re.sub(r"\\([a-zA-Z]+)", r"\1", t)
    return re.sub(r"[{}]", "", re.sub(r"\s+", " ", t)).strip()
