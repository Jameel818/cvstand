"""Legal pages + "Download my data" + "Delete my account" (feature/legal, 2026-12-05).

The facts behind the pages are docs/PRIVACY_DATA_INVENTORY.md. What is pinned:

* Delete removes the account row, its `user:<id>` AI counts, the photos the
  browser names (and nothing outside UPLOADS_DIR), and signs out. A wrong
  confirmation deletes nothing. Cross-site POSTs are refused (app/csrf.py).
* "Download my data" never contains the password hash.
* Every legal page exists in both languages, the Arabic body has no English
  prose, the English body no Arabic, and the owner-only facts show as visible
  markers that keep the pages noindex and out of the sitemap.
* Payments off: no refund page and no pass wording (app/pricing.py rule).
"""
import re

import pytest

from app import auth, create_app, db, legal, pricing
from app.config import UPLOADS_DIR
from app.limits import LIMITS

GOOD = "correct-horse-battery"
EMAIL = "wren@example.com"
EN = {"Accept-Language": "en"}


@pytest.fixture
def app():
    app = create_app()
    app.config.update(TESTING=True)
    return app


@pytest.fixture
def client(app):
    with app.test_client() as c:
        yield c


def _signed_up(client, email=EMAIL):
    r = client.post("/account/sign-up", data={"email": email, "password": GOOD})
    assert r.status_code == 302
    with client.application.app_context():
        return db.query_one("SELECT id FROM users WHERE email = ?", (email.lower(),))["id"]


def _photo(name: str) -> str:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    (UPLOADS_DIR / name).write_bytes(b"\xff\xd8\xff jpeg-ish")
    return f"/uploads/{name}"


# ------------------------------------------------------------- delete account

def test_the_account_pages_need_sign_in(client):
    for path in ("/account", "/account/delete", "/account/data"):
        r = client.get(path)
        assert r.status_code == 302 and "/account/sign-in" in r.headers["Location"], path
    r = client.post("/account/delete", data={"confirm_email": EMAIL})
    assert r.status_code == 302 and "/account/sign-in" in r.headers["Location"]


def test_a_wrong_confirmation_deletes_nothing(client, app):
    uid = _signed_up(client)
    r = client.post("/account/delete", data={"confirm_email": "someone@else.com"}, headers=EN)
    assert r.status_code == 400
    assert b"Type the email address of this account to confirm." in r.data
    with app.app_context():
        assert db.query_one("SELECT id FROM users WHERE id = ?", (uid,)) is not None
    assert client.get("/account").status_code == 200


def test_delete_removes_the_account_its_ai_counts_and_signs_out(client, app):
    uid = _signed_up(client)
    with app.app_context():
        db.execute("INSERT INTO ai_usage (day, who, action, count) VALUES ('2026-12-05', ?, 'import', 3)",
                   (f"user:{uid}",))
        db.execute("INSERT INTO ai_usage (day, who, action, count) VALUES ('2026-12-05', 'ip:1.2.3.4', 'import', 1)")
    r = client.post("/account/delete", data={"confirm_email": "  WREN@example.com "})
    assert r.status_code == 302 and r.headers["Location"].endswith("/account/deleted?clear=0")
    with app.app_context():
        assert db.query_one("SELECT id FROM users WHERE id = ?", (uid,)) is None
        assert db.query("SELECT * FROM ai_usage WHERE who = ?", (f"user:{uid}",)) == []
        assert len(db.query("SELECT * FROM ai_usage WHERE who = 'ip:1.2.3.4'")) == 1
    # signed out, and the old password no longer works
    assert client.get("/account").status_code == 302
    r = client.post("/account/sign-in", data={"email": EMAIL, "password": GOOD})
    assert r.status_code == 401


def test_a_copied_session_cookie_dies_with_the_account(app):
    """Sessions are cookies, not rows: a second browser holding the same
    cookie must lose access because the ROW is gone."""
    a = app.test_client()
    _signed_up(a)
    b = app.test_client()
    b.set_cookie("session", a.get_cookie("session").value)
    assert b.get("/account").status_code == 200
    a.post("/account/delete", data={"confirm_email": EMAIL})
    assert b.get("/account").status_code == 302


def test_delete_removes_only_the_named_photos_inside_uploads(client, tmp_path):
    _signed_up(client)
    mine = _photo("0123456789abcdef.jpg")
    other = _photo("fedcba9876543210.jpg")
    outside = tmp_path / "keep.jpg"
    outside.write_bytes(b"x")
    names = "\n".join([mine, "/uploads/../cvstand.db", f"/uploads/{outside}",
                       "/uploads/ZZZZ.jpg", "https://evil.example/uploads/0123456789abcdef.jpg"])
    client.post("/account/delete", data={"confirm_email": EMAIL, "clear_browser": "1",
                                          "photos": names})
    assert not (UPLOADS_DIR / "0123456789abcdef.jpg").exists()
    assert (UPLOADS_DIR / "fedcba9876543210.jpg").exists()
    assert outside.exists()
    assert (db.DB_PATH).exists()
    (UPLOADS_DIR / "fedcba9876543210.jpg").unlink()
    assert other  # named for readability above


def test_the_done_page_clears_the_browser_only_when_asked(client):
    on = client.get("/account/deleted?clear=1", headers=EN).get_data(as_text=True)
    off = client.get("/account/deleted?clear=0", headers=EN).get_data(as_text=True)
    assert "data-clear-browser-now" in on and "data-clear-browser-now" not in off
    assert "data-clear-browser" in off       # the button, to do it by hand
    assert "js/account.js" in on and "js/account.js" in off


