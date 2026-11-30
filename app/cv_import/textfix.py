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

What CANNOT be repaired (stated, not guessed at): two Arabic text boxes glued
with no space and no known word at the seam ("الاتجاه الفنيخبير" is split only
because "خبير" is a known level word, by the skills reader); the order of
items in a reversed list (a "·" list comes out last-to-first - the items are
right, the order is not); a number in the middle of a sentence that has more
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


def repair_rtl_line(line: str) -> str:
    """One PDF line with Arabic in it, runs put back in reading order."""
    if not ARABIC.search(line):
        return line
    s = line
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
        lines = [repair_rtl_line(ln) for ln in lines]
        # a date-only line ("2015 – 2013") has no Arabic letter to trigger the
        # repair above, but in an Arabic PDF it is reversed all the same
        if len(re.findall(_A, text)) > len(re.findall(r"[A-Za-z]", text)):
            lines = [swap_ranges(ln) for ln in lines]
    return lines
