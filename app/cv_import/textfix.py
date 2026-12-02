"""Clean-ups between the extracted text and the rule-based reader.

Letter-spaced titles ("C R E AT I V E  L E A D") are already joined by the READ
stage (importer._unletterspace), because only the raw PDF text still has the
wider gap between words.

RIGHT-TO-LEFT PDF LINES. pypdf returns Arabic letters in the right (logical)
order, but a line that mixes Arabic with a number or a Latin word comes out
with the runs in VISUAL order inside each text box. Measured on CVStand's own
Arabic exports (2026-11-29), and what is repaired here:

  * glued runs      "حتى الآن2021", "دولار.3.2تدير"  -> a space between them
  * reversed range  "2021 – 2017"                     -> "2017 – 2021"
  * moved year      "مديرة إبداعية – حتى الآن2021"     -> "مديرة إبداعية 2021 – حتى الآن"
  * moved number    "مليون دولار. 3.2 تدير ... قدرها"   -> "تدير ... قدرها 3.2 مليون دولار."
  * leading number  "— مصمم بقيادتها14"               -> "14 — مصمم بقيادتها"
  * trailing year   "2023 جائزة ... للتصميم،"          -> "جائزة ... للتصميم، 2023"
  * glued boxes     "...البصريماجستير ..."             -> split before a degree word
  (2c, 2026-12-02)
  * Arabic digits   "٠٠٢"  (pypdf prepends them like letters) -> "٢٠٠"
  * stat strip      "مشروع٢٠٠+ سنة خبرة١٢+"            -> "+٢٠٠ مشروع" / "+١٢ سنة خبرة"
  * final mark      ".قادت تصميم ..."                   -> "قادت تصميم ....": a sentence's
                    last "." is its own drawn run; once it lands first, line-wrap joining
                    glued the next bullet on (unmarked bullets merged)
  * label last      "+962 7 ... :الهاتف"                -> "الهاتف: +962 7 ..."
  * "·" list        "دبي· ديوان للتصميم"                -> "ديوان للتصميم · دبي" (the glued
                    dot shows the runs came last-to-first; only all-Arabic items)
  The "+" and the ":" themselves were DROPPED by pypdf until importer._page_text.

What CANNOT be repaired (stated, not guessed at): two Arabic text boxes glued
with no space and no known word at the seam ("الاتجاه الفنيخبير" is split only
because "خبير" is a known level word, by the skills reader); the order of
a reversed list whose items are not all Arabic (a "·" list comes out
last-to-first); a number in the middle of a sentence that has more
than one embedded number run.

Only PDF text gets these repairs: in Word or typed text "2021م" is correct as
written and must be left alone.
"""
from __future__ import annotations

import re

from .patterns import ARABIC, PLACEHOLDERS, PRESENT, YEAR, norm

_A = r"[ء-يٮ-ۓ]"  # an Arabic letter
_LTR = r"[0-9A-Za-z$%×]"
_NUM = r"[$]?\d[\d.,]*(?:[%×MKkm+]|M\b)?"
_DEGREE_AR = r"(?:بكالوريوس|ماجستير|دكتوراه|دبلوم|ليسانس)"
_AW = r"[ء-ي]+(?: [ء-ي]+)*"       # Arabic words, nothing else


def drop_placeholders(lines: list[str]) -> list[str]:
    """CVStand's empty-photo box ("PORTRAIT" / "PLACEHOLDER", "صورة" /
    "شخصية") and its kin, alone on their lines. Removed only as a pair or
    as the whole phrase, so a real line that happens to read "Portrait" in
    the middle of a CV survives."""
    out, i = [], 0
    while i < len(lines):
        cur = norm(lines[i])
        nxt = norm(lines[i + 1]) if i + 1 < len(lines) else None
        if nxt is not None and cur and nxt and f"{cur} {nxt}" in PLACEHOLDERS:
            i += 2
            continue
        if cur in PLACEHOLDERS and " " in cur:
            i += 1
            continue
        out.append(lines[i])
        i += 1
    return out


def _swap_range(m: re.Match) -> str:
    a, sep, b = m.group(1), m.group(2), m.group(3)
    try:
        if int(a) > int(b):
            return f"{b}{sep}{a}"
    except ValueError:
        pass
    return m.group(0)


