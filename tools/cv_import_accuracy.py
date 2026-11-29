"""Accuracy of the rule-based CV import on CVStand's own demo CVs.

    venv/Scripts/python tools/cv_import_accuracy.py [--misses] [--cache DIR]

Builds the fixtures (tests/cv_import_fixtures.py: EN + AR; PDF and Word of
ats-t1 and the sidebar modern-t2; .txt in UTF-8, cp1256, UTF-16 without
BOM), reads each through the real path (importer.read_upload -> cv_import.
run_rules) and prints fields filled correctly / fields the file shows.
--cache keeps the generated files in DIR so a second run skips Chromium.
Fictional demo data only; nothing is written outside --cache.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--misses", action="store_true")
    ap.add_argument("--cache")
    ap.add_argument("--only")
    a = ap.parse_args()

    from app import cv_import, importer
    from tests import cv_import_fixtures as F

    cache = Path(a.cache) if a.cache else None
    files = None
    if cache and (cache / "index.txt").exists():
        files = {}
        for row in (cache / "index.txt").read_text(encoding="utf-8").splitlines():
            lang, label, fn, stored = row.split("\t")
            files[(lang, label)] = (fn, (cache / stored).read_bytes())
    if files is None:
        from app.exporters.pdf import render_pdf
        files = F.build(render_pdf)
        if cache:
            cache.mkdir(parents=True, exist_ok=True)
            rows = []
            for i, ((lang, label), (fn, blob)) in enumerate(files.items()):
                stored = f"{i:02d}-{fn}"
                (cache / stored).write_bytes(blob)
                rows.append(f"{lang}\t{label}\t{fn}\t{stored}")
            (cache / "index.txt").write_text("\n".join(rows), encoding="utf-8")

    tot_ok = tot = 0
    for (lang, label), (fn, blob) in files.items():
        if a.only and a.only not in f"{lang} {label}":
            continue
        kind, text = importer.read_upload(fn, blob)
        got = cv_import.run_rules(text, lang, kind)
        ok, n, miss = F.score(F.demo(lang), got["resume"], text)
        tot_ok, tot = tot_ok + ok, tot + n
        print(f"{lang} {label:22} {ok:3}/{n:3}  {100 * ok / max(n, 1):5.1f}%  "
              f"unplaced={len(got['could_not_place'])} dropped={got['dropped']}")
        if a.misses:
            for m in miss:
                print("     -", m)
            for u in got["could_not_place"]:
                print("     ?", u.replace("\n", " / ")[:160])
    print(f"ALL {tot_ok}/{tot} {100 * tot_ok / max(tot, 1):.1f}%")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
