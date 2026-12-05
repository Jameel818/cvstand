<!-- CURRENT JOB -->
CURRENT JOB (2026-12-05, feature/legal from feature/test-fixes eb198fb) - **Legal pages + account deletion done**
(pushed, NOT merged; main untouched)
BUILT: docs/PRIVACY_DATA_INVENTORY.md (16 rows = source of truth for /privacy). /account (signed in): Download my
  data (JSON, never the hash), clear this browser, Delete my account (type the email; deletes users row +
  user:<id> ai_usage + the photos THIS browser's CVs name; signs out; /account/deleted clears cvstand:* keys).
  app/legal.py + templates/legal.html + legal/<page>_<en|ar>.html: Privacy, Terms, Refunds (only PAYMENTS_LIVE),
  Cookies (with a clear-browser button for anonymous visitors), Contact; footer "Legal" column.
OWNER FACTS: app/legal.py OWNER (legal_name, country_city, governing_law, hosting_region, log_retention,
  refund_rule). While any is None: visible [OWNER: ...] markers, pages noindex, not in sitemap.
CHECKS: fast suite 6911 passed 0 failed (3 chunks; chunk 1 took 13 min -> split it in 2 next time); e2e
  account_delete EN+AR + shell e2e (mobile, rtl geometry, offline, csrf, brand, language switch, cairo) pass
  in small batches (one big batch crashed Chromium mid-run: memory, not code); download lock 15 passed.
DECISIONS: pricing.py NOT changed: owner's $2/$5/$10/$20 adds a 4th (two-week) plan + AR hero rebuild +
  test_the_plans_are_what_the_user_set = a separate small job. Legal pages read PLANS, so they follow.
NEXT: owner fills OWNER facts + confirms refund rule; lawyer in Jordan reviews; decide photo retention (R1),
  ai_usage IP clean-up (R2), photo filename in logs (R3); pricing change as its own task.
<!-- /CURRENT JOB -->

## LAUNCH TO-DO (things that MUST happen before the named switch goes live)
- CSRF, whole app - DONE on feature/csrf (2026-12-03; not merged): app/csrf.py, one before_request same-origin
  check on every POST/PUT/PATCH/DELETE, empty allow-list, no tokens (docs/CSRF.md). Still before payments:
  (a) merge feature/csrf; (b) the payment webhook joins the allow-list ONLY via @csrf.allow_cross_site and
  verifies the provider's signature itself; (c) LIVE CHECK after deploy (Opus): the check compares the Host
  header (X-Forwarded-Host when CVSTAND_TRUSTED_PROXIES is set) - one real export + one sign-in from a browser
  succeed, and the logs show no "csrf: refused" for real traffic. Do together with the X-Forwarded-For check below.
- Before CVSTAND_CV_IMPORT=1: owner confirms CVSTAND_TRUSTED_PROXIES=1 on Railway, then after deploy check one
  real request's X-Forwarded-For so the per-IP limits use the visitor's address (Opus). (Added 2026-12-02.)

# RESUME HERE - 2026-11-28 feature/photos (from feature/download-lock 2aeccb7; pushed; NOT merged; main untouched)
TASK: the photo has the SAME size, shape and position in preview, PDF and Word, CV + letter, EN + AR, A4 + Letter.
UPLOADED PHOTO IN PDFs (KNOWN #9, all 16 photo templates): render_pdf -> app/exporters/photo.py inline_photo turns
  /uploads/<name> into a data: URI (set_content has no base URL). Only /uploads/<secure name> inside UPLOADS_DIR or an
  inline data:image/ may print; http:, file:, ../ print nothing. Word uses the same rule (photo_file). Lock-neutral:
  fast lock test 0 differences after this step (the lock's photos are already data: URIs).
AUDIT (new): tools/photo_audit.py stage WORK gen I/4 | raster | word I/4 | report | quick (guide §18). A REAL upload
  (POST /api/photo) of a 4-quadrant JPEG; preview (app origin, letter pinned to the CV's fit) is the reference; 4px.
  Before the fix: no PDF had the photo. After: 512/512 images match (C:\Users\User\cvstand-photo-audit\report.md).
OWNER'S LIST vs MEASURED: t14 Word (photo beside the panel) REAL -> fixed. t20 squeezed REAL (AR Letter: 0px PDF, 22px
  Word; EN Letter shrank too) -> fixed. t15: circle matched within 2px; the amber band stopped at the green column in
  Word -> fixed. t7/t8 letters, t11 EN PDF, t18 AR Word: the photo WAS there with the lock's inline photo; it was the
  upload bug (every PDF lost an uploaded photo).
FIXES: modern-t14 Word: photo = page-anchored behindDoc picture (docx_design.anchor_picture) at the PDF's 420,35
  336x290, in the paragraph AFTER the header table (an anchor in a table cell is placed from the cell: EN went off
  the page). modern-t15 Word: side_fill=None (the green column is the page rect; a cell fill hid the band).
  modern-t20: OWNER CHOSE (2026-11-28, of 4 options) a FIXED 160px photo (flex-shrink:0, no cv-photo mark) in HTML
  and Word; the Arabic CV now auto-fits (Letter 0.85/0.9, A4 0.94/1) in PDF and Word alike; letters fit.
LOCK: update modern-t14 / modern-t15 / modern-t20 (one call each) --approved "owner, 2026-11-27, photo consistency
  fixes": t14 36 Word, t15 36 Word, t20 36 PDF + 36 Word downloads changed. Every other lock file byte-identical to
  the pre-change snapshot. HTML goldens: modern-t20 only (5 files).
TIER 2 FULL (staged, 1 Chromium, C:\Users\User\cvstand-stage-photos): tier1 0 differences; 912 PDFs, 1368 Word files
  (own Word, none left running); compare: "every page of every download matches". CLEAN.
TESTS: tests/test_photos.py (new, 57 incl. a real-upload browser check ~2.5 min); test_word_audit_docx (cv-photo test
  replaced), test_docx_designs (contrast test knows t15's page-shape column), test_docx_run7_fixes (t20 AR fit).
  Fast suite in 4 foreground chunks: 1552(+fixed 1)/1379/2363/1341 passed; 1 FAIL PRE-EXISTING (fails on 2aeccb7 too):
  test_showcase_language::test_without_the_flag_the_route_still_renders_the_stored_resume. Word test files (20):
  2270 passed, 52 skipped.
REVIEW: Desktop\review-photos-2026-11-27 (index.html: before/after sheets, side-by-side for t14/t15/t20, audit report).
LEFT ON DISK (safe to delete): C:\Users\User\cvstand-photo-audit*, C:\Users\User\cvstand-photo-quick,
  C:\Users\User\cvstand-stage-photos.

# RESUME HERE - 2026-11-27 feature/download-lock (pushed; NOT merged; main untouched): deterministic PDF rasteriser
OWNER DECISION (a), 2026-11-27: PDF page images rasterised by Playwright Chromium's PDF viewer, not tools/pdf_raster.ps1.
ONE-TIME EXCEPTION approved by the owner ("rasteriser change only, no download content changed"): the locked PDF page
images of all 49 templates rebuilt. Recorded in tests/golden/downloads/_printer.json (pdf_raster, exceptions) and in
LOCK.md ("Exceptions approved by the owner"). `rebuild-pdf-images` refuses a second run (tested).
RASTERISER (tools/lock_downloads.py raster_pdf): full Chromium build (channel="chromium"), viewer zoom 104% (it rounds
  to whole %, 99.84 DPI), viewport taller than the document (no scroll), screenshot once 3 in a row are identical, crop =
  rects CALIBRATED per (MediaBox, page count) from a solid-colour PDF (page edges sit at fractional px; nothing depends
  on content). Page images: Letter 848x1097, A4 824x1166. Word pages still use pdf_raster.ps1 (their images kept).
PROOF OF DETERMINISM: 34 PDFs (incl. ats-t25, modern-t11, modern-t5, ats-t20, ats-t5) x 3 runs: 34/34 byte-identical;
  a 4th run with 1 process in reverse order: 34/34 identical. After the rebuild, an independent full tier 2 (fresh
  print + raster): 912/912 PDF pages BYTE-identical to the lock.
STAGED RUNS (new, foreground, each < 10 min, CVSTAND_LOCK_PDF_JOBS=1): `tools/lock_downloads.py stage WORK
  tier1 | print I/6 | raster I/6 | word I/8 | compare | rebuild-write --approved NOTE`. tier1 writes WORK/tier1.ok
  bound to HEAD + the working-tree diff; compare and rebuild-write refuse without it. Reason: the first rebuild ran in
  the background and was STOPPED by Claude Code for low memory (after tier 1 + printing, before any write: verified
  nothing changed). Timings: tier1 ~3 min, print 3-5 min x6, raster ~2.7 min x6, word ~4.3 min x8, compare 78 s.
REBUILD VERIFIED against snapshots taken BEFORE any change (scratchpad copies of tests/golden/downloads + sha256 of
  every Word PNG): Word store 1824/1824 byte-identical; in all 1368 downloads _meta, pdf, docx, docx_parts, word_png
  identical, only pdf_png changed; every new pdf_png hash is a store file (912); _printer.json old fields identical.
TIER 2 FULL (staged, 1 Chromium, after the rebuild): tier 1 0 differences; 912 PDFs + 1368 Word files (1824 pages,
  own Word process, none left running); compare: "every page of every download matches". CLEAN.
TESTS: tests/test_download_lock.py + test_install_hooks.py fast part: 17 passed (new: rebuild-pdf-images refusal,
  test_the_pdf_images_are_from_the_deterministic_rasteriser).
LEFT ON DISK (outside git, safe to delete once the owner is happy): C:\Users\User\cvstand-download-lock\pdf.backup-2026-11-27-winrt\
  (the 912 old PDF images), C:\Users\User\cvstand-stage-rebuild\ and C:\Users\User\cvstand-stage-tier2\ (stage work folders).
NOT RE-RUN: the full fast suite and the Word test files (only tools/, tests/test_download_lock.py, docs changed; the
  pre-commit hook runs the lock test). The contact sheets (Desktop\review-download-lock-2026-11-26) still show the OLD
  PDF images: rebuild them with `tools/lock_downloads.py sheets` if wanted.

# RESUME HERE - 2026-11-26 feature/download-lock (from feature/word-audit 12d9908; pushed; NOT merged; main untouched; hook + tier-2 run added)
Download lock: approved PDF/Word downloads can never change silently. Rule (CLAUDE.md, guide section 17): Approved
downloads are locked. A change may only touch templates the task names. Run the download-lock test before every commit.
Never update the lock without the owner's approval.
FILES: tools/lock_downloads.py (check [--images] | update <t1,t2> --approved "..." | init | rebuild-images | sheets),
  tests/test_download_lock.py, tests/golden/downloads/ (49 <template>.json + _printer.json + LOCK.md, in git),
  conftest --lock-images, docs/KNOWN_TEMPLATE_ISSUES.md (11 open issues inside the lock), CLAUDE.md, guide sections
  1/11/12/15/16 + new 17. Page images OUTSIDE git: C:\Users\User\cvstand-download-lock\ (912 PDF + 1824 Word PNGs,
  158 MB; CVSTAND_LOCK_DIR); lost -> `tools/lock_downloads.py rebuild-images`.
MATRIX: 49 x demo/sample (+photo for 16) x EN/AR x Letter/A4 x cv/letter/both = 1368 downloads, PDF + Word.
  Tier 1 (every commit): PDF = sha256 of the printed HTML (CV, letter at no fit + fixed fit, paper, faces); Word = per-part
  sha256, _ID/_SHAPE_N reset per file, docProps masked, fonts de-obfuscated (random key masked, a swapped font fails).
  Tier 2 (before merges): every page at 100 DPI, Chromium PDF + REAL Word (own process), 8/255 + 50 px tolerance.
LOCK: init 2026-11-25 from 12d9908, note "baseline: the word-audit approved state"; Playwright 1.62.0, Chromium
  151.0.7922.34, Word 16.0.20026.20168. Init took 42m51s (fingerprints 202s, PDF images 494s, Word images 1865s).
VERIFIED:
- Tier 1 test: 13 passed, 1 skipped (the opt-in tier 2) in 3m21s. Fingerprints identical forward and reverse order.
- Calibration: padding:33px in t20.j2 + node=4 in t20.py -> 60 downloads named (36 PDF + 24 Word) with pixel counts and
  before|after|diff images; passed again after the revert.
- Update on a throwaway copy (update ats-t1): only ats-t1.json and its LOCK.md row changed; its Word PNGs identical,
  2 PDF PNG hashes differed by anti-aliasing only (8 px <= 50).
- Refusals (no names, all, wildcard, 6 templates, no/short note, unknown, init again) + font-key/font-swap/timestamp
  mask tests pass.
2026-11-26 (second session, same branch; only tools/, tests/, docs, CLAUDE.md changed - no product code, lock untouched):
- PRE-COMMIT HOOK: tools/hooks/pre-commit (tracked) + tools/install_hooks.py (install | --check; respects
  core.hooksPath/worktrees; a foreign hook is kept as pre-commit.local-backup). Runs `pytest tests/test_download_lock.py`
  and refuses the commit on failure. INSTALLED in this clone. Measured: 3m27s per commit (13 passed, 1 skipped).
  Checks the working tree, not the index: commit with no half-staged changes. tests/test_install_hooks.py (3, fast):
  real `git commit` in a throwaway repo with a stub python - passes, refuses on failure (nothing committed), reinstall.
- TIER 2 full run, 2 Chromium processes (gen_pdfs default 2, CVSTAND_LOCK_PDF_JOBS), no dev server, no Word open:
  48m08s, NOT killed. Word: 0 differences (all 1368 in real Word). PDF: 18 differences, 7 templates (ats-t11, ats-t25,
  ats-t5, modern-t11/t16/t5, all EN), 54-227 px of scattered glyph-edge pixels, tier 1 green (identical HTML).
  CAUSE MEASURED: the rasteriser (tools/pdf_raster.ps1, Windows.Data.Pdf / Direct2D) is NOT deterministic: the SAME PDF
  file rasterised 0, 0, 71 px vs the lock (ats-t20); same print rasterised 0 then 227 (ats-t25). It seems to flip between
  two fixed outputs (the same counts recur: 71, 64, 59, 55, 54), in streaks. (A first idea - "PDF depends on which
  templates the browser printed before" - was WRONG: disproved by the same-file test.)
  FIX in the checker: a failing PDF page is rasterised again up to PDF_RASTER_TRIES=3. Re-run of those 7 + ats-t20:
  18 -> 3 still failing on all 3 tries (ats-t25 demo EN a4 both p2 71px, modern-t11 photo EN a4 letter 59px, modern-t5
  demo EN a4 both p2 54px) - the streaks outlast 3 tries. NOT CLEAN -> RESOLVED 2026-11-27 (owner chose (a), see above). Owner decision needed: (a) a different
  deterministic rasteriser (Playwright Chromium's PDF viewer works here) = rebuild every locked PDF image = a lock
  update for all 49 -> needs the owner's explicit approval and the "never all" rule waived; or (b) accept the noise
  (more tries / a scattered-pixel rule) - weakens the PDF image gate. Word images are unaffected.
- CONTACT SHEETS: built, C:\Users\User\Desktop\review-download-lock-2026-11-26\ (49 PNG + index.html), 19m55s;
  spot-checked modern-t20: every cell filled. Awaiting the owner's review.
- Fast suite alone: 6580 passed, 1932 skipped, 0 failed (21m19s). Word test files (20): 2272 passed, 50 skipped, 0 failed.
- Not done: test_suite_invariants on its own (it is inside the fast suite: passed there); e2e not re-run (no product
  code changed). The local dev server (127.0.0.1:5000) is NOT running.

# RESUME HERE - 2026-11-25 feature/word-audit (from feature/word-pages 033c791; pushed; NOT merged; main untouched)
Full Word audit: every Word download vs its PDF in REAL Word (own WINWORD PID only). Review folder:
Desktop\review-word-audit-2026-11-25\ (before\ = first audit, after*\ = after the fixes, STATUS.md = every failure + status).
STEP 0: the local server ran feature/word-pages 033c791 (latest); it follows the working tree (Flask reloader).
STEP 1 (user's files defects\_4 = t21 AR A4, _5 = t20 AR A4), reproduced on 033c791, ALL still failed then:
  t21 side card cut/short at the CV foot (Word 1153 vs PDF 1177, square corners), t21 letter side column at ~1/3-2/3,
  t20 photo CV != letter (Word CV 99px, letter 212px; the PDF letter was 212 too), t20 beige column OK (page shape),
  "lines": t21 minor only; real line defects were elsewhere (below).
AUDIT TOOL (new, in the repo): tools/word_audit.py + tools/word_com.ps1 + tools/pdf_raster.ps1.
  `python tools/word_audit.py all <work> [--keys ..] [--src demo,sample,photo] [--ref <earlier work>]`, `sheets <work> <dir>`.
  Matrix 49 x EN/AR x Letter/A4 x cv/letter/both x demo+sample (+16 photo templates with a magenta test photo) =
  1368 Word files / 2280 pages, ~80 min. Checks: pages, columns/bands to the foot (fill map), stray/missing rules and
  dashes, text cut/moved (Latin tokens, Arabic letter counts), text off the page, photo frame vs PDF and CV vs letter,
  letterhead = CV header. TRAP: Word's ExportAsFixedFormat HUNG on every file until paths went through
  [IO.Path]::GetFullPath. Line checks are noisy (reflow): every flag triaged by eye on crop galleries.
RESULTS: run 1 (033c791) 1131 flags / 29 templates; run 2 422 flags; re-audits of the last-changed templates
  (r3, r4, r5): no page failures anywhere, every remaining flag explained (tests/test_word_audit_real.py ACCEPTED).
FIXES (each measured in real Word):
- modern-t21: page-anchored rounded side card (header + body copy) to 24px above the foot, CV AND letter; photo 8px lower.
- modern-t20: PDF letter keeps the photo's column in place (.cv-photo, app/letter.py) -> photo = CV's; Word letter copies
  the CV's frame (docx_letter._photo_like_cv); Word CV shrink reserve -2.5 (was 9px short); rail cell 27 -> 3px
  (rail 25px off, text 25px narrow).
- modern-t1: side column = the PDF's 236px border-box (text 205, was 236: divider 30px off, main 30px narrow);
  divider to the page foot (SidebarPage.rule_to_foot). modern-t6: divider to the page foot.
- modern-t13 (+ latent t1/t6/t19/t21): body_page_shapes CREATED an empty header part (default 14pt paragraph) ->
  t13's band 17-21px below the paper's top. Now never created; t19's 32 Word pages are pixel-identical (proven).
- modern-t12: name line 1.0 (Word clipped 10px at 0.9; summary row gives 8px back); letter body beside the contact
  list, heading row dropped (ctx.doc.cvstand_letter mark). modern-t13 letter: band rule dropped ("unrule" mark).
- Letters (docx_letter._blank): headline kept when the summary repeats it (t14/t16/t17 AR lost it); blanked tables
  lose their borders (t8 rule); a FILLED band keeps its blanked lines' height as space BEFORE (Word keeps only the
  larger of after/next-before) - t17 band was 24px short. Unfilled name boxes (t16/t18/t23) unchanged (PDF removes).
- modern-t9: side boxes 2px narrower (Word clipped the end border).
- ATS (docx_ats): div rules keep the gap above (tiny() reset it: t3/t10/t13/t14 rules hugged the line), keep their CSS
  width (t14 accent 74px), an empty box drawn by borders is written (t9 double rule), side rules split per section by an
  unbordered gap paragraph (t18 one bar header-to-foot).
- PDF (app/letter.py): emptied page-level section rules below the letter body removed (ats-t5 two grey lines).
- One page (sample CV, Letter), sweeps in real Word, demo+sample x Letter+A4, one step past the first fit:
  ats-t4 EN_RESERVE 40; ats-t10 40 / t12 24 / t6 24 + EN_TYPE_FIT_KEYS (gaps alone ended at 0.85 still over);
  ats-t7 AR_RESERVE_DELTA -100 (estimate read +172, ladder refused every step); modern-t18 EN main 40, t24 EN main 72,
  t9 AR main 40, t5/t9 EN main 72 (the side cell is merged down the main rows: a "side" spill was a MAIN spill; a side
  bias was tried and REVERTED - it shrank the demo's type too).
SCOPE PROOF (baseline = clean worktree of 033c791, counters reset per render, both runs):
- HTML (document_html + letter.document_html, 784): only ats-t5 letters (8) and modern-t20 (16) differ.
- docx (1368): 571 differ, templates: all on the failure list plus ats-t3/ats-t13 (same rule-gap defect: PDF gap
  22px vs Word 8px, measured), modern-t16 AR letters (same lost-headline defect), modern-t19 (empty header part only:
  pixel-identical in Word), modern-t11 letters (blank table border element only: 30/30 pages pixel-identical).
- Goldens: HTML goldens of modern-t20 only (5 files, the added class="cv-photo"); no pixel golden changed.
TESTS: tests/test_word_audit_docx.py (fast, 256 tests; 51 failed on 033c791 = every test class); tests/
  test_word_audit_real.py (opt-in `pytest --word`, CVSTAND_WORD_AUDIT_KEYS=...); conftest --word option.
DOCS: docs/CVSTAND_TEMPLATES_GUIDE.md §8.11-8.21 (all lessons of defects / word-pages / word-audit), §11 checklist +
  step 3b (the audit before approval), §12 tests, §15 prompt, §16 pitfalls 16-32.
VERIFIED (2026-11-25/26):
- Real Word: full audit run 2 (1368 files) + re-audits r3/r4/r5 of the templates changed after it: 0 page failures;
  every remaining row is in tests/test_word_audit_real.py ACCEPTED with its reason.
- Fast suite alone: 6562 passed, 289 skipped, 2 failed -> both test_letterhead_word ats-t18 (the new gap paragraph
  above the letter body counted as letterhead); test fixed, test_letterhead_word 442 passed.
- Word test files (20 incl. the 2 new): 2272 passed, 50 skipped, 0 failed.
- e2e, all 51 files one at a time, Word closed: all passed (test_pdf_bounds 2 passed in 626s, alone in the background:
  one test, cannot be split with -k, exceeds the 10-min foreground cap). Pixel goldens (--e2e): 100 passed.
NOT VERIFIED: the user's own files (defects\_4, _5) re-downloaded from the app - the same templates/data are covered by
  the audit (photo variant included), but not those exact files.
NOT FIXED / OPEN (see STATUS.md):
- NEEDS THE OWNER'S CALL: the PDF letters of modern-t5 / t8 drop the side "Contact" heading their CV shows; the Word
  letters keep it (= the CV header). Which is right?
- modern-t20 AR Letter CV photo: PDF 6px strip vs Word 22px (Word floor). modern-t14 photo under the panel
  (documented simplification). modern-t18 rail starts under the photo frame (documented).
- PDF-side quirks not copied: t11 letter accent dash; t16 letter drops the empty photo placeholder; t8 AR letter
  body at the page edge (PDF too). modern-t8 AR: 1px white hairline under the top strip in Word.
- User-uploaded photos never print in the PDF (set_content without a base URL; see memory pdf-render-base-url) - the
  audit inlines its photo; not changed here.

# RESUME HERE - 2026-11-24 feature/word-pages DONE (from feature/defects 2eb5ce5; pushed; NOT merged; main untouched)
Fixes the 4 English LETTER Word CVs that were 2 pages (open item from feature/defects). Review images:
Desktop\review-word-pages-2026-11-24\{before,after}\ (Word's own PDFs as PNG + word_pages.csv).
CAUSES (measured in real Word, paragraph y positions vs the estimate):
- ats-t5: estimate ~27pt short (achievement lines mix black Archivo into Inter; header) AND the inline
  Tools/Certifications/Languages labels are class cv-section -> keepNext chain -> the 3 rows move together.
  The keepNext rule is shared by ats-t5/t11/t14/t15/t16, so it was NOT changed.
- modern-t19: the "CERTIFICATIONS" gutter label (128px) is wider than its 124px box; the PDF lets the word run into
  the gap, Word broke it "CERTIFICATION / S" (+1 line the estimate never counted); and the EN estimate is ~18pt short.
- modern-t1: BOTH columns: main ~40pt short (last Education row) and side (Languages), same table row.
- modern-t7: side column short (the website line spilled).
FIXES (each scoped to its template, English only; Arabic output byte-identical):
- docx_ats.EN_RESERVE_PT {"ats-t5": 40} (CV only, not the letterhead build); the ladder's floor allows the same
  extra (else a page the reserve pushed past the floor fell back to UNFITTED: the sample spilled at 32).
- t19: gutter cell end padding gives the widest label WORD what it needs (+4px); MAIN_RESERVE_EN_PT 40.
- t1: MAIN_RESERVE_EN_PT 72 + SIDE_RESERVE_EN_PT 48. t7: SIDE_RESERVE_EN_PT 36.
  Sweeps in real Word (demo + sample, Letter): t5 24 spill / 32,40 fit; t19 10 spill / 24,32,40 fit;
  t7 12 spill / 24..48 fit; t1 main 45 spill / 60 fit, then side 24 spill / 36,48 fit (main alone up to 60 and side
  alone up to 48 both still spilled - both are needed).
VERIFIED:
- Real Word (own PID only, Start-Job): 32/32 one page = 4 templates x demo/sample x EN/AR x Letter/A4 (before: 7 were
  2 pages - the 4 demo + t19/t1/t7 sample; ats-t5 sample was already 1). The 27 changed files: every cv and letter
  1 page, every both 2 pages.
- Word hash, 1176 exports (sample + demo x EN/AR x cv/letter/both x Letter/A4 x 49, fonts masked): 27 differ, ALL in
  the 4 templates, ALL English, word/document.xml only, 0 outside. Changed beyond the EN Letter CVs: t19 EN A4
  (demo + sample) and t1 / ats-t5 EN A4 sample (a little gap space), ats-t5 + t19 letter files (the ATS letter takes
  the CV's fit; t19's letter is its own design).
  HASH TRAP: docx_dml._ID and docx_design._SHAPE_N are PROCESS-WIDE id counters; extra ladder builds shift every
  later file's drawing ids (first naive compare: 416 "differences" outside). The hash must reset both before
  each render, in the before AND after run (baseline from a clean worktree of 2eb5ce5).
- Fast suite alone: 6304 passed, 1934 skipped, 0 failed. Word test files (19, test_ats_word ... test_stat_chips_word):
  2155 passed, 53 skipped, 0 failed.
NOT DONE / OPEN:
- No e2e run (Word-only change). Longer user content still depends on the estimate, as for every template.
- Pre-existing, not touched: modern-t1's side start-edge rule in Word spans only the first main row.
NEEDS THE USER'S MANUAL CHECK: the 4 EN Letter CVs in Word (gaps are a little tighter in t1/t5/t19).

# RESUME HERE - 2026-11-21 feature/defects DONE (from feature/logo-v2 ae0bd29; pushed; NOT merged; main untouched)
User's defect list (files in Desktop\defects\). Review folder: Desktop\review-defects-2026-11-20\ (1..8 per item).
USER DECISIONS 2026-11-20: exact Word heights allowed NARROWLY (single-line decorative bands + empty spacers; the
  test enforces it); the 43 bullet/timeline goldens updated; ATS collapsing rules fixed in the PDF (flex-shrink:0).
DONE:
1. Bullets/timelines: tools/audit_markers.py (proven on known good/bad pages first) - 43 templates failed before
   (all 25 ATS + modern t2 t3 t4 t5 t7 t10-16 t18-20 t22-24), 196/196 pass after. Dots centred on the line, level
   with the first title line, line stops at first/last dot. Word: shared Timeline helper in word_designs/common.py
   for t2 t5 t12 t13 t14 t20 t22 t24 (node y ignored the paragraph's space-before).
2. Paper switch = the same pill segmented control as dl-parts/doc-switch (radiogroup/aria-checked); .rb-groups
   basis 470px: ribbon ONE row (46px) at 1280-1920, EN + AR.
3. modern-t4 Word ribbons: Word sets the label at the face's Windows line (1.51em embedded Archivo Black, 1.347em
   Google's) not the CSS 1.088 the overhang/fold were cut to -> ribbon 46-49px vs a 40.7px overhang, fold over the
   ribbon. Now ONE number (padding + CSS line + padding, read from the final paragraph) = exact row height = overhang
   height = fold top. EN + AR, Letter + A4 checked in real Word.
4a. PDF shift: app/exporters/pdf.py PRINT_ORIGIN - Chromium printed every RTL document 850x(1-scale)px too far LEFT
   (34px Letter, 57px A4) and every A4 document 1px right. New e2e tests/e2e/test_pdf_bounds.py + tools/pdf_bounds.py:
   392 PDFs (49 x EN/AR x Letter/A4 x CV/letter) must stay on the page; proven to fail on the old output.
4b. Word stray lines: t21 continuous rails, corner masks/tabs (round_corners now makes the height true in Word),
   rule_heading leaders in Arial (t2 t12 t22 Arabic rules were dashed), t23 pill strip. ATS t3 t6 t10 t13 t14:
   the header rule collapsed to 0px on the site/PDF -> flex-shrink:0.
5. Arabic builder fonts: section titles, drawer group labels, card titles Cairo 700; ribbon labels 600; selects 400.
   (Supersedes "keep IBM Plex for builder titles".)
6. modern-t11 EN Word = 1 page in real Word (Letter + A4, demo + sample CV). The user's file was the 11-17 "before".
7. (2026-11-21) ats-t15 Arabic Word rule was a pale DASHED underscore leader vs the PDF's solid plum: docx_ats
   _rule_tab now draws the leader in Arial (same fix as rule_heading). Also moves ats-t1/t2 rules (now solid).
   English was already plum #6B2A5A. Word rule stays ~1 device px vs the PDF's 2 (thickness not changed).
TESTS CHANGED: test_docx_flow::test_no_exact_spacing_anywhere = the narrow exception (exact line only on a no-text
  paragraph; exact row only with ONE text paragraph whose before + 1.51em fits). test_shell_cairo_weight: a glyph
  inside a title (the section caret) may inherit the title's 700. test_paper_builder, test_ribbon, cairo_body,
  test_t4_ribbon_fold updated for items 2/3/5.
VERIFIED:
- Goldens: exactly the 43 listed templates changed (HTML Letter + A4, pixel Letter + A4); before/after/diff in
  review 1-bullets-timelines\goldens\compare\. Pixel gate 100 passed.
- Fast suite alone: 6304 passed, 1934 skipped, 0 failed.
- e2e, ALL 51 files one at a time, foreground: all pass (test_pdf_bounds needs ~630s alone: exceeds a 380s cap).
- Real Word (own PID only): 196 CV files (49 x EN/AR x Letter/A4, demo CV) after the fixes; 12 rule files for item 7
  all 1 page.
NOT FIXED / OPEN (pre-existing, same at ae0bd29 in real Word):
- 4 English LETTER Word CVs (demo CV, part=cv) are 2 pages: ats-t5 (Tools/Certifications/Languages), modern-t19
  (Certification row), modern-t1 (Education/Languages), modern-t7 (contact email + sidebar fill). A CV alone
  should be 1 page -> a Word-estimator DEFECT, not CV+letter. A4 versions are 1 page. Images: review 8-en-letter-2-pages\.
- Design hook flag app/static/css/app.css:471 (side accent border) predates this branch, left as is.
NEEDS THE USER'S MANUAL CHECK: t4 Word ribbons, t21/t22/t23 Word lines, the builder ribbon at 1280px.

# RESUME HERE - 2026-11-18 feature/logo-v2 DONE (from feature/fixes af859d8; NOT merged; main untouched)
Logo 10e from brand-kits/cvstand-aligned-sw12-gap24_6-r14-11/ (same kit as the SEO og-image / twitter-card).
brand-kits/ stays out of git (.git/info/exclude); its files were copied, never edited.
DONE:
- SAFETY CHECK (before copying, and again on the copies): all 11 kit SVGs have no <script>, event handlers,
  javascript:, foreignObject/iframe/embed/object, <image>, href/xlink:href, url(), @import or remote URLs.
  Elements: svg, path, metadata, c2pa:manifest (content credentials). The only URL besides the SVG namespace is
  xmlns:c2pa="http://c2pa.org/manifest", a namespace name, never fetched. PASSED.
- app/static/icons/ replaced byte for byte from the kit (SHA-256 checked), nothing generated (every size exists):
  cvstand.svg <- logo/svg/cvstand-logo.svg; cvstand-dark.svg <- logo/svg/cvstand-logo-dark.svg;
  logo-mark.svg <- icons/svg/cvstand-icon.svg; apple-touch-icon.png <- favicon/apple-touch-icon.png (180);
  icon-192.png <- favicon/android-chrome-192x192.png; icon-512.png <- favicon/android-chrome-512x512.png;
  icon-maskable-512.png <- favicon/maskable-512x512.png; favicon.ico <- favicon/favicon.ico (16/32/48).
- Sizes kept (image height): header 52px desktop (72px bar), 34px phones (66px bar), footer 40px.
  New ratio 1398/443 = 3.156 (was 3.835): base.html img 164x52 (was 199x52) and 126x40 (was 153x40);
  e2e LOCKUP_RATIO = 1398/443.
- The new file's transparent margin is 5.42% on every side (measured from the kit raster; old ~16-19%), so the
  CSS edge cancels changed: footer margin-block -6.5/-7.5 -> -2/-2px, phone margin-inline -5 -> -2px.
  VISIBLE CHANGE: at the same 52px the framed lockup draws ~46px of ink (old ~34px), so it reads bigger and
  heavier; it is narrower (164 vs 199px; 107 vs 130px on phones).
- Before/after: Desktop\review-logo-v2-2026-11-18\{before,after}\ header-{en,ar}-{1440,1024,390}.png,
  footer-*.png, icons-sheet.png (favicon 16/32 at 1x and 4x, apple-touch, 192, maskable plain + round mask),
  geometry.json.
VERIFIED:
- Geometry EN + AR at 1440/1024/390: header 72/72/66px as before, no overlap between header items, no
  horizontal scroll; logo 164.1x52 / 107.3x34, footer 126.2x40.
- test_logo + test_brand 63 passed. e2e one at a time: test_brand_and_cache 19, test_mobile_layout 35,
  test_ribbon 18 (A4|Letter ribbon), test_paper_builder 8: all passed. Fast suite alone: 6300 passed,
  1922 skipped, 0 failed.
NOT VERIFIED / NOT CHANGED:
- Not seen on a real phone or in an installed PWA (icons checked as files and in the sheet only).
- theme-color stays #4f46e5 (kit indigo is #3730A3) - not asked; test_logo pins the current value.
- cvstand-dark.svg and logo-mark.svg are replaced but not referenced by any page (as before).
- Design hook flagged app/static/css/app.css:471 (side accent border) - predates this branch, left as is.
# RESUME HERE - 2026-11-18 feature/fixes DONE (branched from feature/paper-size c5dbe7a; NOT merged; main untouched)
DONE:
1. modern-t11 EN Word was 2 pages in real Word with the demo CV ("German · Fluent" on page 2), Letter AND A4.
   Cause: t11 pins Language to the rail foot with spread_side(), default reserve 4pt in EN; the EN estimate runs
   4-8pt short. Fix (t11.py only): reserve 16pt in EN; AR keeps its default 24 (output unchanged).
   Measured in real Word (demo CV, EN, both papers): reserve 8 -> 2 pages, 12 -> 1 page, 16/20/24 -> 1 page.
   16 = 4pt beyond the measured threshold, same value t21 uses.
2. e2e test_journey_ar::test_the_gallery_ignores_the_documents_language: page.request.get() is an API call and
   sends no Accept-Language, so the server saw a no-signal visitor (Arabic since feature/seo). The request now
   states "Accept-Language: en-US", like conftest's en-US page. Test change only.
3. docs/CVSTAND_TEMPLATES_GUIDE.md for two papers: §3 (paper row: app/paper.py single source, page.h,
   data-paper/data-page-h, autofit MAX_H; A4 goldens), §3.1 rewritten (Letter 850x1100 / 0.72pt, A4 850x1202 /
   0.70033pt, PDF + Word sheets, which paper a CV is on, Word helpers, no literals), §4 (both-papers rule for
   every NEW/replaced template; steps 2/4/5/6/7), §11 (screenshots + 2 checklist rows), §15 prompt. Also §8.1's
   stale "Word page is US Letter" line.
VERIFIED:
- Real Word (only my own Word PIDs, Start-Job harness): before = t11 EN 2 pages on Letter + A4, AR 1 + 1;
  after = all 4 x 1 page (612x792 / 595.3x841.9). Before/after page images (Word's own PDFs, rendered by
  Windows.Data.Pdf): Desktop\review-fixes-2026-11-18\t11\{before,after}\.
- Word hash diff, 1176 exports (sample + demo CVs x EN/AR x cv/letter/both x Letter/A4 x 49, fonts masked):
  exactly 8 differ = modern-t11 EN cv + both, on both papers and both CVs, word/document.xml only. Every other
  template, all AR, all letter-only files: identical.
- Letter pixel + HTML goldens: unchanged (fast suite).
- test_docx_designs + test_docx_sizes + test_stat_chips_word + test_docx_joined_rtl + test_docx_cloud_fonts +
  test_paper: 481 passed. e2e test_journey_ar.py: 14 passed. Fast suite alone: 6300 passed, 1922 skipped, 0 failed.
NOT VERIFIED: the full e2e suite was not re-run (only test_journey_ar; the t11 change is Word-only).
  t11 EN with user content much longer than the demo CV still depends on the estimator (as every template does).
NEEDS THE USER'S MANUAL WORD CHECK: modern-t11 EN on Letter and A4 (Language now sits ~12pt higher on the rail).
  Still open from feature/paper-size: modern-t4 EN A4, modern-t22 EN/AR A4.
# RESUME HERE - 2026-11-18 PAPER SIZE RUNS 1-5 DONE (feature/paper-size, NOT merged; main untouched)
DONE (Run 5):
- e2e: all 50 files, ONE AT A TIME in the foreground (stdin from /dev/null, 380s cap per file). 1,629 passed (counting test_ribbon after the fix),
  1 failed = PRE-EXISTING test assumption (below). Per-file log: scratchpad e2e_results.txt (summarised here).
- FIXED a Run 1 regression found by test_ribbon (3 failures): the A4|Letter switch pushed the labels toggle onto a
  2nd ribbon row at 1440px (79 cmds + 520 groups + 168 switch + 28 toggle + gaps = 825 > 811px). Now: the word
  "Paper size" is visually hidden (still the group's aria-label + tooltip; compact mode already hid it), seg
  padding 9->8px, .rb-groups basis 520->480px. Measured EN+AR: ribbon is one line (43px) at 1280/1366/1440/1600
  exactly as before the switch; 1100 unchanged (2 lines before and after). TRADE-OFF: 1200-1279px windows now
  take 2 lines (were 1) - the 98px switch does not fit there without squeezing the selects under their 72px min.
  Re-ran after the fix: test_ribbon + test_ribbon_font_fixed 21 passed; mobile_layout, paper_builder,
  fonts_section, font_roles, arabic_builder, journey all passed.
- Two files stalled mid-run inside my loop (autofit_gate 40 min idle, brand_and_cache 380s); both pass alone
  (98 in 99s, 19 in 18s). Cause: pytest inherited the loop's stdin; with stdin=/dev/null no further stalls.
- Fast suite, alone, after the fix: 6300 passed, 1922 skipped (e2e), 0 failed (15:36). Letter pixel + HTML
  goldens unchanged.
PRE-EXISTING, NOT FIXED (not caused by paper size; for a later branch):
- e2e test_journey_ar::test_the_gallery_ignores_the_documents_language fails: also fails at bfc37f4 (this
  branch's parent), passes at 32e10a3. feature/seo made a no-signal visitor Arabic; the test does not state an
  English browser. Test assumption, not a product bug.
- modern-t11 EN Word = 2 pages in real Word on Letter and A4 (user decision 2026-11-18: separate branch).
NEEDS THE USER'S MANUAL WORD CHECK: modern-t4 EN A4 (reserve change), modern-t11 EN both papers (the bug),
  modern-t22 EN/AR A4 (new rail picture). Optional look: any A4 cover letter in word-a4-letter\.
# RESUME HERE - 2026-11-18 RUN 4 DONE (feature/paper-size; Run 5 = e2e one file at a time + fast suite next)
USER DECISION 2026-11-18: modern-t11 EN 2 pages in real Word (Letter AND A4, demo CV; "German · Fluent" goes to
  page 2) is LEFT for a separate fix on its own branch later. Not caused by A4. Do not fix it on feature/paper-size.
DONE (Run 4):
- Real Word (Word 16, Start-Job harness, only my own PID stopped, user's Word untouched): 106 A4 files
  (49 x EN/AR cv + 4 templates x EN/AR cv+letter) -> 105 correct (cv 1 page, both 2 pages, all 595.3x841.9pt).
  The 1 exception = modern-t11 EN (above). Files + Word PDFs: Desktop\review-paper-2026-11-17\word-a4\.
- Real Word, cover letter ALONE (part=letter) on A4: 98 files (49 x EN/AR) -> 98 x 1 page, all 595.3x841.9pt.
  Files + Word PDFs: Desktop\review-paper-2026-11-17\word-a4-letter\.
- FIXED (A4 only) modern-t4 EN: References (push_to_bottom, a row that cannot split) went to page 2 on A4. Measured:
  the estimator ran ~28pt short on A4 vs ~22pt on Letter (Letter ends 2pt from the margin). push_to_bottom now holds
  12pt more on non-Letter paper. Re-checked in real Word: 1 page.
- FIXED hidden Letter values in Word designs: common.py _above width 612.0 -> page_w_pt(); pt->px "/ 0.72" in
  common.py (rounded blocks) and t14 (x2) -> px_pt().
- letter capacity per paper was done in Run 3 (A4 +102px for every template).
VERIFIED: Letter Word output still identical (196 files vs the pre-Run-3 HEAD, fonts masked); test_paper +
  test_docx_designs + test_docx_run8_sidebars 492 passed; real Word 203/204 A4 files right (t11 EN = known bug).
NOT VERIFIED YET: Run 5 (e2e one file at a time + full fast suite).
NEEDS THE USER'S MANUAL WORD CHECK (none hung; automation checks page count/size, not looks):
  modern-t4 EN A4 (reserve change), modern-t11 EN (both papers, the bug), modern-t22 EN/AR A4 (new rail picture).
# RESUME HERE - 2026-11-17 RUN 3 DONE (feature/paper-size: Word engine on A4; Run 4 real-Word check next)
DONE (Run 3):
- docx.render_docx binds paper.use(data) for the whole export (body moved to _render_docx).
- docx_design: px_pt(), page_w_tw(), page_w_pt(), page_h_pt(), page_h_px(); pt()/tw() follow the paper. The old
  PX/PAGE_W/PAGE_H_PT constants stay as LETTER values for callers. size_sections(doc): A4 only, sets 11906x16838;
  called in new_document() (design/ATS/letter paths) and after docxtpl render (masters are Letter).
- docx_layout: PAGE_W/PAGE_H_PT/PAGE_W_PT uses -> _page_w_tw/_page_h_pt/_page_w_pt (TEXT_W left: gutter master).
- docx_ats avail, docx_letter section size + rail height, word_designs/common.py avail + sidebar rect, literal 1100
  rects in t5 t7 t8 t9 t11 t12 t14 t15 t18 t22 t23 t24 -> page_h_px().
- t22 Word rail: modern-t22-{en,ar}-a4.png (tools/build_t22_rail.py writes both papers); t22.py picks by page height.
  The tool re-encoded the Letter AR PNG with identical pixels -> original bytes restored (git checkout).
- letter capacity per paper (Run 4 item, done here because its --check test needed it): letter_capacity.json gains
  "templates_a4" (Letter table byte-equal; every template +102px height, same widths); letter.room() reads the
  table of paper.current(); letter.document_html binds the paper.
VERIFIED: Letter Word output identical for all 49 x EN/AR x cv/both (196 files; every part except word/fonts/* and
  fontTable.xml, whose obfuscation key is random per export) vs HEAD in a worktree; A4: 294 files (49 x EN/AR x
  cv/letter/both) all build and every section is 11906x16838; tests/test_paper.py 143 (Word cases added);
  fast suite: first run killed by Claude Code for LOW MEMORY at 35% (0 failures by then); re-ran only the rest in
  7 foreground chunks: all green (1 failure = capacity json not yet rebuilt -> rebuilt -> passes).
NOT VERIFIED YET: one page in REAL Word on A4 (Run 4), e2e (Run 5).

# RESUME HERE - 2026-11-17 RUN 2 DONE (feature/paper-size: templates + A4 goldens; Run 3 Word engine next)
DONE (Run 2):
- modern-t15: absolute sidebar = {{ page.h }} (done in Run 1) - fills A4, checked by eye.
- modern-t22 EN: A4-only branch in t22.j2 (Letter line untouched): rail centred at 604.25, width 1145.5, Archivo
  214->235px, stroke 5.5, kerns x1.0977. Measured ink end gaps A4 39/40 vs Letter 38/39.
- modern-t22 AR: 222px CLIPPED (ink as thick as the size, 222 > 215px rail - measured), so A4 keeps Letter's 202px and
  stretches the word along its length only: [data-paper=a4][dir=rtl] .vrail span { scaleX(1.0977) } in RTL_TYPOGRAPHY.
  Measured: ink x 642-846 (= Letter), end gaps 46/46 (Letter 45/45).
- NEW GOLDENS (pre-approved): tests/golden/pixels-a4/ (49, 850x1202) + `a4` HTML scenario (tests/golden/html/a4, 49).
  tools/golden.py --pixels --paper a4; tests/test_golden_pixels.py has the A4 twin; .gitignore un-ignores pixels-a4
  (the *.PNG rule would otherwise have left them untracked, the same trap as the Letter set).
- REVIEW FOR THE USER: C:\Users\User\Desktop\review-paper-2026-11-17\before and \after (all 49 x EN/AR x Letter/A4,
  196 PNGs each + probe json). before = Run 1 state, after = Run 2. Only t22 EN/AR A4 differ.
VERIFIED: Letter pixel goldens 49/49 unchanged; A4 pixel 49/49; HTML 5 scenarios x 49 (Letter 4 unchanged);
  before/after: every Letter screenshot pixel-identical; all 49 EN+AR A4 PDFs = 1 page, 594.96x841.92 (98/98);
  probe: no A4 element ends at 1100 except ats-t21 AR (a content block ending there by chance, looked at).
  CLAUDE.md compliance pass: diff is page height + rail geometry only; palette/type/structure/skill text unchanged.
NOT VERIFIED YET: Word (Runs 3-4), letter capacity on A4 (Run 4), full e2e (Run 5).

# RESUME HERE - 2026-11-17 RUN 1 DONE (feature/paper-size: engine + builder switch; Runs 2-5 next, in order)
USER CONFIRMED: old CVs (no `paper`) stay LETTER; new CV = A4, Letter if browser en-US/en-CA; user can switch.
DONE (Run 1):
- app/paper.py = the one source (LETTER 850x1100 0.72pt/px; A4 850x1202 0.70033pt/px, twips 11906x16838), paper_of,
  default_for_locale, ContextVar use()/current() for the exporters (Word engine uses it in Run 3).
- schema: optional root `paper` enum a4|letter. DEVIATION: normalize() does NOT add it (normalize goldens unchanged);
  templates get `page` as a render variable (rendering.canvas_html, letter.canvas_html).
- 49 roots + _letter.j2: height:{{ page.h }}px (t15's absolute sidebar too). Letter fragments byte-identical (tested x49).
- document_html: @page 850px {h}px; A4 docs carry <html data-paper="a4" data-page-h="1202">; Letter docs no attribute.
- autofit.js MAX_H from data-page-h (default 1100).
- pdf.py: per paper (page_css, format, scale). MEASURED DEVIATION: Chromium cannot emit ISO A4 595.28x841.89; every
  @page form (mm/pt/in/px/"A4") gives 594.96x841.92pt (= Chrome's own Save-as-PDF A4; 0.32pt off, inside ISO +-2mm).
  So A4 PDF = 594.96x841.92, scale 594.96/637.5 = 0.93327 (1px = 0.69996pt vs Word 0.70033: 0.05%). Paper.pdf_pt.
- builder: ribbon «حجم الورق» / "Paper size" A4|Letter switch (#paper-switch, undo-able, saved in the résumé, sent with
  every export); --page-h CSS var sizes the stage, iframe, zoom margin and drawer minis.
  New-CV default ONLY when #resume-data is the untouched demo: routes.builder sets data-new="1" (resume == seed_resume);
  in local SERVER_STORE mode a saved resume.json without paper therefore stays Letter (e2e tested).
- labels: Paper size / A4 tooltip / US Letter tooltip / "Letter" (kept Latin in AR per the user; SAME_IN_BOTH_SCRIPTS).
VERIFIED: tests/test_paper.py 130; e2e test_pdf_a4_page 22 (5 templates EN+AR cv, letter, both, px->pt), e2e
  test_pdf_letter_page 20 (unchanged), e2e test_paper_builder 8; fast suite 6227 passed / 11 failed -> the 11 were
  test assumptions (exact `var MAX_H = 1100;` pin; seed regex not allowing data-new) - fixed, those files re-run green.
NOT VERIFIED YET: pixel goldens (Run 2), all 49 A4 PDFs, Word (Runs 3-4), full e2e (Run 5).

# RESUME HERE - 2026-11-17 (feature/paper-size from feature/pricing bfc37f4: A4 / US Letter INVESTIGATION ONLY; no product code changed)
GOAL (user): two paper sizes for every CV + cover letter, A4 default and US Letter, chosen per CV, identical in preview,
PDF and Word; each a TRUE page the design fills. Full plan: C:\Users\User\.claude\plans\clever-bouncing-pearl.md.
DECISIONS PROPOSED:
- A4 canvas 850 x 1202px (width unchanged -> every width-keyed/absolute layout holds). A4 1px = 595.28/850 = 0.70033pt;
  PDF scale 0.93377 on format A4 (Letter keeps 0.96); Word 11906 x 16838 twips. Cost: A4 type prints 2.7% smaller in pt.
- New root field `paper: "a4"|"letter"` (schema root is additionalProperties:false). MISSING = LETTER (old CVs keep the page
  they approved; Letter goldens stay valid). New CV: A4, Letter if navigator.language is en-US/en-CA.
- Letter output must stay byte-identical: templates get height:{{ page.h }}px, which renders 1100 for Letter.
ENGINE TOUCH POINTS: app/rendering.py (_DOC_TMPL @page 850x1100, canvas_html), autofit.js MAX_H=1100, exporters/pdf.py
  (LETTER_PT/CANVAS_PX/PDF_SCALE/_LETTER_PAGE), docx_design PX/PAGE_W/PAGE_H_PT, docx_layout PAGE_W/PAGE_H_PT, docx_ats
  CANVAS_H, docx_letter Twips(12240/15840)+PAGE_H_PX, word_designs/common.py:46 + literal 1100 rects in t5 t7 t8 t9 t11
  t12 t14 t15 t18 t22 t23 t24, _letter.j2 height, letter_capacity.json (measured at 1100, rebuild per paper),
  builder.js:994 + app.css:684/687 preview height, schema.py, builder ribbon switch «حجم الورق».
49 TEMPLATES MEASURED (scratchpad probe: root height/@page/MAX_H -> 1202, EN+AR samples, bottom-edge pixel row vs Letter,
  elements still ending at 1100, contact sheets checked by eye):
- AUTO 47: ATS t1-t25; Modern t1-t14, t16-t21, t23, t24 (flex roots; sidebars stretch; bottom-pinned blocks move down).
- NEEDS WORK 2: modern-t15 (absolute sidebar height:1100px, t15.j2:22 -> 102px white strip); modern-t22 (rotated RESUME
  rail positioned for 1100: top:553.25px width:1043.5px; Word rail PNG needs an A4 pair, tools/build_t22_rail.py).
- Word: all 24 Modern Word designs need an A4 one-page re-check in real Word (avail budgets follow PAGE_H_PT).
- Note: white single-column templates get ~100px more white below content on A4 (autofit never expands) = page room.
TESTS/GOLDENS: Letter goldens (html 4 scenarios, pixels 49) must NOT move. NEW for user approval: tests/golden/pixels-a4/
  (49) + an `a4` HTML scenario. 11 test files hold a literal 1100 (stay Letter or get an A4 twin); new test_paper.py and
  an A4 PDF page test beside e2e/test_pdf_letter_page.py.
RUNS: 1 engine+switch 3-4h | 2 t15/t22 + A4 visual pass + A4 goldens for approval 2h | 3 Word engine 3h |
  4 Word fidelity in real Word + cover letter capacity 3h | 5 e2e one file at a time + fast suite 2h.
NOT DONE: everything above; this commit is the findings only. main untouched.

# RESUME HERE - 2026-11-16b (feature/pricing from feature/seo 95f5cc6: pricing copy + hook points behind PAYMENTS_LIVE; NOT merged, NOT deployed)
DONE (copy + UI only; NO payment code, no gateway, no external script; nothing gates a download):
- ONE SOURCE: app/pricing.py. PLANS day $1/1 day, week $3/7 days (popular), month $7/30 days; AUTO_RENEW False;
  fmt_usd ("$0.43", Arabic "0.43$" inside <bdi dir=ltr>); ar_count = Arabic number agreement incl. the adjective
  (24 قالباً عصرياً, 7 أيام, 30 يوماً, 24 ساعة, دولار واحد); copy_values(lang) + the `fill` Jinja filter put
  {modern} {ats} {total} {price} (+ {modern_ar} {ats_ar} {total_ar} {price_words}) into copy AFTER t().
  Counts: registry.counts() (24/25/49), used by the landing route, hero, cards, gallery title/description, meta.
- THE SWITCH: CVSTAND_PAYMENTS_LIVE (app/config.py strict _flag, default 0, .env.example), read only via
  pricing.payments_live() per request. Per the user's change after the plan:
  OFF = no price, no pass wording, no "from $1", no Pricing nav/footer link, /pricing 404 (and not in the sitemap),
  no pass FAQ, no JSON-LD offers, SEO descriptions without prices, AND no "free download"/"no sign-up" promise
  (neutral copy). Old EN hero h1 + old outlined _hero_ar.html are kept for OFF.
  ON = hero "Your professional CV — starting at just $1" (AR outlined _hero_ar_pricing.html), 4th bullet "Pay once…",
  #pricing section on landing + /pricing page (3 cards: price, duration, per day, "All 49 templates · PDF + Word ·
  Arabic & English", week badge "Most popular"/«الأكثر طلباً»), 5 pass FAQ items, cta-band "from $1",
  account intro, JSON-LD offers (3 x USD, eligibleDuration days), /pricing in the sitemap.
  Both states: user's sub-line with registry counts, bullets Two styles / PDF+Word / AR-EN, CTA "Start now".
- BUY BUTTONS: a disabled <button> "Coming soon"/«قريباً» even when ON. DEVIATION from the plan ("Buy", inert):
  a clickable button that does nothing is worse; switch the label when checkout exists.
- Removed claims: "Start building — it's free", "No sign-up" chip, "No sign-up, no paywall", account "downloading a PDF
  stays free, with no sign-up", meta "Free PDF download", JSON-LD price 0, "No account, no upload". 13 dead _UI_AR rows
  deleted (test_labels dead-row gate). docs/SEO_COPY.md rewritten (placeholders, two states, offers rule).
- STORAGE FAQ fixed (AR+EN), split on SERVER_STORE like the footer. Deployed: CV saved in this browser only,
  the account keeps no copy (db.py has no résumé table), download = browser sends it, server builds the file and
  keeps nothing (test_stateless), clearing browser data deletes it. Local: this browser + the app's data file.
  "Which family should I use?" replaced by the user's "Modern or ATS — which should I pick?".
- Arabic hero (ON): rebuilt with tools/outline_text.py --build-hero; price words come from pricing at build time.
  The dash is joined to the previous word by U+00A0 and the tool now splits runs on ASCII spaces only, so a line
  never starts with "—". The 4 existing outlined partials are byte-identical.
- CSS: .hero-checks (inline SVG tick, no CSS content) replaces .hero-trust; .price-grid/.price-card (logical
  properties, 3 cols, 1 col <=1024px). Arabic: per-day/includes Cairo 400; badge, duration, amount, hero bullets 600;
  headings unchanged.
VERIFIED:
- tests/test_pricing.py (new, 64): plans, ar_count 1..111, price grep over app/ (mutation: a planted "$1" fails it),
  monkeypatched PLANS/counts change every page, OFF: 7 pages x AR/EN no price/pass/free promise (mutation: against
  a live app 12/14 fail; /builder has no pricing copy either way), /pricing 404, no offers, sitemap; ON: cards,
  inert buttons, hero, FAQ, offers, sitemap, no free-download claim; storage FAQ; SEO_COPY.md.
- Fast suite: 6108 passed, 1842 skipped, 0 failed.
- e2e foreground one file at a time, switch OFF: brand_and_cache 19, mobile_layout 35, shell_cairo_body 9,
  shell_rtl_geometry 12. Switch ON (CVSTAND_PAYMENTS_LIVE=1): shell_cairo_body + mobile_layout 44. All passed.
- Screenshots Desktop\review-pricing-2026-11-16\: before\, after-switch-off\, after-switch-on\ (landing + /pricing,
  EN/AR, 1440/390; /pricing is 404 before and OFF), crops\, compare-hero-*.png (before | off | on). Measured rects:
  0 elements outside the viewport in all 24 captures.
NOT DONE / NOT VERIFIED:
- No checkout, no entitlement: downloads stay free whatever the switch says. Do NOT turn PAYMENTS_LIVE on in
  production before checkout exists: the ON copy says a pass unlocks downloads.
- Arabic copy (hero, cards, FAQ, storage answer) awaits the user's review. Pass = «باقة».
- Changing a price = edit PLANS + run venv/Scripts/python tools/outline_text.py --build-hero (test_hero_outline fails
  until then).
- Lighthouse not re-run; real devices not checked (Chromium only).

---

# RESUME HERE - 2026-11-16 (feature/seo from feature/pdf-letter: SEO, private until launch; VERIFICATION COMPLETE; NOT merged, NOT deployed)
DONE:
- THE LAUNCH SWITCH: CVSTAND_SITE_INDEXABLE (app/config.py, default 0; documented in .env.example).
  Read only in app/seo.py, from app.config at request time. While 0: X-Robots-Tag noindex,nofollow on
  EVERY response (pages, PDFs, fonts, /preview), <meta robots noindex,nofollow>, robots.txt
  "Disallow: /", /sitemap.xml 404. While 1: robots.txt allows the site, disallows
  /api/ /export/ /preview /account/ /dev/ /uploads/ /lang/, names the sitemap; the sitemap lists
  5 pages x ar/en with xhtml:link alternates. Sign-in/up and error pages set `page_noindex` = noindex for good.
  LAUNCH = set CVSTAND_SITE_INDEXABLE=1 on Railway. Nothing else.
- Per-language URLs: ?lang=ar|en (app/i18n.py) beats cookie + Accept-Language and is remembered like the
  switcher. lang_next() drops ?lang= (else the EN switch would bounce straight back to Arabic).
- USER CHANGE 2026-11-16: no cookie + no ar/en Accept-Language => ARABIC (i18n.NO_SIGNAL_UI_LANG).
  DEFAULT_UI_LANG stays "en" (catalogue base, normalise()). Tests that assumed the no-signal visitor was
  English were changed to state their visitor: e2e `page` fixture now locale="en-US";
  test_seed_language_journey._open_page en-US; fr-FR now expects Arabic; test_pwa footer test,
  test_ui_language unknown-cookie test and test_builder_seed_language bogus-cookie test updated.
- base.html head: per-page meta_description block, canonical (https://cvstand.com from brand.DOMAIN, never
  the request host), hreflang ar/en/x-default (x-default = ?lang=ar, user), og:* + twitter:* with
  absolute images (static/icons/og-image.png 1200x630, twitter-card.png 1200x600, copied from
  brand-kits/cvstand-aligned-sw12-gap24_6-r14-11/social/). Landing: JSON-LD WebApplication + Organization
  built in seo.structured_data() (template literals trip the label gates).
- New titles/descriptions for landing, gallery x3 cats, builder, AR+EN; sr-only H1 on the builder
  ("CV builder"/"منشئ السيرة الذاتية"). All copy listed in docs/SEO_COPY.md for the user's Arabic review.
  Visible headings unchanged. Old rows "Builder", "designer résumés, done in minutes" and the old
  sitewide description removed from _UI_AR (dead).
- test_labels MACHINE_META now also exempts og:type and twitter:card (fixed vocabulary, not reader text).
- brand-kits/ added to .git/info/exclude (local only, not committed).
- NOT DONE ON PURPOSE: font preload (planned step E). Lighthouse perf was already 99-100 and the faces
  are hashed, multi-weight files; a preload would gain nothing measurable and risks "preloaded but unused".
VERIFIED:
- tests/test_seo.py (new, 54 cases, all pass): switch off on the default app, switch on, ?lang, Arabic fallback,
  one H1 per public page.
- Fast suite: 6035 passed, 2 failed (test_pwa footer, Arabic fallback) -> fixed and re-run
  (test_pwa + test_seo + test_labels 139 passed). Full fast suite re-run after that fix (2026-11-16b):
  6037 passed, 1842 skipped, 0 failed (15 min).
- e2e, the 9 own-context files, FOREGROUND one file at a time with -rf (2026-11-16b): browser_store 9,
  autofit_gate 98, heading_clipping 5, name_fit 296, overflow_gate 99, ribbon 18, typography_apply 595,
  word_follows_the_builder 2, void_gate 50 = 1172 passed / 0 failed. One failure on the way, a TEST
  assumption, not a product bug: browser_store's two-visitor test built contexts with no locale, got
  Arabic and waited for the English "Saved"; both contexts now state locale="en-US", file re-run 9/9.
  The other 8 files needed no change (their checks do not read UI text).
- e2e: brand_and_cache, mobile_layout, offline, language_choice_sticks, language_consistency,
  language_switch, resume_per_language, seed_language_journey, selected_language_everywhere:
  110 passed + the 1 failure fixed and re-run (3 language files, 22 passed).
- roier-seo audit.js (Lighthouse, localhost only; audit-api.js never run). Scores are
  perf / a11y / best practices / SEO.
  - Before (EN): home 99/93/100/100, gallery 100/93/100/100, builder 99/96/96/100.
  - After, switch OFF: SEO 69 (EN and AR home). Expected: "blocked from indexing" = the private lock.
  - After, switch ON: /?lang=en 99/93/100/100, /?lang=ar 96/98/100/100,
    /templates?cat=ats&lang=ar 91/98/100/100, /builder?lang=en 99/96/96/100.
    SEO 100 everywhere, so the hreflang and canonical checks pass.
NOT DONE / NOT VERIFIED:
- Keyword priorities are judgment, not measured volume (no keyword tool). Check them in Search Console
  and Keyword Planner after launch. Cover letter has no page of its own yet: a gap for
  "cover letter" / "رسالة تغطية".
- Arabic copy awaits the user's review in docs/SEO_COPY.md.

---

# RESUME HERE - 2026-11-10b (feature/pdf-letter from feature/site-cairo: PDF page = US Letter; NOT merged, NOT deployed)
DONE (app/exporters/pdf.py only; rendering.py, templates, preview, Word untouched):
- PDF printed on US Letter 612x792pt at scale 0.96 (LETTER_PT, CANVAS_PX, CSS_PX_PT=0.75, PDF_SCALE=0.96,
  assert the height gives the same factor). An @page { size: 8.5in 11in; margin: 0 } is added to the
  HEADLESS page only, then page.pdf(format=Letter, scale=PDF_SCALE, prefer_css_page_size=True).
  1px = 0.72pt in the PDF = docx_design.PX. Was 637.92 x 824.88pt (0.75pt/px).
- MEASURED why not the brief's "Letter + scale 0.96": with prefer_css_page_size OFF Chromium already
  shrinks the 850px @page to the paper (0.96), so scale on top = 0.9216 (text 4% smaller than Word);
  with it ON the 850px @page wins and the page stays 637.92. The explicit @page override = V1 output.
- New tests/e2e/test_pdf_letter_page.py (via POST /export/pdf, never render_pdf in-process: a second
  sync_playwright breaks the session - tests/test_suite_invariants.py caught a first version): every page
  612x792 for modern-t1/t22, ats-t1/t22, EN/AR, cv/letter/both; largest text = canvas px x 0.72.
  Old code: 20/20 fail (size 48pt = 64px x 0.75, the known answer); new: 20/20 pass.
- docs/CVSTAND_TEMPLATES_GUIDE.md §3.1 updated; pdf.py docstring ("Letter @ 100dpi") corrected.
VERIFIED:
- Sweep 49 templates x EN/AR x cv+letter (196) + heavy sample cv (49): 245/245 still 1 page before and
  after; every page 637.92x824.88 before, 612x792 after.
- Review set Desktop\review-pdf-letter-2026-11-10\: modern-t1 + ats-t22 CV, modern-t1 letter, EN+AR:
  1 page each, 612x792, font sets identical before/after, all embedded (Arabic CIDFontType2, Latin
  Type3 = Chromium's form for the variable faces). compare-*.png = PDF page 1 before | after at the same
  96dpi (Chromium's own PDF viewer; pypdfium2 install was blocked): after = 0.96 x before.
- Goldens: test_golden_html + test_golden_pixels 247 passed, no golden file changed.
- Fast suite: 5982 passed + the 1 invariant failure, fixed and re-run (2/2).
- e2e batches 00-03 (24 files): 718 passed; one unnamed failure in batch 01 did not reproduce
  (55/55 twice). test_pdf_letter_page + test_pdf_fonts: 28 passed.
- e2e batches 04-07 (24 files, test_new_arabic_fonts_pdf .. test_word_themes_current), run 2026-11-10
  after memory was freed, FOREGROUND one file at a time with -rf: 881 passed / 0 failed
  (test_typography_apply 595 needs ~5 min: give it its own call). e2e COMPLETE: 48 files, 1599 passed,
  0 failed; the one batch-01 failure never reproduced.
NOT DONE / NOT VERIFIED:
- WORD page 1 render: Word COM opens the .docx but hangs on SaveAs2/ExportAsFixedFormat to PDF (hidden
  and visible, inside Start-Job); only my own Word PID was ever stopped. No LibreOffice on this PC.
  The .docx files are in the review folder's after/ for a manual check. Word page size is 612x792 by
  code (docx_design PAGE_W 12240 twips / PAGE_H_PT 792).

---

# RESUME HERE - 2026-11-10 (feature/site-cairo from feature/logo: Arabic SHELL text -> Cairo; NOT merged, NOT deployed)
DONE (Arabic only, app/static/css/app.css [dir=rtl] block):
- --font-body and --font-cta = "Cairo", "IBM Plex Sans Arabic", var(--font-ui). Cairo is the vendored
  VARIABLE woff2 (wght 200-1000, fsType 0, OFL; fonts_ar_shell.css declares 200 1000) -> 400 and 600 are
  real weights; nothing fetched or built. Its unicode-range is Arabic only: Latin bits ("EN", digits,
  e-mail) still fall back to Inter, as before.
- Cairo 400: prose, small text, .blurb (was 500), inputs/selects/textareas, ribbon. Cairo 600: every .btn
  variant (was Tajawal 700 primary / 800 outline), button, .tab, nav links (were 400), footer links,
  lang switch, labels, chips, badges, .hero-trust bullets, inline <b> in prose (was 700).
- Headings UNCHANGED: h1-h4 Cairo 600, hero Tajawal 800 (outlined), .eyebrow/.stat-strip b/.num Cairo 600,
  .faq summary Cairo 500. Non-<h*> titles PINNED to their old face (else they inherit Cairo):
  .sec > summary, .drawer .grp-label, .drawer .info b (drawer card titles) = IBM Plex Sans Arabic 700/800.
- FONTS.md roles table + note. Tests updated for the new decision: test_font_roles, test_primary_button_weight
  (ar Cairo 600, outline too), test_ribbon_font_fixed (ar Cairo), test_shell_cairo_weight (docstring).
  New tests/e2e/test_shell_cairo_body.py (every Arabic text node on /, /templates, /builder + drawer,
  /account/sign-in: non-heading = Cairo 400|600; headings keep their face). It fails on the old CSS (5 fail).
VERIFIED:
- Computed-style audit, English before vs after: byte-identical (Desktop review folder, audit-*.txt).
- 390px header: Arabic CTA got narrower (122 vs 143px); logo 34px, ratio intact; nothing wraps at 1024.
- Fast 5983 passed / 0 failed. e2e (48 files, 6 foreground batches) 1579 passed; one F at
  test_letterhead_matches_cv #70 inside a batch cut by the 10-min limit did NOT reproduce (file alone 99/99,
  same flake as 2026-11-08). --e2e tests in tests/ (golden pixels, bidi, rtl) 274 passed.
- Screenshots: Desktop\review-site-cairo-2026-11-10\ (before/, after/, compare-*.png).
NOT DONE / NOT VERIFIED:
- English unchanged (Inter; Fraunces accent) - waits for the user's approval.
- Real-device check (iOS/Android) not done; only Chromium.
- The 2026-10-07 and 2026-10-18 user rules (nav Cairo 400, blue buttons Tajawal 700) are superseded.

---

# RESUME HERE - 2026-11-10 (feature/logo: templates guide, page size/units fix; docs only)
- docs/CVSTAND_TEMPLATES_GUIDE.md: A4 and "use pt" removed everywhere. New §3.1 table:
  canvas 850x1100px with px inline styles (@page in app/rendering.py); PDF page.pdf(850px x
  1100px) MEASURED 637.92 x 824.88pt (Letter proportions, ~4% larger than Letter);
  Word Modern = US Letter 612x792pt, 1px = 0.72pt (docx_design PX / pt() / tw(), used by all
  word_designs/tN.py); Word ATS = same rule in docx_ats. User-chosen sizes are pt ->
  x4/3 px (typography/render.py PT_TO_PX) -> x0.72 in Word (apply_chosen_sizes).
  §4 Step 2/3/5, §6, §7.1, §8.1, §8.8, §11 checklist, §16 #6/#7 updated.
- Thumbnails removed from §3, §4 Step 3, §6 (none exist).

---

# RESUME HERE - 2026-11-09d (feature/logo: templates guide added; docs only, NO code change)
- CVSTAND_TEMPLATES_GUIDE.md moved from the repo root to docs/CVSTAND_TEMPLATES_GUIDE.md.
- Every unverified (magnifier) path checked against the code and marked verified:
  ATS ids t1..t25 (real key ats-tN / modern-tN); registry app/registry.py (Python, no JSON,
  no thumbnail field); HTML app/templates/resumes/<group>/<block>.j2; NO per-template CSS
  (inline styles + app/rendering.py); Word: Modern app/exporters/word_designs/tN.py,
  ATS app/exporters/docx_ats.py (from the markup, no per-template module); letter themes
  app/letter_themes.json (generated); golden tests/golden/{html,pixels,normalize};
  removal: no id mapping exists, store.load_meta() falls back to registry.default_key().
- Also corrected 4 rows already marked verified that were wrong: font registry (no
  registry.json; build.json), font files under app/static/fonts/, generated CSS is
  app/static/fonts/typography.css (not static/css/fonts.css), app/exporters/docx_font_embed.py
  (not app/export/).
- Flagged, NOT changed (design guidance, owner's call): §4 Step 2 says A4 and pt sizes, but the
  templates are an 850x1100px canvas (Letter; docx_ats: 1px = 0.72pt) with px inline styles;
  §3/§6 mention template thumbnails, which do not exist.

---

# RESUME HERE - 2026-11-09c (feature/logo: desktop logo 52px; NOT merged, NOT deployed)
- Desktop (>=641) header logo 44 -> 52px (<img> 199x52; renders 200x52, ratio 3.846),
  max-width:none on .logo img. --header-h 66 -> 72px on desktop (10px above/below the image,
  ~34px of ink = the old lockup's visible height); every item centred at y=35.5, EN/AR x
  1440/1024, one line each, scrollWidth = viewport.
- Phones (<=640) untouched: the media block resets --header-h to 66px; 390px rects identical
  to before (34px logo). Footer unchanged (40px, ink-to-tagline 10px).
- e2e squeeze test now (1440,52,72) (1024,52,72) (390,34,66): height, header height, centring
  and ratio, EN/AR. test_logo + test_brand 63/63; e2e brand + mobile layout 54/54;
  fast suite 5983 passed / 0 failed.

---

# RESUME HERE - 2026-11-09b (feature/logo: FINAL logo installed; NOT merged, NOT deployed)
- The 8 files from Downloads/static/icons-final copied unedited (byte-identical) over
  app/static/icons/. Checked first: no script/href/foreignObject/image in the SVGs (they carry
  a C2PA metadata block only); cvstand.svg viewBox 276.76 x 72.16 (3.835; the browser sizes it
  from width/height 277x72 = 3.847); PNGs 180/192/512/512 square; favicon frames 16-256.
  apple-touch + maskable are opaque white; icon-192/512 transparent (purpose "any").
- Sizes kept: header 44px (<img> 169x44), footer 40px (<img> 153x40), phones 34px (no step-down).
  Header height 66 -> 66; all items centred at y=32.5, EN/AR x 1440/390; scrollWidth = viewport.
- The new file has MORE transparent margin (measured render, 40px: 6.5 above / 7.5 below /
  ~6 each end), so 44px = ~29px of ink. Footer margin-block -6.5px -7.5px -> ink-to-tagline 10px.
- Phones (<=640): logo 130px wide. Paid for by header gap 8->5, side padding 14->12, button
  padding 10->8, and margin-inline -5px on the img (its transparent ends). max-width:none is
  REQUIRED: the global img max-width:100% resolves against the link, which the negative margins
  make 10px narrower -> the lockup squeezed to 120.8 (EN) / 113.8 (AR) at height 34.
  390 AR: ink-to-language-switch ~5.5px, 14px slack before the button.
- Tests: squeeze test now on the new ratio; mutation without max-width:none fails [390-34-en/ar].
  test_logo + test_brand 63/63; e2e brand + mobile layout 52/52; fast suite 5983 passed / 0 failed.

---

# RESUME HERE - 2026-11-09 (feature/logo follow-up: bigger header logo; NOT merged, NOT deployed)
- Header lockup 32 -> 44px desktop, 27 -> 34px phones (<=640); <img> 136x44. The real
  cvstand.svg ratio is 1379.93:445.72 = 3.096 (the brief's 3.835 / 169x44 is a different
  file's ratio; using it would have stretched the image). Header height 66 -> 66: the 44px
  image fits, --header-h unchanged (the builder grid's row is untouched). Every header item
  centred at y=32.5, EN/AR x 1440/390; no overflow (scrollWidth = viewport).
- Phones: header gap 10 -> 8, button padding 12 -> 10px. Without that the 390px ARABIC row ran
  ~7px short and squeezed the logo to 97.8x34 (ratio broken), height looked fine.
- Arabic: logo stays dir=ltr on the IMG, at the start (right) of the RTL row.
- Footer logo 32 -> 40px (<img> 124x40); margin-block -2.4 -> -4px cancels its transparent
  margin, so the tagline gap from the ink stays ~10px (was ~10.8).
- Builder has no site header (chrome block emptied): pixel-unchanged, as expected.
- Tests: new e2e test_the_header_logo_is_full_size_and_undistorted (height 44/34 + ratio,
  EN/AR); mutation with the old phone padding fails exactly [390-34-ar]. e2e brand 17/17, fast suite 5983 passed / 0 failed,
  mobile layout passes, test_logo + test_brand 63/63.

---

# RESUME HERE - 2026-11-08 (feature/logo from origin/main 32e10a3; NOT merged, NOT deployed - site is offline on purpose)
- Logo installed from Downloads/static/icons (7 files, unedited) into app/static/icons/.
  Overwritten: apple-touch-icon.png, icon-192.png, icon-512.png. New: favicon.ico, logo-mark.svg,
  cvstand.svg, cvstand-dark.svg (PNGs/ico later replaced by square exports, below). The run-14 merge note (4d5f724) lives on feature/ats-word, not here.
- base.html: favicon = icons/favicon.ico (inline data: SVG gone); header + footer = the lockup
  <img cvstand.svg alt=brand_name height 32> ALONE (the box already says "CV": no HTML wordmark
  beside it). dir="ltr" sits on the IMG: on the full-width footer link it threw the Arabic logo
  to the left edge (caught by the after-screenshots). .logo-mark CSS removed (nothing else used it).
  The svg has 44/446 transparent margin: 32px = the old 26px ink; phone 27px = old 22px; the
  footer img has margin-block -2.4px so the tagline does not move (measured <= 0.1px).
  Header height 66 -> 66 and button rects identical, EN/AR x 1440/390.
- No dark header/footer exists -> cvstand-dark.svg ships but is unused.
- Manifest: already listed icon-192/icon-512 exactly as asked; unchanged.
- Follow-up: square exports from Downloads/static/icons-square replaced apple-touch-icon (180),
  icon-192, icon-512, favicon.ico (16-256, all frames square) and icon-maskable-512 (new CV mark
  inside the safe zone). SVGs untouched; that folder's preview.png not shipped.
- Tests: tests/test_logo.py (7 icons 200 + magic bytes; base.html favicon/lockup/no "CV CVStand";
  manifest sizes; every manifest PNG square AND its declared size, apple-touch 180x180, every
  favicon frame square - the old 192x183 icon fails it); test_brand WORDMARK + e2e test_brand_and_cache now assert the lockup image
  (loaded, alt=CVStand). Mutation: old base.html -> 12 fail.
- Suites: fast 5981 passed / 0 failed; browser 1564 passed / 0 failed (one F inside a batch cut
  off by the 10-min tool limit did not reproduce: test_letterhead_matches_cv alone 99/99);
  verify_docker_context OK (588); test_requirements_cover_imports 3/3.
  After the square icons: fast 5983 passed / 0 failed; e2e brand 13/13; browser suite not re-run
  (only icon files and tests/test_logo.py changed).

---

# RESUME HERE - 2026-10-21 (run 13b on `feature/ats-word`: letterhead = CV header in Word + PDF; NOT merged)
User's review fixes, all in the shared letter code:
1. TOP GAP (Word, "CV + letter"): the letter section got Word's DEFAULT header paragraph
   (a line tall) -> with header distance 0 over a ~0 top margin the letter page sat 13.4pt
   lower (ats-t7, measured on the old build). docx_letter.append_document: a letter with
   its own header (Modern) copies it EXACTLY; one with none (ATS) gets a zero-height one.
2. ARABIC NAME SIZE: the Arabic CV takes a fit step (Word type 0.90-0.96; PDF density
   0.91-0.97) that the letter did not. Word: ATS letters build with the CV's fit
   (docx_ats.fitted base=, body pre-divided), Modern letters draw the emptied design with
   the CV's fit + _place_like_cv (the CV's spacing on the name and its letterhead lines -
   modern-t9 centred its name block from the column's contents). PDF: the export lays the
   CV out first and passes its fit (pdf._print); the letter's .tpl data-header-fit pins
   the letterhead (autofit.js pinned(), opt-in; CV pages pixel-identical 196/196) and only
   .cl-body is fitted; builder preview does the same client-side (builder.js pinLetterhead).
3. Band height / name column kept: CV content inside the name's band or the name's own
   column (when the body is elsewhere) is HIDDEN IN PLACE (visibility:hidden,
   data-letter-hidden); Word blanks the same lines (docx_letter._band_content/_blank).
Proof: tests/e2e/test_letterhead_matches_cv.py (PDF, 98 + export check) and
tests/test_letterhead_word.py (Word structure, 442) - all within 1pt; real Word 98/98:
name position <= 0.24pt, band 0, size 0 (standalone and CV + letter). Letters 98/98 and
longest 98/98 one page in Word; longest letter fits all 49 x EN/AR in PDF.
Unchanged: Modern CV Word 96/96 vs main, ATS CV Word 50/50 vs run 13, CV pages 196/196
pixel-identical vs main. Suites: fast 5969 passed / 242 skipped / 0 failed; browser all
batches 1564 passed / 0 failed. Review: Desktop "CVStand ATS Word review"/4 Letterhead top.

---

# RESUME HERE - 2026-10-20 (run 13 on `feature/ats-word`, from main cf85458; NOT merged; main untouched)
A. ATS WORD FILES built from each template's OWN markup: app/exporters/docx_ats.py reads the
   rendered template's inline styles into Word BODY paragraphs (shading for bands, right tab
   stops for dates, tab-stop columns, paragraph borders for rules, a raised underscore tab
   leader for "LABEL ----", inline drawings for dots/bars beside the real level word). No
   tables, text boxes, floating shapes or header/footer text. Real Word, demo CV: before
   5.1-21.2% strict, 42/50 two pages -> after 4.2-9.9% strict, 50/50 one page (table in
   Desktop "CVStand ATS Word review"/README.md). tests/test_ats_word.py = the ATS rules
   (601 checks: body-flow only, plain text == the template's text in order, headings real
   text kept-with-next, Auto spacing, fonts embedded). Measured facts: docs in the module
   (mixed-face CSS line boxes, Chromium rounds ascent/descent, Word gives a drawn border no
   height, English PDF autofit never scales type -> English Word fits by gaps only).
B. LETTERHEAD = the CV's own header: letter.letterhead_canvas() = the CV canvas with the CV
   content taken out (sections, summary, stats, entries; contact kept) and the plain body
   (_letter_body.j2) set where the main column's first section stood. Word: ATS via
   docx_ats on that page; Modern = the template's own Word design with the CV emptied, body
   in the column that held the jobs (docx_letter.design_letter_doc), stepped down until the
   column estimate reads -15pt. CV+letter = letter copied into its own section
   (docx_letter.append_document). Body size by measured room: tools/build_letter_capacity.py
   -> app/letter_capacity.json (--check test). Longest letter 1 page in all 49 x EN/AR,
   PDF and real Word; demo letters 98/98 one page in Word.
C. ARABIC FILE NAMES: app/filenames.py (Content-Disposition filename*=UTF-8, ASCII fallback,
   Windows/Mac-forbidden characters stripped); builder.js reads the header. English header
   byte-identical to before ("Wren_Ashworth.pdf"; builder lower-cases as it did).
Suites: fast 5527 passed / 242 skipped / 0 failed; browser 6 batches (45 files) 1465
passed / 0 failed; real Word: ATS CVs 50/50, letters 98/98 demo + 98/98 longest, CV+letter
8/8 (= CV + 1 page). Pushed feature/ats-word only (§9 form). Local server: run.py live-like.
Unchanged (proved): Modern CV Word files 96/96 vs main (ids masked); CV document HTML
196/196 vs main (= PDF/website). No golden touched. Step 7 OFF.
Known, not changed: modern-t12 EN Word CV clips its name's top (pre-existing; the letter
shows the same); ats-t18 Word draws its side rule continuous where the PDF breaks it per
section; modern-t13's letter band is shorter than the CV's (the CV band holds the stats).
Scratch tools (this session's scratchpad): gen_docx.py, word_pdf.ps1 (+word_all.ps1: one
Start-Job per batch - a direct child powershell stalls Word COM here), cmp.py, dy.py,
pitch.py, lcmp.py, letter_sheet.py, thumbs.py, make_review.py.

---

# RESUME HERE - 2026-10-19 (MERGE + DEPLOY run 12: feature/builder-ui MERGED into main and LIVE)
- main = cf85458 (fast-forward from e56240d; carries feature/word-fidelity). Live on Railway
  as deployment 228d898a-f27e-4d24-b4c0-e620cc88d9fa (built from cf85458, SUCCESS).
- ROLLBACK: tag pre-merge-2026-10-19 (pushed) = old main e56240d; previous live deployment
  78d1c5ed-a201-4afe-8ad9-621d67fe6564 (now REMOVED in Railway's list - redeploy by id
  from the dashboard, or `git revert` on main + push).
- Gates before the push: fast 4889 passed / 0 failed; browser 6 batches = 44 files, 1462
  passed / 0 failed (77, 113, 419, 596 typography, 247 batch 5, 10 Word-builder); real Word
  tools/verify_word_embedding.py 98/98 (46 flow to 2 pages, allowed) + letters 6/6
  (letter 1 page, both = CV + 1); verify_docker_context OK (586 files); fresh venv from
  requirements.txt alone imports all 13 third-party packages + create_app(); secrets
  audit clean; root Fonts/ untracked + in .dockerignore.
- Live: smoke_deploy 25/25; live checks 46/46 (EN/AR pages + language sticks; PDF + Word
  for modern-t4 / modern-t13 / ats-t1 x EN/AR with non-default fonts, chosen fonts
  embedded in both; cover letter box, own-page preview, cv/letter/both downloads;
  Import "Coming soon"; no assistant UI, POST /api/assist 404); HTTP logs 0 x 5xx.
- This note is committed on feature/builder-ui ONLY (pushing main again = a second,
  unapproved deploy). main is 1 doc commit behind the branch - harmless.
- Seen, NOT changed (pre-existing on old main too): download filename keeps ASCII only
  (`[^\w\-]` in builder.js), so an Arabic name downloads as `_.pdf` / `_cover_letter.pdf`.
- Still for the user: ANTHROPIC_API_KEY on Railway to switch Import on; step 7 OFF.

---

# RESUME HERE - 2026-10-19 (run 11 on `feature/builder-ui`, from da5b0e2; NOT merged; main untouched)
- The September writing assistant (`/api/assist`, EN<->AR adaptation, no UI) got its OWN
  switch: app/assist.py `ENABLED = False` (code constant, NOT an env var). A key now turns
  on Import my CV only; with the switch off /api/assist is 404 before any client/call.
  Model moved claude-opus-5 -> claude-haiku-5-5 (adaptive thinking, effort low).
  tools/assist_samples.py refuses while off. Flip ENABLED only after the user approves
  docs/AI_ASSISTANT_PLAN.md. Tests: tests/test_assist.py (switched-off section).
- Cover letter is always its own page: tests/test_cover_letter.py (Word: letter after the
  CV's last section break, section type nextPage, all 49 x EN/AR; letter alone has no CV)
  + tests/e2e/test_letter_own_page_builder.py (PDF: both = CV pages + 1, CV pages
  unchanged, letter only on the last page, also for 2-page CVs; preview: separate frame
  below the CV, no overlap).

# RESUME HERE - 2026-10-19 (run 10 on `feature/builder-ui`, from ee25bc0; NOT merged; main untouched)
1. Ribbon keeps the INTERFACE font (labels, buttons, selects, menu options = the
   form fields' face, Inter / IBM Plex Sans Arabic) whatever font is chosen; the
   Font select no longer draws itself in the chosen face. e2e/test_ribbon_font_fixed.py.
2. Arabic blue (.btn-primary) buttons Tajawal 800 -> 700 (shell has no Tajawal 600);
   English unchanged. e2e/test_primary_button_weight.py.
3. COVER LETTER: "Add a cover letter" box (off by default) -> resume["cover_letter"]
   (per-language store + undo for free). ONE layout resumes/_letter.j2 dressed in the
   template's identity measured into app/letter_themes.json (tools/build_letter_themes.py,
   --check gate): band / side column / open header, rail, colours (contrast >= 4.5,
   deepened not replaced), CV role hooks (.cv-name/.cv-section) so the ribbon + Arabic
   policy apply. Preview = own page after the CV + CV / Cover letter switch. Downloads
   `part` = cv | letter | both (PDF joined with pypdf - now pinned; Word letter in its
   own section with its own header). OFF = byte-identical CV outputs (294 outputs + 12
   PDFs vs d20ff71). One page: schema caps; PDF autofit (all 49 x EN/AR); Word: English
   long letters a step smaller (docx_letter.WORD_BODY_SIZES_EN, measured in real Word).
   Review: Desktop "CVStand run 10 review/3 cover letter" (modern-t4, t13, t3, ats-t1).
4. docs/AI_ASSISTANT_PLAN.md - PLAN ONLY (Haiku 5.5: Improve / Tailor / Write my letter,
   costs, limits, privacy, errors, time). Root AI_ASSISTANT_PLAN.md points to it.
5. IMPORT MY CV built, AI step DARK until ANTHROPIC_API_KEY exists (button "Coming soon").
   app/importer.py (bytes-checked types, macro/DOCTYPE/zip-bomb refusal, pypdf, NFKC for
   Arabic PDF text, upload kept in memory, verbatim_guard drops anything not word for
   word in the CV), app/ai_quota.py (10/day per user in SQLite, refund on provider
   failure, monthly budget default $15 / CVSTAND_AI_MONTHLY_USD). Review -> Replace / Add
   / Cancel, one undo step. Tests mock the client (no API call was ever made).
Suites: fast 4768 passed / 0 failed (opt-in run: 4776 passed, 77 old n/a skips);
browser 6 batches, every e2e test, 0 failed; Word batch (100 files, real Word): letters
1 page, CV + letter = CV + 1 page, EN + AR.
NOT done / for the user: add ANTHROPIC_API_KEY on Railway to switch Import on (steps in
the run-10 report); no golden changed; step 7 OFF; t22 rail untouched.
Local server: run.py live-like on :5000.

---

# RESUME HERE - 2026-10-08 (run 9 on `feature/builder-ui`; NOT merged; main untouched)
1. modern-t4 Arabic ribbons now as tall as English (PDF 48->40px, Word 47->41px;
   EN 40px unchanged): Arabic label takes Archivo's line 1.088 (t4.j2 + Word
   true_lines). Folds still mirrored. Tests: test_t4_ribbon_fold.py, e2e/test_t4_ribbon_height.py.
2. Speed: app/compress.py = gzip (stdlib) for text + TTF, `font/ttf` MIME, 1-day
   cache on /static/fonts|icons|rails; CSS/JS stay no-cache. First-visit bytes
   -40..70%; AR gallery slow-mobile 9.8s->6.7s; LCP <= 1.3s everywhere. Numbers:
   Desktop "CVStand run 9 review/2 page speed". Railway untouched.
3. Arabic heading clipping = outlined-SVG headings clip at their viewBox
   (inline svg overflow hidden): "دقائق" tail and the dots of "احترافي" were cut.
   Fix: overflow:visible (app.css). Live-text headings: none clipped (geometric
   scan, AR+EN, desktop+phone). Test: e2e/test_heading_clipping.py.
4. Language: cookie `ui_lang` (1 year, path /, Lax) renewed on every page view;
   switcher keeps the query string; in-language error pages (404/405/500,
   app/templates/error.html); builder bar has its own switcher (phone: "ع"/EN).
   Accept-Language only decides for a visitor who never chose (stores nothing).
   Tests: e2e/test_language_choice_sticks.py, test_language_cookie.py.
5. One-line font bar: Section -> Font -> Weight -> Size (#ty_section).
6. Stat chips centred (number + label) in modern t1 t3 t4 t7 t9 t11 t13 t16 t18
   t19 t21 t23, PDF + Word. Goldens updated WITH approval: 36 HTML
   (gpa/partial/sample x those 12) + 12 pixel (tests/golden/pixels/<those>.png).
Suite: fast 4287 passed; browser 1559 all green in batches; Word batch (48 files) done.
Review: Desktop "CVStand run 9 review". Local server: run.py live-like on :5000.

---

# RESUME HERE - 2026-10-07 (BUILDER UI run on `feature/builder-ui`, branched from `feature/word-fidelity`; NOT merged; main untouched)
Both branches still wait for the merge decision; this one carries word-fidelity too.
1. Font RIBBON above the preview (builder.html #ribbon, builder.js ribbon block):
   Name/Headings/Details x Font/Weight/Size; labels or icons+tooltips (toggle,
   localStorage `cvstand:ribbon-labels`); compact automatically <=900px. Moved,
   not copied: same ids/keys, the form's Fonts section is gone.
2. UNDO (100 steps, Ctrl+Z everywhere, typing coalesced per field burst):
   text, list entries, photo, fonts, Default fonts, template. NOTE: the builder
   has NO colour control, so "colour choices" has nothing to undo yet.
3. CAIRO one step lighter in the ARABIC shell only (app.css "CAIRO ONE STEP
   LIGHTER"); English and CV templates untouched (e2e test_shell_cairo_weight).
4. modern-t4 Arabic ribbon folds mirrored (t4.j2 + word_designs/t4.py, VML+DML);
   English pixel-identical. There is NO Arabic golden for t4 (goldens are EN).
5. BUG fixed: (a) one localStorage résumé shared by both languages -> now
   `cvstand:resume:<lang>`, old slot migrated by its script; (b) sw.js served
   code cache-first under a hand-bumped VERSION never bumped since 09-14 -> code
   network-first + VERSION stamped by /sw.js from a static fingerprint.
   Tests: e2e/test_resume_per_language.py (mutation-checked), test_pwa.py.
6. DEFAULT FONTS button (all nine keys null), undoable.
7. Nine Arabic families via tools/build_fonts.py (pinned commit, OFL, +32 faces,
   +7.8 MB): Beiruti, Changa, Zain (Headings); Parastoo, Alyamama, Cascadia
   Code, Cascadia Mono, Vazirmatn, Estedad, Zain (Details). All have Arabic.
   Cascadia ships unmodified (RFN). Zain has no Latin-Ext (Work Sans fallback).
   Calibration measured (step 7 still OFF). Samples: Desktop "CVStand new
   Arabic fonts"; review images: Desktop "CVStand builder-ui review".
   Real Word: all 9 drawn from the embedded file; Beiruti/Changa/Alyamama
   samples are 2 pages in Word (1 in PDF) - the known §1b user-settings gate.
Suite: fast 4247+ passed; browser 5 batches all green; Word batch done.
Local server: run.py live-like on :5000, left running.

---

# RESUME HERE - 2026-10-07 (WORD FIDELITY run 8 on `feature/word-fidelity`; NOT merged; main untouched)
- Sidebars solid on Word's SCREEN: the colour lived only in the header, which
  Word dims while editing -> page shapes copied into the body (page 1 + last
  page; docx_design.body_page_shapes). 19 templates checked by Word window
  capture (scratch 3f1e2a02.../wshot.ps1 uses PrintWindow - never the screen).
- 46/48 <= 10% strict in Word (t9 EN 15.2 / AR 12.6 as run 6), all 1 page.
  Full suite 5374 passed / 0 failed; batch 5 247 passed.
- t1 AR side spacing like the PDF; t10 card rounded.
- WAITING on the user: item 3 (EN t7/t9/t12 at 12pt) - O1 type floor 0.88
  recommended, NOT applied. Then the merge (merge plan: READY for step A).
- User-settings gate: large chosen sizes -> 2 Word pages where the PDF fits
  (merge plan §1b).
- Local server: run.py live-like on :5000, left running.

---

# RESUME HERE - 2026-10-06 (WORD FIDELITY run 7 on `feature/word-fidelity`; NOT merged; main untouched)
- User's review of the 24 AR downloads: findings confirmed in real Word first.
  Their files = Details 12pt Markazi Text (t1-t4, t6-t16). Most LibreOffice
  findings were their LibreOffice version (26.8 draws the fills).
- Fixed (decisions 69-73, queue "Run 7"): Word type fit = the PDF's autofit
  steps (docx_design.render, TYPE_FIT_*, doc.cvstand_fit) -> all 7 AR
  overflows 1 page in Word; corner-mask hairlines; t23 dots + pill; t21
  header masks; photo ring outer edge; t20 photo strip; t10 sliders.
- NOT done: strict-% re-measure (Word PDFs in a1d5eef3 scratch fid/r7 exist;
  the compare stage was KILLED for low memory); suite batch 5 (browser); t1
  side spacing; EN t7/t9/t12 at 12pt still 2 pages.
- Server NOT running (stopped for the memory rules). Step 7 OFF. No goldens.
- This session's scratch: 3f1e2a02.../ (u/ = user's files in Word, a/ = after).

---

# RESUME HERE — 2026-10-05 (status-only session; NO fixes; `feature/word-fidelity`; NOT merged; main untouched)
- Save confirmed: tree clean, local = origin at 965fc7d before this note.
- Server was NOT running at start (run 6's process had ended); restarted
  `venv/Scripts/python run.py` (live-like, :5000) and LEFT RUNNING:
  /builder 200, GET /export/pdf 405. LATER KILLED by Claude Code for low
  system memory while idle - NOT running now; restart only when asked.
- Status unchanged from run 6 below: 46/48 <= 10% (t9 EN 14.58, t9 AR 12.65);
  t22 rail done (Cairo Black 900, fixed artwork); DrawingML+VML done.
- STILL PENDING: suite batch 5 (merge plan §1a), modern-t9 EN/AR fit,
  then the merge decision (user's call). Step 7 OFF. No golden updates.

---

# RESUME HERE — 2026-10-04 (WORD FIDELITY run 6 on `feature/word-fidelity`; NOT merged; main untouched)

## RUN 6 - portability, the t22 rail, the 90% target (queue "Run 6")
- docs/review/ excluded from the image (R6-1).
- Design shapes = DrawingML + VML fallback (app/exporters/docx_dml.py); layout
  byte-identical; LibreOffice now draws t2 bars / t22 rings and rail.
- t22 rail word: fixed artwork, Arabic Cairo Black 900 (96.8% of the rail),
  Word = header picture from tools/build_t22_rail.py (--check).
- 90% target: 46/48 demo files <= 10% strict in Word, all 1 page; exceptions
  modern-t9 EN (14.6%: Archivo 900 vs Archivo Black + a URL wrap) and AR
  (12.7%: content taller in Word, fit needed). Decisions 61-68.
- Suite: batches 1-3 + most of 4 green after fixes; **batch 5 NOT run (low
  memory)** - run it before merging (merge plan §1a).
- Local server: run.py live-like on :5000 (left running). LibreOffice is an
  ADMIN EXTRACT in this session's scratchpad (lo/x/program/soffice.exe), not
  installed; a partial winget download sits in %LOCALAPPDATA%\Temp\WinGet.
- Measuring tools (scratch a1d5eef3.../): ovl.py, vprof.py (DTW column
  offsets), heat.py (where the % sits), dy.py, wvw.py (Word-vs-Word),
  review6.py. Results: fid/final6.

---

# RESUME HERE — 2026-10-03 (WORD FIDELITY run 5 on `feature/word-fidelity`; NOT merged; main untouched)

## RUN 5 (finishing run 4 item 8, low-memory rules)
Rules this run: never Word + browser tests at once; suite in batches; close
every Word / server I start. Never push main / merge / deploy / env / DNS.
Step 7 stays OFF. No golden updates without approval.
- [x] R4-8a full suite in 5 batches: 5278 passed / 47 skipped / 0 failed
  (decisions 57-59 in docs/WORD_FIDELITY_AUDIT.md).
- [x] R4-8b all 24 re-measured (scratch a1d5eef3.../ovl.py r5 + review5.py r5);
  review page + Desktop folder refreshed. shots.py/ovl.py now refuse to attach
  to an existing Word and only ever stop the PID they started.
- [x] R4-8c run.py (live-like) RUNNING on :5000 (python PIDs 20692 + reloader child 10132,
  started 2026-10-03 ~21:10); builder EN/AR check done, t11/t6/t19 AR phone fix (decision 60).
- [x] Merge prep (NOT executed): docs/MERGE_PLAN_WORD_FIDELITY.md. Waiting for the
  user's approval of step A (merge) and, separately, step B (push main = deploy).
  OPEN before step A: re-run suite batches 4-5 (typography_apply + calibration
  page + word gates; autofit/overflow/void gates) - stopped by LOW MEMORY at
  ~21:45 on 2026-10-03, not restarted per Claude Code's rule. Decision for the
  user: docs/review/ (16 MB) ships in the Docker image (docs/ not excluded).
Two WINWORD windows open at start (19:24, one = the user's own Arabic doc
"كحلي ذهبي-2") are the USER'S - never close them.

---

# RESUME HERE — 2026-10-02 (WORD FIDELITY run 4 on `feature/word-fidelity`; NOT merged; main untouched)

## AUTONOMOUS RUN 4 (user away ~7 h)
Queue: `docs/WORD_FIDELITY_QUEUE.md` "Run 4" (take the next unticked item);
decisions 40-56 in `docs/WORD_FIDELITY_AUDIT.md`. Never push main / merge /
deploy. Local server: `venv/Scripts/python run.py` now starts LIVE-LIKE
(browser store); `--server-store` = the old single-user mode.
Done: R4-1/2 (cause of both = the local single-user mode), R4-3 (Arabic PDF
policy faces), R4-4 (Arabic phones isolated), R4-5 (7 "Calibri" fonts = M365
cloud first-open download; no code change), R4-6 (t22 t14 t21 t3 t9 t24 +
two cross-template fixes: RTL cell borders, estimator merged cells, foot push
after the fit), R4-7 (step 7 calibration built; optical scale OFF pending the
user's review). Item 8: Desktop "CVStand PDF font fix review" DONE. STOPPED at 2026-10-02
~17:00: the system ran low on memory and Claude Code killed the full suite
(--e2e), its watcher and the local server; per its rule they were NOT
restarted. Still to do on the user's go: R4-8a full suite --e2e, R4-8b
re-measure all 24 (scratch review4.py fid/<run>) + review page/Desktop
folder, R4-8c restart run.py + real builder EN/AR Word check.
Scratch: ovl.py now takes the app PDF image from Chromium (--pdfjs = old way).

---

# RESUME HERE — 2026-10-01 (WORD FIDELITY run 2 on `feature/word-fidelity`; NOT merged; main untouched)

## AUTONOMOUS RUN 2 (user away ~15 h)
Queue: `docs/WORD_FIDELITY_QUEUE.md` (take the next unticked item). Decisions,
measurement method, Arabic font table and the PDF FINDING:
`docs/WORD_FIDELITY_AUDIT.md` from "Run of 2026-10-01". Never push main /
merge / deploy; push this branch only (§9 form) + `git ls-remote`.

Scratch tools (session scratchpad a1d5eef3...): `ovl.py RUN keys` (demo+photo+refs
and long CV, EN/AR, real Word, strict + tolerant % and overlays), `dy.py RUN key
lang` (per-line vertical offsets), `hbox.py` (HTML element rects), `mval2.py`
(estimator vs Word), `calib.py` (per-face single lines), `ckpt2.sh "msg"`.

Status (2026-10-02): QUEUE COMPLETE. All 24 Modern templates have Word designs
(grades + % in docs/WORD_FIDELITY_QUEUE.md; 48/48 demo files 1 page in real
Word); item 4 chosen sizes in Word (tests/test_docx_sizes.py); item 5 review
page docs/review/word_fidelity_review.html + Desktop "CVStand Word fidelity
review" (236 images, 96 .docx); item 6 full suite --e2e 5232 passed / 47
skipped / 0 failed. No golden image changed.
2026-10-02: the app was started locally from feature/word-fidelity
(`venv/Scripts/python run.py`, http://127.0.0.1:5000/builder, debug server,
default data dir) for the user's manual test before any merge. Nothing merged.
Open for the user: (1) the Arabic PDF draws fallback faces (audit FINDING);
(2) Arabic PDF reference phones reversed (queue follow-up); (3) 7 cloud-named
fonts draw Calibri in Word here; (4) t22 long CV: two-column block starts on
page 2. Merge only on the user's go-ahead (pushing main deploys).

---

# RESUME HERE — 2026-09-30 (WORD FIDELITY run on `feature/word-fidelity`, from `feature/word-layouts`; NOT merged; main untouched)

## 🌙 AUTONOMOUS RUN — Word fidelity (user away ~7h)
Branch `feature/word-fidelity` from `feature/word-layouts` `393f655`. Never push
main / merge / deploy. Push this branch only (§9 form) + `git ls-remote`.
Work order (user): 1 audit → 2 demo CV → 3 pilot t2 + t8 → 4 other templates
(Sidebar, Band, Open, t19) → 5 font sizes → 6 review page + Desktop folder →
7 full suite. Decisions: `docs/WORD_FIDELITY_AUDIT.md` "Decisions made during the run".

- [x] 1. AUDIT — `docs/WORD_FIDELITY_AUDIT.md` (24 × EN/AR, PDF vs real-Word
  render; 15 cross-cutting losses X1-X15 incl. Arabic phones/`$3.2M` reversed
  and wrong accents in t6 t14 t15). Fast suite 3929 passed.
- [x] 2. DEMO CV — `data/demo_resume{,_ar}.json` (builder seed via
  `config.DEMO_RESUME_PATHS` / `store.seed_resume`); samples unchanged. PDF: 48/48
  one page, auto-fit a no-op. Word (layout exporter): 47/48 one page, t8-ar = 2
  (rebuilt in the pilot). `tests/test_demo_resume.py`. Fast suite 3937 passed.
- [x] 3. PILOT t2 + t8 — per-template Word DESIGNS built in code:
  `app/exporters/docx_design.py` (primitives, Box, bidi rules, render) +
  `app/exporters/word_designs/{common,t2,t8}.py`; `docx.render_docx` routes a
  designed key there. Grades t2 EN/AR CLOSE, t8 EN/AR CLOSE; demo 1 page all 4;
  long CV flows. pdf2docx compared: not usable (see audit). Tests:
  `tests/test_docx_designs.py`, flow rule for designs. Fast suite 3921 passed.
- [x] 4. other templates (7 of 24 done: t2 t4 t8 t10 t15 t20 t23, all CLOSE EN/AR; 17 not reached)
  - t10 CLOSE EN/AR (demo 1 page; long flows)
  - t15 CLOSE EN/AR (demo 1 page; long flows)
  - t23 CLOSE EN/AR (demo 1 page; long flows)
  - t20 CLOSE EN/AR (demo 1 page; long flows)
  - t4 CLOSE EN/AR (demo 1 page; long flows)
- [ ] 5. font sizes: NOT reached
- [x] 6. review — `docs/review/word_fidelity_review.html` (+ `fidelity_img/`) and
  Desktop `CVStand Word fidelity review` (page + images + 28 .docx + README).
- [x] 7. Tests: fast suite 3876 passed / 0 failed / 0 errors; browser tests for
  what changed (`--e2e -k "word or seed or journey or export or download or
  builder"`) 68 passed after one test was made design-aware (it looked for the
  name as ONE run; t8 writes it as two, like its PDF). The complete `--e2e`
  run was stopped at 10% after 35 min (too slow alongside Word) - NOT run in
  full this time. Real Word (`tools/verify_word_embedding.py`, 7 designs x EN/AR,
  the test sample): 14/14 pass.

### NEXT (for the user / the next run)
1. Review the page; decide whether CLOSE is good enough to continue this way.
2. Remaining 17 templates in the same order (Sidebar t3 t5 t9 t16 t17 t24,
   Band t7 t11 t13 t14 t18 t21, Open t1 t6 t12 t22, t19); rings need a shape.
   Pattern: `app/exporters/word_designs/tN.py` + register in `__init__` + HEADINGS
   (and PHOTO/PERCENT) in `tests/test_docx_designs.py`; render with scratch
   `fid.py NAME modern-tN` (demo+photo+refs and long CV, EN/AR, real Word).
3. Item 5: Word applies the user's chosen SIZES.
4. Merge only on the user's go-ahead; pushing main deploys.

Scratch tools (session scratchpad): `shots.py` (batch Word→PDF with ONE Word
instance, pdf.js PNGs, side-by-side sheets), `audit_render.py`, `demo_fit.py`,
`demo_word.py`.

---

# (previous) RESUME HERE — 2026-09-30 (WORD LAYOUTS BUILT on `feature/word-layouts`, all 24 Modern templates, 48/48 real Word, full suite green; NOT merged; main = `e56240d`, live, untouched)

## 🌙 OVERNIGHT RUN — Word layouts (user asleep; approved plan, decisions in plan §9–§10)
Branch `feature/word-layouts` from `main` `e56240d` (+ cherry-picks of the
test/plan commits). **Never push main / merge / deploy.** Work order and
checkpoints: see the user's overnight message, mirrored in the plan §9.
- **Measured, not hand-mapped:** `tools/build_word_layouts.py` →
  `app/word_layouts.json` (24 templates × EN/AR: cells, order, template's
  own headings, zone colours, side width, band, photo; `--check`; fails unless
  it finds exactly the sections the template source uses).
- **Masters:** `modern_layout(.docx/_rtl)` = 2x2 table [top side|top main] /
  [side|main], each cell loops `lay.<cell>`; `modern_gutter` for t19. Built
  by `tools/build_word_masters.py <names>` (names only: the ATS/editorial
  masters stay byte-identical). Word 2013 mode (compat 15) on these only.
- **Export:** `app/exporters/docx_layout.py` (`context()` + `apply()`),
  gated by `ARCHETYPES_ON` (one archetype per milestone).
- **Traps found:** docxtpl `fix_tables()` widens the OUTER grid to the
  widest NESTED row (5-segment bars → 5 grid cols) → `_grid()` rewrites it.
  Word 2010 compat mode shifts a table left by its first cell's padding →
  compat 15. Word COM PDF → PNG: scratch `wordshots.py` + pdf.js.
- **Shell classifier outage** mid-run: Bash/PowerShell calls got "no verdict"
  ~8 times in a row; file tools kept working.
- **Page breaks:** Word IGNORES keep-with-next between paragraphs inside a
  table cell that breaks across pages (t5 AR orphaned "الشهادات"). Fix: main
  column = one `cantSplit` row per block (a section + heading; each job its
  own row, the first carrying the heading); the side column = ONE cell
  vMerge'd down all rows. `docx_layout.blocks()`.
- **Chip numbers** got their own "Metric" style: a heading can be white on a
  dark pill (t5, t24) while the chips stand on the page (the contrast test
  caught white-on-white).

### Milestone status
1. ✅ **Sidebar (12 templates: t2 3 4 5 9 10 15 16 17 20 23 24), EN + AR.**
   Word tests 750 passed (test_docx_layouts.py 241); fast suite 3682 passed
   / 0 failed; `build_word_layouts.py --check` OK. Real Word (this PC): 24/24
   files open, 0 flow failures (t3/t5/t17 AR flow to 2 pages: accepted).
2. ✅ **Band (7 templates: t7 8 11 13 14 18 21), EN + AR.** Word tests 912
   passed; fast suite 3819 passed / 0 failed; `--check` OK. Real Word: 14/14
   open, 0 flow failures. Fixed on the way (measurement): t8's inline labels
   ("Also" block), t14's tools heading was a certification title, t15's
   `<br>` in headings, t1's summary highlight read as a heading, t22's per-line
   "Email" label, t5/t9/t18 "Contact" headings taken by the chips beside them,
   t11's white pseudo-pill (a sibling band is not an item's own ground). Export:
   t13 one-column grid, band strip z-order (t21), 0.75pt overlap between fills
   (t18 seam), hairline same-colour borders on bar segments.
3. ✅ **Open (4 templates: t1 6 12 22), EN + AR.** A vertical rule only
   where the PDF draws one AT the split (t1, t6; measured colour). Side
   column ≥ 30% of the page (t22's 24.7% broke the email mid-word); stacked
   contact lines 9pt. Fast suite 3891 passed / 0 failed. Real Word 8/8 open,
   0 flow failures. Seven older tests used modern-t1 as "the Modern master"
   and read only top-level paragraphs: now they read table cells too, expect
   the layout's measured headings, t16 for the photo (t1's PDF has no photo
   slot), and a "visible blank line" = an empty paragraph > 4pt (a layout's
   1-4pt structural paragraphs are required by Word).
4. ✅ **Gutter (t19) + timeline (t4 5 12 13 14 22 23 24), EN + AR.** Gutter
   = one cantSplit row per section / per job, label beside content. Timeline =
   an accent bar on each job's title + company line, at the START edge (Word
   reads a border's `w:left` PHYSICALLY even in RTL: Arabic takes `w:right`).
   **Keep-with-next removed from the layout masters:** inside a table Word
   chains every row that holds a keep-with-next paragraph to the next row, so
   t19 AR's whole table jumped to page 2 (proved: stripping keepNext put 95
   paragraphs back on page 1). The cannot-split rows are the guarantee; the
   flow test now asserts it for layouts (heading/title shares a cantSplit row
   with what follows; no keepNext in a layout table). Fast suite 3929 passed.
5. ✅ **Real-Word verification, 48 files** (24 Modern × EN/AR,
   `tools/verify_word_embedding.py modern-t1..t24`, this PC, none of the fonts
   installed): **48/48 pass** - open, clean page breaks (no orphan heading, no
   split job, no exact spacing), every visible glyph from an embedded font or
   an allowed system face. 8 Arabic files flow to 2 pages (t3 5 8 13 14 17 18
   19; accepted). 5 files drew Open Sans from Microsoft 365's cloud copy (known,
   step 6). Report: scratchpad `verify48/report.json` (not kept).
6. ✅ **Review page** `docs/review/word_layouts_review.html` (+ `img/`, 185
   JPEGs, 6.7 MB): per template × EN/AR, PDF | Word today (main `e56240d`) |
   Word new, the Word columns from Word's OWN PDFs (this PC). **Desktop:**
   `C:\Users\User\Desktop\CVStand Word layouts review` = the page + img + the
   48 new .docx (`docx/`) + README.txt. Built by scratch scripts
   (review_stage_a/c.py; main's .docx made in a temp worktree `C:\cvmain`).
7. ✅ **Full suite (--e2e): 5419 passed / 24 skipped / 0 failed / 0 errors**
   (28m). First run had 2 failures, both in test_word_follows_the_builder.py
   asserting the pre-layout design (name = accent; one font part per NAME):
   now it reads the style the name's RUN uses, expects the template's
   measured name colour on its own cell's fill, and counts one part per
   embed ENTRY (Regular + Bold share a name). No test weakened.
8. ✅ `docs/STEP7_CALIBRATION_PLAN.md` (plan only; found: Word applies the
   chosen fonts but never the chosen SIZES - DECIDE (2) there).

### ⏭ NEXT TASK (user, 2026-09-30) — on `feature/word-layouts`
(a) **Word must apply the user's chosen SIZES** (Name, Headings, Details),
    not only the fonts, in the layout masters AND the ATS masters, EN + AR,
    with tests and a real-Word check.
(b) **Test a PHOTO and a LONG CV** (5 jobs, 12 skills, 4 languages) on 6
    templates — 2 Sidebar, 2 Band, 1 Open, and t19 — EN + AR, in real Word.
(c) **Add those 12 cases** to the review page (`docs/review/`) and the Desktop
    folder "CVStand Word layouts review".
**Merge + deploy only after the user's review and approval.**

### ⏭ FOR THE USER (morning)
1. Review `docs/review/word_layouts_review.html` (or the Desktop folder
   "CVStand Word layouts review", which also has the 48 .docx) and plan §10
   (17 decisions made overnight).
2. Optional: the Word 2013 PC check with a few of the 48 .docx.
3. Merge `feature/word-layouts` → main only on the user's go-ahead. **Pushing
   main DEPLOYS** (Railway): full suite + `verify_docker_context.py` +
   `test_requirements_cover_imports.py` first.
4. Then typography step 7 (plan written).
8. ✅ `docs/STEP7_CALIBRATION_PLAN.md` written early (during the outage).

## ⏭ NEXT, in this order (each needs the user's go-ahead)
1. ~~User reviews `docs/WORD_LAYOUTS_PLAN.md`~~ approved 2026-09-29 → being
   built (above).
2. **Typography step 7** (calibration, §4.1 / §7.4) AFTER the Word layouts
   (decision 6), on a new branch from `main`: plan → approval first.
3. **Pushing `main` DEPLOYS** (Railway auto-deploy): it needs explicit deploy
   approval, with `verify_docker_context.py`,
   `tests/test_requirements_cover_imports.py` and the full suite first.
4. Follow-ups still open (below): DM Sans, Arabic autofit first pass, IBM
   Plex Sans Arabic RFN in `fonts_ar.css`.

## 🔎 2026-09-29 — "Word download looks plain" (live, Incognito): NO DEFECT
The user downloaded Word from the live builder in Incognito (a non-default
template + fonts) and reported that it follows neither the fonts nor the
template. Investigated read-only; the user accepted the findings:
- **Their files ARE themed:** `hhh.docx` = modern-t8, Arabic RTL master,
  Cairo ExtraBold / Markazi Text / Alexandria embedded, accent `#003366`. The
  two earlier downloads were themed too (accents `#3A6B5C`, `#8E7335`).
- **The live builder path works:** Playwright, fresh context, gallery "Use
  this" → Fonts → the real `#dl-docx` / `#dl-pdf` clicks. The requests carry
  `template_key` + every font key; the files come back themed and embedded
  (AR modern-t8 204,491 B ≈ the user's 204,496 B; EN modern-t16 too). Local
  `main` is identical. `builder.js` is served `no-cache`. There is no silent
  fallback in the Word code.
- **Word draws embedded fonts even in Protected View** (tested with real Word
  COM: `ProtectedViewWindows.Open`, then after Enable Editing). The only
  system-font text is the skill dots ●○ and the bullets (the chosen fonts lack
  those glyphs).
- **Why it looks plain:** by design, Word has ONE Modern layout (option 1).
  modern-t8's blocks/sidebar become one column. → the Word layouts plan.
- **Instrument notes:** a full-screen `CopyFromScreen` captured the user's
  desktop (deleted at once); capture the Word window only (`PrintWindow` on
  its handle). A DOM probe for photo slots / skill styles read "none" on all
  24 → it was not used for those; the investigation table was.

**Added:** `tests/e2e/test_word_follows_the_builder.py` (EN modern-t16, AR
modern-t8; `deployed_server`, fresh context, real clicks). It asserts the
request keys, the role-style fonts, the template accent (text-safe, not the
master navy) and that the faces are embedded. Mutation-tested: a wrong
template_key and dropped font keys each fail both cases. Fast suite 3407
passed.

**Written:** `docs/WORD_LAYOUTS_PLAN.md` (measured from a contact sheet of the
24 + a column probe in EN and AR; in Arabic every sidebar mirrors). SIDEBAR 12
/ BAND 7 / OPEN 4 / GUTTER 1, a timeline flag, risks (RTL `bidiVisual`,
shading height, heading orphans across a broken row, editability, parsers),
a test plan (144 real-Word files), about 4–5 sessions, and 6 decisions for the
user.

## ⏸ TYPOGRAPHY CONTROLS — branch `feature/typography-controls`

Spec: `docs/CVSTAND_FONT_CONTROLS.md` (§8 is the step order; §9 governs every
push and merge). One §8 step at a time: plan → user approval → implement →
tests → commit → report verified / not verified → ask before the next step.

### ✅ USER TESTED THE BUILDER — 2026-09-25 (branch at `d6b21ec`, local run)
- **The Fonts section works and looks great** (user's words). Name /
  Headings / Details, all three groups, in the live preview.
- **PDF export ignores the chosen fonts** — expected; that is step 4.
- **Word export ignores the chosen fonts** — expected; steps 5–6.
- **Word export ALSO does not follow the selected template's design.** This
  is separate from typography; investigated 2026-09-26, see below.

### ✅ STEP 6 DONE — Word embeds its fonts (2026-09-27, `6fc374f`, pushed)
Full suite 4891 passed / 24 skipped / 0 failed; real Word check 98/98 clean
page breaks (78 flow to 2 pages — ACCEPTED, see below).
- **USER DECISION — WORD CONTENT FLOWS.** With the real fonts embedded, 78/98
  sample exports ran to 2 pages (every Arabic face and Open Sans / Source
  Sans 3 / Poppins are taller than the Arial the layouts were tuned in). The
  user REJECTED squeezing line spacing to Arial's pitch ("cramped") and
  decided: keep natural spacing ("Auto", Multiple 1.15, never "Exactly"), let
  content flow to page 2 — **a 2-page Word file is accepted**. Failures are
  only: exact spacing (clipping/overlap), an orphaned heading, a job title
  parted from its company/date line. Recorded in the spec (§6.3 "Page flow",
  §7.8). Normal now has widow/orphan control; headings and job lines already
  kept with next. `tests/test_docx_flow.py` (200) checks it in the XML.
- **Built 11 template-default faces** (`registry.TEMPLATE_DEFAULT_FACES`, TTF
  only, `"use": "word"`): Open Sans 400/700/800, Archivo Narrow 400/700,
  Fraunces 700 (default opsz) instanced; Source Sans 3 400/700/900,
  Merriweather 700 (official 24pt normal-width static — smallest official
  opsz), IBM Plex Mono 600 UNMODIFIED. `build_fonts.py` is now incremental and
  pinned to build.json's commit: the 112 existing faces stayed byte-identical,
  typography.css unchanged.
- **Licence bug found + fixed:** `reserved_names()` only read double quotes;
  Source Sans 3 reserves 'Source' in SINGLE quotes and would have been built
  as a modified file. Fixed (any quotes, plus unquoted like Aref Ruqaa's
  EURM10); re-audit: no already-built family changed status.
- **`app/exporters/docx_font_embed.py`**: embeds exactly the faces the text
  draws (`docx_theme.faces_drawn`), ECMA-376 obfuscation, fontTable + rels +
  content type, `embedTrueTypeFonts` at its schema position, no
  saveSubsetFonts; refuses fsType 2/4 and two faces under one (name, bold).
  `tests/test_docx_font_embed.py` (42): key derivation, round trip = source
  TTF bytes, names = nameID 1 (Windows record) = styles, schema order,
  charset B2 for Arabic, refusals. Size 68–900 KB, median ~250 KB.
- **Proved in real Word** (`tools/verify_word_embedding.py`, this PC has none
  of the fonts installed): every non-cloud font in Word's PDF matched our TTF
  widths EXACTLY. **Office cloud fonts:** M365 downloaded Anton, IBM Plex
  Mono, Merriweather, Montserrat, Open Sans, Playfair Display, Poppins itself
  and Word prefers those copies (Open Sans' comma differs slightly); the tool
  reports them as "cloud". Calibri appears only for spaces beside Arial's
  skill dots (nothing visible).
- FONTS.md "Word masters are a deliberate exception" rewritten as "Word
  downloads embed their fonts"; the unsupported "broke the masters" claim is
  corrected there.
- **Desktop folder `CVStand Word font check`** (6 .docx + Word-made PDFs +
  CHECKLIST.txt) for the user's §7.8 check on another PC.
- Rendering PDFs to images for review: pdf.js (npm, scratch only) in
  Chromium. Word's EMF page export garbles embedded Arabic — don't use it.

### ✅ STEP 5 DONE — Word: template colours + fonts, and chosen fonts (2026-09-27)
User decisions: option 1 of the Word investigation; readable-accent rule for
all 13 light accents, TEXT only (rules keep the original); Arabic menu
caption "Word: نسخة قابلة للتحرير · PDF: التصميم الدقيق"; modern-t10 DM Sans
-> Poppins in Word; Modern job title upright (no faked italic). Review page
(Word before/after, EN + AR) approved.
- **Masters carry ROLE STYLES** (`CV Name`, `CV Heading`, `CV Role`,
  `CV Body Bold`, `CV Accent Text`, `Normal`); themed runs carry no direct
  face/bold/colour. `_apply_rtl` no longer forces `w:cs` on unstyled runs.
- **`app/word_themes.json`** measured by `tools/build_word_themes.py`
  (Chromium computed style, both languages; `--check`; e2e test keeps it
  current). Arabic follows the font policy exactly.
- **`app/exporters/docx_theme.py`** rewrites the role styles at export: user
  choice per group (via `effective()`) else template face, weights snapped to
  built ones, Word names from build.json (`word_family_name` + `word_bold`),
  all four rFonts slots + `bCs`, schema-ordered. Collision guard keyed on
  (name, bold): Archivo 900 and Archivo Black share "Archivo Black".
- **`PENDING_BUILD`** (step 6 must build): Open Sans 400/700/800, Source Sans 3
  400/700/900, Archivo Narrow 400/700, Merriweather 700, Fraunces 700, IBM
  Plex Mono 600 (Plex RFN: unmodified official file). A test keeps it exact.
- Download menu note `#dl-note`, EN + AR.
- `tests/test_docx_theme.py` (100); theme pass off -> 26 fail. 3 tests in
  `test_docx_rtl.py` now read styles.xml too (fonts moved there).
- **NOT VERIFIED: Word page-fit.** No theme font is installed on this PC, so
  Word paginated all 98 exports in its own substitutes: 14 EN files came out
  at 2 pages (ats-t7/8/11/12/15/17/18/23/25, modern-t5/7/10/16/24). With the
  REAL fonts (Word's HTML export rendered in Chromium) modern-t10/-t16 EN use
  ~843 of 1056px, so the 2-page results look like a substitution artifact,
  but that is an approximation. **Step 6 must re-run the page count once the
  fonts are embedded** (Word then uses them) and fix any real overflow.
  -> **Resolved in step 6:** the approximation was wrong (78/98 really flow
  to 2 pages); the user accepted flowing content (see STEP 6).
- Word COM trap: a new `Word.Application` can attach to an instance still
  quitting and hang forever. One fresh instance per file, started only after
  no WINWORD is left, is reliable.

### ✅ STEP 4 DONE — PDF (2026-09-26, committed + pushed)
- Full suite before starting: 4462 passed / 24 skipped / 0 failed.
- **Weight bug fixed.** `fonts_inline.css` is now `fonts.css` rule for rule
  (`tools/fetch_fonts.py --inline`, offline; `--check` compares rule for
  rule). 1.38 -> 4.2 MB per render: user chose exact preview parity over a
  weight range (a range differs from the preview on modern-t5/t8/t24,
  ats-t19, which use undeclared weights). **48/49 EN pixel goldens moved,
  user-approved from before/after images**; measured 49/49 pixel-identical to
  the preview; ats-t23 unchanged; no Arabic document uses these families.
- **Chosen faces in the PDF.** `document_blocks(for_pdf=True)` inlines
  `pdf_faces()` (faces_for + Latin-Ext fallback) from typography.css's own
  rules (RFN families as TTF). `pdf.py` loads + checks every chosen face
  (`Promise.allSettled`) and refuses to print a fallback.
- **§7.5 test:** `tests/e2e/test_pdf_fonts.py`, 3 combos per language via
  POST /export/pdf, pypdf listing. Mutation: reverting the PDF path fails 6/6.
  Chromium writes STROKED text (modern-t22 "RESUME") and variable fonts as
  Type3; Arabic Type3 ToUnicode maps glyph skeletons, not letters.
- **Item 5 (font-load race): none.** Chosen faces are loaded when autofit
  measures, EN and AR; the preview did not change.
- **modern-t13:** real weights exposed a wide-contact overflow (+12.8px; the
  preview always had it). User approved `overflow-wrap:anywhere` in the
  contact column; sample pixels unchanged, 3 HTML goldens changed only by
  that style.
- Full suite after: 4482 passed / 24 skipped / 0 failed. Overflow EN/AR 49/49,
  autofit all pass, voids 0/49.

### ⏭ NEXT SESSION, in this order
1. ~~ECC `/e2e` check~~ passed (912 typography tests). ~~Step 4~~ done above.
2. ~~Investigate the Word export~~ done below (2026-09-26, report only).
3. ~~The user picks a Word option~~ **USER DECIDED 2026-09-27: option 1**
   (per-template colours and fonts on the existing 2 layouts), built as part
   of step 5 together with the chosen fonts. ~~Step 5~~ done above.
4. ~~Step 6~~ done above.
### ⏭ REMAINING — in this order
5. ~~§7.8 manual Word check~~ **PASSED 2026-09-28** (user's report):
   another PC, **Windows 8, Word 2013**, none of the fonts installed. All 6
   files in `CVStand Word font check` looked correct; re-saving in Word 2013
   as .docx AND as .doc (Word 97-2003) kept the fonts. Microsoft 365: not
   stated, and moot: Word 2013 has no cloud-font download, so files 1 and 3
   were real embedding tests too. Recorded in spec §7.8.
   **Merge prep 2026-09-28 (nothing merged/pushed):** full suite 4891 passed
   / 24 skipped / 0 failed / 0 errors (25m20s). §7.9: live preview, no
   typography keys, 49 templates × EN/AR, `main` vs branch served side by
   side: 98/98 pixel-identical (instrument self-test 0 vs 489,919 px). Audit:
   no .env/.db/venv/data/resume.json/key tracked; 123 font files = build.json
   exactly, every family has its OFL.txt, all 9 RFN families byte-identical
   to upstream, fsType 0/8 throughout.
   **USER DECISION 2026-09-28: option (b).** §9.3 amended: step 7 and the
   §7.4 calibration page follow AFTER the merge (spec §9.3 records it).
   Approved and run in order: push branch, `git merge --ff-only` into main,
   push main. **Deploy NOT approved.**
6. **Step 7 — AFTER the merge, on a new branch** (spec §8, §9.3 amended): calibration — `optical_scale` / `line_height`,
   `tools/calibrate_fonts.py` reusing the SIZE_ADJUST measurement in
   `tools/fetch_fonts_ar.py`, and the §7.4 calibration page. Plan → approval
   first. (Was a merge prerequisite; moved after the merge 2026-09-28.)
7. **Optional: quality-council audit** (the `anthropic-skills:quality-council`
   skill) of the finished feature — the user's call whether to run it.
8. **Merge (approved 2026-09-28) + Railway deploy (NOT yet approved), each only on the user's explicit go-ahead**
   (spec §9.2). Merge gate §9.3: every §7 test passes, §7.9 regression shows
   existing CVs unchanged, §7.8 done with its Word version recorded. Then
   §9.4 audit, the non-interactive push form (§9.5, confirm with
   `git ls-remote`). **PUSHING `main` AUTO-DEPLOYS TO RAILWAY (found
   2026-09-28, spec §9.6 corrected): a push of `main` IS a deploy and needs
   the user's approval as one.** Before it: `tools/verify_docker_context.py`
   (§9.7), `tests/test_requirements_cover_imports.py`, full suite. After:
   `tools/smoke_deploy.py` + one EN and one AR PDF/DOCX export with a
   non-default font (§9.8). Don't touch production settings (§9.9).

### 🚨 2026-09-28 INCIDENT — Word export 500 on the live site
The approved merge push of `ced0c95` auto-deployed (deployment `e3868c42`,
~20 s after the push). `requirements.txt` lacked `fonttools`, which
`docx_font_embed.py` imports at runtime, so every live Word download
answered 500 (EN + AR; PDF was fine). The local suite passed because this venv has
fontTools for `tools/build_fonts.py`. Fix (user-approved): pin
`fonttools==4.65.0`; proved in a FRESH venv with only requirements.txt (Word
tests 384 passed, EN + AR exports 200 with fonts embedded); new gate
`tests/test_requirements_cover_imports.py` (mutation-tested). Last good
deployment before this: `7afaf9d3` (`a4188a5`, 2026-09-22, now REMOVED).
**FIXED + LIVE-VERIFIED 2026-09-28 21:53:** `e56240d` pushed (main, user-
approved), auto-deployed as `78d1c5ed`. `smoke_deploy.py`: 25/25. Live EN
(Montserrat 800 / Inter 300) and AR (Cairo 900 / Amiri 400), modern-t1: PDFs
200 embedding exactly Montserrat-ExtraBold, Inter-Light/-Bold and
Cairo-Black, Amiri-Regular/-Bold. Word files 200, `embedTrueTypeFonts` on,
3 embedded faces each; de-obfuscated, each is byte-identical to our shipped
TTF. The unembedded `Inter` (style CV Body Bold) and `Courier` (Word's
MacroText) names draw no text (0 references).

### 🔎 WORD EXPORT INVESTIGATION — 2026-09-26 (report only, no code)

**How it is built.** Word is a PARALLEL template family, not a render of the
HTML. `tools/build_word_masters.py` (python-docx) GENERATES four masters with
docxtpl tags: `ats_standard`, `modern_editorial`, and an `_rtl` twin of each.
`app/exporters/docx.py` picks the master from `registry.Template.docx_master`
(by CATEGORY) plus the résumé's `lang`, and fills it with docxtpl
(`autoescape=True`). Skills become dot glyphs, contact becomes one line, and
the photo is 22 mm on Modern only. Fonts and colours are DIRECT run
formatting baked in at build time (`_p(..., color=, font=)`), not named styles.

**Word layouts: 2 (4 files with RTL). All 49 templates map by category:**

| Templates | Word master (EN / AR) | What the Word file looks like |
|---|---|---|
| modern-t1 … modern-t24 (24) | `modern_editorial` / `_rtl` | one wide column, sidebar content folded into the main flow, navy `#1F3A5F`, Georgia display + Arial body (AR: Times New Roman + Arial), 22 mm photo when set |
| ats-t1 … ats-t25 (25) | `ats_standard` / `_rtl` | one column, monochrome, Arial (+ Courier), no photo |

Per template, what Word does NOT carry over (all of these columns are lost):

| key | label | skills | accent | photo | template fonts |
|---|---|---|---|---|---|
| modern-t1 | Editorial Redline | dot-grid | #D8F035 | - | Source Sans 3, Archivo |
| modern-t2 | Navy & Gold | bars | #C8A24A | yes | Archivo |
| modern-t3 | Yellow Photo Rail | bars | #F2C200 | yes | Archivo |
| modern-t4 | Ribbon Sidebar | dot-grid | #3A6B5C | yes | Source Sans 3, Archivo |
| modern-t5 | Rounded Dark | bars | #FF6F5E | yes | Open Sans, Archivo |
| modern-t6 | Centred Symmetric | bars | #2B6CB0 | - | Source Sans 3, Poppins |
| modern-t7 | Poster Band | bars | #E4572E | yes | Poppins, Archivo |
| modern-t8 | Interlocking Blocks | dot-grid | #003366 | yes | Archivo |
| modern-t9 | Boxed Sections | bars | #F2C200 | - | Archivo |
| modern-t10 | FinTech Elite | bars | #A93005 | yes | DM Sans (not vendored), Archivo |
| modern-t11 | Colour Header Rail | dot-grid | #2F855A | yes | Open Sans, Archivo |
| modern-t12 | Typographic Mono | rings | #111111 | - | Inter, Anton |
| modern-t13 | Band Timeline | dot-grid | #2B6CB0 | - | Inter, Archivo |
| modern-t14 | Offset Plaque | dot-grid | #B83280 | yes | Source Sans 3, Anton |
| modern-t15 | Forest & Amber | bars | #2F855A | yes | Archivo |
| modern-t16 | Charcoal Rings | rings | #A32638 | yes | Open Sans, Montserrat |
| modern-t17 | Two-Tone Ribbon | rings | #003366 | yes | Montserrat, Archivo |
| modern-t18 | Interlocking Block | bars | #002B66 | yes | Open Sans, Archivo |
| modern-t19 | Label Gutter | bars | #6B2A5A | - | Inter, Archivo |
| modern-t20 | Cotton & Cherry | dot-grid | #810100 | yes | Archivo |
| modern-t21 | Rounded Card Shell | dot-grid | #013F32 | yes | Source Sans 3, Montserrat |
| modern-t22 | Vertical Rail Rings | rings | #CB3500 | - | Montserrat, Archivo |
| modern-t23 | Spine Timeline | bars | #3182CE | - | Inter, Archivo |
| modern-t24 | Hard-Edged Sidebar | rings | #FFD633 | yes | Open Sans, Archivo |
| ats-t1 | Tech Lead | dot-grid | #2563EB | - | Archivo, IBM Plex Mono |
| ats-t2 | Data Scientist | inline | #0D9488 | - | Archivo |
| ats-t3 | Portal Standard | dot-grid | #334155 | - | Archivo |
| ats-t4 | Editorial Redline | dot-grid | #D8F035 | - | Source Sans 3, Archivo |
| ats-t5 | Sectioned Plum | bars | #7C3AED | - | Inter, Archivo |
| ats-t6 | Rule Stack | inline | #475569 | - | Source Sans 3, Archivo |
| ats-t7 | Accent Band | inline | #1E3A5F | - | Open Sans, Archivo |
| ats-t8 | Big Type | inline | #C0392B | - | Source Sans 3, Anton |
| ats-t9 | Ledger | inline | #1A1A1A | - | Source Sans 3, Merriweather |
| ats-t10 | Marker | dot-grid | #FDE047 | - | Source Sans 3, Archivo |
| ats-t11 | Caps Tick | dot-grid | #0D9488 | - | Open Sans, Montserrat |
| ats-t12 | Serif Executive | inline | #1A1A1A | - | Open Sans, Merriweather |
| ats-t13 | Mono Tech | dot-grid | #2563EB | - | IBM Plex Mono, Source Sans 3 |
| ats-t14 | Numbered | inline | #B45309 | - | Source Sans 3, Archivo Narrow |
| ats-t15 | Split Rule | bars | #7C3AED | - | Open Sans, Poppins |
| ats-t16 | Fraunces Stack | inline | #C2410C | - | Source Sans 3, Fraunces |
| ats-t17 | Wide Caps | inline | #166534 | - | Inter, Anton |
| ats-t18 | Indent Rule | dot-grid | #4F46E5 | - | Montserrat |
| ats-t19 | Ochre Ledger | inline | #B45309 | - | Source Sans 3, IBM Plex Mono |
| ats-t20 | Centred Serif | inline | #8B1E3F | - | Inter, Merriweather |
| ats-t21 | Mono Label | dot-grid | #06B6D4 | - | Inter, IBM Plex Mono |
| ats-t22 | Accent Bar | inline | #DC2626 | - | Archivo |
| ats-t23 | Open Air | inline | #0F6E63 | - | Poppins |
| ats-t24 | Narrow Two-Tone | bars | #4D7C0F | - | Inter, Archivo Narrow |
| ats-t25 | Dense Career | inline | #3B6EA5 | - | Open Sans, Montserrat |

(template fonts = the two families carrying the most text, measured in
Chromium; photo = has a photo slot: 16 of 24 Modern, 0 of 25 ATS.)

**Why Word ignores the selected design: BY DESIGN, not a bug.** The mapping
is per category, so 24 (or 25) designs share one file with ONE fixed palette
(navy / monochrome), system-font substitutes (Georgia, Arial, Times New Roman,
Courier), no sidebar (folded into one column), and dot glyphs for every skill
graphic. Documented in `word_masters/README.md` and the builder's header
("DIVERGENCES FROM THE HTML FAMILY"). Only the template's CATEGORY reaches the
.docx; its colour, fonts, layout and skill style never do.

**Options, simplest to closest match:**

0. *Label it* (hours, no risk). Keep Word generic; the download menu says
   "Word: simple editable version, PDF: exact design". The user sees an
   honest menu, not a different file.
1. *Theme per template on the 2 existing layouts* (about 1–2 sessions, low
   risk). A runtime post-pass over the filled .docx (like `_apply_rtl`, but at
   export) sets the template's accent, font pairing and heading treatment
   (caps, letter-spacing, rule). The builder first tags runs by ROLE (name /
   heading / body character styles) so the pass can find them. The user sees
   the template's colours and fonts; the shape is still one of two. Catches:
   light accents (#D8F035, #FDE047, #FFD633, #F2C200) are fills in the HTML
   and unreadable as text, so a text-safe variant rule is needed. New font
   widths change pagination, so `--verify` (Word COM) must run per template ×
   language (98 exports).
2. *Layout archetypes* (about 3–5 sessions, medium risk). Add about 4 Word
   layouts (shaded two-column sidebar via a table, full-width header band,
   centred, timeline), each with an RTL twin; map every Modern template to
   archetype + theme (option 1's pass). ATS stays single column: tables hurt
   parsers, and the ATS HTML is already close to its master. The user sees
   Modern templates in recognisably the same shape. Catches: table sidebars
   repaginate badly with long content; each archetype needs one-page tuning
   with and without a photo.
3. *One master per template* (many sessions, high risk). 49 × 2 bespoke
   masters. Still not identical: Word has no rings, rotated text (modern-t22's
   vertical RESUME), overlapping blocks or rounded cards, and 98 files must
   stay one page under variable content. Not recommended.
   HTML→DOCX conversion (LibreOffice / pdf2docx) is rejected outright:
   absolute-positioned text boxes, poor editability, ATS-hostile, and it puts
   LibreOffice in the Docker image.

**Recommendation: option 1 now, as part of step 5; option 2 later for the
Modern category only if the user wants a closer shape.** Option 1's runtime
pass is what step 5 needs anyway (it must restyle runs by role at export), so
the design work and the font feature share one mechanism.

**How steps 5–6 fit each option:**
- Step 5 (chosen fonts into runs, incl. `w:cs` / `w:bCs` / `w:szCs` for
  Arabic, `word_family_name` + `word_bold` from build.json) needs runs
  findable BY ROLE in every option. Option 0 does it on the 4 masters;
  option 1 uses the same pass with "user choice, else template font"; option
  2 adds nothing new per archetype once runs carry role styles; option 3
  multiplies the tuning, not the mechanism.
- Step 6 (embed TTFs as obfuscated `.odttf`, `w:embedTrueTypeFonts` in
  settings.xml) is a post-save ZIP step, identical in every option. But
  options 1–3 embed the TEMPLATE's own fonts when nothing is chosen, and
  several are not in the typography build: Open Sans, Source Sans 3,
  Merriweather, Fraunces, IBM Plex Mono and Archivo Narrow (buildable as
  "template-default" faces per spec §6.3, more MB). DM Sans is not vendored at
  all (modern-t10). Decision needed then: embed template defaults, or keep
  system substitutes when no font is chosen.
- File size: each embedded face is about 50–300 KB (Arabic larger); a 3-role
  choice with emphasis faces is about 4–8 faces per .docx.

**"Embedding broke the masters once before": NOT supported by any record.**
Searched git history (it starts at `8d2aa2f`, 2026-09-14), BUILD.md,
RESUME_HERE.md, word_masters/README.md, the memory files, and every session
transcript of this project and of the older template project. No session
ever embedded a font in a .docx. The sentence entered FONTS.md in `4b595a9`
(2026-09-19), written in a session that had just listed the masters' fonts;
nothing it read described an embedding failure. What DID break the masters
is recorded: the first cut appended `w:pBdr` / `w:spacing` / `w:tblBorders`
to the END of `w:pPr` / `w:rPr` / `w:tblPr`. That is well-formed but
schema-invalid, and Word refused to open the files ("unreadable content")
while every python-docx round-trip test passed. Fixed with
`insert_element_before`, guarded by `tests/test_docx_validity.py`. The FONTS.md
line most likely conflates the two. **It still matters for step 6:**
`w:embedTrueTypeFonts` sits in `settings.xml`'s CT_Settings SEQUENCE, so
appending it is the same trap (the spec already asks for "a schema-valid
position"). And `--verify` (Word COM) bypasses Protected View, so it cannot
prove the double-click path; that is what the §7.8 manual check on a PC
without the fonts is for. Correct the FONTS.md sentence when step 6 updates
that section (the user decided Word downloads MUST embed).

The local dev server is STOPPED (`venv/Scripts/python run.py` restarts it on
http://127.0.0.1:5000). An open builder tab then shows "تعذّر الوصول إلى خدمة
المعاينة" / "Could not reach the preview service": that means the server is
off, not a code fault.

**Step 1 DONE — `0d8de14`.** `app/typography/` (registry + whitelist), the six
optional keys in the schema, `normalize()` fills them, `PUT /api/resume`
returns and logs `resets`. Off-whitelist values reset to null; only a wrong
JSON type is 422. 105 new tests; full fast suite 2063 passed; HTML goldens
unchanged. Pixel goldens not run (nothing renders the keys yet).

**Step 2 DONE — committed on this branch, NOT pushed.** `tools/build_fonts.py`
built 106 faces over 35 families (69 instanced, 20 subset-static, 17
unmodified) from google/fonts @ 23e54b51ddff; rebuild is byte-identical.
Output: `app/static/fonts/{ttf,web}/`, `typography.css` (families `'CVT …'`),
`app/typography/build.json` (+ `faces.py` accessor). **+19.05 MB** to
`app/static/fonts/` (ttf 15.15, woff2 3.77, licences 0.11). The six RFN
families ship byte-for-byte TTF, no woff2 — FONTS.md cites OFL FAQ 2.2/2.2.1/
2.2.2, 2.6, 1.12. `.gitignore` `Fonts/` → `/Fonts/`, verified with
`git check-ignore`. `tests/test_typography_build.py` (707); fast suite 2770
passed; pixel goldens 50/50.

Found while building, for later steps:
- 8 Arabic families stop at Latin-1 UPSTREAM (Almarai, Aref Ruqaa, El Messiri,
  IBM Plex Sans Arabic, Jomhuria, Lateef, Scheherazade New, Tajawal): "Ł", "ř"
  fall to the fallback. Step 3's font stack must account for it.
- Official ExtraLight statics say usWeightClass 275/250 (GDI convention).
- `Almarai Bold` is its own nameID 1 WITH the bold bit — step 5 must read
  `word_family_name` + `word_bold` from build.json, not assume RIBBI.
- `typography.css` is linked nowhere yet, and there is no inline copy for PDF
  (set_content has no base URL) — step 4 must inline only the used faces.
- Root `Fonts/` (Thmanyah + unlicensed retail faces) is now `/Fonts/` in
  `.dockerignore` (the Dockerfile does `COPY . .`), and
  `verify_docker_context.py` fails if anything under it enters the context.

**Step 3 DONE — committed on this branch, NOT pushed.** Plan:
`~/.claude/plans/stateful-humming-waffle.md`. User decisions: template-bold
Details keeps a real 700 (6 emphasis faces added, 112 total, +1.43 MB);
sizes are PROPORTIONAL per role (autofit multiplies a factor from
`typography.js`); the section is **"Fonts" / "الخطوط"**, last, collapsed.
- `app/typography/render.py` emits link + family CSS (`html[data-cvt]`,
  switched on by the runtime AFTER weights are written) + config + runtime,
  and NOTHING when no key is set. `for_pdf` emits none (step-4 pin test).
- `/api/render` returns `resets` (a deployment never sends PUT); the builder
  nulls them, saves, and shows `#form-notice`.
- A headline that INHERITS its family was restyled by a Details-only choice;
  found by the browser suite, fixed in the runtime (pins pre-switch family).
- Horizontal overflow at max Headlines size: modern-t3 clips the name from
  36pt, modern-t9 from 38pt (default 32 is clean on all 49). NOT fixed —
  a design question for the user.
- Step 4 must: inline the chosen faces into the PDF doc (the runtime + config
  already work there), delete `test_pdf_keeps_the_template_look_until_step_4`.

**Step 3b DONE — name fit, committed, NOT pushed.** autofit.js shrinks a
`.cv-name` wider than its room (ancestors' PADDING boxes + canvas; its own box
only if it clips) in font-size only, floor 0.70, never wraps. Runs on EVERY
document, typography or not. Before it: long EN name clipped modern-t2/t3/t9
(+9.8/+17.9/+18.6px) with no keys; 44pt clipped t3/t9. After: nothing clips in
49 x EN/AR x {long name, max headline}. At the floor: only modern-t9 at 44pt,
2.8px past its yellow panel (not clipped, not off-canvas). Normal names: never
touched (98/98; 50/50 pixel goldens).
- **INSTRUMENT TRAP, hit once here:** `set_content()` + `<base>` = about:blank
  origin, so every LINKED font is a blocked cross-origin fetch and the page
  silently renders in system fallbacks (Arial Black for Montserrat 900). Serve
  documents same-origin (page.route) — `test_name_fit.py::test_fonts_really_load`.
- User ACCEPTED modern-t9 at 44pt (2.8px past its panel, visible).

**Step 3c DONE — Name / Headings / Details, committed, NOT pushed.** Nine
keys. `font_name` null = "Same as Headings" (font AND weight unless
`font_name_weight` set); `"template"` = template's face. `font_heading_size`
= section titles directly (EN 11-18 / AR 12-20, 1pt); Name 24-44 / 26-48.
Pre-split résumés migrate BY VALUE (ranges disjoint): old headline size ->
`font_name_size`, sections -> round(clamp(old x 0.42)) (32 -> 13). Reported
as `migrations` on render and PUT; builder applies silently. Old-format CVs:
name pixel-identical to step 3; sections move <= 0.5pt (reflow below).

- **PRE-EXISTING PDF BUG — FIX IN STEP 4 (user decision), show before/after
  images of the affected goldens BEFORE updating them:**
  `fonts_inline.css` keeps ONE font-weight per variable file, so the PDF (and
  the pixel goldens) draw Montserrat 900 from the variable font pinned at 400
  ("Montserrat-Thin"), while the preview draws real Black. The FONTS.md
  variable-font trap, in the inline sheet.

### ⏭ FOLLOW-UP — do AFTER the typography feature merges, not on this branch
- **Add DM Sans properly — preview, PDF and Word (user, 2026-09-27).**
  `modern/t10.j2` names `'DM Sans'`, vendored nowhere: the preview and PDF
  draw a system fallback (Arial on this PC, something else on Railway's
  Linux), and step 5 sends Word Poppins instead (`WORD_SUBSTITUTES` in
  `app/exporters/docx_theme.py`). Vendor DM Sans (OFL) through FONTS.md
  "Adding a family", then drop the substitute. It MOVES modern-t10's English
  pixels, so show before/after and get approval first (font policy);
  `tests/test_template_fonts.py` has the named exemption to remove.
- **Word layout archetypes, Modern only (option 2 of the Word investigation,
  2026-09-26).** A possible later step, user decision 2026-09-27: add ~4 Word
  layouts (shaded two-column sidebar via a table, full-width header band,
  centred, timeline) with RTL twins, and map each Modern template to an
  archetype plus its option-1 theme. ATS stays single column. Estimated 3–5
  sessions, medium risk (table sidebars repaginate badly; one-page tuning per
  archetype with and without a photo). See the investigation section above.
- **Arabic autofit first-pass compression (found in step 4, 2026-09-26).**
  Arabic sample on modern-t1 with Cairo headings / Amiri details / Tajawal
  name: the FIRST fit measures natural 1131px and compresses to d=0.94; an
  immediate second `ResumeAutofit.fit()` measures 1100px and fits at d=1.
  All chosen faces were already `loaded` at the first fit, so it is not a
  font-loading race. Same in preview and PDF (both print the first pass), so
  parity holds; the document is just compressed when it need not be. Likely
  the step-3 size factor / autofit interplay. Probe: add a `resume-autofit`
  listener, compare `detail.natural` with a second `fit().natural`.
- **IBM Plex Sans Arabic in the older Arabic alias layer.** `fonts_ar.css`
  serves it as Google-CSS-API woff2 subsets (`ibm-plex-sans-arabic-*.woff2`)
  under its Reserved Font Name ("Plex"). Under OFL FAQ 2.2.2 / 2.6 a subset or
  converted file is a Modified Version and may not keep that name. Decide:
  serve the unmodified official TTF (as the typography build does), or keep
  it on the view that Google's served subsets are the Original Version.
  Either way it moves ARABIC rendering of the 49 templates — Arabic overflow
  gate + Arabic pixel check required; English must not move.

Standing notes for steps 3/6/7 are in the typography memory file; the key one
for step 3: a chosen font with weight None renders at `nearest_weight()` to
the template's own weight, never the raw template weight.

---

# Previous pause — 2026-09-22 (ONE LANGUAGE EVERYWHERE · nothing blocked)

## ⏸ EXACTLY WHERE THIS STOPPED

**Reported from production:** choosing العربية and then opening `/builder`
gave an Arabic *interface* around an *English* CV. Confirmed on the live site
before touching anything — `curl -b "ui_lang=ar" .../builder` returned
`<html lang="ar" dir="rtl">` wrapped around a seed of `"name": "Wren
Ashworth"`.

**Cause, and it was not the language code.** Seeding by interface language was
already wired (`load_resume(seed_lang)`, `data/sample_resume_ar.json`). It
also WROTE the seed to `data/resume.json` — one file for the whole server,
which nothing rewrites at `CVSTAND_SERVER_STORE=0`. So the language of the
first request to reach the container became everyone's, permanently.

**Fixed** in `app/store.py`: with the store off, `load_resume()` neither reads
nor writes that path — it is `seed_resume(lang)` and nothing else. Not reading
it is the half that makes the fix arrive on its own: `/data` is a PERSISTENT
volume, so the stale file outlives every deploy, and a version that only
stopped writing would have shipped green and changed nothing on the live site.

`data/sample_resume_ar.json` also came up to parity with the English sample
(3 posts, 2 degrees, 6 tools — it was 2/1/4, so the Arabic default rendered
visibly sparser). **The three added Arabic strings are awaiting the user's
wording review** — دار الرواق للنشر / مصممة أولى, ماجستير الاتصال البصري, and
نوشن + كي نوت.

**Gates:** `tests/test_builder_seed_language.py` (13) and
`tests/e2e/test_seed_language_journey.py` (3). Both mutation-tested: restore
either the write or the read and the two-visitor tests fail. One visitor
passes either way, which is how this shipped.

**Then the claim was widened to the whole site**, because selecting a language
reaching every surface was true and asserted nowhere:
`tests/e2e/test_selected_language_everywhere.py` (6) picks العربية ONCE on the
landing page and checks what the app decides on its own — the shells, the
builder's browser-generated form labels, the hero and gallery cards, a
template opened with "Use this", and the drawer minis across a template
switch. `test_every_live_template_opens_in_the_selected_language` makes the
same claim over all 49 at request level. No app change was needed: the seed
fix was the missing piece.

**SHIPPED.** `d125c58` (the fix) and `c947ac1` (the whole-site gates), both
pushed and confirmed with `git ls-remote` — the local ref lies after a push.

**VERIFIED ON THE LIVE SITE** after deploy, both languages in one container:

    [ar] seed lang='ar'  name='ليلى خليل'     preview <html lang="ar" dir="rtl">
    [en] seed lang=None  name='Wren Ashworth' preview <html lang="en" dir="ltr">

Full suite **2526 passed / 24 skipped / 0 failed** (`--e2e`, 12m44s).

## ⏭ THEN THE MODEL CHANGED, ON THE USER'S CALL

Two asks, and they are one change:

1. **`Accept-Language`** — "every Arabic-browser visitor lands in Arabic
   without clicking anything, every English-browser visitor in English."
   `current_lang()` is now cookie → `best_match` → English: a CHOICE beats a
   HINT beats the default, so an Arabic speaker who picked English is not
   argued with on every page load. Responses carry
   `Vary: Accept-Language, Cookie`.

2. **The `Résumé language` control is GONE** — "completely useless after I
   have checked it." It was: it restated the choice already made in the
   header. **Removing it is only safe because the document now follows the
   interface** — otherwise someone who began an English CV and switched the
   header would have no way back. The level words remap by position on boot,
   silently and losslessly (switch back, they come back); the text the user
   wrote is never touched.

**WHAT THIS GIVES UP, deliberately:** an Arabic interface around an English
résumé. That pair was the reason the two languages were independent, and it is
no longer expressible. If it is ever wanted back, the way in is a per-document
override that DEFAULTS to the interface — not a second control that restates
it. `tests/test_document_language.py` carries the reasoning.

Rewritten around the new model rather than deleted: `test_document_language.py`
(the three tests that asserted the old invariant), `test_ui_language.py`'s
"the two must be able to disagree" section, and
`tests/e2e/test_language_control.py` → **`tests/e2e/test_language_switch.py`**,
which drives the header switch and keeps every claim underneath the control
(turns the document round, re-offers the vocabulary, translates the stored
words, reversible, survives a reload).

### Still open
- **The three added Arabic strings still await a wording review** (see above).
  They are live.
- **`/builder` has no language switcher at all** — it blanks the site header
  (`{% block chrome %}{% endblock %}`). The language is chosen on the landing
  or gallery page and carried in by the cookie. That is the reported journey
  and it now works, but a visitor already sitting on the builder cannot switch
  from there. Not changed: it is new UI, not a bug fix.
- **`cvstand.com` is still a Hostinger PARKED DOMAIN** and has never served
  this app (see below) — unchanged from 2026-09-20.

---

## ✅ THE FONT POLICY, PAST THE HEADLINES

It was reaching about six selectors and the outlined hero. It now reaches
every shell surface and the CV documents themselves — **in Arabic only**.

### The headlines were 20% small, by construction

Each outlined run's viewBox is the face's ascent+descent, 1.25x the em for
Thmanyah Serif Display, and `app.css` set `height: 1em`. Measured: the landing
h1 asked for 57.6px and painted a **46.1px** em; the gallery asked 41.6 and
painted 33.3. Both exactly 0.80. Now `--outline-box` is written per run and
the em equals the font-size — verified on production at 1.000.

**No optical correction on top, and that is measured.** Thmanyah's Arabic
x-height (medial heh) is 0.695em against Cairo 0.770 and Tajawal 0.560, and
against Inter's 0.730 CAP height. A display headline reads by its caps, so the
Arabic h1 wanted the clamp() it already had. It was wrong by 0.80, not by scale.

**Runs are one per WORD.** A phrase is one box with a fixed aspect ratio and
cannot break; the ATS gallery heading was a single 1374-unit run that would
have overflowed a phone the moment the size was corrected.

### The shell: six role gaps, found by auditing computed style

`h4`, `.eyebrow`, `.stat-strip b`, `.num`, `.faq summary` inherited body copy
where the policy asks for Cairo. `.tab` sat on body copy beside CTA buttons.
`.btn` shipped at 700 where the policy says ExtraBold. Added `--font-nav`.

And a real bug: `[dir=rtl] button` set the CTA family on every DESCENDANT, so
the same `.chip-modern` rendered in Tajawal inside a button and in Plex on a
card. **A component's face must not depend on what contains it.**

### The CV documents: roles, in all 49

Name Tajawal ExtraBold, body IBM Plex Sans Arabic, section titles split
**27 Tajawal / 22 Cairo** — the policy assigns section titles twice and
contradicts itself, and the answer to that was "50% Cairo, 50% Tajawal". The
split follows each template's own Latin register (grotesque → Tajawal,
geometric/serif/humanist → Cairo), because two templates that look alike in
English must not diverge in Arabic for no reason.

**The alias layer could not do this.** `fonts_ar.css` keys on (family, weight),
so it can say "Archivo becomes Tajawal" but never "the name becomes Tajawal".
Weight is not a proxy for role either: Archivo 900 is used at 25px AND at 12px,
Open Sans 700 is 12px in 42 of its uses. Hence markup hooks + an RTL-only sheet.

### ENGLISH DID NOT MOVE — and that is the load-bearing claim

- **0 of 3722** English elements changed computed font, across 6 pages.
- **50/50 pixel goldens pass unchanged.**
- The HTML goldens moved and **only** by the class attributes: strip
  `cv-name`/`cv-section`/`cv-sections-taj` back out and they are byte-identical.
- Arabic overflow stays **49/49 clean** after the face swap.

---

## Two near-misses worth keeping

1. **`cv-section` was very nearly called `sec-head`.** That class already
   exists on four templates, and `RTL_TYPOGRAPHY` forces it to
   `font-size: 14px !important` to rescue headings that read as body text.
   Mass-applying the name would have crushed every Arabic section heading in
   all 49, including 24px mastheads, **and no gate would have caught it.**
   Found by reading the stylesheet the class already lived in.

2. **`modern/t10` declares `'DM Sans'`**, vendored nowhere — so it renders in
   a system fallback in Latin and the OS default in Arabic, the one template of
   49 the Arabic work never reached, **and the pixel golden was captured WITH
   the fallback, so the baseline agreed with the bug.** Changed to Inter, then
   changed BACK: fixing it moves that template's English pixels, and the
   standing instruction is that the Arabic policy must not alter English CV
   templates. No Arabic-only fix exists — the alias generator only emits rules
   for families present in `fonts.css`. Named exemption in
   `tests/test_template_fonts.py`, with a staleness guard.

## ✅ TWO DEAD UI BUGS, both only on a DEPLOYMENT

Found because the user previewed the real site. Neither could reproduce
locally, and that is the whole lesson: **`CVSTAND_SERVER_STORE=0` is a
different application**, and the default test fixture runs with it ON.

### 1. The gallery's "Use this" button did nothing, on every deployment

`POST /api/template` answers **403** when the server holds nothing, and the
gallery's script navigated only on `res.ok` — its entire failure path was
`else { b.disabled = false; }`. So all 49 buttons re-enabled themselves and
stayed put, silently.

`builder.js` already had the right order: write `localStorage` FIRST, mirror
to the server only `if (S.serverStore)`. The gallery did the opposite. It now
stores under `cvstand:template`, the key `builder.js` already reads on boot —
**the POST never carried the choice on a deployment; the localStorage write
is what does.**

**Why no test caught it:** `test_the_deployed_server_refuses_to_hold_a_resume`
asserts the server correctly says no. Nothing asserted the USER CAN STILL
PROCEED after it says no. Those are different claims and only one was tested.

### 2. The builder's bar named the wrong template

Found while verifying fix 1 on production: localStorage held `ats-t8` ("Big
Type"), the canvas rendered ats-t8, the exports used ats-t8 — and the bar read
"Editorial Redline", the deployed default. `#tpl-label` is Jinja-rendered from
`load_meta()` and was only ever repainted inside the drawer's switch handler,
never on boot. **The bar was the single surface lying, which is why it
survived: everything else agreed with itself.**

Both are covered against the `deployed_server` fixture and mutation-tested.

---

## Instrument errors — three, and none of them reported a number

A new measurement is wrong until it has been pointed at something whose answer
is already known. All three were caught by their own self-tests:

1. **fontTools vs canvas** — fed Cairo-900 and Kufi-900 against 400-weight
   files for the others, then called the difference "optical size". Self-test
   missed the recorded values by -18.3 and +17.2.
2. **Raster + background reference** — probes bled glyph overflow into each
   other's boxes, and `px[0,0]` is meaningless on the gradient hero.
3. **The wrapping probe** — `سيرتك الذاتية` contains a space and wrapped to two
   lines at 200px, while `Handgloves` is one unbreakable word and never did.
   So Latin linearity read a perfect 2.000 while Arabic read 6.349.

The instrument that worked photographs the element twice, once with the text
hidden, and diffs. Gradients, neighbours and antialiasing all cancel.

**And the same brittleness four times in the test suite:** `test_smoke`,
`test_autofit`, `e2e/test_journey` and `test_rtl_typography` each matched an
exact class ATTRIBUTE string. Adding a second class to the same element made
them report a missing canvas, and zero marked headings on a template with
eight. They match the class token now.

## Verification at the pause

    fast suite                     1941 passed, 586 skipped
    full suite (--e2e)             2504 passed, 24 skipped, 0 failed
    pixel goldens                  50/50 unchanged (English did not move)
    verify_overflow en / ar        49/49 clean both
    smoke_deploy (LIVE)            all 25 checks passed
    live em/size, ar / and /templates   1.000 and 1.000 (was 0.800)
