"""The photo a user UPLOADS: the same size, shape and place in the preview,
the PDF and Word, in the CV and the cover letter (feature/photos, 2026-11-27).

    UPLOAD -> PDF   until 2026-11-27 no PDF showed an uploaded photo: the PDF is
                    printed from set_content() (base URL about:blank), so
                    "/uploads/<hash>.jpg" loaded nothing and every photo
                    template printed its empty slot. exporters/photo.py
                    inlines the uploaded file; only /uploads/<name> inside
                    UPLOADS_DIR (or an inline data: image) may print.
    WORD            the uploaded picture is in every photo template's .docx,
                    CV and letter; modern-t14's photo lies UNDER the orange
                    panel as in the PDF (was beside it); modern-t15's green
                    column is a page shape, so the amber band runs behind the
                    circle (a cell fill cut it off); modern-t20's photo is a
                    fixed 160px everywhere (it shrank to nothing in Arabic).
    BROWSER         one real upload, printed through render_pdf and read back
                    from the page images (tools/photo_audit.py quick, in its
                    own process): the photo's box, shape and orientation match
                    the builder's preview, CV and letter, for all 16 templates.

The full matrix (EN/AR x Letter/A4 x cv/letter/both, PDF AND real Word) is
`tools/photo_audit.py stage WORK gen|raster|word I/N|report` (guide §17).
"""
from __future__ import annotations

import base64
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from lxml import etree

from app import config
from app.exporters import photo as P
from app.exporters.docx import render_docx
from tests import letter_samples as LS
from tools import photo_audit as PA
from tools.word_audit import PHOTO_KEYS

ROOT = Path(__file__).resolve().parent.parent
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
PIC = "{http://schemas.openxmlformats.org/drawingml/2006/picture}"
EMU_PT = 12700
PT_PX = {"letter": 0.72, "a4": 0.70033}


@pytest.fixture()
def client():
    from app import create_app
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


@pytest.fixture()
def uploaded(client):
    """A real upload: the four-quadrant JPEG through POST /api/photo."""
    r = client.post("/api/photo", data={"photo": (io.BytesIO(PA.quad_photo_bytes()), "me.jpg", "image/jpeg")},
                    content_type="multipart/form-data")
    body = r.get_json()
    assert r.status_code == 200 and body["ok"], body
    assert body["url"].startswith("/uploads/")
    return body["url"]


def _data(lang="en", paper="letter", photo=""):
    d = dict(LS.with_letter(lang))
    d.pop("paper", None)
    if paper == "a4":
        d["paper"] = "a4"
    d["photo_url"] = photo
    return d


# ------------------------------------------------------------ upload -> PDF

def test_an_uploaded_photo_prints_inline(uploaded):
    src = P.printable_photo(uploaded)
    assert src.startswith("data:image/jpeg;base64,")
    stored = config.UPLOADS_DIR / uploaded.rsplit("/", 1)[1]
    assert base64.b64decode(src.split(",", 1)[1]) == stored.read_bytes()


@pytest.mark.parametrize("url", [
    "http://example.com/me.jpg", "https://example.com/me.jpg", "file:///C:/Windows/win.ini",
    "/uploads/../app/config.py", "/uploads/..%2Fconfig.py", "/uploads/sub/me.jpg", "/uploads/",
    "/static/img/logo.png", "javascript:alert(1)", "uploads/me.jpg", "/uploads/does_not_exist.jpg",
])
def test_nothing_but_an_upload_may_print(url):
    """The printer must never fetch a remote URL or read a file the user did
    not upload: anything else prints no photo."""
    assert P.photo_file(url) is None
    assert P.printable_photo(url) == ""


def test_a_file_in_uploads_that_is_not_an_image_does_not_print():
    (config.UPLOADS_DIR).mkdir(parents=True, exist_ok=True)
    (config.UPLOADS_DIR / "notes.jpg").write_bytes(b"just text")
    assert P.photo_file("/uploads/notes.jpg") is not None
    assert P.printable_photo("/uploads/notes.jpg") == ""


def test_an_inline_photo_and_no_photo_are_left_exactly_as_they_are():
    """The download lock's and the audit's photos are data: URIs: unchanged,
    so their fingerprints do not move; no photo = the very same dict."""
    data_url = "data:image/png;base64,iVBORw0KGgo="
    d = _data(photo=data_url)
    assert P.inline_photo(d) is d
    d = _data(photo="")
    assert P.inline_photo(d) is d


def test_inline_photo_does_not_change_the_callers_resume(uploaded):
    d = _data(photo=uploaded)
    out = P.inline_photo(d)
    assert d["photo_url"] == uploaded
    assert out["photo_url"].startswith("data:image/jpeg;base64,")


@pytest.mark.parametrize("part", ["cv", "letter", "both"])
def test_render_pdf_prints_the_uploaded_photo_in_every_part(uploaded, part, monkeypatch):
    """The wiring, without a browser: the documents handed to the printer
    carry the photo inline (CV and letter), never the /uploads/ path."""
    from app.exporters import pdf

    seen = []

    def fake_print(docs, faces, paper):
        for html, _printed in docs:
            seen.append(html(None) if callable(html) else html)
        return [b"%PDF-1.4 fake"] * sum(1 for _h, printed in docs if printed)

    monkeypatch.setattr(pdf, "_print", fake_print)
    monkeypatch.setattr(pdf, "_join", lambda blobs: blobs[0])
    pdf.render_pdf(_data(photo=uploaded), "modern-t7", part)
    assert seen
    for html in seen:
        assert uploaded not in html
        assert 'src="data:image/jpeg;base64,' in html


