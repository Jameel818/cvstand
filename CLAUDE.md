# Project rules

## CV/resume template generation — always close the loop

After generating or editing ANY CV/resume template in this project, run a
**brief-compliance pass** before reporting back. Never deliver a template that
has only been generated, not checked.

The pass is:

1. **Restate the locked spec** for that template — the palette hexes, type
   pairing, skill pattern, section order, and any explicit user instruction
   from the request ("name font same size as Summary", "sidebar sky blue",
   "line ends at the paragraph"). Pull it from the request, not from memory.
2. **Walk `references/brief-compliance-checklist.md`** and mark each row
   pass/fail against the actual rendered output.
3. **Fix every fail, then re-check.** Loop until clean or two rounds have
   passed with no progress; then say plainly what still does not comply.
4. **Report only the deltas** — what failed and what was changed. Do not
   restate the whole spec back to the user.

Standing requirements for every template here, checked every time:

- Skill graphics carry name AND level as real selectable text, never
  color/shape alone.
- Stat chips hide entirely when the metric is empty — never a bordered chip
  with a floating caption and no number.
- No content in CSS (`::before { content: }`), no text baked into backgrounds.
- Repeating entries are true siblings with identical structure — no
  specially-styled first entry.
- Pure-white templates use rules and whitespace for structure, no background
  tints except the skill graphic and the accent marker.
- When a reference image was supplied, at least three named divergence axes
  from that reference, stated in writing.

## Download lock

Approved downloads are locked. A change may only touch templates the task names. Run the download-lock test before every commit. Never update the lock without the owner's approval.

- Before every commit: `venv/Scripts/python -m pytest tests/test_download_lock.py` (~3.5 min; all 1368
  PDF + Word downloads against `tests/golden/downloads/`). A failure names template, CV, language, paper,
  part and PDF|Word, with before|after|diff images in `tests/e2e/artifacts/download-lock/`.
- The pre-commit hook runs that test and refuses a failing commit: `venv/Scripts/python tools/install_hooks.py`
  installs it (once per clone).
- Before merges: `venv/Scripts/python -m pytest --lock-images tests/test_download_lock.py` (page images,
  PDF + REAL Word, own Word process only; ~45 min). From Claude Code, run it as foreground stages instead
  (`tools/lock_downloads.py stage WORK tier1|print I/6|raster I/6|word I/8|compare`, `CVSTAND_LOCK_PDF_JOBS=1`; guide §17):
  background runs get stopped for low memory.- Update ONLY with the owner's approval, ONLY the templates the task names (max 5, never all):
  `venv/Scripts/python tools/lock_downloads.py update <t1,t2> --approved "<who approved what, when>"`.
- Review sheets (preview | PDF | Word): `venv/Scripts/python tools/lock_downloads.py sheets`.
- Any photo change: check ALL 16 photo templates with a real upload, `tools/photo_audit.py stage WORK gen|raster|word I/4|report` (guide §18).
- The lock is the current state, not perfect: docs/KNOWN_TEMPLATE_ISSUES.md.

## Persistent user preferences

- Templates live as numbered blocks in `Resume Templates Coded.dc.html`, each
  with a `<!-- N -->` marker and an `id="tN"` wrapper. Keep that convention.
- Colors always diverge from any uploaded reference, for copyright reasons.
- Deliverable format is coded HTML that Claude Code can port to Jinja2.

Typography feature spec: docs/CVSTAND_FONT_CONTROLS.md. Follow it for any font/weight/size work, and its §9 rules for any git push or merge.

## Model levels

- **OPUS** (critical/hard): planning big jobs; unknown causes; Word/PDF fidelity
  investigations; changes to SHARED code used by many templates; the download
  lock; payments; security; merging to main; any job a Sonnet attempt failed
  or went in circles on.
- **SONNET** (normal): known-cause fixes; copy/text and CSS changes; page
  layout; docs and RESUME_HERE updates; running checks/tests and reporting.
- Rule: **Known problem -> Sonnet. Unknown problem or high risk -> Opus.**
- At the START of every task, state in one line which level it needs. If the
  current model is not that level, tell the owner to switch with `/model`
  BEFORE doing the work.
- Token savers: short reports (max ~15 lines unless asked); quiet test output
  (`-q`, failures/summary only); don't re-read files just read; suggest
  `/clear` between unrelated jobs.

## Handoff & compaction

- `RESUME_HERE.md` is the handoff file. CLAUDE.md stays rules-only.
- Keep a short **CURRENT JOB** block at the top of RESUME_HERE.md, between the
  `<!-- CURRENT JOB -->` and `<!-- /CURRENT JOB -->` markers: goal, done, next
  step, decisions made, open questions, branch/commit. Max ~25 lines. Update
  it after EVERY finished step, and REPLACE it (don't append) as the job moves.
- Warning signs: repeating yourself, re-reading the same files, contradicting
  an earlier decision, losing track of the plan, a very long session. When you
  see one, update CURRENT JOB first, then tell the owner to run `/compact`
  (same job) or `/clear` (new job).
- After any compaction, re-read CURRENT JOB before continuing.
- A PreCompact hook (`.claude/settings.json` -> `tools/hooks/precompact.py`)
  appends a timestamped snapshot (trigger, branch, HEAD, `git status --short`,
  CURRENT JOB) to `.claude/handoff-log.md` (git-ignored), so even an automatic
  compaction leaves a record.
