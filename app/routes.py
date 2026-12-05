"""Routes.

Pages
  GET  /                     marketing landing
  GET  /templates            gallery, category tabs (All / Modern / ATS)
  GET  /builder              the editor (stepped form + live preview)

API
  GET  /api/resume           current resume JSON + selected template
  PUT  /api/resume           replace resume JSON (validated)
  POST /api/render           {data, template_key} -> {html fragment, doc}
  GET  /preview              full standalone HTML doc for an iframe
  POST /api/template         {template_key} -> persist selection
  GET  /export/pdf           download current resume as PDF
  GET  /export/docx          download current resume as DOCX
  POST /api/assist           {job, text, target_lang} -> SSE rewrite stream

Accounts (anonymous use needs none of these)
  GET/POST /account/sign-up  create an account
  GET/POST /account/sign-in  start a session
  POST     /account/sign-out end it
  POST /api/photo            upload + square-resize a photo -> its URL
  GET  /uploads/<name>       serve an uploaded photo

Every POST/PUT/PATCH/DELETE above must come from a CVStand page: one
before_request check in app/csrf.py, with a documented (empty) allow-list.
"""
from __future__ import annotations

import hashlib
import io
import json
import re

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.utils import secure_filename

from . import i18n as i18n_mod
from . import registry
from . import filenames
from .config import ROOT, SERVER_STORE, UPLOADS_DIR

ROOT_STATIC = ROOT / "app" / "static"
from . import auth
from . import db
from .assist import (
    JOBS,
    AssistBadRequest,
    AssistDisabled,
    AssistError,
    AssistNotEntitled,
    AssistUnavailable,
    configured as assist_configured,
    enabled as assist_enabled,
    has_ai_access,
)
from . import brand
from .limits import LIMITS, RenderBusy, client_key, rate_limited, render_slot
from . import cv_import
from .labels import all_levels, levels_for, ui_catalogue, ui_t
from .exporters import DocxExportError, PdfExportError, render_docx, render_pdf
from .rendering import UnknownTemplate, canvas_html, document_html
from . import letter as letter_mod
from . import ai_quota, importer
from .schema import (
    SUPPORTED_LANGS, ResumeValidationError, typography_migrations, typography_of, validate,
)
from .store import load_meta, load_resume, load_showcase, save_resume, seed_resume, set_template
from .typography.ui import builder_payload as typography_payload

bp = Blueprint("main", __name__)


def _store_disabled(message: str, *, allow: str | None = None):
    """Refuse a route that only makes sense when the server holds the résumé.

    NOT `abort(405, message)`. `MethodNotAllowed`'s first positional argument is
    `valid_methods`, not `description`, so `abort(405, "some text")` spreads the
    text one character at a time into the `Allow` header. With a non-ASCII
    character in it that produced a header the real server could not send at
    all: the connection was closed with no response, which reads as "the server
    crashed" rather than "that route is off here". The Flask test client
    tolerated it and the browser suite did not — found 2026-09-10.
    """
    status = 405 if allow else 403
    headers = {"Allow": allow} if allow else {}
    return jsonify({"ok": False, "error": message}), status, headers


def _attachment(resp, data: dict, part: str, ext: str):
    """The download carries the person's real name, in any script
    (app/filenames.py: an Arabic name is no longer "_.pdf")."""
    resp.headers["Content-Disposition"] = filenames.content_disposition(
        data.get("name"), part, ext)
    return resp


class _BadPart(ValueError):
    pass


def _export_part(data: dict) -> str:
    """Which document(s) to export: "cv" (default - every export before the
    cover letter existed), "letter" or "both". Asking for a letter the
    résumé does not have is the caller's mistake, not an empty page."""
    if request.method == "POST":
        part = (request.get_json(silent=True) or {}).get("part") or "cv"
    else:
        part = request.args.get("part") or "cv"
    if part not in letter_mod.PARTS:
        raise _BadPart(f"`part` must be one of {', '.join(letter_mod.PARTS)}.")
    if part != "cv" and not letter_mod.enabled(data):
        raise _BadPart("This résumé has no cover letter to export.")
    return part


def _resolve_key(explicit: str | None) -> str:
    key = explicit or load_meta()["template_key"]
    tpl = registry.get(key)
    if tpl is None or not tpl.ported:
        return registry.default_key()
    return key


# ---------------------------------------------------------------- pages

#: Error pages for page NAVIGATIONS, in the visitor's language (2026-10-08).
ERROR_PAGES = {
    404: ("Page not found", "That page does not exist. It may have moved, or the link is mistyped."),
    405: ("Page not found", "That page does not exist. It may have moved, or the link is mistyped."),
    500: ("Something went wrong", "The server could not finish this request. Please try again."),
}
#: Machine answers keep Flask's plain errors: the builder reads their TEXT.
_PLAIN_ERRORS = ("/api/", "/export/", "/static/", "/uploads/", "/sw.js", "/manifest.webmanifest")


