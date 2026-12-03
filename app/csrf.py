"""Cross-site request forgery guard, for the WHOLE app (2026-12-03).

ONE rule, applied before every view: a request with an unsafe method
(POST, PUT, PATCH, DELETE) must come from a CVStand page. Before this, only
/api/import checked (2026-11-29); everything else leaned on
`SESSION_COOKIE_SAMESITE = "Lax"` alone.

How "came from a CVStand page" is decided (`same_origin_request`):

  Sec-Fetch-Site   set by the BROWSER (a page cannot forge it). "same-origin"
                   is the browser's own verdict and is accepted outright, so
                   modern browsers do not depend on the Host header at all.
                   "cross-site" / "same-site" are refused. "none" (typed URL,
                   bookmark) falls through to the Origin check.
  Origin           sent by every current browser on every POST. Its host must
                   equal this request's Host; "null" (sandboxed iframe, data:
                   URL, file://) is refused. The scheme is NOT compared: behind
                   Railway's proxy the app can see http while the browser says
                   https.
  Referer          the fallback for an old browser that sent no Origin.
  none of them     not a browser acting for a signed-in person (curl, the test
                   client, a monitoring probe). It carries no visitor's cookie,
                   so there is nothing to forge: allowed.

Why no CSRF TOKENS on the forms: see docs/CSRF.md. In short, every browser
that could carry a CVStand session cookie into a forged request also sends
Origin or Sec-Fetch-Site on it, and the session cookie is SameSite=Lax on top;
a token would close no gap those two leave open.

ALLOW-LIST — routes that must accept cross-site unsafe requests. EMPTY today.
A view joins it only through `@allow_cross_site("reason")`, and only if it
proves who sent the request some OTHER way: a payment-provider webhook must
verify the provider's signature (HMAC over the raw body, with a timestamp
window) before doing anything, because without this guard nothing else stops
a forged call. `tests/test_csrf.py` pins the list, so adding to it is a
deliberate, reviewed change.
"""
from __future__ import annotations

from urllib.parse import urlsplit

from flask import Flask, current_app, jsonify, render_template, request

UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})

#: The refusal, as an English msgid (app/labels.py carries the Arabic).
REFUSED_TITLE = "Request refused"
REFUSED_MESSAGE = "This request did not come from CVStand. Reload the page and try again."

#: Answered as JSON - the builder reads `error` / `reason` from these.
_JSON_PREFIXES = ("/api/", "/export/")

_EXEMPT_ATTR = "_csrf_cross_site_reason"


def allow_cross_site(reason: str):
    """Put a view on the allow-list. `reason` must say how the view verifies
    its caller instead (e.g. "Stripe webhook: verifies Stripe-Signature")."""
    if not reason or not reason.strip():
        raise ValueError("allow_cross_site needs a reason naming the view's own verification.")

    def mark(view):
        setattr(view, _EXEMPT_ATTR, reason)
        return view

    return mark


def allow_list(app: Flask) -> dict[str, str]:
    """endpoint -> reason, for every view on the allow-list."""
    return {
        endpoint: getattr(view, _EXEMPT_ATTR)
        for endpoint, view in app.view_functions.items()
        if getattr(view, _EXEMPT_ATTR, None)
    }


def same_origin_request() -> bool:
    """Did this request come from a CVStand page? (rules in the module doc)"""
    site = request.headers.get("Sec-Fetch-Site")
    if site == "same-origin":
        return True
    if site and site != "none":
        return False
    host = (request.host or "").lower()
    origin = request.headers.get("Origin")
    if origin is not None:
        return origin != "null" and urlsplit(origin).netloc.lower() == host
    ref = request.headers.get("Referer")
    if ref:
        return urlsplit(ref).netloc.lower() == host
    return True


def _exempt() -> bool:
    view = current_app.view_functions.get(request.endpoint or "")
    return bool(view is not None and getattr(view, _EXEMPT_ATTR, None))


def refusal():
    """403, in the visitor's interface language: JSON for the builder's
    fetches, a shell page (header, language switcher) for a form post."""
    from . import i18n
    from .labels import ui_t

    lang = i18n.current_lang()
    if request.path.startswith(_JSON_PREFIXES) or request.is_json:
        message = str(ui_t(REFUSED_MESSAGE, lang))
        return jsonify({"ok": False, "error": message, "reason": "origin"}), 403
    return render_template("error.html", code=403, title=REFUSED_TITLE,
                           message=REFUSED_MESSAGE), 403


def register(app: Flask) -> None:
    @app.before_request
    def _csrf_guard():
        if request.method not in UNSAFE_METHODS or _exempt():
            return None
        if same_origin_request():
            return None
        # Hosts only - never the body, cookies or the path's query string.
        current_app.logger.warning(
            "csrf: refused %s %s (Sec-Fetch-Site=%r, Origin host=%r, Referer host=%r, Host=%r)",
            request.method, request.path, request.headers.get("Sec-Fetch-Site"),
            urlsplit(request.headers.get("Origin") or "").netloc or request.headers.get("Origin"),
            urlsplit(request.headers.get("Referer") or "").netloc, request.host)
        return refusal()
