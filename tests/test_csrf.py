"""Full-app CSRF guard (app/csrf.py, 2026-12-03).

Every POST/PUT/PATCH/DELETE must come from a CVStand page. These tests pin:
the decision rule (header matrix), that EVERY unsafe route is behind it, that
a refusal happens BEFORE the view (no account made, no session started), the
EN + AR refusal in both shapes (JSON / page), and the allow-list (empty).
"""
from __future__ import annotations

import pytest
from flask import Flask

from app import create_app, csrf, db, registry

SAME = {"Sec-Fetch-Site": "same-origin", "Origin": "http://localhost"}
CROSS = {"Sec-Fetch-Site": "cross-site", "Origin": "https://evil.example"}

#: Every unsafe route today. A new one is guarded automatically; it is pinned
#: here so whoever adds it also decides, on purpose, that it needs no
#: allow-list entry (a payment webhook WOULD - see app/csrf.py).
UNSAFE_ROUTES = {
    ("/account/delete", "POST"),  # feature/legal 2026-12-05: same-origin only
    ("/account/sign-in", "POST"), ("/account/sign-out", "POST"), ("/account/sign-up", "POST"),
    ("/api/assist", "POST"), ("/api/import", "POST"), ("/api/photo", "POST"),
    ("/api/render", "POST"), ("/api/resume", "PUT"), ("/api/template", "POST"),
    ("/export/docx", "POST"), ("/export/pdf", "POST"),
}


@pytest.fixture
def app():
    app = create_app()
    app.config.update(TESTING=True)
    return app


@pytest.fixture
def client(app):
    with app.test_client() as c:
        yield c


def _template(client, headers):
    return client.post("/api/template", json={"template_key": registry.default_key()},
                       headers=headers)


# ------------------------------------------------------------ the decision rule

@pytest.mark.parametrize("headers,ok", [
    ({}, True),                                                      # curl / no browser
    ({"Origin": "http://localhost"}, True),
    ({"Origin": "https://localhost"}, True),                         # proxy: scheme differs
    ({"Origin": "http://localhost:8000"}, False),                    # port is part of the host
    ({"Origin": "https://evil.example"}, False),
    ({"Origin": "https://localhost.evil.example"}, False),
    ({"Origin": "null"}, False),                                     # sandboxed iframe, data:, file:
    ({"Referer": "https://evil.example/page"}, False),
    ({"Referer": "http://localhost/builder"}, True),
    ({"Origin": "https://evil.example", "Referer": "http://localhost/builder"}, False),
    ({"Sec-Fetch-Site": "cross-site"}, False),
    ({"Sec-Fetch-Site": "same-site", "Origin": "http://cv.localhost"}, False),
    ({"Sec-Fetch-Site": "none", "Origin": "https://evil.example"}, False),
    ({"Sec-Fetch-Site": "none"}, True),
    ({"Sec-Fetch-Site": "same-origin", "Origin": "http://localhost"}, True),
    # The browser's own verdict wins over a Host the proxy rewrote.
    ({"Sec-Fetch-Site": "same-origin", "Origin": "https://cvstand.com"}, True),
])
def test_decision_rule(client, headers, ok):
    r = _template(client, headers)
    if ok:
        assert r.status_code == 200, r.get_data(as_text=True)
    else:
        assert r.status_code == 403 and r.get_json()["reason"] == "origin"


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_methods_no_route_uses_yet_are_still_checked(client, method):
    assert client.open("/api/resume", method=method, headers=CROSS).status_code == 403
    assert client.open("/api/resume", method=method, headers=SAME).status_code == 405


def test_safe_methods_are_never_refused(client):
    for path in ("/", "/builder", "/api/resume", "/templates"):
        assert client.get(path, headers=CROSS).status_code == 200, path


# ------------------------------------------------------------ coverage

def test_the_unsafe_route_inventory_is_pinned(app):
    found = {(r.rule, m) for r in app.url_map.iter_rules()
             for m in r.methods & csrf.UNSAFE_METHODS}
    assert found == UNSAFE_ROUTES


