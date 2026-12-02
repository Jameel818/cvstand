"""The rule-based reader: CV text -> CVStand's résumé fields, with no AI.

HOW IT READS (each step one function, in this order):

1. `clean_lines` (textfix.py): placeholders out, right-to-left PDF lines
   repaired.
2. `_sections`: a line that IS a known heading (patterns.HEADINGS, English
   and Arabic) starts a section; "Skills: a, b" starts one with content.
   Lines before the first heading are the "header".
3. `_header_region`: the person's name, title and contact block. Usually the
   header; in a sidebar layout a PDF can put it AFTER other sections (the
   columns come out one after another), so it is found by its contact lines
   (an email, a phone, a "PHONE" label) wherever they are - but never inside
   References, whose emails are other people's.
4. `_rescue_entries`: a two-column PDF can hand the Experience entries to the
   section printed beside them ("EXPERIENCE" then "REFERENCES" then the jobs).
   Dated entries found under the wrong heading go back to Experience.
5. One parser per section. Stat lines ("15+ Years Experience") in the header
   or an Achievements section become `achievements` (four at most). Each returns (items, lines it could not use), and
   every unused line ends in `could_not_place` - nothing is dropped silently.

It never invents: every value is a piece of a line of the CV. Level words
are the exception they are everywhere in CVStand - a level the CV states is
written as CVStand's own word for it (patterns.*_LEVEL_WORDS). The caller
still runs `importer.verbatim_guard` over the result.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from . import patterns as P
from .textfix import clean_lines

# "->", "=>" and a lone "o" are what pasted Word bullets turn into.
_BULLET = re.compile(r"^\s*(?:->|=>|o(?=\s)|[•●▪◦‣∙·\-–—*»>✓✔▸►▷➤➢→■□◆◇○❖✦★]|\d{1,2}[.)])\s+")
_HEADING_FRAME = "=#~*_【】〔〕[]<>«»■◆▪● \t"      # "=== SKILLS ===", boxed headings
_SPLIT_LIST = re.compile(r"\s*(?:[·•|،;]|,(?!\d))\s*")
_SENT_END = re.compile(r"[.!?؟]$")


@dataclass
class Section:
    key: str
    title: str = ""
    lines: list[str] = field(default_factory=list)


# ---- small helpers -------------------------------------------------------------------

def _words(s: str) -> int:
    return len(s.split())


def _is_bullet(s: str) -> bool:
    return bool(_BULLET.match(s))


def _unbullet(s: str) -> str:
    return _BULLET.sub("", s).strip()


def _strip_edges(s: str) -> str:
    return s.strip(" \t,،;:|·•–—-").strip()


def _detect_lang(text: str) -> str:
    ar = len(re.findall(P.ARABIC_LETTER, text))
    lat = len(re.findall(r"[A-Za-z]", text))
    return "ar" if ar > lat else "en"


def _heading(line: str) -> tuple[str, str, str] | None:
    """(key, heading text, inline content) when `line` is a section heading."""
    s = line.strip()
    if not s or len(s) > 70:
        return None
    s = s.strip(_HEADING_FRAME) or s
    n = P.norm(s)
    if n in P.HEADING_OF and _words(n) <= 6:
        return P.HEADING_OF[n], s, ""
    m = re.match(r"^([^:：]{2,40})[:：]\s*(.+)$", s)
    if m and P.norm(m.group(1)) in P.HEADING_OF:
        return P.HEADING_OF[P.norm(m.group(1))], m.group(1).strip(), m.group(2).strip()
    return None


def _contact_label(line: str) -> tuple[str, str] | None:
    """("phone", "") for a bare label line; ("email", "x@y") for "Email: x@y"."""
    s = line.strip()
    n = P.norm(s)
    if n in P.CONTACT_LABELS:
        return P.CONTACT_LABELS[n], ""
    m = re.match(r"^([^:：]{2,25})[:：]\s*(.+)$", s)
    if m and P.norm(m.group(1)) in P.CONTACT_LABELS:
        return P.CONTACT_LABELS[P.norm(m.group(1))], m.group(2).strip()
    return None


def _phones(s: str) -> list[str]:
    out = []
    for m in P.PHONE.finditer(s):
        v = m.group(0).strip(" ().-")
        if P.is_phone(v) and not P.RANGE.search(v) and not P.YEAR_RE.fullmatch(v):
            out.append(v)
    return out


def _contactish(line: str) -> bool:
    return bool(P.EMAIL.search(line) or _contact_label(line) or
                (P.URL.search(line) and _words(line) <= 6) or
                (_phones(line) and _words(line) <= 6))


def _name_like(line: str) -> bool:
    s = line.strip()
    return (bool(s) and _words(s) <= 6 and not re.search(r"\d", s) and not _heading(s)
            and not _contactish(s) and not _SENT_END.search(s) and len(s) <= 60)


def _find_dates(line: str) -> tuple[str, str, str] | None:
    """(start, end, the line without them) - a range first, else one date."""
    m = P.RANGE.search(line)
    if m:
        start, end = m.group("start").strip(), m.group("end").strip()
        return start, end, _date_rest(line, m)
    m = P.SINGLE.search(line)
    if m:
        return "", m.group("date").strip(), _date_rest(line, m)
    return None


def _date_rest(line: str, m: re.Match) -> str:
    """The line without its date: no empty brackets, no lone "from"."""
    rest = (line[:m.start()] + " " + line[m.end():]).strip()
    rest = re.sub(r"\(\s*\)|\[\s*\]", " ", rest).strip()
    return "" if _strip_edges(rest).casefold() in ("from", "since", "من", "منذ") else rest


def _split_parts(s: str) -> list[str]:
    """"Role - Company, Place" -> its parts, on the separators CVs use."""
    parts = re.split(r"\s+(?:[—–|·]|-|at|@|لدى|في شركة)\s+|\s*\|\s*|\s*[—–·]\s*", s)
    return [p for p in (_strip_edges(x) for x in parts) if p]


# ---- 2. sections -------------------------------------------------------------------------

def _sections(lines: list[str]) -> list[Section]:
    secs = [Section("header")]
    for ln in lines:
        h = _heading(ln)
        if h:
            secs.append(Section(h[0], h[1]))
            if h[2]:
                secs[-1].lines.append(h[2])
        else:
            secs[-1].lines.append(ln)
    return secs


# ---- 3. the header (name, title, contact) ---------------------------------------------------

def _header_region(secs: list[Section]) -> list[str]:
    """Take the name/title/contact block out of wherever it is; return it.
    When that block has no name, a two-column layout may have left the
    name and title at the end of the sidebar (`_main_column_head`)."""
    region = _contact_region(secs)
    first = next((x.strip() for x in region if x.strip()), "")
    if not (first and _name_like(first)):
        region = _main_column_head(secs) + region
    return region


def _person_name(s: str) -> bool:
    """2-4 words of letters only, each capitalised (English) - how a
    person's name is printed; a phrase like "Team Coaching" also passes, so
    this is used only together with the position checks of the caller."""
    w = s.split()
    if not 2 <= len(w) <= 4:
        return False
    if P.ARABIC.search(s):
        return bool(re.fullmatch(rf"{P.ARABIC_LETTER}+(?: {P.ARABIC_LETTER}+)+", s.strip()))
    return all(re.fullmatch(r"[A-Z][A-Za-z.'\-]*", x) for x in w)


def _has_level(s: str) -> bool:
    return bool(_level_split(s, "skill", "en")[1] or _level_split(s, "language", "en")[1])


def _main_column_head(secs: list[Section]) -> list[str]:
    """TWO-COLUMN LAYOUTS (Stage 2c). The main column opens with the name and
    the title, but the sidebar is printed first, so those two lines end up
    as the LAST two lines of the last sidebar section, just before the main
    column's first heading (Summary or Experience) - where they became two
    junk "languages". They are taken back only when ALL of this holds:
    exactly the two last lines of that section, the first one a person's
    name, neither one carrying a level word or anything contact-like, and
    the section a sidebar list (not Summary/Experience/Education/References).
    Otherwise nothing moves (the reader never guesses a name)."""
    i = next((k for k, s in enumerate(secs) if s.key in ("summary", "experience")), None)
    if i is None or i < 2:
        return []
    prev = secs[i - 1]
    if prev.key in ("header", "summary", "experience", "education", "references"):
        return []
    rows = [k for k, x in enumerate(prev.lines) if x.strip()]
    if len(rows) < 3:                         # the section must keep entries of its own
        return []
    a, b = rows[-2], rows[-1]
    name, title = prev.lines[a].strip(), prev.lines[b].strip()
    if not (_person_name(name) and _name_like(name) and _name_like(title)) \
            or _has_level(name) or _has_level(title) or _words(title) > 6:
        return []
    prev.lines = prev.lines[:a]
    return [name, title]


def _contact_region(secs: list[Section]) -> list[str]:
    region: list[str] = []
    for s in secs:
        if s.key == "contact":
            region += s.lines
            s.lines = []
    head = secs[0]
    if any(_contactish(x) for x in head.lines) or any(_name_like(x) for x in head.lines):
        region = head.lines + region
        head.lines = []
        if any(_contactish(x) for x in region):
            return region
    # sidebar layout: find the first contact line outside References
    for s in secs[1:]:
        if s.key in ("references",):
            continue
        idx = next((i for i, x in enumerate(s.lines) if P.EMAIL.search(x) or
                    (_contact_label(x) and not _contact_label(x)[1])), None)
        if idx is None:
            continue
        j = idx
        names = []
        k = j - 1
        while k >= 0 and len(names) < 3:
            x = s.lines[k]
            if not x.strip():
                k -= 1
                continue
            if not _name_like(x):
                break
            names.append(k)
            k -= 1
        start = min(names) if names else j
        if len(names) == 3 and not (_words(s.lines[names[2]]) == 1 and
                                    _words(s.lines[names[1]]) == 1):
            start = names[1]               # keep the farthest line in its section
        region = s.lines[start:] + region
        s.lines = s.lines[:start]
        return region
    return region


def _parse_header(region: list[str], out: dict, lang: str) -> list[str]:
    c = out["contact"]
    left: list[str] = []
    names: list[str] = []
    pending = None              # a label line waiting for its value
    seen_contact = False
    for raw in region:
        ln = raw.strip()
        if not ln:
            continue
        lab = _contact_label(ln)
        if lab and not lab[1]:
            pending = lab[0]
            seen_contact = True
            continue
        if lab:
            kind, ln = lab
            pending = kind
        used = False
        for e in P.EMAIL.findall(ln):
            if not c["email"]:
                c["email"] = e
            used = True
        rest = P.EMAIL.sub(" ", ln)
        for u in P.URL.findall(rest):
            _add_url(c, u)
            used = True
        rest = P.URL.sub(" ", rest)
        for ph in _phones(rest):
            if not c["phone"]:
                c["phone"] = ph
            rest = rest.replace(ph, " ")
            used = True
        if used or pending:
            seen_contact = True
            # what is left of a "a@b | 555 | Portside | site" line is the place
            for part in _SPLIT_LIST.split(rest):
                part = re.sub(r"^[A-Za-z]\s*[:：]", "", part.strip())
                part = _strip_edges(_strip_edges(part).strip("() "))
                if len(part) < 2 or P.norm(part) in P.CONTACT_LABELS:
                    continue
                if (pending in (None, "address")) and not c["address"] and _words(part) <= 5 \
                        and not re.search(r"\d", part):
                    c["address"] = part
                elif pending not in ("email", "phone", "site", "social"):
                    left.append(part)
            pending = None
            continue
        if not seen_contact and _name_like(ln) and len(names) < 3:
            names.append(ln)
            continue
        if seen_contact and not c["address"] and _name_like(ln) and _words(ln) <= 4:
            c["address"] = ln             # a bare place among the contact lines
            continue
        left.append(ln)
    _name_title(names, out, left)
    return left


def _add_url(c: dict, u: str) -> None:
    low = u.lower()
    for key, label in P.SOCIAL_SITES.items():
        if key in low:
            c["social"].append({"label": label, "url": u})
            return
    if not c["site"]:
        c["site"] = u
    else:
        c["social"].append({"label": "", "url": u})


def _name_title(names: list[str], out: dict, left: list[str]) -> None:
    if not names:
        return
    if len(names) >= 3 and _words(names[0]) == 1 and _words(names[1]) == 1:
        names = [names[0] + " " + names[1]] + names[2:]
    name = names[0]
    if name.isupper() and not P.ARABIC.search(name):
        name = name.title()           # "WREN ASHWORTH" is a style, not the spelling
    out["name"] = name
    if len(names) > 1:
        out["title"] = names[1]
    left += names[2:]


# ---- stat chips ----------------------------------------------------------------------------

def _chip(line: str, *, marked_only: bool) -> dict | None:
    """{"metric", "label"} when `line` is a figure and a short caption.
    Outside an Achievements section (`marked_only`) the figure must carry a
    mark (+ % x $ K M), so a street number is never a stat."""
    s = _unbullet(line) if _is_bullet(line) else line.strip()
    m = P.CHIP.fullmatch(s)
    if not m:
        return None
    metric, label = m.group("metric").strip(), _strip_edges(m.group("label"))
    if marked_only and not P.CHIP_MARK.search(metric):
        return None
    if P.YEAR_RE.fullmatch(metric) or P.RANGE.search(s) or P.EMAIL.search(s) or P.URL.search(s):
        return None
    if not label or len(label) > 40 or _words(label) > 5 or _SENT_END.search(label) \
            or re.search(r"\d", label):
        return None
    return {"metric": metric, "label": label}


def _take_chips(lines: list[str], chips: list[dict], *, marked_only: bool) -> list[str]:
    """Move up to MAX_CHIPS stat lines into `chips`; return the other lines.
    In an Achievements section a figure may also sit ALONE above its caption."""
    rest, i = [], 0
    while i < len(lines):
        chip, used = _chip(lines[i], marked_only=marked_only), 1
        if not chip and not marked_only and i + 1 < len(lines) \
                and P.CHIP_ALONE.fullmatch(lines[i].strip()):
            chip, used = _chip(lines[i].strip() + " " + lines[i + 1].strip(),
                               marked_only=False), 2
        if chip and len(chips) < P.MAX_CHIPS:
            chips.append(chip)
            i += used
            continue
        rest.append(lines[i])
        i += 1
    return rest


# ---- 4. entries printed under the wrong heading -------------------------------------------

def _rescue_entries(secs: list[Section]) -> None:
    exp = [s for s in secs if s.key == "experience"]
    if not exp or any(x.strip() for x in exp[0].lines):
        return
    for s in secs:
        if s.key in ("experience", "education", "header"):
            continue
        for i, x in enumerate(s.lines):
            m = P.RANGE.search(x)
            if m and _strip_edges(x[:m.start()] + x[m.end():]):
                exp[0].lines = s.lines[i:]
                s.lines = s.lines[:i]
                return


# ---- 5. section parsers ----------------------------------------------------------------------

def _body_lines(lines: list[str], source: str) -> list[str]:
    """Bullets out of body lines: markers stripped, PDF line-wraps joined,
    paragraphs of several sentences split one sentence per bullet."""
    rows = [x for x in lines if x.strip()]
    if not rows:
        return []
    widest = max(len(x) for x in rows)
    merged: list[str] = []
    for x in rows:
        marked = _is_bullet(x)
        t = _unbullet(x) if marked else x.strip()
        if merged and not marked and source == "pdf":
            prev = merged[-1]
            if (t[:1].islower() or (not _SENT_END.search(prev) and not prev.endswith(":")
                                    and len(prev) >= 0.6 * widest)):
                merged[-1] = prev + " " + t
                continue
        merged.append(t)
    out = []
    for m in merged:
        out += [p.strip() for p in re.split(r"(?<=[.!?؟])\s+(?=[A-Z" + P.ARABIC_LETTER[1:-1] + r"])", m)
                if p.strip()]
    return out


def _entries(lines: list[str]) -> list[dict]:
    """Group lines into dated entries: {head: [...], start, end, body: [...]}.
    A line with a date and text starts an entry (its text is the head, the
    next short line its second head line). A line that is ONLY a date closes
    the head made of the short lines just before it."""
    entries: list[dict] = []
    pending: list[str] = []
    want_second = False
    # DATES FIRST (a Word table with the dates in the first column): when the
    # section opens with a line that is only a date, each such line OPENS an
    # entry and the short lines after it are its head.
    first = next((x.strip() for x in lines if x.strip()), "")
    d0 = _find_dates(first) if not _is_bullet(first) else None
    dates_lead = bool(d0) and not _strip_edges(d0[2])
    for raw in lines:
        x = raw.strip()
        if not x:
            continue
        d = _find_dates(x) if not _is_bullet(x) else None
        if d and _words(x) <= 16:
            start, end, rest = d
            rest = _strip_edges(rest)
            if dates_lead and not rest:
                entries.append({"head": [], "start": start, "end": end, "body": [],
                                "orphans": []})
                want_second = False
            elif rest:
                entries.append({"head": [rest], "start": start, "end": end, "body": [],
                                "orphans": pending})
                pending = []
                want_second = True
            else:
                # a date alone closes a head: the short lines just before it
                src = entries[-1]["body"] if entries else pending
                head = []
                while src and len(head) < 2 and _words(src[-1]) <= 8 and \
                        not _SENT_END.search(src[-1]) and not _is_bullet(src[-1]):
                    head.insert(0, src.pop())
                orphans = [] if entries else list(pending)
                entries.append({"head": head, "start": start, "end": end, "body": [],
                                "orphans": orphans})
                pending = []
                want_second = False
            continue
        if not entries:
            pending.append(x)
            continue
        e = entries[-1]
        if dates_lead and len(e["head"]) < 2 and not e["body"] and _words(x) <= 10 \
                and not _is_bullet(x) and not _SENT_END.search(x):
            e["head"].append(x)
            continue
        if want_second and _words(x) <= 8 and not _is_bullet(x) and not _SENT_END.search(x):
            e["head"].append(x)
            want_second = False
            continue
        want_second = False
        e["body"].append(x)
    if pending and not entries:
        return [{"head": [], "start": "", "end": "", "body": [], "orphans": pending}]
    return entries


def _company_location(s: str) -> tuple[str, str]:
    parts = [p for p in (_strip_edges(x) for x in re.split(r"\s*[,،·|]\s*|\s+[-–—]\s+", s)) if p]
    if len(parts) >= 2 and _words(parts[-1]) <= 3 and not re.search(r"\d", parts[-1]):
        return ", ".join(parts[:-1]), parts[-1]
    return _strip_edges(s), ""


def _experience(lines: list[str], source: str, left: list[str]) -> list[dict]:
    out = []
    for e in _entries(lines):
        left += e.get("orphans", [])
        if not e["head"]:
            left += e["body"]
            continue
        parts = _split_parts(e["head"][0])
        role = parts[0] if parts else ""
        company = location = ""
        if len(parts) > 1:
            company, location = _company_location(", ".join(parts[1:]))
            if len(e["head"]) > 1:
                location = location or _strip_edges(e["head"][1])
        elif len(e["head"]) > 1:
            company, location = _company_location(e["head"][1])
        out.append({"role": role, "company": company, "location": location,
                    "start": e["start"], "end": e["end"],
                    "bullets": _body_lines(e["body"], source)})
    return out


_GPA = re.compile(r"(?:gpa|grade|المعدل(?: التراكمي)?)\s*[:：]?\s*(\d(?:[.,]\d{1,2})?)", re.I)


def _education(sec: Section, source: str, left: list[str], recog: list[dict]) -> list[dict]:
    combined = any(w in P.norm(sec.title) for w in ("certif", "شهادات", "الشهادات", "award"))
    out = []
    for e in _entries(sec.lines):
        left += e.get("orphans", [])
        if not e["head"]:
            left += e["body"]
            continue
        parts = []
        for h in e["head"]:
            parts += _split_parts(re.sub(r"\s*,\s*$", "", h))
        if len(parts) == 1 and re.search(r"[,،]", parts[0]):
            # "Degree, School" typed on one line
            parts = [p for p in (_strip_edges(x) for x in re.split(r"\s*[,،]\s*", parts[0], 1))
                     if p]
        deg_i = next((i for i, p in enumerate(parts) if P.DEGREE.search(p)), None)
        if combined and deg_i is None:
            title = parts[0] if parts else ""
            detail = ", ".join(parts[1:] + [d for d in (e["start"], e["end"]) if d])
            recog.append({"title": title, "detail": detail})
            continue
        di = deg_i if deg_i is not None else 0
        degree = parts[di] if parts else ""
        school = ", ".join(p for i, p in enumerate(parts) if i != di)
        body = _body_lines(e["body"], source)
        gpa = ""
        for b in list(body):
            m = _GPA.search(b)
            if m:
                gpa = m.group(1)
                if _strip_edges(_GPA.sub("", b)) == "":
                    body.remove(b)
        out.append({"degree": degree, "school": school, "start": e["start"], "end": e["end"],
                    "gpa": gpa, "bullets": body})
    return out


def _level_split(item: str, kind: str, lang: str) -> tuple[str, str]:
    """"Brand Systems Expert" -> ("Brand Systems", "Expert"); also
    "Python (Advanced)", "English - Native", and glued Arabic PDF text
    "الاتجاه الفنيخبير". Returns (name, CVStand level word or "")."""
    table = P.SKILL_LEVEL_WORDS if kind == "skill" else P.LANGUAGE_LEVEL_WORDS
    s = item.strip()
    m = re.match(r"^(.+?)\s*[(\[]\s*([^)\]]+)\s*[)\]]$", s)
    if m:
        for lg in ("en", "ar"):
            if P.norm(m.group(2)) in table[lg]:
                return _strip_edges(m.group(1)), P.level_word(kind, table[lg][P.norm(m.group(2))],
                                                              lang)
    m = re.match(r"^(.+?)\s*[:：\-–—|/]\s*(.+)$", s)
    if m:
        for lg in ("en", "ar"):
            if P.norm(m.group(2)) in table[lg]:
                return _strip_edges(m.group(1)), P.level_word(kind, table[lg][P.norm(m.group(2))],
                                                              lang)
    # English words that are often PART of a skill ("Visual Basic", "Good
    # Manufacturing Practice") count as a level only after a separator.
    weak = {"basic", "good", "professional", "master", "competent", "novice"}
    # longest tail first: "اللغة الأم" before "الأم"
    for j in range(max(1, len(s) - 24), len(s)):
        tail, head = s[j:], s[:j]
        n = P.norm(tail)
        for lg in ("en", "ar"):
            if n not in table[lg] or not head.strip():
                continue
            glued = not head.endswith(" ")
            if lg == "en":
                if glued or n in weak or not tail[:1].isalpha():
                    continue
            else:
                if glued and not re.search(P.ARABIC_LETTER + "$", head):
                    continue
                if head.rstrip().endswith("ال"):      # "التصميم الأساسي" is a name
                    continue
            return _strip_edges(head), P.level_word(kind, table[lg][n], lang)
    return s, ""


_PCT = re.compile(r"^(.*?)\s*(\d{1,3})\s*%$")


def _skills(lines: list[str], lang: str, left: list[str]) -> list[dict]:
    out: list[dict] = []
    for raw in lines:
        x = _unbullet(raw) if _is_bullet(raw) else raw.strip()
        if not x:
            continue
        m = _PCT.match(x)
        if m and not m.group(1).strip():
            if out and "percent" not in out[-1]:
                out[-1]["percent"] = min(100, int(m.group(2)))
            else:
                left.append(x)
            continue
        items = _SPLIT_LIST.split(x) if _SPLIT_LIST.search(x) else [x]
        for it in items:
            it = _strip_edges(it)
            if not it or _lone_level(it, out, "skill", lang):
                continue
            pct = None
            m = _PCT.match(it)
            if m:
                it, pct = m.group(1).strip(), min(100, int(m.group(2)))
            name, level = _level_split(it, "skill", lang)
            if not name or _words(name) > 8:
                left.append(it)
                continue
            row = {"name": name, "level": level}
            if pct is not None:
                row["percent"] = pct
            out.append(row)
    return out


def _lone_level(item: str, rows: list[dict], kind: str, lang: str) -> bool:
    """A line that is ONLY a level word (the second cell of a table row)
    belongs to the row above it, if that one has no level yet."""
    table = P.SKILL_LEVEL_WORDS if kind == "skill" else P.LANGUAGE_LEVEL_WORDS
    n = P.norm(item)
    for lg in ("en", "ar"):
        if n in table[lg] and rows and not rows[-1]["level"]:
            rows[-1]["level"] = P.level_word(kind, table[lg][n], lang)
            return True
    return False


def _tools(lines: list[str], left: list[str]) -> list[str]:
    out = []
    for raw in lines:
        x = _unbullet(raw) if _is_bullet(raw) else raw.strip()
        for it in re.split(_SPLIT_LIST.pattern + r"|\s+/\s+", x):
            it = _strip_edges(it)
            if it and _words(it) <= 6:
                out.append(it)
            elif it:
                left.append(it)
    return out


def _languages(lines: list[str], lang: str, left: list[str]) -> list[dict]:
    out = []
    for raw in lines:
        x = _unbullet(raw) if _is_bullet(raw) else raw.strip()
        if not x:
            continue
        for it in (_SPLIT_LIST.split(x) if _SPLIT_LIST.search(x) else [x]):
            it = _strip_edges(it)
            if not it or _lone_level(it, out, "language", lang):
                continue
            name, level = _level_split(it, "language", lang)
            if name and _words(name) <= 4:
                out.append({"name": name, "level": level})
            else:
                left.append(it)
    return out


def _recognition(lines: list[str], left: list[str]) -> list[dict]:
    rows = [(_unbullet(x) if _is_bullet(x) else x.strip()) for x in lines]
    rows = [x for x in rows if x]
    out, i = [], 0
    while i < len(rows):
        x = rows[i]
        m = (re.match(r"^(.+?)\s+[—–\-|]\s+(.+)$", x)
             # "Title (2023)" and "Title, Issuer, 2022": the year marks the detail
             or re.match(rf"^(.+?)\s*\(([^()]*{P.YEAR}[^()]*)\)$", x)
             or re.match(rf"^([^,،]+)[,،]\s*([^,،]+[,،]\s*{P.YEAR})$", x))
        if m:
            out.append({"title": _strip_edges(m.group(1)), "detail": m.group(2).strip()})
            i += 1
            continue
        nxt = rows[i + 1] if i + 1 < len(rows) else None
        if nxt and not P.YEAR_RE.search(x) and (P.YEAR_RE.search(nxt) or _words(nxt) <= 6) \
                and not re.match(r"^(.+?)\s+[—–\-|]\s+(.+)$", nxt):
            out.append({"title": x, "detail": nxt})
            i += 2
            continue
        out.append({"title": x, "detail": ""})
        i += 1
    return out


_ON_REQUEST = re.compile(r"available (?:up)?on request|upon request|عند الطلب", re.I)


def _references(lines: list[str], left: list[str]) -> list[dict]:
    out: list[dict] = []
    cur: dict | None = None
    for raw in lines:
        x = raw.strip()
        if not x:
            continue
        if _ON_REQUEST.search(x):
            left.append(x)
            continue
        emails = P.EMAIL.findall(x)
        phones = _phones(P.EMAIL.sub(" ", x))
        text = _strip_edges(P.EMAIL.sub(" ", x))
        for ph in phones:
            text = _strip_edges(text.replace(ph, " "))
        text = re.sub(r"\s+", " ", text)
        lab = _contact_label(text)
        if lab:
            text = lab[1]
        if text and (cur is None or (cur["name"] and (cur["title"] or cur["phone"] or
                                                      cur["email"]))):
            cur = {"name": "", "title": "", "phone": "", "email": ""}
            out.append(cur)
        if cur is None:
            cur = {"name": "", "title": "", "phone": "", "email": ""}
            out.append(cur)
        if text:
            if not cur["name"]:
                cur["name"] = text
            elif not cur["title"]:
                cur["title"] = text
            else:
                left.append(text)
        if emails and not cur["email"]:
            cur["email"] = emails[0]
        if phones and not cur["phone"]:
            cur["phone"] = phones[0]
    return [r for r in out if r["name"]]


# ---- the reader ---------------------------------------------------------------------------

def empty_fields() -> dict[str, Any]:
    return {"name": "", "title": "", "summary": "",
            "contact": {"email": "", "phone": "", "address": "", "site": "", "social": []},
            "achievements": [],
            "experience": [], "education": [], "skills": [], "tools": [], "languages": [],
            "recognition": [], "references": []}


def read(text: str, lang: str = "en", source: str = "text") -> tuple[dict, list[str]]:
    """(résumé fields incl. "lang", lines it could not place)."""
    lines = clean_lines(text, source)
    cv_lang = _detect_lang(text) if text.strip() else lang
    secs = _sections(lines)
    _rescue_entries(secs)
    out = empty_fields()
    unplaced: list[str] = []
    region = _take_chips(_header_region(secs), out["achievements"], marked_only=True)
    secs[0].lines = _take_chips(secs[0].lines, out["achievements"], marked_only=True)
    head_left = _parse_header(region, out, cv_lang)
    if head_left:
        unplaced.append("\n".join(head_left))
    for s in secs:
        left: list[str] = []
        body = [x for x in s.lines]
        if s.key == "header":
            left += [x for x in body if x.strip()]
        elif s.key == "summary":
            paras = [x.strip() for x in body if x.strip()]
            text_ = " ".join(paras)
            out["summary"] = (out["summary"] + " " + text_).strip() if out["summary"] else text_
        elif s.key == "experience":
            out["experience"] += _experience(body, source, left)
        elif s.key == "education":
            out["education"] += _education(s, source, left, out["recognition"])
        elif s.key == "skills":
            out["skills"] += _skills(body, cv_lang, left)
        elif s.key == "tools":
            out["tools"] += _tools(body, left)
        elif s.key == "languages":
            out["languages"] += _languages(body, cv_lang, left)
        elif s.key == "recognition":
            out["recognition"] += _recognition(body, left)
        elif s.key == "references":
            out["references"] += _references(body, left)
        elif s.key == "achievements":
            left += _take_chips([x.strip() for x in body if x.strip()], out["achievements"],
                                marked_only=False)
        else:                                     # other
            left += [x.strip() for x in body if x.strip()]
        left = [x for x in left if x and x.strip()]
        if left:
            label = s.title if s.key != "header" else ""
            unplaced.append((label + ":\n" if label else "") + "\n".join(left))
    out["lang"] = cv_lang
    return out, unplaced
