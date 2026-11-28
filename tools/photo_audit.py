"""Photo audit: is the user's UPLOADED photo the same size, shape and place in
the preview, the PDF and Word - CV, cover letter and CV + letter, English and
Arabic, Letter and A4 - for every template with a photo slot?

The photo goes in the way a user's does: POST /api/photo (centre-cropped,
resized, stored as /uploads/<hash>.jpg) into this run's OWN data dir. It is a
non-square JPEG of four coloured quadrants (magenta | cyan over lime | blue),
so a squeezed, stretched or mirrored photo shows, which a one-colour square
cannot. Nothing here reads or writes the user's data/ or the download lock.

Measured per page image (in 850px template units): the photo's box (union of
the four quadrants), its fill (1.0 a rectangle, ~0.785 a circle) and the
quadrant order (magenta must stay top-left in Arabic too). The preview is the
reference; PDF and Word must match it within TOL px and FILL_TOL.

Foreground stages, each < 10 min (`CVSTAND_LOCK_PDF_JOBS=1`: 1 Chromium):

    python tools/photo_audit.py stage WORK gen I/N      preview PNGs, PDFs, .docx
    python tools/photo_audit.py stage WORK raster I/N   PDF pages (Chromium viewer)
    python tools/photo_audit.py stage WORK word I/N     real Word (own process) + pages
    python tools/photo_audit.py stage WORK report       WORK/report.md; exit 1 on a miss

I/N splits the 16 templates (N=4: 4 templates a part).
"""
from __future__ import annotations

import io
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import word_audit as wa  # noqa: E402

SRC = "upload"
LANGS = ("en", "ar")
PAPERS = ("letter", "a4")
PARTS = ("cv", "letter", "both")
TOL = 4          # px (850px template units)
FILL_TOL = 0.04
QUADS = {        # name: (test, rgb in the source photo)
    "magenta": (lambda r, g, b: r > 180 and g < 90 and b > 180, (255, 0, 255)),
    "cyan": (lambda r, g, b: r < 90 and g > 180 and b > 180, (0, 255, 255)),
    "lime": (lambda r, g, b: r < 90 and g > 180 and b < 90, (0, 255, 0)),
    "blue": (lambda r, g, b: r < 90 and g < 90 and b > 180, (0, 0, 255)),
}


