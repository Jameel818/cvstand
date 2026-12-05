"""The legal pages: Privacy, Terms, Refunds, Cookies, Contact (2026-12-05).

NOT LEGAL ADVICE. Drafted from the facts in docs/PRIVACY_DATA_INVENTORY.md and
app/pricing.py, to be reviewed by a lawyer in Jordan before launch.

ONE FILE PER PAGE PER LANGUAGE (templates/legal/<page>_<lang>.html). A legal
text is a whole document, translated as one, not a set of UI labels: running
every paragraph through the t() catalogue would split sentences a lawyer has
to read whole. The page frame (titles, the page list) does go through t().
The label gate scans templates/*.html only, so the English bodies here are
by design; tests/test_legal.py checks every page has both languages instead.

OWNER FACTS. Only the owner knows the business name, the governing law, and
so on. Each is a key in OWNER below; while its value is None the pages show
a visible "[OWNER: ...]" marker, and the pages stay noindex and out of the
sitemap (app/seo.py) until every marker is gone. Filling a value in here
fills it on every page in both languages. Never invent one.

PRICES come from app/pricing.py through the template context (plans,
plan_price), never written here: tests/test_pricing.py greps for them.
While PAYMENTS_LIVE is off there is no pass wording on any page, so the
refund page is a 404 and the payment sections are not rendered.
"""
from __future__ import annotations

from flask import Blueprint, abort, render_template
from markupsafe import Markup, escape

from . import pricing

#: Facts only the owner can supply. None = not supplied yet.
OWNER: dict[str, str | None] = {
    "legal_name": None,
    "country_city": None,
    "governing_law": None,
    "hosting_region": None,
    "log_retention": None,
    "refund_rule": None,      # set to "confirmed" once the owner approves the rule
}

#: What each marker says while its value is missing.
_PROMPT = {
    "legal_name": "OWNER: legal name / business name",
    "country_city": "OWNER: country/city — Jordan",
    "governing_law": "OWNER: governing law",
    "hosting_region": "OWNER: Railway hosting region",
    "log_retention": "OWNER: how long Railway keeps logs",
    "refund_rule": "OWNER TO CONFIRM: refund rule",
}

LAST_UPDATED = "2026-12-05"

#: (endpoint, path, title msgid, needs PAYMENTS_LIVE)
PAGES: tuple[tuple[str, str, str, bool], ...] = (
    ("privacy", "/privacy", "Privacy Policy", False),
    ("terms", "/terms", "Terms of Use", False),
    ("refunds", "/refunds", "Refund Policy", True),
    ("cookies", "/cookies", "Cookie notice", False),
    ("contact", "/contact", "Contact", False),
)


def owner(key: str) -> Markup:
    """The owner's fact, or a visible marker that it is missing."""
    value = OWNER[key]
    if value:
        return escape(value)
    return Markup('<mark class="owner-todo" dir="ltr">[%s]</mark>') % _PROMPT[key]


def missing() -> list[str]:
    """The owner facts still missing; empty means the pages are complete."""
    return [k for k, v in OWNER.items() if not v]


def complete() -> bool:
    return not missing()


def visible_pages() -> list[tuple[str, str, str, bool]]:
    live = pricing.payments_live()
    return [p for p in PAGES if live or not p[3]]


def sitemap_pages() -> tuple:
    """Listed once nothing is left for the owner to fill in."""
    if not complete():
        return ()
    return tuple((path, {}) for _ep, path, _t, _live in visible_pages())


bp = Blueprint("legal", __name__)


def _view(name: str, title: str, needs_live: bool):
    def view():
        if needs_live and not pricing.payments_live():
            abort(404)
        return render_template("legal.html", page=name, page_title=title)
    view.__name__ = name
    return view


for _ep, _path, _title, _live in PAGES:
    bp.add_url_rule(_path, endpoint=_ep, view_func=_view(_ep, _title, _live))


def register(app) -> None:
    app.register_blueprint(bp)

    @app.context_processor
    def _legal():
        return {
            "owner": owner,
            "legal_pages": visible_pages,
            "legal_complete": complete,
            "legal_updated": LAST_UPDATED,
        }
