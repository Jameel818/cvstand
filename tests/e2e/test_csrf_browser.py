"""The CSRF guard (app/csrf.py) with a REAL browser's headers.

The unit tests (tests/test_csrf.py) set Origin / Sec-Fetch-Site by hand; this
proves what Chromium actually sends: CVStand's own forms and fetches pass, and
a form on another site that posts to CVStand is refused with the 403 page.
Runs against the deployment-mode server (CVSTAND_SERVER_STORE=0), the one
Railway runs.
"""
from __future__ import annotations

import pytest

pytestmark = pytest.mark.e2e

EMAIL = "csrf-check@example.com"
PASSWORD = "correct-horse-battery"


def test_own_forms_and_fetches_pass(page, deployed_server):
    base = deployed_server.url
    page.goto(f"{base}/account/sign-up?next=/templates")   # the builder has no header
    page.fill("#email", EMAIL)
    page.fill("#password", PASSWORD)
    with page.expect_navigation():
        page.click("form[method=post] button[type=submit], form[method=post] input[type=submit]")
    assert page.locator(".site-account .who").inner_text() == EMAIL

    # a fetch POST from our own page (the builder's render call)
    status = page.evaluate("""async () => (await fetch('/api/render', {method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({data: {}})})).status""")
    assert status != 403

    with page.expect_navigation():
        page.click(".site-account form button[type=submit]")
    assert page.locator(".site-account .who").count() == 0

    page.goto(f"{base}/account/sign-in?next=/templates")
    page.fill("#email", EMAIL)
    page.fill("#password", PASSWORD)
    with page.expect_navigation():
        page.click("form[method=post] button[type=submit], form[method=post] input[type=submit]")
    assert page.locator(".site-account .who").inner_text() == EMAIL


def test_a_form_on_another_site_is_refused(page, deployed_server):
    base = deployed_server.url
    evil = "http://evil.test/"
    page.route(evil, lambda route: route.fulfill(content_type="text/html", body=(
        f'<form id="f" method="post" action="{base}/account/sign-in">'
        f'<input name="email" value="{EMAIL}"><input name="password" value="{PASSWORD}">'
        "</form>")))
    page.goto(evil)
    with page.expect_navigation() as nav:
        page.evaluate("document.getElementById('f').submit()")
    assert nav.value.status == 403
    assert "csrf: refused POST /account/sign-in" in deployed_server.log.read_text(
        encoding="utf-8", errors="replace")