def register_error_pages(app) -> None:
    """Flask's default 404 is a bare English page with no header - so a
    mistyped link threw an Arabic visitor out of their language and gave
    them no switcher to get back. Now it is a shell page like any other."""
    from werkzeug.exceptions import HTTPException

    def page(exc):
        code = exc.code if isinstance(exc, HTTPException) else 500
        if (request.method != "GET" or request.path.startswith(_PLAIN_ERRORS)
                or code not in ERROR_PAGES):
            return exc if isinstance(exc, HTTPException) else ("Internal Server Error", 500)
        title, message = ERROR_PAGES[code]
        return render_template("error.html", code=code, title=title, message=message), code

    for code in ERROR_PAGES:
        app.register_error_handler(code, page)


@bp.get("/lang/<code>")
def set_ui_language(code: str):
    """Switch the INTERFACE language and return where the user was.

    The resume's own language is untouched: this changes what the person
    reads, not what the document is written in (app/i18n.py).

    The redirect target comes from `next`, and is accepted only if it is a
    path on this app - an absolute or scheme-relative URL from a query string
    is an open redirect, which is worth refusing even in a local single-user
    tool because the habit is what carries into a deployed one."""
    target = request.args.get("next") or url_for("main.landing")
    if not target.startswith("/") or target.startswith("//"):
        target = url_for("main.landing")
    resp = redirect(target)
    i18n_mod.set_choice(resp, code)
    return resp


@bp.get("/")
def landing():
    featured = [t for t in registry.by_category() if t.ported][:6]
    return render_template(
        "landing.html",
        categories=registry.CATEGORIES,
        featured=featured,
        counts={**registry.counts(), "live": len(registry.ported_keys())},
    )


@bp.get("/pricing")
def pricing_page():
    """The passes. A 404 while PAYMENTS_LIVE is off, so nothing (not even a
    guessed URL) advertises a product that cannot be bought yet."""
    from . import pricing
    if not pricing.payments_live():
        abort(404)
    return render_template("pricing.html")


@bp.get("/templates")
def templates_gallery():
    cat = request.args.get("cat")
    if cat not in ("modern", "ats"):
        cat = None
    return render_template(
        "gallery.html",
        categories=registry.CATEGORIES,
        active_cat=cat,
        templates=registry.by_category(cat),
        meta=load_meta(),
    )


@bp.get("/builder")
def builder():
    resume = load_resume(i18n_mod.current_lang())
    # ONE LANGUAGE, chosen once, for the app AND the document.
    #
    # There used to be two: the interface followed the reader and the résumé
    # carried its own `lang`, set by a `Résumé language` control in Basics.
    # The independence was real - a bilingual applicant writing an English CV
    # from an Arabic interface - but in front of an actual user it was a
    # control that restated a choice they had already made in the header, and
    # it was removed on 2026-09-22 as useless.
    #
    # Removing it is only safe BECAUSE the document now follows the interface.
    # A control that is gone and a language that is stuck are different
    # things: someone who began an English CV and then switched the header
    # would otherwise have no way back, which is worse than the redundancy.
    #
    # What is lost, stated rather than discovered later: an Arabic interface
    # around an English résumé is no longer expressible. See
    # tests/test_document_language.py.
    doc_lang = i18n_mod.current_lang()
    # The builder generates its form in the browser, so its labels cannot go
    # through a Jinja call - the page ships the table instead. `levels` is the
    # document's vocabulary, which is now the same language as `strings`; it
    # stays a separate key because a level word is STORED in the document and
    # printed on the page, and the client has to remap the stored ones when
    # the language changes.
    return render_template(
        "builder.html",
        resume=resume,
        # Paper size: is #resume-data the untouched demo (a NEW CV, which
        # builder.js puts on A4 or the browser's Letter) or a CV someone saved
        # (no `paper` = Letter, the page they approved)? With SERVER_STORE on
        # it can be either; off, it is always the demo. app/paper.py.
        resume_is_new=(resume == seed_resume(i18n_mod.current_lang())),
        meta=load_meta(),
        template=registry.get(load_meta()["template_key"]),
        catalogue=[t.__dict__ for t in registry.by_category()],
        categories=registry.CATEGORIES,
        server_store=SERVER_STORE,
        i18n={
            "strings": ui_catalogue(i18n_mod.current_lang()),
            "levels": levels_for(doc_lang),
            # Both vocabularies, so the language control can re-offer the other
            # one - and translate the words already stored - without a reload.
            "levels_by_lang": all_levels(),
            "doc_lang": doc_lang,
            "doc_langs": list(SUPPORTED_LANGS),
        },
        # The Fonts section: the registry's lists for the DOCUMENT language.
        typography=typography_payload(doc_lang),
        # The cover letter: the demo letter a first tick fills in (the
        # DOCUMENT's language) and the schema's caps for the form's maxlength.
        letter={"demo": letter_mod.demo(doc_lang), "limits": letter_mod.limits()},
        # Import my CV: ready when the rule-based reader is switched on, or the
        # Claude one is (switch + key); "Coming soon" otherwise. Never the key.
        # `import_mode` picks the privacy line under the form.
        import_ready=_import_mode() is not None or (cv_import.ai_enabled() and
                                                    assist_configured()),
        import_mode=_import_mode() or "ai",
        import_max_mb=importer.MAX_FILE_BYTES // (1024 * 1024),
    )


