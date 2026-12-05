# What personal data CVStand holds, and where (2026-12-05)

The source of truth for `/privacy`, `/cookies` and the account pages. Read off
the code on feature/legal (from eb198fb), not from intentions. When a row here
changes, change the legal pages in `app/templates/legal/` in the same commit.

| # | Data | Where | Who / when | Kept for | Deleted by "Delete my account"? |
|---|------|-------|------------|----------|------|
| 1 | Email, password hash (scrypt, werkzeug), created_at, session_version, pass_expires_at (empty until payments) | SQLite `users` table, `$CVSTAND_DATA_DIR/cvstand.db` (Railway volume `/data`) | Only people who make an account | Until the account is deleted | Yes, the row |
| 2 | Sign-in session: user id + session_version | Flask signed cookie `session` (HttpOnly, SameSite=Lax), NOT a server table | Signed-in people | 31 days (Flask default `PERMANENT_SESSION_LIFETIME`) | Yes: cleared on delete; and the row is gone, so any copy elsewhere dies (`auth.current_user`) |
| 3 | AI use counts: day, who (`user:<id>` or `ip:<address>`), action, count | SQLite `ai_usage` | Only when AI import is used (off: `CVSTAND_CV_IMPORT_AI=0`) | No cleanup yet (risk R2) | `user:<id>` rows yes; `ip:` rows cannot be tied to the account |
| 4 | Monthly AI spend in dollars | SQLite `ai_spend` | Site-wide, not personal | Forever | n/a |
| 5 | The CV itself (all fields) | Browser `localStorage` `cvstand:resume:<en/ar>`, `cvstand:resume-backup:<lang>` (import "Replace" backup), legacy `cvstand:resume` | Everyone | Until the person clears it | Optional button clears `cvstand:*` in THIS browser |
| 6 | Preferences: last template, ribbon labels | `localStorage` `cvstand:template`, `cvstand:ribbon-labels` | Everyone | Until cleared | Same button |
| 7 | CV sent for preview/export | POSTed to `/api/render`, `/export/pdf`, `/export/docx`; rendered in memory, not written to disk | Everyone | Request only | n/a |
| 8 | Uploaded photo (cropped, 512px JPEG, name = SHA-1 of the bytes) | `$CVSTAND_DATA_DIR/uploads/<hash>.jpg`, served at `/uploads/<hash>.jpg` to anyone with the link | Anyone who adds a photo | **Indefinitely, no cleanup (risk R1)** | NOT linked to the account on the server. The delete form removes the photos referenced by THIS browser's CVs when the person ticks the box |
| 9 | CV file for "Import my CV" | Memory only, read once, dropped (`app/importer.py`) | When import is on (off today) | Request only | n/a |
| 10 | CV text sent to Anthropic (Claude) | Anthropic API | Only when `CVSTAND_CV_IMPORT_AI=1` + key (off today) | Per Anthropic's terms | No (third party) |
| 11 | Interface language | Cookie `ui_lang` (not HttpOnly, SameSite=Lax) | Anyone who picks a language | 1 year | Not personal |
| 12 | Offline shell | Service-worker Cache Storage `cvstand-shell-*`, `cvstand-assets-*` | Browsers that support it | Until the next version | Holds app files, no CV |
| 13 | Access logs: IP, time, method, path + query, status, size, referer, user agent | gunicorn `--access-logfile -` → Railway log stream | Every request | Railway's plan retention [OWNER: confirm] | No |
| 14 | App logs: rejected-photo **original filename** + reason; import sizes/counts; export failures | Flask logger → Railway logs | When those events happen | Same | No (risk R3: a filename can contain a name) |
| 15 | Rate-limit buckets keyed by IP | Process memory (`app/limits.py`) | Every limited request | Until restart / window end | n/a |
| 16 | Payment records | Future payment provider (Freemius planned), NOT built | Buyers, when payments exist | Provider's legal retention | No: the provider keeps them as the law requires |

Third parties: Railway (hosting, database volume, logs; region [OWNER: confirm]); Anthropic (AI import, only
when switched on); Freemius (planned payments; nothing integrated). No analytics, no ads, no CDN: every font and
script is self-hosted (`base.html`, tests/e2e/test_offline.py). Email goes nowhere: no mail provider exists.

## Risks found while taking stock (not fixed here: out of scope, owner to decide)

- R1 Photos are kept forever and are not tied to anyone. Proposal: a retention job (e.g. delete uploads not
  fetched for 180 days) needs a "last used" signal; propose for later.
- R2 `ai_usage` keeps `ip:<address>` rows forever. Proposal: delete rows older than 30 days on write.
- R3 The rejected-photo log line records the original filename. Proposal: log the size and type only.
