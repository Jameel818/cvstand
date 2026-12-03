# CV Import (rule-based) — Stage 1 plan, 2026-11-29

Status: PLAN ONLY, waiting for owner approval. Branch `feature/cv-import` (from feature/photos 2234aba).

## What already exists (run 10, 2026-10-18)
- `app/importer.py`: READ stage (type from bytes + extension, 5 MB, macro/.docm refusal, zip-bomb
  sum check, XXE-safe lxml, DOCTYPE/ENTITY refusal, pypdf, encrypted + scanned refusal, NFKC for
  Arabic presentation forms, cp1256/UTF-16 text) -> Claude Haiku `read_cv` -> `verbatim_guard`.
- `POST /api/import` (routes.py ~747): in-memory upload (never spooled), rate limit 5/min per IP,
  gated by `assist_configured()` + `has_ai_access()` (paid pass) + monthly budget + 10/day quota.
- Builder dialog (`builder.html` #import-dlg, `builder.js` ~1357): file OR pasted text -> review
  list -> "Replace my CV" / "Add to my CV" (both undoable). EN/AR reason messages via T().
- `tests/test_import_cv.py`: 23 tests (fake AI client).

## Feasibility (own demo CVs: ats-t1 + sidebar modern-t2, EN + AR; txt UTF-8 + cp1256)
- DOCX EN/AR: perfect text and order. TXT UTF-8 / cp1256: perfect.
- PDF EN: good; letter-spaced titles come out "C R E AT I V E L E A D"; "PORTRAIT PLACEHOLDER".
- PDF AR: Arabic letters in correct logical order, BUT digit/Latin runs land at the wrong end of
  RTL lines ("حتى الآن2021", "2021 – 2017" reversed range), and label+level glue ("الاتجاه الفنيخبير").
- Sidebar PDFs: columns come out one after another (AR: name/contact LAST). Section blocks stay
  contiguous, so heading-based segmentation works; contact must be found anywhere by regex.
- Gaps found: a binary file with no NUL bytes renamed .txt is ACCEPTED (cp1256 decodes anything);
  UTF-16 without BOM not detected; no parse time limit; PDF page limit 30; no CSRF defence in the
  app (no token, session cookie SameSite unset); .doc/.rtf get the generic "type" message.

## Plan
A. `app/cv_import/` package: `read.py` (existing READ stage moved, + gaps fixed), `extractors/`
   with `Extractor` protocol `extract(text, lang_hint) -> ImportResult(resume, unplaced[], stats)`.
   `rules.py` (default): line model -> heading dictionary EN/AR (+ variants: Profile/نبذة, Work
   History/الخبرة العملية, Certifications/الشهادات...) -> per-section parsers; regex for email, phone
   (+, Arabic-Indic digits), URLs/LinkedIn, date ranges (EN months, AR months both sets, Present/حتى
   الآن); RTL-PDF repair (move trailing digit runs, order year ranges, split known level words);
   name = first short non-contact line or line nearest contact block. `ai.py` = today's Claude path,
   behind its own flag, unchanged. `verbatim_guard` runs on BOTH extractors.
B. Flow: upload/paste -> "We filled what we could, please review" -> result goes into a NEW CV
   (see open question 1) -> "Could not place this" box (read-only textarea + Copy) -> edit -> save.
C. Security: keep existing; add binary-as-txt check (control-char ratio, UTF-16 no-BOM sniff,
   `charset-normalizer` NOT needed), specific .doc/.rtf/.docm messages, pages 6, parse timeout
   (thread + 10 s deadline, pypdf per-page budget), Origin/Sec-Fetch-Site same-origin check on the
   route, rate limit per user id when signed in, logs = sizes/counts/outcome only.
D. `CVSTAND_CV_IMPORT` (default off) read in config; rules path needs no key, no quota.
E. Tests: unit per parser part; fixtures generated at test time from data/demo_resume*.json
   (fictional) for PDF/DOCX/TXT EN+AR incl. sidebar; security set (wrong type, fake txt, oversize,
   encrypted, scanned, corrupt, zip bomb, timeout, cross-origin).
F. Touches importer/routes/builder.js/builder.html/css/labels/config only; no template or exporter
   -> download lock unaffected (hook still runs it).

## Stage 2a — DONE 2026-11-30 (owner decisions of 2026-11-29)
- Replace = confirm step + backup `cvstand:resume-backup:<lang>` (whole document, browser) + Restore + Undo.
- Rules reader FREE (no sign-in, no pass): `LIMITS["import_free"]` 10/hour per client address (a session
  cookie is free to drop, so per-session would be no limit). Claude reader: `CVSTAND_CV_IMPORT_AI` + key + pass.
- CSRF now: same-origin check on /api/import + `SESSION_COOKIE_SAMESITE=Lax` (no third-party sign-in or
  payment callback exists, so Lax breaks nothing; sign-up/in/out tested). Whole app since 2026-12-03: app/csrf.py (docs/CSRF.md).
- Accuracy (tools/cv_import_accuracy.py; test floor 95% per fixture): 696/698 on OUR OWN exports, which the
  rules were tuned on - real CVs will score lower; Stage 2b needs varied fictional samples.
- NOT repairable (documented in app/cv_import/textfix.py): two Arabic text boxes glued with no known word at the
  seam; the item order of a reversed "·" list in an Arabic PDF; a line with more than one number run; text
  pypdf never returns (the Arabic ats-t1 PDF's contact line loses "دبي").
- 2b (Sonnet): "Could not place this" box in the review UI (API already returns `could_not_place`); longer
  heading/level/month lists; stat chips -> achievements; more fictional sample CVs in other layouts.

## Stage 2b — DONE 2026-11-30
- "Could not place this" box + Copy in the review step; longer EN/AR word lists; stat lines -> achievements.
- Honest set: 8 fictional CVs in non-CVStand layouts (`tools/cv_import_accuracy.py --samples`, strict, test
  floor 80%): 39.3% with the 2a reader -> 96.3% after 2b. The 2b rules were fixed against these samples, so
  this is NOT a measure of unseen CVs. Wrong EXTRA entries are not scored (4 junk languages, see below).
- Top misses: Arabic PDF figure strip (digit-reversed, glued); two-column name/title read as languages;
  Arabic PDF bullets without a marker glued; Arabic PDF phone loses "+".

## Stage 2c — BLIND BASELINE (2026-12-02, reader of 2b57620, before any 2c change)
- HELD-OUT set: 6 fictional CVs, `tests/fixtures/cv_import_blind/` (`tools/make_cv_import_blind.py`):
  enb1 PDF two-column + colour header band; enb2 PDF infographic; enb3 DOCX Europass + text box;
  arb1 PDF Arabic two-column + photo area; arb2 DOCX Arabic with English headings; arb3 TXT Arabic
  e-mail style, Arabic-Indic digits. NEVER tune a rule against them; score only
  (`tools/cv_import_accuracy.py --blind --misses`).
- WRONG EXTRAS (new, `cv_import_fixtures.extras`): an entry the user would have to delete (key field
  matches no expected entry; a contact field filled where the CV has none). net = (correct - extras) / total.
- BLIND BASELINE: **132/224 = 58.9%, 14 wrong extras, net 52.7%.** This is the honest real-world estimate.
  enb1 100% | enb2 73.9% (stat tiles, pill tools, "·" award) | enb3 34.3% (Europass label tables) |
  arb1 62.9% (name/title lost, dates on the role line) | arb2 18.4% (English/bilingual headings not
  recognised in an Arabic CV) | arb3 61.8% (numbered jobs "1) ... (dates)" not read as jobs).
- Tuning set at the same moment: 287/298 = 96.3%, 4 wrong extras (en1, ar2 name+title as languages), net 95.0%.
- Fixture fix (privacy, not tuning): arb1 and the 2b sample ar4 had phones without a "555" block
  (ar4's was a real-looking UAE mobile); both now carry 555. Baseline re-measured on the unchanged reader:
  identical.

## Stage 2c — DONE 2026-12-02 (fixes tuned ONLY on the 8 samples + own exports)
- READ stage (`importer._page_text`): pypdf 6.x drops the text gathered before a right-to-left /
  left-to-right switch inside one drawn run (it gives it only to `visitor_text`). Lost: the phone's "+",
  a label's ":", a sentence's final "." - and, in the blind arb1, the whole city. Now the visitor pieces are
  joined (used only when pypdf's text is a subsequence of them and not >10% longer).
- textfix: Arabic-Indic digits un-reversed; stat strip split one chip per line ("+٢٠٠ مشروع"); a final "."
  drawn first moved back (this is what glued unmarked bullets); "value :label" -> "label: value"; a "·" list
  with all-Arabic items put back in order (the glued dot is the tell).
- rules: `_main_column_head` - in a two-column layout the name + title at the END of the last sidebar
  section, right before Summary/Experience, go back to the header (only: 2 last lines, first one a
  person's name, no level word, the section keeps 1+ entries of its own). Else nothing moves.
- Scores: tuning set 298/298, 0 wrong extras (was 287/298, 4). Own exports 700/700 (was 696/698; the
  restored text shows 2 more fields). BLIND, scored once after the fixes: **135/224 = 60.3%, 13 wrong
  extras, net 54.5%** (baseline 58.9% / 14 / 52.7%). The blind set was NOT tuned against.
- Blind misses left (layout families, for a future round on NEW samples, not these): Europass label/value
  tables; Arabic CV with English or bilingual headings; numbered jobs "1) role في company (dates)" and
  "Heading:" on its own line; stat tiles without a mark; dates on the role line in Arabic PDFs; icon
  glyphs in the contact row; pill lists with no separator; a closing line ("مع خالص التحية") read as an award.

## Stage 2d — DONE 2026-12-02 (LAST rule round; tuned ONLY on new samples + own exports)
- NEW TUNING SAMPLES (6, fictional, `tools/make_cv_import_samples.py ar5 ar6 en5 ar7 en6 ar8`): ar5 PDF
  Arabic with bilingual headings + unmarked figure tiles; ar6 DOCX Arabic with English headings; en5 DOCX
  and ar7 PDF Europass label | value tables; en6 TXT and ar8 DOCX numbered jobs + "Heading:" lines.
  BEFORE: 95/214 = 44.4%, 13 wrong extras, net 38.3%. AFTER: 214/214, 0 extras.
- Unchanged: the 8 older samples 298/298 (0 extras); own exports 700/700.
- FIXES: (1) `importer._digits_one_way` - pypdf counts Arabic-Indic digits as direction-NEUTRAL, so a
  number drawn after Latin text kept its order while one after Arabic was reversed, and textfix
  reversed both; now one way. (2) `rules._bilingual_heading` - "Experience / الخبرات", "/ الملف الشخصي
  Profile": every half a heading of the same section. (3) `rules._europass` - label | value rows (EN +
  AR labels in `patterns.EUROPASS`, glued labels in PDFs, CEFR codes -> CVStand level words, rows with no
  field -> Could not place) rewritten as lines the reader already reads; switched on only by 3 strong
  labels (2 with "Dates"). (4) numbered lines WITH a date range are entries ("1) Role at X (2019 -
  Present)"). (5) "role في company" split; "في شركة" keeps شركة. (6) "Title, 2018" awards. (7) figure
  tiles with no +/% only as a RUN of 2+ figure-over-caption pairs in the header. (8) a LABELLED address
  is the whole value. (9) textfix: mirrored brackets "(العربية )اللغة الأم"; a value split by its number.
- BLIND SET 2 (`tests/fixtures/cv_import_blind2/`, `tools/make_cv_import_blind2.py`, written AFTER the
  fixes, scored ONCE, `--blind2`): **106/200 = 53.0%, 22 wrong extras, net 42.0%.** This is the honest
  number for unseen layouts. enc1 PDF Europass-2020 9.4% (net -34.4%: inline "Label: value" personal line,
  "ROLE – EMPLOYER" then "03/2018 – CURRENT – place", CEFR grid -> 14 junk languages) | enc2 DOCX
  employer-first ("Company — City" then "Role | dates") 89.7% | enc3 TXT "NAME:"/"POSITION:" labels,
  "1. Role, Employer - Place, Mar 2021 to date", "English (C1)" 48.6% | arc1 PDF Arabic bilingual headings
  WITH month-name date lines (runs reversed: "– الآن 2017 يناير") 31.2% | arc2 DOCX Arabic label tables in
  own words ("المسمى الوظيفي" twice, "جيد جداً" in a table cell) 71.4% | arc3 PDF Arabic numbered jobs with
  Arabic-Indic digits in brackets (")١", "(٢٠١٨.") 62.5%.
- OLD BLIND (families now targeted, partly contaminated - its weak families chose this round's work):
  179/224 = 79.9%, 9 wrong extras, net 75.9% (after 2c: 60.3% / 13 / 54.5%).
- RECOMMENDATION: net 42% on fresh layouts is not good enough to switch the rule reader on as a general
  free feature, even as "beta" with the review screen - the user would delete or retype more than half.
  Launch waits for the AI path; the rule reader stays as the free fallback / pre-fill behind the switch.
  Weak families left: Europass 2020 (inline labels, CEFR grid); Arabic PDF lines mixing Arabic, digits and
  brackets or month names; "Label: value" header lines; employer-first entries; CEFR codes outside tables.
