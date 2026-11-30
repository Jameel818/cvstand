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
  payment callback exists, so Lax breaks nothing; sign-up/in/out tested). Whole app = RESUME_HERE LAUNCH TO-DO.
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