def quad_photo_bytes() -> bytes:
    """900x600 JPEG: magenta | cyan over lime | blue (the upload crops it to
    the centre 600x600, still split in four at its centre)."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (900, 600))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 449, 299], fill=QUADS["magenta"][1])
    d.rectangle([450, 0, 899, 299], fill=QUADS["cyan"][1])
    d.rectangle([0, 300, 449, 599], fill=QUADS["lime"][1])
    d.rectangle([450, 300, 899, 599], fill=QUADS["blue"][1])
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=95)
    return buf.getvalue()


def setup(work: Path) -> str:
    """Bind the app to WORK/data, upload the test photo through /api/photo,
    return its URL (/uploads/<hash>.jpg)."""
    work.mkdir(parents=True, exist_ok=True)
    wa._setup(work)
    url_file = work / "photo_url.txt"
    if url_file.exists():
        return url_file.read_text(encoding="utf-8").strip()
    from app import create_app
    client = create_app().test_client()
    r = client.post("/api/photo", data={"photo": (io.BytesIO(quad_photo_bytes()), "me.jpg", "image/jpeg")},
                    content_type="multipart/form-data")
    body = r.get_json()
    if not body or not body.get("ok"):
        sys.exit(f"upload refused: {r.status_code} {body}")
    url_file.write_text(body["url"], encoding="utf-8")
    return body["url"]


def cv(lang: str, paper: str, url: str) -> dict:
    d = wa._cv("demo", lang, None, False)
    d["photo_url"] = url
    if paper == "a4":
        d["paper"] = "a4"
    return d


def _part(spec: str | None, items: list) -> list:
    if not spec:
        return items
    i, n = (int(x) for x in spec.split("/"))
    return [x for j, x in enumerate(items) if j % n == i - 1]


def keys_of(spec):
    return _part(spec, list(wa.PHOTO_KEYS))


# ------------------------------------------------------------------ stages

def all_cases(keys) -> list:
    return [(k, lang, paper) for k in keys for lang in LANGS for paper in PAPERS]


def previews(work: Path, url: str, cases) -> None:
    """WORK/prev/<name>.png for the CV and the letter of each (key, lang,
    paper): the builder's preview, the photo loaded from the app's origin."""
    from playwright.sync_api import sync_playwright

    from app import create_app
    from app import letter as L
    from app.rendering import document_html
    client = create_app().test_client()
    (work / "prev").mkdir(exist_ok=True)
    doc = {"html": ""}

    def serve(route, _request=None):
        # the preview's origin: the document, then /uploads/... and
        # /static/... answered by the app itself (as the builder's iframe)
        path = route.request.url.split("cvstand.test", 1)[1]
        if path.startswith("/__doc__"):
            route.fulfill(status=200, content_type="text/html", body=doc["html"])
            return
        r = client.get(path)
        route.fulfill(status=r.status_code, body=r.get_data(),
                      headers={"content-type": r.headers.get("content-type", "application/octet-stream")})

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox"])
        for key, lang, paper in cases:
            d = cv(lang, paper, url)
            # the letter is pinned to the CV's auto-fit, as the builder's
            # preview does (builder.js pinLetterhead)
            fit = None
            for part in ("cv", "letter"):
                out = work / "prev" / (wa.name_of(SRC, key, lang, paper, part) + ".png")
                if part == "letter" and out.exists():
                    continue
                html = (document_html(d, key) if part == "cv"
                        else L.document_html(d, key, header_fit=fit))
                pg = b.new_page(viewport={"width": 850, "height": 1202 if paper == "a4" else 1100})
                doc["html"] = html
                pg.route("http://cvstand.test/**", serve)
                pg.goto("http://cvstand.test/__doc__", wait_until="networkidle")
                r = pg.evaluate("window.ResumeAutofit ? window.ResumeAutofit.ready : null")
                if part == "cv" and isinstance(r, dict) and (r["density"] != 1 or r["typeScale"] != 1):
                    fit = (r["density"], r["typeScale"])
                if not out.exists():
                    pg.screenshot(path=str(out), full_page=False)
                pg.close()
        b.close()


def downloads(work: Path, url: str, cases, parts=PARTS, docx=True) -> None:
    """The PDFs (and .docx) exactly as the export routes make them."""
    from app.exporters import docx_design, docx_dml
    from app.exporters.docx import render_docx
    from app.exporters.pdf import render_pdf
    (work / "pdf").mkdir(exist_ok=True)
    (work / "docx").mkdir(exist_ok=True)
    for key, lang, paper in cases:
        d = cv(lang, paper, url)
        for part in parts:
            n = wa.name_of(SRC, key, lang, paper, part)
            if not (work / "pdf" / f"{n}.pdf").exists():
                (work / "pdf" / f"{n}.pdf").write_bytes(render_pdf(d, key, part))
            if docx and not (work / "docx" / f"{n}.docx").exists():
                docx_dml._ID[0] = 0
                docx_design._SHAPE_N[0] = 0
                (work / "docx" / f"{n}.docx").write_bytes(render_docx(d, key, part))


def gen(work: Path, spec) -> None:
    url = setup(work)
    for key in keys_of(spec):
        cases = all_cases([key])
        previews(work, url, cases)       # render_pdf runs its own Playwright:
        downloads(work, url, cases)      # never inside the preview's
        print("gen", key, flush=True)


QUICK = [(k, "en", "letter") for k in wa.PHOTO_KEYS] + [
    (k, "ar", "a4") for k in ("modern-t14", "modern-t15", "modern-t20")]


def quick(work: Path) -> int:
    """The fast suite's check (tests/test_photos.py), PDF only: CV + letter
    ("both") of every photo template in English on Letter, and the changed
    templates in Arabic on A4, against the preview. Prints JSON."""
    url = setup(work)
    previews(work, url, QUICK)
    downloads(work, url, QUICK, parts=("both",), docx=False)
    from tools import lock_downloads as ld
    (work / "png").mkdir(exist_ok=True)
    todo = [p for p in sorted((work / "pdf").glob("*.pdf")) if not (work / "png" / f"{p.stem}-p1.png").exists()]
    ld.raster_pdf(todo, work / "png", jobs=1)
    out = []
    for key, lang, paper in QUICK:
        n = wa.name_of(SRC, key, lang, paper, "both")
        for label, rp, img in (("p1", "cv", work / "png" / f"{n}-p1.png"),
                               ("last", "letter", _last_page(work / "png", n))):
            want = measure(work / "prev" / (wa.name_of(SRC, key, lang, paper, rp) + ".png"))
            got = measure(img) if img is not None else None
            out.append({"key": key, "lang": lang, "paper": paper, "page": label,
                        "want": want, "got": got, "ok": bool(want) and _same(want, got)})
    print(json.dumps(out))
    return 0


def raster_pdfs(work: Path, spec) -> None:
    from tools import lock_downloads as ld
    keys = set(keys_of(spec))
    todo = [p for p in sorted((work / "pdf").glob("*.pdf"))
            if wa.split_name(p.stem)["key"] in keys and not (work / "png" / f"{p.stem}-p1.png").exists()]
    (work / "png").mkdir(exist_ok=True)
    ld.raster_pdf(todo, work / "png", jobs=1)
    print("raster", len(todo), flush=True)


def word(work: Path, spec) -> None:
    from tools import lock_downloads as ld
    keys = set(keys_of(spec))
    sub = work / f"word-{spec.replace('/', 'of')}"
    (sub / "docx").mkdir(parents=True, exist_ok=True)
    for p in (work / "docx").glob("*.docx"):
        if wa.split_name(p.stem)["key"] in keys and not (sub / "docx" / p.name).exists():
            (sub / "docx" / p.name).write_bytes(p.read_bytes())
    wa.word(sub)
    pdfs = [p for p in sorted((sub / "word").glob("*.word.pdf"))
            if not (work / "png" / (p.name[:-4] + "-p1.png")).exists()]
    ld.raster(pdfs, work / "png")
    print("word", len(pdfs), flush=True)


# ------------------------------------------------------------------ measure

def _mask(im, hi: str):
    """'L' mask of the pixels whose channels in `hi` are > 180 and the
    others < 90 (a saturated test-photo quadrant colour)."""
    from PIL import ImageChops
    out = None
    for ch, band in zip("rgb", im.split()):
        m = band.point((lambda v: 255 if v > 180 else 0) if ch in hi else (lambda v: 255 if v < 90 else 0))
        out = m if out is None else ImageChops.multiply(out, m)
    return out


QUAD_CH = {"magenta": "rb", "cyan": "gb", "lime": "g", "blue": "b"}


def measure(path: Path):
    """{box: (x0, y0, x1, y1) in 850px units, fill, order_ok, quads} or None.
    Each quadrant's mask is eroded (5x5) before its box is read, so a stray
    anti-aliased text pixel of the same colour elsewhere on the page does not
    stretch the box; the box is then grown back by the erosion's 2px."""
    from PIL import Image, ImageFilter
    im = Image.open(path).convert("RGB")
    k = 850.0 / im.width
    found = {}
    win = (0, 0, im.width, im.height)
    for q, hi in QUAD_CH.items():          # magenta first: it fixes the window
        m = _mask(im, hi)
        bb = m.crop(win).filter(ImageFilter.MinFilter(5)).getbbox()
        if not bb:
            continue
        bb = (bb[0] + win[0], bb[1] + win[1], bb[2] + win[0], bb[3] + win[1])
        bb = (max(bb[0] - 2, 0), max(bb[1] - 2, 0), min(bb[2] + 2, im.width), min(bb[3] + 2, im.height))
        area = m.crop(bb).histogram()[255]
        if area >= 30:
            found[q] = (*bb, area)
        if q == "magenta" and q in found:
            # the other quadrants are its neighbours: look only around it, so
            # a template colour that passes a quadrant test (modern-t10's
            # cyan-ish accents) elsewhere on the page is not read as photo
            w, h = bb[2] - bb[0], bb[3] - bb[1]
            win = (max(bb[0] - 2 * w, 0), max(bb[1] - 2 * h, 0),
                   min(bb[2] + 2 * w, im.width), min(bb[3] + 2 * h, im.height))
    if not found:
        return None
    x0 = min(b[0] for b in found.values()); y0 = min(b[1] for b in found.values())
    x1 = max(b[2] for b in found.values()); y1 = max(b[3] for b in found.values())
    area = sum(b[4] for b in found.values())
    c = {q: ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for q, b in found.items()}
    order_ok = (len(found) == 4 and c["magenta"][0] < c["cyan"][0] and c["lime"][0] < c["blue"][0]
                and c["magenta"][1] < c["lime"][1] and c["cyan"][1] < c["blue"][1])
    return {"box": [round(v * k, 1) for v in (x0, y0, x1, y1)],
            "fill": round(area / float((x1 - x0) * (y1 - y0)), 3),
            "order_ok": order_ok, "quads": sorted(found)}