# ---------------------------------------------------------------- resume CRUD

@bp.get("/api/resume")
def get_resume():
    return jsonify({"resume": load_resume(i18n_mod.current_lang()),
                    "meta": load_meta()})


@bp.put("/api/resume")
def put_resume():
    if not SERVER_STORE:
        return _store_disabled("This deployment keeps your résumé in your browser.")
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        abort(400, "Body must be a JSON object.")
    try:
        validate(data)
    except ResumeValidationError as exc:
        return jsonify({"ok": False, "errors": exc.errors}), 422
    # Typography off the registry's whitelist is RESET, not refused (spec §2):
    # the stored value becomes null (template default) and `resets` tells the
    # builder what changed. Only keys the client sent are rewritten, so a
    # résumé that never chose a font is stored exactly as it was sent.
    # A résumé saved before Name/Headings were split is migrated too (its old
    # headline size moves to the name); those keys are written even though
    # the client did not send them, or the stored file would never converge.
    migrations = typography_migrations(data)
    typography, resets = typography_of(data)
    for key in typography.keys() & (data.keys() | {m["key"] for m in migrations}):
        data[key] = typography[key]
    if resets:
        current_app.logger.info("typography reset on save: %s", resets)
    save_resume(data)
    return jsonify({"ok": True, "resets": resets, "migrations": migrations})


@bp.post("/api/template")
def post_template():
    if not SERVER_STORE:
        return _store_disabled("This deployment keeps your template choice in your browser.")
    body = request.get_json(silent=True) or {}
    key = body.get("template_key")
    tpl = registry.get(key)
    if tpl is None:
        abort(400, f"Unknown template {key!r}.")
    if not tpl.ported:
        abort(409, f"{tpl.label} is not available yet.")
    set_template(key)
    return jsonify({"ok": True, "template_key": key})


# ---------------------------------------------------------------- render / preview

@bp.post("/api/render")
@rate_limited("render")
def api_render():
    body = request.get_json(silent=True) or {}
    data = body.get("data")
    if not isinstance(data, dict):
        abort(400, "`data` must be a JSON object.")
    key = _resolve_key(body.get("template_key"))
    try:
        validate(data)
    except ResumeValidationError as exc:
        return jsonify({"ok": False, "errors": exc.errors}), 422
    # `doc: "letter"` asks for the COVER LETTER page in this template's
    # identity (app/letter.py) instead of the résumé. Absent = the résumé,
    # exactly as before the letter existed.
    as_letter = body.get("doc") == "letter"
    try:
        if as_letter:
            html = letter_mod.canvas_html(data, key)
            doc = letter_mod.document_html(data, key)
        else:
            html = canvas_html(data, key)
            doc = document_html(data, key)
    except UnknownTemplate as exc:
        abort(400, str(exc))
    # Typography the registry does not offer for this document's language was
    # rendered as template default; say which, so the builder can clear it and
    # tell the user. Carried HERE and not only on PUT /api/resume, because a
    # deployment never sends that PUT (the browser is the store), while every
    # preview comes through this route.
    # `migrations` carry a pre-split résumé onto the Name/Headings model; the
    # builder applies them silently to its stored copy (nothing visible moves).
    _, resets = typography_of(data)
    return jsonify({"ok": True, "html": html, "doc": doc, "template_key": key,
                    "resets": resets, "migrations": typography_migrations(data)})


@bp.get("/preview")
def preview():
    """One route, two jobs, told apart by `showcase`.

    WITHOUT it — the builder's live preview and the template drawer: renders
    the user's OWN résumé, because there you are choosing a layout for your
    own content and stock text would be a lie.

    WITH it — the landing hero and the gallery cards: renders the showcase
    sample for the READER's interface language. Those surfaces demonstrate
    what a layout looks like, so an Arabic visitor sees Arabic résumés and an
    English visitor sees English ones, whatever language the document in
    `data/resume.json` happens to be written in.

    Note the two languages stay independent (app/i18n.py): this reads the
    `ui_lang` cookie, never `resume["lang"]`, and it never writes anything.
    """
    key = _resolve_key(request.args.get("template_key"))
    if request.args.get("showcase"):
        data = load_showcase(i18n_mod.current_lang())
    else:
        data = load_resume(i18n_mod.current_lang())
    return Response(document_html(data, key), mimetype="text/html")


# ---------------------------------------------------------------- exports

class _ExportNeedsPost(Exception):
    """GET is off in this deployment — the résumé must come in the body."""


class _BadExportBody(ValueError):
    """The posted résumé is not renderable. Carries the schema's own errors."""

    def __init__(self, errors):
        self.errors = errors


