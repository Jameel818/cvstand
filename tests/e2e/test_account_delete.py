"""Delete my account, in a real browser, English and Arabic (feature/legal, 2026-12-05).

What only a browser can show: account.js names this browser's photos before
the form posts, and clears the `cvstand:*` localStorage keys after the server
has deleted the account. tests/test_legal.py covers the server side.
"""
from __future__ import annotations

import io
import json

import pytest

HEADINGS = {"en": "Your account has been deleted", "ar": "تم حذف حسابك"}


def _jpeg() -> bytes:
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), (200, 40, 90)).save(buf, format="JPEG")
    return buf.getvalue()


@pytest.mark.parametrize("lang", ["en", "ar"])
def test_delete_account_clears_browser_and_photo(browser, live_server, lang):
    ctx = browser.new_context(locale="en-US" if lang == "en" else "ar")
    pg = ctx.new_page()
    pg.set_default_timeout(20_000)
    errors: list[str] = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    base = live_server.url
    email = f"delete-{lang}@example.com"
    try:
        # a real upload, the way the builder makes one
        up = pg.request.post(base + "/api/photo", multipart={
            "photo": {"name": "me.jpg", "mimeType": "image/jpeg", "buffer": _jpeg()}})
        photo = up.json()["url"]
        assert pg.request.get(base + photo).status == 200

        pg.goto(f"{base}/?lang={lang}")
        pg.evaluate("""([key, doc]) => {
            localStorage.setItem(key, doc);
            localStorage.setItem("cvstand:template", "modern-t1");
            localStorage.setItem("not-ours", "stays");
        }""", [f"cvstand:resume:{lang}", json.dumps({"basics": {"name": "Wren", "photo": photo}})])

        pg.goto(f"{base}/account/sign-up?lang={lang}")
        pg.fill("#email", email)
        pg.fill("#password", "correct horse battery")
        pg.click("button.account-submit")
        pg.wait_for_url("**/builder**")

        pg.goto(f"{base}/account?lang={lang}")
        pg.click('a[href="/account/delete"]')
        assert pg.locator("html").get_attribute("dir") == ("rtl" if lang == "ar" else "ltr")
        pg.fill("#confirm_email", email.upper())
        assert pg.is_checked('input[name="clear_browser"]')
        pg.click("#delete-account-form button[type=submit]")
        pg.wait_for_url("**/account/deleted?clear=1")

        assert pg.locator("h1").inner_text().strip() == HEADINGS[lang]
        pg.locator("[data-clear-browser-now]").wait_for(state="visible")
        keys = pg.evaluate("() => Object.keys(localStorage)")
        assert [k for k in keys if k.startswith("cvstand:")] == []
        assert "not-ours" in keys
        assert pg.request.get(base + photo).status == 404
        pg.goto(f"{base}/account?lang={lang}")
        assert "/account/sign-in" in pg.url
        assert not errors, errors
    finally:
        ctx.close()
