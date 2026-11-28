"""The résumé photo as the exporters read it: ONE rule for where a photo may
come from, shared by the PDF and Word paths.

`photo_url` is what POST /api/photo hands the builder: "/uploads/<hash>.jpg".
The preview loads it from the app's own origin. The PDF cannot: it is printed
from `page.set_content()`, whose base URL is about:blank, so a relative
/uploads/ URL resolves to nothing and Chromium prints the template's empty
slot (KNOWN_TEMPLATE_ISSUES #9, every photo template, until 2026-11-27).
`inline_photo` hands the printer the photo's bytes as a data: URI instead -
the same way `for_pdf` inlines the fonts.

What may print:
  * /uploads/<name>  - a file in UPLOADS_DIR (the name passed through
    secure_filename, the path resolved and kept inside UPLOADS_DIR);
  * data:image/...   - already inline (the lock's and the audit's test photo):
    left exactly as it is, so their fingerprints do not move.
Anything else (http:, file:, a path that escapes, a missing file) prints no
photo: the printer must never fetch a remote URL or read a local file the
user did not upload.
"""
from __future__ import annotations

import base64
from pathlib import Path

from werkzeug.utils import secure_filename

from .. import config

_PREFIX = "/uploads/"
_MIME = {b"\xff\xd8\xff": "image/jpeg", b"\x89PNG\r\n\x1a\n": "image/png"}


def photo_file(photo_url: str, root: Path | None = None) -> Path | None:
    """The uploaded file behind `photo_url`, or None. `root`: the uploads
    dir (default config.UPLOADS_DIR; the Word exporter passes its own, which
    its tests point at a temp dir)."""
    if not photo_url or not isinstance(photo_url, str):
        return None
    url = photo_url.split("?", 1)[0].split("#", 1)[0]
    if not url.startswith(_PREFIX):
        return None
    raw = url[len(_PREFIX):]
    name = secure_filename(raw)
    if not name or name != raw:
        return None
    root = Path(root or config.UPLOADS_DIR).resolve()
    path = (root / name).resolve()
    if path.parent != root or not path.is_file():
        return None
    return path


def _mime(blob: bytes) -> str | None:
    for magic, mime in _MIME.items():
        if blob.startswith(magic):
            return mime
    if blob[:4] == b"RIFF" and blob[8:12] == b"WEBP":
        return "image/webp"
    return None


def printable_photo(photo_url: str) -> str:
    """`photo_url` as the PDF printer can load it, or "" for no photo."""
    if not photo_url:
        return ""
    if photo_url.startswith("data:image/"):
        return photo_url
    path = photo_file(photo_url)
    if path is None:
        return ""
    blob = path.read_bytes()
    mime = _mime(blob)
    if mime is None:
        return ""
    return f"data:{mime};base64," + base64.b64encode(blob).decode("ascii")


def inline_photo(data: dict) -> dict:
    """`data` with its photo inlined for the PDF (a copy; `data` unchanged).
    Returned as is when there is nothing to change, so a résumé without a
    photo, or with an inline one, prints byte-for-byte what it always did."""
    url = data.get("photo_url") or ""
    new = printable_photo(url)
    if new == url:
        return data
    out = dict(data)
    out["photo_url"] = new
    return out