def _export_subject():
    """The résumé to export, and the template to export it in.

    Two methods on purpose, and the difference is the whole deployment story:

    **POST** — the client sends the résumé in the body. This is what the
    builder uses, and it is the only shape that works for more than one person
    at a time: the document lives in the visitor's own browser and the server
    never stores it. No account needed to be safe, because there is nothing
    server-side to mix up between two visitors.

    **GET** — the server exports whatever is in `data/resume.json`. That file
    is a SINGLE global résumé, so on a public URL two visitors would export
    each other's document. It stays because the local single-user workflow and
    the browser suite are both built on it, and because `curl localhost/export/pdf`
    is genuinely useful on your own machine — but it must be off in a
    multi-visitor deployment. `CVSTAND_SERVER_STORE=0` is that switch.
    """
    if request.method == "POST":
        body = request.get_json(silent=True) or {}
        data = body.get("data")
        if not isinstance(data, dict):
            raise _BadExportBody([{"path": "data", "message": "must be a JSON object"}])
        try:
            validate(data)
        except ResumeValidationError as exc:
            raise _BadExportBody(exc.errors) from exc
        return data, _resolve_key(body.get("template_key"))

    if not SERVER_STORE:
        raise _ExportNeedsPost()
    return (load_resume(i18n_mod.current_lang()),
            _resolve_key(request.args.get("template_key")))


@bp.route("/export/pdf", methods=["GET", "POST"])
@rate_limited("pdf")
def export_pdf():
    try:
        data, key = _export_subject()
    except _ExportNeedsPost:
        return _store_disabled(
            "This deployment exports the résumé you send it — use POST.",
            allow="POST",
        )
    except _BadExportBody as exc:
        return jsonify({"ok": False, "errors": exc.errors}), 422
    try:
        part = _export_part(data)
    except _BadPart as exc:
        return jsonify({"ok": False, "errors": [str(exc)]}), 422
    try:
        # One Chromium per request (app/exporters/pdf.py). The slot is what
        # keeps a burst of exports from putting N of them on the box at once;
        # the rate limit above only governs how often ONE client may ask.
        with render_slot():
            pdf = render_pdf(data, key) if part == "cv" else render_pdf(data, key, part)
    except RenderBusy as exc:
        current_app.logger.warning("PDF export shed: %s", exc)
        return jsonify({"ok": False, "error": str(exc)}), 503, {"Retry-After": "30"}
    except PdfExportError as exc:
        current_app.logger.exception("PDF export failed")
        abort(500, str(exc))
    return _attachment(send_file(io.BytesIO(pdf), mimetype="application/pdf"), data, part, "pdf")


@bp.route("/export/docx", methods=["GET", "POST"])
@rate_limited("docx")
def export_docx():
    try:
        data, key = _export_subject()
    except _ExportNeedsPost:
        return _store_disabled(
            "This deployment exports the résumé you send it — use POST.",
            allow="POST",
        )
    except _BadExportBody as exc:
        return jsonify({"ok": False, "errors": exc.errors}), 422
    try:
        part = _export_part(data)
    except _BadPart as exc:
        return jsonify({"ok": False, "errors": [str(exc)]}), 422
    try:
        blob = render_docx(data, key) if part == "cv" else render_docx(data, key, part)
    except DocxExportError as exc:
        current_app.logger.warning("DOCX export unavailable: %s", exc)
        abort(501, str(exc))
    return _attachment(send_file(
        io.BytesIO(blob),
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ), data, part, "docx")


# ---------------------------------------------------------------- PWA

