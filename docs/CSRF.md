# CSRF protection (whole app) — 2026-12-03, feature/csrf

Code: `app/csrf.py` (one `before_request` hook). Tests: `tests/test_csrf.py`.

## The rule
Every POST / PUT / PATCH / DELETE must come from a CVStand page, decided before any view runs:

1. `Sec-Fetch-Site: same-origin`: accept (the browser's own verdict; a page cannot set this header).
2. `Sec-Fetch-Site: cross-site` / `same-site`: refuse.
3. `Origin` present: its host must equal the request's `Host`. `null` is refused. The scheme is not compared (the proxy may show http).
4. Otherwise `Referer` present: same host test.
5. None of these headers: allow. That is not a browser acting for a visitor (curl, the test client), so it carries no visitor's cookie.

A refusal is a 403 in the visitor's interface language (EN/AR):
- `/api/*`, `/export/*` or a JSON body get JSON: `{"ok": false, "error": "...", "reason": "origin"}`
- a form post gets the shell error page ("Request refused", with the header and language switcher)

## Routes covered (11; pinned in the test)
- Forms: POST `/account/sign-up`, `/account/sign-in`, `/account/sign-out`
- fetch (JSON or multipart): PUT `/api/resume`; POST `/api/template`, `/api/render`, `/api/photo`, `/api/assist`, `/api/import`, `/export/pdf`, `/export/docx`
- There are no password-change or account-delete routes yet. When they are added, the guard covers them automatically.
- The A4/Letter switch, cover letter and language are fields in the résumé, so they travel through `/api/resume`, `/api/render` and the exports.
- GET `/lang/<code>` sets a cookie on a GET. A forged request can only change the interface language, and `next` is path-only, so it is accepted as is.

## Allow-list (EMPTY)
A view joins it only through `@csrf.allow_cross_site("<how it verifies its caller>")`. The first expected entry is a payment-provider webhook. It must verify the provider's signature (HMAC over the raw body, timestamp window) before doing anything, and must never read the session. `test_the_allow_list_is_empty_today` pins the list.

## Why no CSRF tokens on the forms
A forged request needs a browser that carries the victim's CVStand cookie. Every browser that can do that also sends `Origin` on a cross-origin POST: Chrome 4+, Safari, Firefox 70+ (2019). Most also send `Sec-Fetch-Site`. On top of that, the session cookie is `SameSite=Lax`, so those browsers do not attach it to a cross-site POST at all. A token would only matter in a browser that sends no Origin, no Referer, no Fetch Metadata and ignores SameSite. That is pre-2019 Firefox with the Referer stripped, which is outside what the site supports. Neither tokens nor this check help against XSS. Tokens would add state to every form plus the builder's fetches, and give a new way to break the builder (stale-token 400s after a long edit), for no gap closed. Revisit only if a route ever has to accept a request with no Origin from a real browser.

## Railway / proxy (LAUNCH TO-DO)
Rules 3 and 4 compare against the `Host` the app sees. With `CVSTAND_TRUSTED_PROXIES` set, ProxyFix reads `X-Forwarded-Host`. Modern browsers pass at rule 1 and never reach the Host test. If the proxy rewrote Host, older browsers would get 403 on every save and export. Live check after deploy: one builder export from a real browser succeeds, and the log shows no `csrf: refused` lines for real traffic.