def _same(a, b):
    if a is None or b is None:
        return a is None and b is None
    return (all(abs(p - q) <= TOL for p, q in zip(a["box"], b["box"]))
            and abs(a["fill"] - b["fill"]) <= FILL_TOL and a["order_ok"] and b["order_ok"])


def _txt(m):
    if m is None:
        return "NO PHOTO"
    x0, y0, x1, y1 = m["box"]
    s = f"{x1 - x0:.0f}x{y1 - y0:.0f} @({x0:.0f},{y0:.0f}) fill {m['fill']:.2f}"
    return s if m["order_ok"] else s + " ORDER " + ",".join(m["quads"])


def _last_page(png: Path, stem: str) -> Path | None:
    i, last = 1, None
    while (png / f"{stem}-p{i}.png").exists():
        last = png / f"{stem}-p{i}.png"
        i += 1
    return last


def report(work: Path, keys=None) -> int:
    png, prev = work / "png", work / "prev"
    keys = keys or list(wa.PHOTO_KEYS)
    rows, bad, cache = [], [], {}

    def m(p):
        if p is None or not p.exists():
            return "missing"
        if p not in cache:
            cache[p] = measure(p)
        return cache[p]

    for key in keys:
        for lang in LANGS:
            for paper in PAPERS:
                ref = {part: m(prev / (wa.name_of(SRC, key, lang, paper, part) + ".png"))
                       for part in ("cv", "letter")}
                for part in PARTS:
                    n = wa.name_of(SRC, key, lang, paper, part)
                    checks = []      # (label, reference part, image)
                    if part == "both":
                        checks += [("PDF p1", "cv", png / f"{n}-p1.png"),
                                   ("PDF last", "letter", _last_page(png, n)),
                                   ("Word p1", "cv", png / f"{n}.word-p1.png"),
                                   ("Word last", "letter", _last_page(png, f"{n}.word"))]
                    else:
                        checks += [("PDF", part, png / f"{n}-p1.png"), ("Word", part, png / f"{n}.word-p1.png")]
                    for label, rp, img in checks:
                        got, want = m(img), ref[rp]
                        if got == "missing" or want == "missing":
                            ok = False
                        else:
                            ok = _same(got, want)
                        row = (key, lang, paper, part, label,
                               want if isinstance(want, str) else _txt(want),
                               got if isinstance(got, str) else _txt(got), ok)
                        rows.append(row)
                        if not ok:
                            bad.append(row)
                # the preview itself: a photo, the right way round, CV = letter
                for rp in ("cv", "letter"):
                    w = ref[rp]
                    if not isinstance(w, dict) or not w["order_ok"]:
                        row = (key, lang, paper, rp, "Preview", _txt(w) if isinstance(w, dict) else ("NO PHOTO" if w is None else str(w)),
                               "", False)
                        rows.append(row)
                        bad.append(row)
                if isinstance(ref["cv"], dict) and isinstance(ref["letter"], dict) and not _same(ref["cv"], ref["letter"]):
                    row = (key, lang, paper, "letter", "Preview letter vs CV", _txt(ref["cv"]), _txt(ref["letter"]), False)
                    rows.append(row)
                    bad.append(row)
    head = ("| Template | Lang | Paper | Part | Image | Preview (reference) | Measured | OK |\n"
            "|---|---|---|---|---|---|---|---|\n")
    body = "".join(f"| {' | '.join(str(c) for c in r[:-1])} | {'ok' if r[-1] else '**NO**'} |\n" for r in rows)
    summ = f"{len(rows) - len(bad)}/{len(rows)} images match the preview (tolerance {TOL}px, fill {FILL_TOL})."
    (work / "report.md").write_text(f"# Photo audit\n\n{summ}\n\n{head}{body}", encoding="utf-8")
    (work / "report.json").write_text(json.dumps({"rows": rows}, indent=0), encoding="utf-8")
    print(summ)
    by = {}
    for r in bad:
        by.setdefault(r[0], []).append(r)
    for k, rs in by.items():
        print(f"  {k}: {len(rs)} misses, e.g. {rs[0][1]} {rs[0][2]} {rs[0][3]} {rs[0][4]}: "
              f"want {rs[0][5]} got {rs[0][6]}")
    return 1 if bad else 0


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) < 3 or args[0] != "stage":
        print(__doc__)
        return 2
    work, step, spec = Path(args[1]), args[2], (args[3] if len(args) > 3 else None)
    os.environ.setdefault("CVSTAND_LOCK_PDF_JOBS", "1")
    if step == "gen":
        gen(work, spec)
    elif step == "raster":
        raster_pdfs(work, spec)
    elif step == "word":
        word(work, spec or "1/1")
    elif step == "quick":
        return quick(work)
    elif step == "report":
        return report(work, keys_of(spec))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