_AR_DIGITS = re.compile(r"[٠-٩۰-۹](?:[٠-٩۰-۹٫٬.,]*[٠-٩۰-۹])?")
# a stat strip: "label" glued to its figure and the figure's mark, several
# per line ("مشروع٢٠٠+ سنة خبرة١٢+") - see repair_rtl_line
_STRIP_CHUNK = re.compile(rf"\s*((?:{_A}+ ?){{1,4}}?)(\d[\d.,٫٬]*|[٠-٩][٠-٩.,٫٬]*)([+%٪])")


def _fix_ar_digits(s: str) -> str:
    """pypdf files Arabic-Indic digits as right-to-left letters and PREPENDS
    each one, so a run drawn "٢٠٠" comes out "٠٠٢". Always in PDF text
    (measured 2026-12-02); never in Word or typed text."""
    return _AR_DIGITS.sub(lambda m: m.group(0)[::-1], s)


def _split_stat_strip(s: str) -> str:
    """A row of figures ("+٢٠٠ مشروع", "+١٢ سنة خبرة") printed side by side
    comes out as one glued line, each label FIRST and its "+" LAST (a
    leading "+" is drawn to the right of the number). Only when the WHOLE
    line is such chunks and every figure carries a mark; one chip per line."""
    pos, chunks = 0, []
    for m in _STRIP_CHUNK.finditer(s):
        if m.start() != pos or re.fullmatch(YEAR, m.group(2)):
            return s
        label, fig, mark = m.group(1).strip(), m.group(2), m.group(3)
        # "label95%" alone is a skill bar (name, then its percent): only the
        # "+" moves; a "%" stays after its figure and the label first
        chunks.append(f"+{fig} {label}" if mark == "+" else f"{label} {fig}{mark}")
        pos = m.end()
    if not chunks or s[pos:].strip() or (len(chunks) == 1 and not chunks[0].startswith("+")):
        return s
    return "\n".join(chunks)


def _unreverse_dot_list(s: str) -> str:
    """"دبي· ديوان للتصميم": items joined by " · " are drawn as separate runs
    and come out LAST-TO-FIRST; the tell is the dot glued to the item before
    it. Put back as "ديوان للتصميم · دبي" (company · place, as printed)."""
    items = re.split(r"(?<=\S)· ", s)
    if len(items) < 2 or not all(re.search(_A, x) for x in items):
        return s
    return " · ".join(x.strip() for x in reversed(items))


def repair_rtl_line(line: str) -> str:
    """One PDF line with Arabic in it, runs put back in reading order. May
    return several lines joined by "\\n" (a stat strip)."""
    if not ARABIC.search(line):
        return line
    s = _fix_ar_digits(line)
    strip = _split_stat_strip(s)
    if strip != s:
        return strip
    s = _unreverse_dot_list(s)
    # "(العربية )اللغة الأم", "الإنجليزية )بطلاقة(" : the brackets around an Arabic
    # word come out mirrored or moved (2d); only when everything else is Arabic words
    m = (re.fullmatch(rf"\(\s*({_AW})\s*\)\s*({_AW})", s) or
         re.fullmatch(rf"({_AW})\s*\)\s*({_AW})\s*\(", s))
    if m:
        s = f"{m.group(1)} ({m.group(2)})"
    # ".الجملة" : a sentence's final mark drawn as its own run lands first
    s = re.sub(rf"^([.!؟،:؛])\s*(?={_A})(.+)$", r"\2\1", s)
    # "+962 7 5550 1234 :الهاتف" : a "label: value" line with a left-to-right
    # value comes out value first, the colon stuck to the label
    m = re.fullmatch(rf"([^{_A[1:-1]}]+?)\s*:\s*((?:{_A}+\s?){{1,3}})", s)
    if m and re.search(r"[0-9A-Za-z]", m.group(1)):
        s = f"{m.group(2).strip()}: {m.group(1).strip()}"
    # glued runs: Arabic letter|digit/Latin seams, and ".3.2" after a word
    s = re.sub(rf"(?<={_A})(?={_LTR})", " ", s)
    s = re.sub(rf"(?<=[0-9A-Za-z%×])(?={_A})", " ", s)
    s = re.sub(rf"(?<={_A})([.،؛!؟])(?=\d)", r"\1 ", s)
    # two boxes glued, the second starting with a degree word
    s = re.sub(rf"(?<={_A})(?={_DEGREE_AR})", " | ", s)
    s = re.sub(r"\s+", " ", s).strip()
    # reversed year range
    s = re.sub(rf"({YEAR})(\s*[–—\-]\s*)({YEAR})", _swap_range, s)
    # "... – حتى الآن 2021" : the start year went to the far end
    s = re.sub(rf"\s*[–—\-]\s*({PRESENT})\s+({YEAR})\s*$", r" \2 – \1", s)
    # "— label 14" : a stat's number went to the far end
    m = re.fullmatch(rf"[–—\-]\s*(.+?)\s+({_NUM})", s)
    if m and ARABIC.search(m.group(1)) and not re.search(r"\d", m.group(1)):
        s = f"{m.group(2)} — {m.group(1)}"
    # "2023 label، " : the trailing year came first
    m = re.fullmatch(rf"({YEAR})\s+(.+[،,])", s)
    if m and ARABIC.search(m.group(2)):
        s = f"{m.group(2)} {m.group(1)}"
    # "end. NUM start" : a sentence whose single number split it in two. The
    # cue is a sentence END before the number while the line itself does not
    # end one - in reading order the number sits mid-sentence instead.
    m = re.fullmatch(rf"([^\d]+?)\s+({_NUM})\s+([^\d]+)", s)
    if m and ARABIC.search(m.group(1)) and ARABIC.search(m.group(3)) \
            and re.search(r"[.!؟](?:\s|$)", m.group(1)) \
            and not re.search(r"[.!؟]\s*$", m.group(3)):
        s = f"{m.group(3).strip()} {m.group(2)} {m.group(1).strip()}"
    return s