@pytest.mark.parametrize("path,method", sorted(UNSAFE_ROUTES))
def test_every_unsafe_route_refuses_a_cross_site_request(client, path, method):
    r = client.open(path, method=method, headers=CROSS, json={})
    assert r.status_code == 403, path


@pytest.mark.parametrize("path,method", sorted(UNSAFE_ROUTES))
def test_every_unsafe_route_lets_its_own_page_through(client, path, method):
    r = client.open(path, method=method, headers=SAME, json={})
    assert r.status_code != 403 or (r.is_json and r.get_json().get("reason") != "origin"), path


def test_a_refused_sign_up_makes_no_account(client, app):
    r = client.post("/account/sign-up", headers=CROSS,
                    data={"email": "wren@example.com", "password": "correct-horse-battery"})
    assert r.status_code == 403
    with app.app_context():
        assert db.query_one("SELECT * FROM users") is None


def test_login_csrf_starts_no_session(client):
    """Forged sign-in into the ATTACKER's account (so the victim's CV lands
    there) is the classic login-CSRF; it must not set a session cookie."""
    client.post("/account/sign-up", headers=SAME,
                data={"email": "wren@example.com", "password": "correct-horse-battery"})
    client.post("/account/sign-out", headers=SAME)
    r = client.post("/account/sign-in", headers=CROSS,
                    data={"email": "wren@example.com", "password": "correct-horse-battery"})
    assert r.status_code == 403
    assert "session=" not in (r.headers.get("Set-Cookie") or "")


def test_a_cross_site_sign_out_leaves_the_session(client):
    client.post("/account/sign-up", headers=SAME,
                data={"email": "wren@example.com", "password": "correct-horse-battery"})
    assert client.post("/account/sign-out", headers=CROSS).status_code == 403
    with client.session_transaction() as s:
        assert s.get("uid")


# ------------------------------------------------------------ the refusal, EN + AR

EN = {**CROSS, "Accept-Language": "en-GB,en;q=0.9"}   # no signal = Arabic (app/i18n.py)


def test_api_refusal_is_json_in_english(client):
    r = _template(client, EN)
    j = r.get_json()
    assert j["ok"] is False and j["reason"] == "origin"
    assert j["error"] == csrf.REFUSED_MESSAGE


def test_api_refusal_is_json_in_arabic(client):
    client.set_cookie("ui_lang", "ar")
    j = _template(client, CROSS).get_json()
    assert j["error"].startswith("لم يصدر هذا الطلب من CVStand")


def test_form_refusal_is_a_page_in_the_visitors_language(client):
    r = client.post("/account/sign-in", headers=EN, data={"email": "a@b.co"})
    assert r.status_code == 403 and r.mimetype == "text/html"
    body = r.get_data(as_text=True)
    assert "Request refused" in body and "Reload the page" in body
    client.set_cookie("ui_lang", "ar")
    body = client.post("/account/sign-in", headers=CROSS).get_data(as_text=True)
    assert "تم رفض الطلب" in body and 'dir="rtl"' in body


# ------------------------------------------------------------ the allow-list

def test_the_allow_list_is_empty_today(app):
    """A payment webhook will be the first entry, and it must verify the
    provider's signature itself. Changing this set is a reviewed decision."""
    assert csrf.allow_list(app) == {}


def test_allow_cross_site_needs_a_reason():
    with pytest.raises(ValueError):
        csrf.allow_cross_site("  ")


def test_an_allow_listed_view_accepts_a_cross_site_post():
    app = Flask(__name__)
    csrf.register(app)

    @app.post("/hook")
    @csrf.allow_cross_site("test webhook: verifies its signature")
    def hook():
        return "ok"

    @app.post("/api/other")
    def other():
        return "ok"

    c = app.test_client()
    assert c.post("/hook", headers=CROSS).status_code == 200
    assert c.post("/api/other", headers=CROSS).status_code == 403
    assert csrf.allow_list(app) == {"hook": "test webhook: verifies its signature"}
