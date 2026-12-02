"""Fixtures and the accuracy score for the rule-based CV import.

Every fixture is made AT TEST TIME from CVStand's own demo CVs
(data/demo_resume*.json - fictional people), so no real person's data is
ever committed: PDF and Word exports of ats-t1 (one column) and modern-t2
(sidebar), and .txt files written from the same data (UTF-8, Windows-1256,
UTF-16 without BOM).

SCORE = fields filled correctly / fields the file actually shows. A field
the template does not print (modern-t2 has no tools list, ats-t1 no
references) is not counted against the reader: a check is in the total only
when its expected value appears in the extracted text.
"""
from __future__ import annotations

import json
from pathlib import Path

from app.importer import _key

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ("ats-t1", "modern-t2")


def demo(lang: str) -> dict:
    name = "demo_resume_ar.json" if lang == "ar" else "demo_resume.json"
    d = json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))
    d["lang"] = lang
    return d


_HEADS = {
    "en": ["Summary", "Experience", "Education", "Skills", "Tools", "Languages", "Awards",
           "References"],
    "ar": ["الملخص", "الخبرات", "التعليم", "المهارات", "الأدوات", "اللغات", "الجوائز", "المراجع"],
}


def as_text(d: dict, lang: str) -> str:
    """A plain-text CV the way people type one: name, title, contact lines,
    headings, "Role - Company, Place, start - end", dash bullets."""
    h = _HEADS[lang]
    c = d["contact"]
    L = [d["name"], d["title"], c.get("email", ""), c.get("phone", ""), c.get("address", ""),
         c.get("site", ""), "", h[0], d["summary"], "", h[1]]
    for e in d["experience"]:
        L.append(f'{e["role"]} - {e["company"]}, {e.get("location", "")}, '
                 f'{e["start"]} - {e["end"]}')
        L += ["- " + b for b in e.get("bullets", [])]
        L.append("")
    L.append(h[2])
    for e in d["education"]:
        dates = f'{e["start"]} - {e["end"]}' if e.get("start") else e.get("end", "")
        L.append(f'{e["degree"]}, {e["school"]}, {dates}')
    L += ["", h[3]] + [f'{s["name"]} - {s["level"]}' if s.get("level") else s["name"]
                       for s in d["skills"]]
    L += ["", h[4], ", ".join(d.get("tools", []))]
    L += ["", h[5]] + [f'{x["name"]} - {x["level"]}' for x in d.get("languages", [])]
    L += ["", h[6]] + [f'{x["title"]} - {x["detail"]}' for x in d.get("recognition", [])]
    L += ["", h[7]]
    for r in d.get("references", []):
        L += [r["name"], r["title"], r["phone"], r["email"], ""]
    return "\n".join(L)


SAMPLES = ROOT / "tests" / "fixtures" / "cv_import_samples"
# HELD OUT (Stage 2c): scored, never tuned against (tools/make_cv_import_blind.py)
BLIND = ROOT / "tests" / "fixtures" / "cv_import_blind"
# HELD OUT (Stage 2d): written after the 2d fixes, scored once (tools/make_cv_import_blind2.py)
BLIND2 = ROOT / "tests" / "fixtures" / "cv_import_blind2"


def samples(where: Path = SAMPLES) -> list[tuple[str, str, bytes, dict]]:
    """[(key, filename, bytes, expected fields)] - the fictional CVs in
    layouts that are not CVStand's (tools/make_cv_import_samples.py; the
    held-out set with `where=BLIND`)."""
    expected = json.loads((where / "expected.json").read_text(encoding="utf-8"))
    out = []
    for key, d in expected.items():
        path = next(p for ext in ("pdf", "docx", "txt")
                    if (p := where / f"{key}.{ext}").exists())
        out.append((key, path.name, path.read_bytes(), {**d, "lang": key[:2]}))
    return out


def build(render_pdf=None) -> dict[tuple[str, str], tuple[str, bytes]]:
    """{(lang, label): (filename, bytes)}. PDFs only when `render_pdf` is
    given (it needs Chromium; the caller decides how to run it)."""
    from app.exporters.docx import render_docx
    out = {}
    for lang in ("en", "ar"):
        d = demo(lang)
        for t in TEMPLATES:
            out[(lang, f"docx {t}")] = ("cv.docx", render_docx(d, t))
            if render_pdf is not None:
                out[(lang, f"pdf {t}")] = ("cv.pdf", render_pdf(d, t))
        text = as_text(d, lang)
        out[(lang, "txt utf-8")] = ("cv.txt", text.encode("utf-8"))
        if lang == "ar":
            out[(lang, "txt cp1256")] = ("cv.txt", text.encode("cp1256"))
        else:
            out[(lang, "txt utf-16 no BOM")] = ("cv.txt", text.encode("utf-16-le"))
    return out


