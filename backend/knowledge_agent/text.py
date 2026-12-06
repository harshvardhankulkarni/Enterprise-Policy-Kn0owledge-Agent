"""Small, dependency-free text utilities shared by retrieval, answering and evaluation."""
from __future__ import annotations

import re

_WORD = re.compile(r"[a-z0-9]+(?:[.'][a-z0-9]+)*")
_SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"(])")

STOPWORDS = frozenset(
    """a an and are as at be been but by can could do does did for from had has have how i if in into is it its
    me my of on or our please should so than that the their them then there these they this to was we were what
    when where which who whom why will with would you your yours about any all also am may might must shall per
    tell know need want get much many some each other more most such only own same too very just own after before
    under over again further once here both few nor not no off out up down while during through above below between
    company policy policies document documents brightwater kestrel happen happens happened rule rules
    regarding say says""".split()
)

# Deliberately tiny concept lexicon used only by the offline hashing embedder. It lets the
# "semantic" mode bridge a few common paraphrases; a real embedding model replaces it.
CONCEPTS = {
    "vacation": "leave", "pto": "leave", "holiday": "leave", "holidays": "leave", "time-off": "leave",
    "wfh": "remote", "home": "remote", "telework": "remote", "hybrid": "remote",
    "laptop": "equipment", "computer": "equipment", "hardware": "equipment", "monitor": "equipment",
    "salary": "compensation", "pay": "compensation", "bonus": "compensation", "wage": "compensation",
    "trip": "travel", "flight": "travel", "hotel": "travel", "lodging": "travel",
    "reimbursement": "expense", "reimburse": "expense", "claim": "expense", "receipt": "expense",
    "password": "credential", "passwords": "credential", "mfa": "authentication", "2fa": "authentication",
    "breach": "incident", "hack": "incident", "outage": "incident",
    "deploy": "release", "deployment": "release", "ship": "release",
    "baby": "parental", "maternity": "parental", "paternity": "parental",
    "sick": "illness", "ill": "illness",
    "minimum": "least", "length": "long", "lose": "lost", "quickly": "within", "fast": "within",
}


def tokenize(text: str) -> list[str]:
    return _WORD.findall(text.lower())


IRREGULAR = {"lost": "lose", "paid": "pay", "spent": "spend", "went": "go", "took": "take", "taken": "take"}
_SUFFIXES = (
    ("ational", "ate"), ("ations", "ate"), ("ation", "ate"), ("ating", "ate"), ("ated", "ate"), ("ates", "ate"),
    ("nesses", ""), ("ness", ""), ("ments", ""), ("ment", ""), ("ingly", ""), ("ings", ""), ("ing", ""),
    ("ily", "y"), ("ly", ""), ("ies", "y"), ("ied", "y"), ("ed", ""), ("es", ""), ("s", ""),
)


def stem(token: str) -> str:
    """Light, consistent suffix stripping (escalated/escalation -> escalat)."""
    token = IRREGULAR.get(token, token)
    for suffix, repl in _SUFFIXES:
        if len(token) > len(suffix) + 2 and token.endswith(suffix) and not token.endswith("ss"):
            token = token[: -len(suffix)] + repl
            break
    if len(token) > 4 and token.endswith("e"):
        token = token[:-1]
    return token


def content_terms(text: str) -> list[str]:
    """Stemmed tokens without stopwords: the unit used for keyword scoring and support checks."""
    return [stem(t) for t in tokenize(text) if t not in STOPWORDS and len(t) > 1]


def concept_terms(text: str) -> list[str]:
    out: list[str] = []
    for t in tokenize(text):
        if t in STOPWORDS:
            continue
        out.append(stem(t))
        if t in CONCEPTS:
            out.append(stem(CONCEPTS[t]))
    return out


def sentences(text: str) -> list[str]:
    parts: list[str] = []
    for block in re.split(r"\n\s*\n|\n(?=[-*•] |\d+\. )", text):
        block = " ".join(block.split())
        if block:
            parts.extend(s.strip() for s in _SENT.split(block) if s.strip())
    return parts
