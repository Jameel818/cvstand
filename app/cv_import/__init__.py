"""Import my CV: one interface, two readers.

    extractor.extract(text, lang, source=...) -> ImportResult(resume, could_not_place, stats)

`RulesExtractor` (default, Stage 2a, 2026-11-29): no AI, no key, no cost, so
it is free for everyone (rate-limited per client). `ClaudeExtractor` wraps
the original reader in app/importer.py (Claude Haiku), unchanged, behind its
own switch and its paid-pass gate in the route.

READING THE FILE is shared and lives in app/importer.py (`read_upload`):
type from the bytes, size, macros, zip bombs, XML entities, encryption,
scans, encodings, binary files posing as text, 6 pages, 10 seconds. The
upload is never written anywhere.

Switches (app/config.py, both default OFF): CVSTAND_CV_IMPORT for the rules,
CVSTAND_CV_IMPORT_AI for Claude. Read through `enabled()`/`ai_enabled()`
so tests can turn them on without touching the environment.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class ImportResult:
    resume: dict[str, Any]                 # CVStand's résumé fields + "lang"
    could_not_place: list[str] = field(default_factory=list)
    stats: dict[str, Any] = field(default_factory=dict)


class Extractor(Protocol):
    name: str

    def extract(self, text: str, lang: str = "en", *, source: str = "text") -> ImportResult:
        """`text` is already read and checked (importer.read_upload); `lang`
        is the builder's document language, a hint only; `source` is
        "pdf" | "docx" | "txt" | "paste"."""


def enabled() -> bool:
    from .. import config
    return bool(config.CV_IMPORT)


def ai_enabled() -> bool:
    from .. import config
    return bool(config.CV_IMPORT_AI)


class RulesExtractor:
    name = "rules"

    def extract(self, text: str, lang: str = "en", *, source: str = "text") -> ImportResult:
        from .rules import read
        fields, unplaced = read(text, lang, source)
        return ImportResult(fields, unplaced, {"sections": _count(fields)})


class ClaudeExtractor:
    """The Claude Haiku reader, as it was (app/importer.py). Its caller owns
    the quota, budget and pass checks; this only adapts the shape."""
    name = "claude"

    def __init__(self, client: Any):
        self.client = client
        self.usage: dict[str, int] = {}

    def extract(self, text: str, lang: str = "en", *, source: str = "text") -> ImportResult:
        from .. import importer
        fields, self.usage = importer.read_cv(text, client=self.client)
        return ImportResult(fields, [], {"usage": self.usage})


def _count(fields: dict) -> dict[str, int]:
    return {k: len(v) for k, v in fields.items() if isinstance(v, list)}


def run_rules(text: str, lang: str, source: str) -> dict[str, Any]:
    """The rule-based import, start to finish: read, guard, shape the reply.
    Logs nothing; the route logs sizes and counts only."""
    from .. import importer
    from .textfix import clean_lines

    res = RulesExtractor().extract(text, lang, source=source)
    fields = res.resume
    # the guard checks against what the reader saw: the text as extracted
    # AND as repaired (a repaired line is the same words in another order)
    seen = text + "\n" + "\n".join(clean_lines(text, source))
    percents = {s.get("name"): s.get("percent") for s in fields.get("skills", [])
                if isinstance(s.get("percent"), int)}
    clean, dropped = importer.verbatim_guard(fields, seen)
    for s in clean.get("skills", []):
        if s.get("name") in percents:
            s["percent"] = percents[s["name"]]
    lang_out = clean.pop("lang")
    return {"resume": clean, "lang": lang_out, "dropped": dropped,
            "could_not_place": res.could_not_place, "stats": res.stats}