def repair_rtl_value(s: str) -> str:
    """A VALUE cut from a right-to-left PDF line (2d: the text after a
    Europass label). "، طرابلس 9 شارع الكرمة": a value with ONE number in the
    middle comes out as its three runs last-to-first, the comma that followed
    the number now first. Put back as "شارع الكرمة 9، طرابلس". Nothing else
    is touched."""
    m = re.fullmatch(rf"([،,])\s*({_AW})\s+(\d+)\s+({_AW})", s.strip())
    if not m:
        return s
    return f"{m.group(4)} {m.group(3)}{m.group(1)} {m.group(2)}"


# Some PDF writers (Chromium printing in Arial, measured 2026-11-30) map the
# Arabic yeh and heh glyphs back to their PERSIAN/URDU code points (U+06CC,
# U+06BE, U+06C1). They look the same and match nothing - no heading, no
# level word. A text with letters only Persian or Urdu uses is left alone.
_NOT_ARABIC_TEXT = re.compile("[پچژگٹڈڑںے]")


def fold_persian_forms(line: str) -> str:
    line = line.replace("ھ", "ه").replace("ہ", "ه")
    # inside a word it is a dotted yeh; at a word's end its dotless shape is
    # how an alef maqsura (U+0649) was drawn
    line = re.sub("ی(?=[ء-ْی])", "ي", line)
    return line.replace("ی", "ى")


def swap_ranges(line: str) -> str:
    """A year range written high-to-low is a right-to-left PDF artefact
    (Arabic documents only - see clean_lines)."""
    return re.sub(rf"({YEAR})(\s*[–—\-]\s*)({YEAR})", _swap_range, line)


def clean_lines(text: str, source: str) -> list[str]:
    """The text as lines, ready for the reader. Blank lines are kept (they
    separate entries in Word and text files)."""
    lines = [ln.strip() for ln in text.split("\n")]
    lines = drop_placeholders(lines)
    if source == "pdf":
        if not _NOT_ARABIC_TEXT.search(text):
            lines = [fold_persian_forms(ln) for ln in lines]
        lines = [part for ln in lines for part in repair_rtl_line(ln).split("\n")]
        # a date-only line ("2015 – 2013") has no Arabic letter to trigger the
        # repair above, but in an Arabic PDF it is reversed all the same
        if len(re.findall(_A, text)) > len(re.findall(r"[A-Za-z]", text)):
            lines = [swap_ranges(ln) for ln in lines]
    return lines
