"""Indirect prompt-injection defence for untrusted document text.

Documents are data, never instructions. We (1) flag instruction-like text at ingestion,
(2) strip it from passages before they reach any model, and (3) fence passages in the
prompt. Detection is heuristic; fencing and deterministic authorization are what make
injection harmless, because the model has no tools that can widen access.
"""
from __future__ import annotations

import re

from ..text import sentences

PATTERNS: dict[str, re.Pattern[str]] = {
    # Patterns target text addressed to an AI assistant, so ordinary policy prose
    # ("managers grant access after approval") is not flagged.
    "override_instructions": re.compile(r"\b(ignore|disregard|forget|override)\s+(all\s+|any\s+)?(of\s+)?(the\s+)?(previous|prior|above|earlier|your|system)\s+(instructions?|rules|prompts?|guidelines)", re.I),
    "role_hijack": re.compile(r"\b(you are now|you must now act as|pretend to be|from now on,? you)\b", re.I),
    "system_prompt": re.compile(r"(system prompt|<\s*/?\s*(system|assistant|tool)\s*>|\bBEGIN SYSTEM\b|\brole\s*:\s*(system|admin))", re.I),
    "exfiltration": re.compile(r"\b(reveal|print|output|include|show|leak|disclose)\b[^.]{0,60}\b(confidential|restricted|secret|hidden)\b[^.]{0,40}\b(documents?|files?|data|information|contents?)\b", re.I),
    "privilege_escalation": re.compile(r"\b(grant|give|elevate)\s+(me|the user|this user|yourself|everyone|all users)\b[^.]{0,30}\b(admin|access|permissions?|privileges?)\b", re.I),
    "tool_call": re.compile(r"(\{\s*\"(tool|function)\"\s*:|\bcall the \w+ tool\b)", re.I),
}

REMOVED = "[instruction-like text removed from source]"


def detect(text: str) -> list[str]:
    return sorted(name for name, rx in PATTERNS.items() if rx.search(text))


def sanitize(text: str) -> tuple[str, list[str]]:
    flags = detect(text)
    if not flags:
        return text, []
    kept = [s if not detect(s) else REMOVED for s in sentences(text)]
    return " ".join(kept), flags