# ------------------------------------------------------------ Word

def _doc(blob):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        return etree.fromstring(z.read("word/document.xml")), [n for n in z.namelist()
                                                              if n.startswith("word/media/")]


def _pics(doc):
    return list(doc.iter(f"{PIC}pic"))


@pytest.mark.parametrize("key", PHOTO_KEYS)
def test_the_uploaded_photo_is_in_the_word_cv_and_letter(key, uploaded):
    doc, media = _doc(render_docx(_data(photo=uploaded), key, "both"))
    assert media, key
    assert len(_pics(doc)) >= 2, f"{key}: the photo in the CV AND the letter"


def _photo_box(doc):
    pic = _pics(doc)[0]
    box = next(a for a in pic.iterancestors() if a.tag in (f"{WP}inline", f"{WP}anchor"))
    return box


@pytest.mark.parametrize("lang", ["en", "ar"])
@pytest.mark.parametrize("paper", ["letter", "a4"])
@pytest.mark.parametrize("part", ["cv", "letter"])
def test_t14_word_photo_lies_under_the_panel_where_the_pdf_has_it(lang, paper, part, uploaded):
    doc, _ = _doc(render_docx(_data(lang, paper, uploaded), "modern-t14", part))
    box = _photo_box(doc)
    assert box.tag == f"{WP}anchor" and box.get("behindDoc") == "1"
    k = PT_PX[paper] * EMU_PT
    x = 420 if lang == "en" else 850 - 420 - 336
    assert box.find(f"{WP}positionH").get("relativeFrom") == "page"
    assert abs(int(box.find(f"{WP}positionH/{WP}posOffset").text) / k - x) < 1
    assert abs(int(box.find(f"{WP}positionV/{WP}posOffset").text) / k - 35) < 1
    ext = box.find(f"{WP}extent")
    assert abs(int(ext.get("cx")) / k - 336) < 1 and abs(int(ext.get("cy")) / k - 290) < 1
    # NOT inside a table cell: Word places a cell's anchor from the cell
    assert not any(a.tag == f"{W}tc" for a in box.iterancestors())


@pytest.mark.parametrize("lang", ["en", "ar"])
@pytest.mark.parametrize("paper", ["letter", "a4"])
@pytest.mark.parametrize("part", ["cv", "letter"])
def test_t20_photo_is_a_fixed_160px_in_word(lang, paper, part, uploaded):
    doc, _ = _doc(render_docx(_data(lang, paper, uploaded), "modern-t20", part))
    ext = _photo_box(doc).find(f"{WP}extent")
    k = PT_PX[paper] * EMU_PT
    assert abs(int(ext.get("cy")) / k - 160) < 1
    assert abs(int(ext.get("cx")) / k - 262) < 1


@pytest.mark.parametrize("lang", ["en", "ar"])
def test_t15_green_column_is_not_a_cell_fill_over_the_band(lang, uploaded):
    """A cell fill is drawn over every shape behind the text: the green
    column as the side cell's fill cut the amber band off at the column."""
    doc, _ = _doc(render_docx(_data(lang, "letter", uploaded), "modern-t15", "cv"))
    fills = {s.get(f"{W}fill") for s in doc.iter(f"{W}shd")}
    assert "1A3F22" not in fills


# ------------------------------------------------------------ t20 HTML

@pytest.mark.parametrize("lang", ["en", "ar"])
@pytest.mark.parametrize("paper", ["letter", "a4"])
def test_t20_photo_is_a_fixed_160px_in_the_cv_and_the_letter(lang, paper, uploaded):
    from app import letter as L
    from app.rendering import document_html
    d = _data(lang, paper, uploaded)
    for html in (document_html(d, "modern-t20"), L.document_html(d, "modern-t20")):
        assert "height:160px; flex-shrink:0;" in html
        assert "cv-photo" not in html            # nothing shrinks: no column kept in place


# ------------------------------------------------------------ the browser

def test_every_photo_template_prints_the_uploaded_photo_like_its_preview(tmp_path):
    """tools/photo_audit.py quick, in its own process (render_pdf runs its
    own Playwright): all 16 templates EN Letter, t14/t15/t20 AR A4, CV and
    letter pages of the "both" PDF vs the builder's preview (~2.5 min)."""
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "photo_audit.py"), "stage", str(tmp_path), "quick"],
                       capture_output=True, text=True, cwd=ROOT, timeout=900)
    assert r.returncode == 0, r.stderr[-3000:]
    rows = json.loads(r.stdout.strip().splitlines()[-1])
    assert len(rows) == 2 * (len(PHOTO_KEYS) + 3)
    bad = [x for x in rows if not x["ok"]]
    assert not bad, json.dumps(bad, indent=1)[:3000]