# ---- the score ------------------------------------------------------------------------

def _eq(a: str, b: str) -> bool:
    return _key(a or "") == _key(b or "")


def score(expected: dict, got: dict, text: str,
          strict: bool = False) -> tuple[int, int, list[str]]:
    """(correct, total, misses). `text` is what the reader was given.
    `strict` counts every expected value, even one the extracted text lost
    (used on the fictional samples, which print every field)."""
    src = _key(text)
    src_rev = src[::-1]
    shown = lambda v: bool(v) and (strict or _key(v) in src or _key(v) in src_rev or  # noqa: E731
                                   all(_key(w) in src for w in str(v).split()))
    ok = total = 0
    miss: list[str] = []

    def check(label, exp, val):
        nonlocal ok, total
        if not shown(exp):
            return
        total += 1
        if _eq(exp, val):
            ok += 1
        else:
            miss.append(f"{label}: want {exp!r} got {val!r}")

    check("name", expected["name"], got.get("name"))
    check("title", expected["title"], got.get("title"))
    for k in ("email", "phone", "address", "site"):
        check(k, expected["contact"].get(k, ""), got.get("contact", {}).get(k, ""))
    check("summary", expected["summary"], got.get("summary"))

    def best(items, key, want):
        return next((i for i in items if _eq(i.get(key, ""), want)), {})

    for e in expected.get("experience", []):
        g = best(got.get("experience", []), "role", e["role"])
        for k in ("role", "company", "location", "start", "end"):
            check(f"exp.{k}", e.get(k, ""), g.get(k, ""))
        gb = [_key(b) for b in g.get("bullets", [])]
        for b in e.get("bullets", []):
            if shown(b):
                total += 1
                if _key(b) in gb:
                    ok += 1
                else:
                    miss.append(f"exp.bullet: {b[:40]!r}")
    for e in expected.get("education", []):
        g = best(got.get("education", []), "degree", e["degree"])
        for k in ("degree", "school", "start", "end"):
            check(f"edu.{k}", e.get(k, ""), g.get(k, ""))
    for s in expected.get("skills", []):
        g = best(got.get("skills", []), "name", s["name"])
        check("skill", s["name"], g.get("name", ""))
        check("skill.level", s.get("level", ""), g.get("level", ""))
    for t in expected.get("tools", []):
        g = next((x for x in got.get("tools", []) if _eq(x, t)), "")
        check("tool", t, g)
    for x in expected.get("languages", []):
        g = best(got.get("languages", []), "name", x["name"])
        check("lang", x["name"], g.get("name", ""))
        check("lang.level", x.get("level", ""), g.get("level", ""))
    for x in expected.get("recognition", []):
        g = best(got.get("recognition", []), "title", x["title"])
        check("award", x["title"], g.get("title", ""))
        check("award.detail", x.get("detail", ""), g.get("detail", ""))
    for x in expected.get("achievements", []) if strict else []:
        g = best(got.get("achievements", []), "metric", x["metric"])
        for k in ("metric", "label"):
            check(f"chip.{k}", x[k], g.get(k, ""))
    for x in expected.get("references", []):
        g = best(got.get("references", []), "name", x["name"])
        for k in ("name", "title", "phone", "email"):
            check(f"ref.{k}", x.get(k, ""), g.get(k, ""))
    return ok, total, miss


# list section -> the field an entry is recognised by
_ENTRY_KEY = {"experience": "role", "education": "degree", "skills": "name", "tools": None,
              "languages": "name", "recognition": "title", "achievements": "metric",
              "references": "name"}


def extras(expected: dict, got: dict) -> list[str]:
    """WRONG EXTRA entries: what the user would have to DELETE. An entry in
    a list section whose key field matches no expected entry of that section
    (a name read as a language, a sentence read as a skill), and a contact
    field or title filled when the CV has none. A garbled copy of a real
    entry counts too: the reader missed the real one (a miss) AND put a
    wrong one on the page (an extra)."""
    out = []
    for sec, k in _ENTRY_KEY.items():
        want = [_key(x if k is None else x.get(k, "")) for x in expected.get(sec, [])]
        for g in got.get(sec, []):
            v = g if k is None else g.get(k, "")
            if _key(v) not in want:
                out.append(f"{sec}: {v!r}")
    for f in ("email", "phone", "address", "site"):
        v = got.get("contact", {}).get(f, "")
        if v and not expected["contact"].get(f):
            out.append(f"contact.{f}: {v!r}")
    for f in ("name", "title", "summary"):
        if got.get(f) and not expected.get(f):
            out.append(f"{f}: {got[f]!r}")
    return out
