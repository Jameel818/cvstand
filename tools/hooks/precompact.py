"""PreCompact hook: leave a written record before Claude Code compacts.

Appends one timestamped snapshot to .claude/handoff-log.md (git-ignored):
trigger (manual|auto), branch, HEAD, `git status --short`, and the CURRENT JOB
block of RESUME_HERE.md (between the <!-- CURRENT JOB --> markers).

It must NEVER block or fail a compaction: stdlib only, every step guarded,
always exits 0, prints nothing.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
LOG = ROOT / ".claude" / "handoff-log.md"
HANDOFF = ROOT / "RESUME_HERE.md"
START, END = "<!-- CURRENT JOB -->", "<!-- /CURRENT JOB -->"


def _git(*args: str) -> str:
    try:
        out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=15)
        # rstrip only: `status --short` starts lines with a meaningful space.
        return out.stdout.rstrip() or "(empty)"
    except Exception as exc:  # noqa: BLE001 - a record with a hole beats no record
        return f"(git {' '.join(args)} failed: {exc})"


def _current_job() -> str:
    try:
        text = HANDOFF.read_text(encoding="utf-8")
        a, b = text.index(START) + len(START), text.index(END)
        return text[a:b].strip() or "(CURRENT JOB block is empty)"
    except Exception:  # noqa: BLE001
        return "(no CURRENT JOB block found in RESUME_HERE.md)"


def main() -> None:
    trigger = "?"
    try:
        raw = sys.stdin.buffer.read().decode("utf-8-sig", errors="replace").strip()
        trigger = json.loads(raw or "{}").get("trigger", "?")
    except Exception:  # noqa: BLE001
        pass
    stamp = _dt.datetime.now().astimezone().isoformat(timespec="seconds")
    entry = (
        f"\n## {stamp} - compaction ({trigger})\n\n"
        f"- branch: {_git('rev-parse', '--abbrev-ref', 'HEAD')}\n"
        f"- HEAD: {_git('log', '-1', '--format=%h %s')}\n\n"
        f"git status --short:\n```\n{_git('status', '--short')}\n```\n\n"
        f"CURRENT JOB:\n```\n{_current_job()}\n```\n"
    )
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(entry)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001
        pass
    sys.exit(0)