def test_delete_is_refused_from_another_site(client, app):
    uid = _signed_up(client)
    r = client.post("/account/delete", data={"confirm_email": EMAIL},
                    headers={"Origin": "https://evil.example", "Sec-Fetch-Site": "cross-site"})
    assert r.status_code == 403
    with app.app_context():
        assert db.query_one("SELECT id FROM users WHERE id = ?", (uid,)) is not None


def test_the_account_actions_are_rate_limited(client):
    _signed_up(client)
    allowed = int(LIMITS["account"].capacity)
    codes = [client.post("/account/delete", data={"confirm_email": "x@y.com"}).status_code
             for _ in range(allowed + 1)]
    assert codes[:allowed] == [400] * allowed and codes[-1] == 429


# ------------------------------------------------------------ download my data

def test_download_my_data_is_the_account_without_secrets(client):
    _signed_up(client)
    r = client.get("/account/data")
    assert r.status_code == 200 and r.mimetype == "application/json"
    assert "attachment" in r.headers["Content-Disposition"]
    assert r.headers["Cache-Control"] == "no-store"
    body = r.get_json()
    assert body["account"]["email"] == EMAIL
    text = r.get_data(as_text=True)
    assert "password_hash" not in text and "scrypt" not in text and "session_version" not in text


@pytest.mark.parametrize("lang", ["en", "ar"])
def test_the_account_page_offers_both_actions(client, lang):
    _signed_up(client)
    html = client.get(f"/account?lang={lang}").get_data(as_text=True)
    assert 'href="/account/data"' in html and 'href="/account/delete"' in html
    assert "data-clear-browser" in html
    assert 'noindex' in html


# ---------------------------------------------------------------- legal pages

def _article(html: str) -> str:
    m = re.search(r'<article class="legal-body">(.*?)</article>', html, re.S)
    assert m, "no legal article"
    body = re.sub(r"<mark class=\"owner-todo\".*?</mark>", " ", m.group(1), flags=re.S)
    body = re.sub(r"<(\w+)[^>]*dir=\"ltr\"[^>]*>.*?</\1>", " ", body, flags=re.S)
    return re.sub(r"<[^>]+>", " ", body)


#: Names and formats that are Latin in an Arabic text on purpose.
LATIN_OK = {"PDF", "Word", "HTTPS", "IP", "Railway", "Anthropic", "Claude", "CVStand"}


@pytest.mark.parametrize("live", [False, True])
def test_every_legal_page_has_both_languages(live):
    from pathlib import Path
    folder = Path(legal.__file__).parent / "templates" / "legal"
    for ep, path, _title, _l in legal.PAGES:
        for lang in ("en", "ar"):
            assert (folder / f"{ep}_{lang}.html").is_file(), (ep, lang)
    app = create_app()
    app.config.update(TESTING=True, PAYMENTS_LIVE=live)
    c = app.test_client()
    for ep, path, _title, needs_live in legal.PAGES:
        for lang in ("en", "ar"):
            r = c.get(f"{path}?lang={lang}")
            if needs_live and not live:
                assert r.status_code == 404, path
                continue
            assert r.status_code == 200, (path, lang)
            text = _article(r.get_data(as_text=True))
            if lang == "ar":
                latin = set(re.findall(r"[A-Za-z]{2,}", text)) - LATIN_OK
                assert not latin, (path, sorted(latin))
            else:
                assert not re.search(r"[؀-ۿ]", text), path


def test_owner_facts_show_as_markers_and_keep_the_pages_out_of_search(app, monkeypatch):
    app.config.update(SITE_INDEXABLE=True)
    c = app.test_client()
    assert legal.missing(), "every owner fact is filled: update this test"
    html = c.get("/privacy?lang=en").get_data(as_text=True)
    assert '[OWNER: legal name / business name]' in html
    assert 'noindex' in html
    assert "/privacy" not in c.get("/sitemap.xml").get_data(as_text=True)
    monkeypatch.setattr(legal, "OWNER", {k: "Filled" for k in legal.OWNER})
    html = c.get("/privacy?lang=en").get_data(as_text=True)
    assert "owner-todo" not in html and 'content="index, follow"' in html
    assert "/privacy?lang=ar" in c.get("/sitemap.xml").get_data(as_text=True)


@pytest.mark.parametrize("live", [False, True])
@pytest.mark.parametrize("lang", ["en", "ar"])
def test_the_footer_links_every_legal_page(live, lang):
    app = create_app()
    app.config.update(TESTING=True, PAYMENTS_LIVE=live)
    html = app.test_client().get(f"/?lang={lang}").get_data(as_text=True)
    footer = html[html.index('<footer class="site-footer">'):]
    for href in ("/privacy", "/terms", "/cookies", "/contact"):
        assert f'href="{href}"' in footer, href
    assert ('href="/refunds"' in footer) is live


def test_refunds_and_terms_read_the_prices_from_pricing_py(monkeypatch):
    monkeypatch.setattr(pricing, "PLANS", (pricing.Plan("day", 4, 1), pricing.Plan("week", 8, 7)))
    app = create_app()
    app.config.update(TESTING=True, PAYMENTS_LIVE=True)
    c = app.test_client()
    for path in ("/refunds", "/terms"):
        html = c.get(f"{path}?lang=en").get_data(as_text=True)
        assert "$4" in html and "$8" in html, path
    assert "OWNER TO CONFIRM: refund rule" in c.get("/refunds?lang=en").get_data(as_text=True)


def test_the_inventory_doc_exists_and_names_every_cookie():
    from pathlib import Path
    doc = (Path(legal.__file__).parents[1] / "docs" / "PRIVACY_DATA_INVENTORY.md").read_text(encoding="utf-8")
    for name in ("`session`", "`ui_lang`", "cvstand:resume", "uploads", "ai_usage"):
        assert name in doc, name