@bp.get("/manifest.webmanifest")
def manifest():
    """The install manifest, in the READER's interface language.

    Rendered rather than served as a static file because the shell is
    bilingual: `name`, `description`, `lang` and `dir` all differ between an
    Arabic and an English visitor, and a static manifest would name the
    installed app in whichever language happened to be written into the file.
    The `ui_lang` cookie decides, exactly as it does for every other shell
    string (app/i18n.py) — and never `resume["lang"]`, which is the document's
    own language and a different question.
    """
    lang = i18n_mod.current_lang()
    return jsonify({
        # The brand, NOT run through ui_t(): a brand does not change script
        # when the interface does, so the wrapper was always a no-op here.
        "name": brand.NAME,
        "short_name": brand.NAME,
        "description": ui_t(
            "Build a résumé in minutes — 49 designer layouts, PDF and Word.", lang),
        "lang": lang,
        "dir": "rtl" if lang == "ar" else "ltr",
        "start_url": "/builder",
        "scope": "/",
        "display": "standalone",
        "background_color": "#fbfbfd",
        "theme_color": "#4f46e5",
        "icons": [
            {"src": url_for("static", filename="icons/icon-192.png"),
             "sizes": "192x192", "type": "image/png"},
            {"src": url_for("static", filename="icons/icon-512.png"),
             "sizes": "512x512", "type": "image/png"},
            {"src": url_for("static", filename="icons/icon-maskable-512.png"),
             "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    })


def _static_fingerprint() -> str:
    """Twelve hex digits that change whenever any shipped static file does:
    its path, size and modification time, so no file is read (the fonts
    alone are tens of MB). A stat walk of a few hundred files per /sw.js
    request - which a browser makes once per navigation at most."""
    h = hashlib.sha256()
    for p in sorted(ROOT_STATIC.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            st = p.stat()
            h.update(f"{p.relative_to(ROOT_STATIC).as_posix()}|{st.st_size}|{st.st_mtime_ns}\n".encode())
    return h.hexdigest()[:12]


@bp.get("/sw.js")
def service_worker():
    """The worker, served from the ROOT so its scope is the whole app.

    A worker registered from /static/js/sw.js may only control /static/ — it
    would cache the stylesheet and never see a single page. The file lives
    under static/ for editing; this route is what gives it authority.
    """
    # THE VERSION IS STAMPED HERE, NOT BY HAND. sw.js said "bump VERSION
    # whenever app.css or builder.js changes", and from 2026-09-14 to
    # 2026-10-07 nobody did - so a browser that had ever opened the site kept
    # running the builder.js of 14 September (cache-first, and an unchanged
    # worker never re-installs). That old builder.js is one of the two causes
    # of Arabic résumés showing English text. The fingerprint of the shipped
    # static files makes every change a new worker, whose `activate` sweeps
    # the old caches.
    src = (ROOT_STATIC / "js" / "sw.js").read_text(encoding="utf-8")
    src = src.replace('const VERSION = "v2";', f'const VERSION = "v2-{_static_fingerprint()}";', 1)
    resp = current_app.response_class(src, mimetype="text/javascript")
    # Belt and braces: the scope is already / because the script is served
    # from /, but this makes the intent explicit and survives a move.
    resp.headers["Service-Worker-Allowed"] = "/"
    # A stale worker is a stale APP — it decides what every other response is
    # allowed to be. Never let an intermediary hold on to it.
    resp.headers["Cache-Control"] = "no-cache"
    return resp


# ---------------------------------------------------------------- photo upload

_ALLOWED_IMG = {"image/png", "image/jpeg", "image/webp"}

_NOT_AN_IMAGE = "That file is not a photo — use a PNG, JPEG or WebP."
_BROKEN_IMAGE = "That photo is damaged or incomplete — try another file."


def _reject_photo(msg: str, code: int = 415):
    """Answer a bad upload in JSON rather than Flask's HTML error page.

    The builder shows `error` verbatim. An HTML body would force it back to
    guessing the reason from the status code, which is how the wrong layer got
    named the last time this path failed.
    """
    return jsonify({"ok": False, "error": msg}), code


@bp.post("/api/photo")
@rate_limited("photo")
def upload_photo():
    file = request.files.get("photo")
    if file is None or not file.filename:
        return _reject_photo("No file was chosen.", 400)
    if file.mimetype not in _ALLOWED_IMG:
        return _reject_photo(_NOT_AN_IMAGE)
    try:
        from PIL import Image, UnidentifiedImageError
    except ImportError:  # pragma: no cover
        abort(500, "Pillow is not installed.")

    # THE MIMETYPE ABOVE IS THE BROWSER'S GUESS FROM THE FILE EXTENSION, NOT
    # FROM THE BYTES. Renaming notes.txt to notes.png makes the browser send
    # `image/png`, so that gate only catches a user who picked a file with an
    # honest extension. Two shapes get through it, both ordinary:
    #   * a non-image with an image extension -> UnidentifiedImageError here
    #   * a truncated photo (interrupted download, failing card) -> a valid
    #     header, so `open()` succeeds and it fails later, inside crop()
    # Both used to escape as an unhandled 500, which the builder reported as
    # "error 500" — blaming the server for the user's file. `load()` forces the
    # decode now, so the failure happens where it can still be explained.
    try:
        img = Image.open(file.stream)
        img.load()
    except UnidentifiedImageError:
        return _reject_photo(_NOT_AN_IMAGE)
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        current_app.logger.info("rejected photo %r: %s", file.filename, exc)
        return _reject_photo(_BROKEN_IMAGE)

    side = min(img.size)
    left = (img.width - side) // 2
    top = (img.height - side) // 2
    img = img.crop((left, top, left + side, top + side)).convert("RGB")
    img.thumbnail((512, 512), Image.LANCZOS)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=88)
    digest = hashlib.sha1(buf.getvalue()).hexdigest()[:16]
    name = f"{digest}.jpg"
    (UPLOADS_DIR / name).write_bytes(buf.getvalue())
    return jsonify({"ok": True, "url": url_for("main.photo", name=name)})


@bp.get("/uploads/<name>")
def photo(name: str):
    name = secure_filename(name)
    path = UPLOADS_DIR / name
    if not path.exists():
        abort(404)
    return send_file(path)


# ------------------------------------------------------------------- assistant

def _assist_error(message: str, code: int):
    """JSON, for the reason `_reject_photo` already gives.

    The builder shows what it is handed; an HTML error page forces the client
    back to guessing from the status code, and this project's whole history of
    silent failures is error messages that name the wrong layer.
    """
    return jsonify({"ok": False, "error": message}), code


@bp.post("/api/assist")
@rate_limited("assist")
def api_assist():
    """Stream one AI rewrite back as server-sent events.

    Nothing here writes to a résumé, by design: the assistant PROPOSES, the
    user accepts, and the accepted value goes through `validate()` on the
    ordinary path like anything else they typed. See `app/assist.py` for why
    that boundary is the whole defence.

    The first chunk is pulled BEFORE the response is constructed. Everything
    `adapt()` refuses — no entitlement, no key, empty or oversized text, an
    unsupported language — raises on the first `next()`, and a generator is
    lazy, so handing Flask the raw generator would send `200 text/event-stream`
    and only then discover the request was a 402. Pulling one chunk first means
    a refusal is still an HTTP status the client can branch on, and a failure
    mid-stream (the only kind left) is reported as an `error` frame inside a
    stream that has honestly already begun.
    """
    # Its own switch, checked first: a key on the server turns on Import my
    # CV, never this (app/assist.py ENABLED). Refused before anything else -
    # no client, no call, no bill.
    if not assist_enabled():
        return _assist_error("AI writing help is not switched on.", 404)
    body = request.get_json(silent=True) or {}
    job = body.get("job") or "adapt"
    if job not in JOBS:
        return _assist_error(f"`{job}` is not something the assistant does.", 400)
    if not assist_configured():
        return _assist_error(
            "AI writing help is not switched on for this server.", 503
        )

    context = body.get("context")
    try:
        stream = JOBS[job](
            body.get("text") or "",
            target_lang=body.get("target_lang") or "",
            context=context if isinstance(context, dict) else None,
        )
        first = next(stream)
    except AssistDisabled as exc:
        return _assist_error(str(exc), 404)
    except AssistNotEntitled as exc:
        return _assist_error(str(exc), 402)
    except AssistUnavailable as exc:
        return _assist_error(str(exc), 503)
    except AssistBadRequest as exc:
        return _assist_error(str(exc), 400)
    except AssistError as exc:
        return _assist_error(str(exc), 502)
    except StopIteration:
        return _assist_error("The assistant returned nothing.", 502)

    def frames():
        yield f"data: {json.dumps(first, ensure_ascii=False)}\n\n"
        try:
            for chunk in stream:
                yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
        except AssistError as exc:
            yield f"data: {json.dumps({'type': 'error', 'error': str(exc)}, ensure_ascii=False)}\n\n"
        except Exception:
            # The provider or the network failed mid-answer. Say which layer
            # broke rather than letting the client infer it from a truncated
            # stream, and do NOT echo the exception — it can carry the request.
            yield (
                'data: {"type": "error", "error": '
                '"The writing service stopped responding."}\n\n'
            )

    return Response(
        frames(),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


# ------------------------------------------------------------------- import my CV

def _import_error(message: str, code: int, reason: str):
    return jsonify({"ok": False, "error": message, "reason": reason}), code


def _import_mode() -> str | None:
    """"ai" | "rules" | None, and the error to give when None."""
    ai_on = cv_import.ai_enabled() and assist_configured()
    if ai_on and has_ai_access():
        return "ai"
    if cv_import.enabled():
        return "rules"
    return None


def _rules_read(name: str | None, blob: bytes | None, text: str | None, lang: str) -> dict:
    """Read + extract in ONE deadline (importer.read_with_deadline)."""
    if blob is not None:
        kind, text = importer.read_upload(name, blob)
    else:
        kind = "paste"
    out = cv_import.run_rules(text, lang, kind)
    out["_chars"], out["_kind"] = len(text), kind
    return out


@bp.post("/api/import")
@rate_limited("import")
def api_import():
    """Import my CV: a file (multipart `file`) or pasted text (JSON `text`)
    -> CVStand's résumé fields for the builder's REVIEW screen. Nothing here
    writes a résumé: the user chooses Replace / Add / Cancel in the browser,
    and what they keep goes through the ordinary validated path.

    TWO READERS (app/cv_import): the rule-based one (CVSTAND_CV_IMPORT) is
    free for everyone - no sign-in, no pass - and limited per client to
    LIMITS["import_free"] an hour; the Claude one (CVSTAND_CV_IMPORT_AI plus a
    key) keeps its pass, daily quota and monthly budget. Someone with a pass
    gets Claude when it is on; everyone else gets the rules.

    The upload never touches the disk: werkzeug spools a multipart file over
    500 KB to a temporary FILE by default, so this request's file stream is
    swapped for memory, read once, and dropped. Reading has a 10-second limit.
    Nothing is logged but sizes, counts and the outcome.
    """
    # Same-origin is checked for EVERY unsafe request before any view runs
    # (app/csrf.py); a refusal here arrives as 403 {"reason": "origin"}.
    mode = _import_mode()
    if mode is None:
        if cv_import.ai_enabled() and assist_configured():
            return _import_error("Import is part of the paid pass.", 402, "not_entitled")
        return _import_error("Import my CV is coming soon.", 503, "not_configured")
    if mode == "ai":
        try:
            ai_quota.check_budget()
        except ai_quota.BudgetReached:
            if not cv_import.enabled():
                return _import_error("The AI assistant is resting until next month.", 503,
                                     "budget")
            mode = "rules"
    if mode == "rules":
        wait = LIMITS["import_free"].check(client_key())
        if wait:
            return _import_error("You have imported several CVs this hour. Try again later.",
                                 429, "hour_limit")

    request.max_content_length = importer.MAX_FILE_BYTES + 256 * 1024
    request._get_file_stream = lambda *a, **k: io.BytesIO()   # never a temp file
    name = blob = raw_text = None
    try:
        if request.mimetype == "multipart/form-data":
            f = request.files.get("file")
            if f is None or not f.filename:
                return _import_error("No file was chosen.", 400, "empty")
            blob, name = f.read(importer.MAX_FILE_BYTES + 1), f.filename
            f.close()
        else:
            body = request.get_json(silent=True) or {}
            raw = body.get("text")
            raw_text = importer.check_text(raw if isinstance(raw, str) else "")
        if mode == "rules":
            out = importer.read_with_deadline(_rules_read, name, blob, raw_text,
                                              i18n_mod.current_lang())
        elif blob is not None:
            text = importer.read_with_deadline(importer.extract_text, name, blob)
        else:
            text = raw_text
    except RequestEntityTooLarge:
        return _import_error("The file is larger than 5 MB.", 413, "size")
    except importer.CVImportError as exc:
        current_app.logger.info("import: refused (%s), %d bytes", exc.code,
                                len(blob) if blob else 0)
        return _import_error(str(exc), exc.status, exc.code)
    finally:
        del blob

    if mode == "rules":
        current_app.logger.info(
            "import(rules): %s, %d chars -> %s, %d unplaced, %d dropped", out.pop("_kind"),
            out.pop("_chars"), out["lang"], len(out["could_not_place"]), out["dropped"])
        out.pop("stats", None)
        return jsonify({"ok": True, "mode": "rules", **out})

    try:
        left = ai_quota.reserve("import")
    except ai_quota.LimitReached:
        return _import_error(
            f"You have used today's {ai_quota.DAILY_LIMITS['import']} imports. More tomorrow.",
            429, "daily_limit")
    try:
        client = importer.client()
        fields, usage = importer.read_cv(text, client=client)
    except AssistUnavailable:
        ai_quota.refund("import")
        return _import_error("Import my CV is coming soon.", 503, "not_configured")
    except importer.ImportUnavailable as exc:
        billed = str(exc) in ("refusal", "malformed", "max_tokens")
        if not billed:
            ai_quota.refund("import")
        current_app.logger.warning("import: AI step failed (%s), %d chars", exc, len(text))
        msg = ("This CV could not be read. Please check it and try again." if billed else
               "The reader didn't answer. Nothing in your CV changed - try again in a minute.")
        return _import_error(msg, 502, "ai_failed")
    ai_quota.add_spend(importer.cost_usd(usage))
    clean, dropped = importer.verbatim_guard(fields, text)
    lang = clean.pop("lang")
    current_app.logger.info("import: %d chars -> %s, %d dropped, tokens in %s out %s",
                            len(text), lang, dropped, usage.get("input_tokens"),
                            usage.get("output_tokens"))
    return jsonify({"ok": True, "mode": "ai", "resume": clean, "lang": lang, "dropped": dropped,
                    "could_not_place": [], "left_today": left})


# ---------------------------------------------------------------- accounts

def _safe_next(raw: str | None) -> str:
    """A redirect target, accepted only if it is a path on this app.

    Same rule as `set_ui_language`, and worth repeating rather than trusting:
    an absolute or scheme-relative URL arriving in a form field or query string
    is an open redirect, and an open redirect on a SIGN-IN page is the classic
    credential-phishing setup — the user checks the domain, signs in for real,
    and is then bounced to a lookalike that asks again.
    """
    if not raw or not raw.startswith("/") or raw.startswith("//"):
        return url_for("main.builder")
    return raw


def _account_page(mode: str, *, error: str = "", email: str = "", status: int = 200):
    """Render the account form.

    `error` is an ENGLISH MSGID, not a translated string, and the template
    runs it through `t()`. The first cut called `ui_t()` here instead — whose
    signature is `ui_t(text, lang="en")` — so with no language argument every
    heading, button and error rendered in English on the Arabic page while the
    rest of it mirrored correctly. `test_labels.py` passed throughout, because
    the catalogue rows existed; nothing was reading them.
    """
    body = render_template(
        "account.html",
        mode=mode,
        error=error,
        email=email,
        next_url=_safe_next(request.values.get("next")),
        min_password=auth.MIN_PASSWORD_LENGTH,
    )
    return (body, status) if status != 200 else body


@bp.route("/account/sign-up", methods=["GET", "POST"])
@rate_limited("auth")
def sign_up_page():
    if auth.current_user() is not None:
        return redirect(_safe_next(request.values.get("next")))
    if request.method == "GET":
        return _account_page("signup")

    email = request.form.get("email", "")
    try:
        user_id = auth.create_user(email, request.form.get("password", ""))
    except auth.AuthError as exc:
        # 400, not 200: the request was not accepted, and a status that says
        # otherwise makes the failure invisible to anything but a human eye.
        return _account_page("signup", error=str(exc), email=email, status=400)

    auth.sign_in(db.query_one("SELECT * FROM users WHERE id = ?", (user_id,)))
    return redirect(_safe_next(request.form.get("next")))


@bp.route("/account/sign-in", methods=["GET", "POST"])
@rate_limited("auth")
def sign_in_page():
    if auth.current_user() is not None:
        return redirect(_safe_next(request.values.get("next")))
    if request.method == "GET":
        return _account_page("signin")

    email = request.form.get("email", "")
    row = auth.authenticate(email, request.form.get("password", ""))
    if row is None:
        # One message for "no such account" and for "wrong password". Telling
        # them apart hands an unauthenticated stranger a way to enumerate who
        # has an account here. `auth.authenticate` also equalises the TIMING,
        # since a fast "no such user" leaks the same thing more quietly.
        return _account_page(
            "signin", error="That email and password do not match.",
            email=email, status=401,
        )
    auth.sign_in(row)
    return redirect(_safe_next(request.form.get("next")))


@bp.post("/account/sign-out")
def sign_out_page():
    """POST only, and that is not pedantry.

    A GET that changes state is CSRF-able from any page with an <img> tag, and
    browsers and link-prefetchers fetch GET links speculatively — a sign-out
    link would log people out while they were still reading.
    """
    auth.sign_out()
    return redirect(url_for("main.landing"))


# ------------------------------------------------- your data (2026-12-05)
#
# What the server holds is listed in docs/PRIVACY_DATA_INVENTORY.md, and the
# privacy page is written from it. POST /account/delete is covered by the
# app-wide same-origin guard (app/csrf.py) like every other unsafe request.

#: A stored photo's name: 16 hex digits of the SHA-1 of its bytes, as
#: `upload_photo` writes it. Anything else in the form is ignored, so the
#: field can never name a file outside UPLOADS_DIR or one we did not write.
_PHOTO_URL = re.compile(r"^/uploads/([0-9a-f]{16}\.jpg)$")
_MAX_PHOTOS_PER_DELETE = 20


def _delete_named_photos(raw: str) -> int:
    """Remove the uploaded photos this browser's CVs point at.

    On the server a photo belongs to nobody: its name is a hash and anyone
    with the link can fetch it. Knowing the link is therefore the only claim
    there is, and the person deleting is the one whose browser holds it.
    """
    gone = 0
    for line in (raw or "").splitlines()[:_MAX_PHOTOS_PER_DELETE]:
        m = _PHOTO_URL.match(line.strip())
        if not m:
            continue
        path = (UPLOADS_DIR / m.group(1)).resolve()
        if path.parent != UPLOADS_DIR.resolve() or not path.is_file():
            continue
        path.unlink(missing_ok=True)
        gone += 1
    return gone


def _account_settings(mode: str, *, error: str = "", status: int = 200):
    body = render_template("account_settings.html", mode=mode, error=error)
    return (body, status) if status != 200 else body


@bp.get("/account")
@auth.login_required
def account_home():
    return _account_settings("home")


@bp.get("/account/data")
@rate_limited("account")
@auth.login_required
def account_data():
    """"Download my data": the account's rows as one JSON file."""
    user = auth.current_user()
    payload = json.dumps(auth.export_user(user["id"]), ensure_ascii=False, indent=2)
    resp = Response(payload, mimetype="application/json")
    resp.headers["Content-Disposition"] = 'attachment; filename="cvstand-my-data.json"'
    resp.headers["Cache-Control"] = "no-store"
    return resp


@bp.route("/account/delete", methods=["GET", "POST"])
@rate_limited("account")
@auth.login_required
def account_delete():
    if request.method == "GET":
        return _account_settings("delete")
    user = auth.current_user()
    typed = auth.normalise_email(request.form.get("confirm_email", ""))
    if typed != user["email"]:
        return _account_settings(
            "delete", status=400,
            error="Type the email address of this account to confirm.")
    photos = _delete_named_photos(request.form.get("photos", ""))
    auth.delete_user(user["id"])
    auth.sign_out()
    current_app.logger.info("account deleted (%d photo(s) removed)", photos)
    clear = "1" if request.form.get("clear_browser") else "0"
    return redirect(url_for("main.account_deleted", clear=clear))


@bp.get("/account/deleted")
def account_deleted():
    """After the delete. No sign-in: the account no longer exists."""
    return _account_settings("deleted")
