"""Import my CV, the RULE-BASED reader (Stage 2a, 2026-11-29): no AI, no key.

Four groups:
  1. the parts, one by one: text repairs, dates, contact values, levels;
  2. whole CVs written in OTHER styles than CVStand's own (the reader must
     not only work on the templates it was tuned on), EN + AR, and the
     promise that nothing is silently dropped;
  3. accuracy on CVStand's own exports, EN + AR, PDF / Word / text, including
     the sidebar template modern-t2 (tests/cv_import_fixtures.py);
  4. the route: free (no sign-in, no pass), its own hourly limit, same-origin
     check, every untrusted-file refusal, the 10-second limit, memory only,
     nothing in the logs - plus SameSite=Lax on the session cookie.

All fixtures are generated from the fictional demo CVs or written here.
"""
from __future__ import annotations

import io
import random
import threading
import time
import zipfile

import pytest

from app import cv_import, create_app, importer
from app.cv_import import patterns as P
from app.cv_import import rules as R
from app.cv_import.textfix import drop_placeholders, repair_rtl_line, swap_ranges
from tests import cv_import_fixtures as F


# ---- 1. the parts -----------------------------------------------------------------------

@pytest.mark.parametrize("raw,want", [
    ("C R E AT I V E  L E A D", "CREATIVE LEAD"),
    ("S U M M A R Y", "SUMMARY"),
    ("C r e a t i v e L e a d", "Creative Lead"),
    ("Led a team of 4 designers", "Led a team of 4 designers"),     # ordinary text untouched
    ("ليلى خليل", "ليلى خليل"),                                       # Arabic never letter-spaced
])
def test_letter_spaced_titles_are_joined(raw, want):
    assert importer._unletterspace(raw) == want


@pytest.mark.parametrize("raw,want", [
    ("مديرة إبداعية – حتى الآن2021", "مديرة إبداعية 2021 – حتى الآن"),
    ("مديرة تصميم2021 – 2017", "مديرة تصميم 2017 – 2021"),
    ("مليون دولار.3.2تدير استوديو وتتولى ميزانية قدرها",
     "تدير استوديو وتتولى ميزانية قدرها 3.2 مليون دولار."),
    (" — مصمم بقيادتها14", "14 — مصمم بقيادتها"),
    ("2023جائزة الهوية البصرية — المعهد الوطني للتصميم،",
     "جائزة الهوية البصرية — المعهد الوطني للتصميم، 2023"),
    ("2015 – 2013 — المعهد العالي للاتصال البصريماجستير الاتصال البصري",
     "2013 – 2015 — المعهد العالي للاتصال البصري | ماجستير الاتصال البصري"),
    ("تدير استوديو قدرها 3.2 مليون دولار.", "تدير استوديو قدرها 3.2 مليون دولار."),  # already right
    ("Creative Lead 2021 – Present", "Creative Lead 2021 – Present"),                  # not Arabic
])
def test_right_to_left_pdf_lines_are_put_back_in_reading_order(raw, want):
    assert repair_rtl_line(raw) == want


def test_a_date_only_range_is_swapped_and_an_ascending_one_is_not():
    assert swap_ranges("2015 – 2013") == "2013 – 2015"
    assert swap_ranges("2013 – 2015") == "2013 – 2015"


def test_the_portrait_placeholder_goes_but_a_real_word_stays():
    assert drop_placeholders(["PORTRAIT", "PLACEHOLDER", "Wren"]) == ["Wren"]
    assert drop_placeholders(["صورة", "شخصية", "ليلى"]) == ["ليلى"]
    assert drop_placeholders(["Portrait", "photography lead"]) == ["Portrait", "photography lead"]


@pytest.mark.parametrize("line,start,end", [
    ("Senior Engineer, Jan 2019 – Present", "Jan 2019", "Present"),
    ("March 2015 to Dec. 2018", "March 2015", "Dec. 2018"),
    ("03/2016 - 11/2019", "03/2016", "11/2019"),
    ("مهندس أول، يناير 2019 - حتى الآن", "يناير 2019", "حتى الآن"),
    ("محاسب، كانون الثاني 2016 – تشرين الأول 2018", "كانون الثاني 2016", "تشرين الأول 2018"),
    ("مدير، أيار ٢٠١٩ - حاليا", "أيار ٢٠١٩", "حاليا"),                 # Arabic-Indic digits
])
def test_date_ranges_in_english_and_both_arabic_month_sets(line, start, end):
    m = P.RANGE.search(line)
    assert m and (m.group("start"), m.group("end")) == (start, end)


@pytest.mark.parametrize("s,ok", [
    ("+971 50 123 4567", True), ("555-0138-64", True), ("٠٥٠١٢٣٤٥٦٧", True),
    ("(02) 555 0100", True), ("2014 - 2017", False), ("3.2", False),
])
def test_phone_numbers_including_arabic_indic_digits(s, ok):
    assert P.is_phone(s) is ok and (not ok or R._phones(s))


def test_email_link_and_social_profiles_land_in_their_fields():
    out = R.empty_fields()
    left = R._parse_header(["Sam Rivers", "Data Analyst",
                            "sam@example.org | linkedin.com/in/samr | samrivers.dev | Leeds"],
                           out, "en")
    c = out["contact"]
    assert (out["name"], out["title"]) == ("Sam Rivers", "Data Analyst")
    assert c["email"] == "sam@example.org" and c["site"] == "samrivers.dev"
    assert c["social"] == [{"label": "LinkedIn", "url": "linkedin.com/in/samr"}]
    assert c["address"] == "Leeds" and not left


@pytest.mark.parametrize("item,kind,lang,want", [
    ("Brand Systems Expert", "skill", "en", ("Brand Systems", "Expert")),
    ("Python (Advanced)", "skill", "en", ("Python", "Advanced")),
    ("SQL - intermediate", "skill", "en", ("SQL", "Proficient")),
    ("Visual Basic", "skill", "en", ("Visual Basic", "")),              # part of the name
    ("الاتجاه الفنيخبير", "skill", "ar", ("الاتجاه الفني", "خبير")),     # glued in a PDF
    ("التصميم الأساسي", "skill", "ar", ("التصميم الأساسي", "")),         # "ال" + level = a name
    ("العربيةاللغة الأم", "language", "ar", ("العربية", "اللغة الأم")),
    ("Arabic: Native", "language", "en", ("Arabic", "Native")),
    ("French (conversational)", "language", "en", ("French", "Conversational")),
])
def test_levels_become_cvstands_own_words_and_only_when_stated(item, kind, lang, want):
    assert R._level_split(item, kind, lang) == want


# ---- 2. CVs in other styles --------------------------------------------------------------

EN_OTHER = """JORDAN BLAKE
Senior Data Engineer
jordan.blake@example.net · +44 7700 900123 · Bristol, UK
github.com/jblake

PROFESSIONAL PROFILE
Data engineer with eight years of pipelines, warehouses and the teams around them.

WORK HISTORY
Senior Data Engineer at Northwind Analytics | Jan 2019 – Present
• Moved 40 batch jobs to streaming, cutting report lag from a day to minutes.
• Mentored five engineers.
Data Engineer at Contoso Retail | Mar 2015 – Dec 2018
• Built the first company-wide warehouse.

EDUCATION
BSc Computer Science, University of Leeds, 2011 – 2014

KEY SKILLS
Python (Advanced), SQL (Advanced), Airflow, Spark

LANGUAGES
English: Native
French (conversational)

HOBBIES
Fell running, chess

REFERENCES
Available on request"""

AR_OTHER = """سامي ناصر
مهندس برمجيات
البريد الإلكتروني: sami.n@example.net
الجوال: ٠٥٠١٢٣٤٥٦٧
المدينة: عمّان

الملخص المهني
مهندس برمجيات بخبرة سبع سنوات في بناء الأنظمة المصرفية.

الخبرة العملية
مهندس برمجيات أول - البنك العربي، عمّان، كانون الثاني 2019 - حتى الآن
- قاد نقل نظام المدفوعات إلى بنية الخدمات المصغرة.
- خفّض زمن الاستجابة بنسبة 40٪.
مطور برمجيات - شركة أرامكس، دبي، 2015 - 2018
- طوّر لوحة تتبع الشحنات.

المؤهلات العلمية
بكالوريوس علم الحاسوب، الجامعة الأردنية، 2011 - 2015

المهارات
جافا: خبير
بايثون: متقدم

اللغات
العربية: اللغة الأم
الإنجليزية: بطلاقة

الهوايات
القراءة والسباحة"""


def test_an_english_cv_in_another_style():
    out, unplaced = R.read(EN_OTHER, "en", "paste")
    assert out["lang"] == "en"
    assert (out["name"], out["title"]) == ("Jordan Blake", "Senior Data Engineer")
    c = out["contact"]
    assert c["email"] == "jordan.blake@example.net" and c["phone"] == "+44 7700 900123"
    assert c["social"][0]["label"] == "GitHub"
    assert out["summary"].startswith("Data engineer with eight years")
    e0, e1 = out["experience"]
    assert (e0["role"], e0["company"], e0["start"], e0["end"]) == \
        ("Senior Data Engineer", "Northwind Analytics", "Jan 2019", "Present")
    assert len(e0["bullets"]) == 2 and e1["company"] == "Contoso Retail"
    assert out["education"][0]["degree"] == "BSc Computer Science"
    assert out["education"][0]["school"] == "University of Leeds"
    assert [(s["name"], s["level"]) for s in out["skills"]] == [
        ("Python", "Advanced"), ("SQL", "Advanced"), ("Airflow", ""), ("Spark", "")]
    assert [(x["name"], x["level"]) for x in out["languages"]] == [
        ("English", "Native"), ("French", "Conversational")]
    assert out["references"] == []
    blob = "\n".join(unplaced)
    assert "Fell running, chess" in blob and "Available on request" in blob


def test_an_arabic_cv_in_another_style():
    out, unplaced = R.read(AR_OTHER, "ar", "paste")
    assert out["lang"] == "ar"
    assert (out["name"], out["title"]) == ("سامي ناصر", "مهندس برمجيات")
    c = out["contact"]
    assert c["email"] == "sami.n@example.net" and c["phone"] == "٠٥٠١٢٣٤٥٦٧"
    assert c["address"] == "عمّان"
    e0, e1 = out["experience"]
    assert (e0["role"], e0["start"], e0["end"]) == ("مهندس برمجيات أول", "كانون الثاني 2019",
                                                     "حتى الآن")
    assert e0["company"].startswith("البنك العربي") and len(e0["bullets"]) == 2
    assert (e1["start"], e1["end"]) == ("2015", "2018")
    assert out["education"][0]["degree"] == "بكالوريوس علم الحاسوب"
    assert [(s["name"], s["level"]) for s in out["skills"]] == [("جافا", "خبير"),
                                                                 ("بايثون", "متقدم")]
    assert [(x["name"], x["level"]) for x in out["languages"]] == [
        ("العربية", "اللغة الأم"), ("الإنجليزية", "بطلاقة")]
    assert "القراءة والسباحة" in "\n".join(unplaced)


@pytest.mark.parametrize("cv", [EN_OTHER, AR_OTHER])
def test_nothing_is_silently_lost(cv):
    """Every word of every line ends up in a field or in "Could not place
    this" (headings and contact labels aside - they name, they are not
    content)."""
    res = cv_import.run_rules(cv, "en", "paste")
    placed = importer._key(repr(res["resume"]) + "\n".join(res["could_not_place"]))
    for line in cv.split("\n"):
        if not line.strip() or R._heading(line) or R._contact_label(line) and \
                not R._contact_label(line)[1]:
            continue
        lab = R._contact_label(line)
        body = lab[1] if lab else line
        for w in body.replace("|", " ").replace("·", " ").replace("•", " ").split():
            k = importer._key(w)
            if k and not P.norm(w) in P.CONTACT_LABELS:
                assert k in placed, f"lost {w!r} from {line!r}"


def test_a_referees_email_is_never_taken_as_the_persons():
    cv = "Ana Ruiz\nSUMMARY\nTeacher.\nREFERENCES\nBo Lee\nHead, Acme\nbo@example.com"
    out, _ = R.read(cv, "en", "paste")
    assert out["contact"]["email"] == ""
    assert out["references"] == [{"name": "Bo Lee", "title": "Head, Acme", "phone": "",
                                  "email": "bo@example.com"}]


# ---- 3. accuracy on CVStand's own exports --------------------------------------------------

@pytest.fixture(scope="module")
def own_files():
    from concurrent.futures import ThreadPoolExecutor

    from app.exporters.pdf import render_pdf

    def pdf(d, t):
        # a worker thread: under --e2e an event loop may already run here
        with ThreadPoolExecutor(1) as pool:
            return pool.submit(render_pdf, d, t).result()
    return F.build(pdf)


# Measured 2026-11-29: 696/698. The floor leaves room for small layout
# changes, not for a broken reader. The two known misses are the Arabic
# address "دبي", which pypdf does not return from those two PDFs at all.
FLOOR = 0.95


def test_accuracy_on_cvstands_own_cvs(own_files, capsys):
    rows, ok_all, total_all = [], 0, 0
    for (lang, label), (fn, blob) in sorted(own_files.items()):
        kind, text = importer.read_upload(fn, blob)
        got = cv_import.run_rules(text, lang, kind)
        ok, total, miss = F.score(F.demo(lang), got["resume"], text)
        assert got["lang"] == lang
        rows.append((lang, label, ok, total, miss))
        ok_all, total_all = ok_all + ok, total_all + total
    with capsys.disabled():
        print("\nrule-based import accuracy (fields correct / fields shown):")
        for lang, label, ok, total, _ in rows:
            print(f"  {lang} {label:22} {ok:3}/{total:3}  {100 * ok / total:5.1f}%")
        print(f"  ALL {ok_all}/{total_all}  {100 * ok_all / total_all:.1f}%")
    for lang, label, ok, total, miss in rows:
        assert total >= 40, (lang, label, "too few fields found to score")
        assert ok / total >= FLOOR, (lang, label, miss)


# ---- 4. the route ------------------------------------------------------------------------

@pytest.fixture()
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


@pytest.fixture()
def rules_on(monkeypatch):
    """CVSTAND_CV_IMPORT=1, without touching the environment; no key, no pass."""
    import app.routes as routes
    monkeypatch.setattr(cv_import, "enabled", lambda: True)
    monkeypatch.setattr(routes, "assist_configured", lambda: False)
    monkeypatch.setattr(routes, "has_ai_access", lambda: False)


def _upload(client, name, blob, **headers):
    return client.post("/api/import", data={"file": (io.BytesIO(blob), name)},
                       content_type="multipart/form-data", headers=headers)


def _again(client, *a, **k):
    """Each call refills the per-minute burst bucket, so a test can reach the
    per-HOUR limit of the free reader."""
    from app.limits import LIMITS
    LIMITS["import"].reset()
    return _upload(client, *a, **k)


@pytest.fixture(scope="module")
def docx_en():
    from app.exporters.docx import render_docx
    return render_docx(F.demo("en"), "ats-t1")


def test_the_free_reader_needs_no_key_no_pass_and_no_sign_in(client, rules_on, docx_en):
    r = _upload(client, "cv.docx", docx_en)
    j = r.get_json()
    assert r.status_code == 200, j
    assert j["mode"] == "rules" and j["lang"] == "en"
    assert j["resume"]["name"] == "Wren Ashworth"
    assert isinstance(j["could_not_place"], list)
    assert j["resume"]["achievements"] == F.demo("en")["achievements"][:4]   # chips (2b)


def test_pasted_text_goes_through_the_same_reader(client, rules_on):
    r = client.post("/api/import", json={"text": EN_OTHER})
    assert r.status_code == 200 and r.get_json()["resume"]["name"] == "Jordan Blake"


@pytest.mark.parametrize("lang,says", [("en", "not stored or sent to anyone"),
                                       ("ar", "لا يُحفَظ ولا يُرسَل")])
def test_the_button_is_ready_and_the_privacy_line_says_nothing_leaves(client, rules_on, lang,
                                                                      says):
    client.get(f"/lang/{lang}")
    html = client.get("/builder").get_data(as_text=True)
    btn = html[html.index('id="import-btn"') - 60: html.index('id="import-btn"') + 400]
    assert "disabled" not in btn
    privacy = html[html.index('class="import-privacy"'):]
    privacy = privacy[: privacy.index("</p>")]
    assert says in privacy and "Anthropic" not in privacy
    assert 'id="import-confirm"' in html and 'id="import-restore"' in html


def test_with_both_readers_on_a_pass_holder_gets_claude_and_others_the_rules(
        client, monkeypatch, docx_en):
    import app.routes as routes
    from tests.test_import_cv import FakeClient, perfect
    fake = FakeClient(perfect("en"))
    monkeypatch.setattr(cv_import, "enabled", lambda: True)
    monkeypatch.setattr(cv_import, "ai_enabled", lambda: True)
    monkeypatch.setattr(routes, "assist_configured", lambda: True)
    monkeypatch.setattr(importer, "client", lambda: fake)
    monkeypatch.setattr(routes, "has_ai_access", lambda: True)
    assert _upload(client, "cv.docx", docx_en).get_json()["mode"] == "ai" and fake.calls
    monkeypatch.setattr(routes, "has_ai_access", lambda: False)
    fake.calls.clear()
    assert _again(client, "cv.docx", docx_en).get_json()["mode"] == "rules" and not fake.calls


def test_a_key_alone_does_not_turn_the_claude_reader_on(client, monkeypatch):
    import app.routes as routes
    monkeypatch.setattr(routes, "assist_configured", lambda: True)
    r = client.post("/api/import", json={"text": EN_OTHER})
    assert r.status_code == 503 and r.get_json()["reason"] == "not_configured"


def test_ten_free_imports_an_hour_then_429(client, rules_on):
    for _ in range(10):
        assert _again(client, "cv.txt", EN_OTHER.encode()).status_code == 200
    r = _again(client, "cv.txt", EN_OTHER.encode())
    assert r.status_code == 429 and r.get_json()["reason"] == "hour_limit"


@pytest.mark.parametrize("headers,ok", [
    ({}, True),                                                     # not a browser
    ({"Origin": "http://localhost"}, True),
    ({"Origin": "https://localhost"}, True),                        # proxy: scheme differs
    ({"Origin": "https://evil.example"}, False),
    ({"Origin": "null"}, False),
    ({"Referer": "https://evil.example/page"}, False),
    ({"Referer": "http://localhost/builder"}, True),
    ({"Sec-Fetch-Site": "cross-site"}, False),
    ({"Sec-Fetch-Site": "same-site", "Origin": "http://cv.localhost"}, False),
    ({"Sec-Fetch-Site": "same-origin", "Origin": "http://localhost"}, True),
])
def test_only_cvstands_own_pages_may_post_an_import(client, rules_on, headers, ok):
    r = client.post("/api/import", json={"text": EN_OTHER}, headers=headers)
    if ok:
        assert r.status_code == 200
    else:
        assert r.status_code == 403 and r.get_json()["reason"] == "origin"


def _pdf_pages(n: int) -> bytes:
    from pypdf import PdfWriter
    w = PdfWriter()
    for _ in range(n):
        w.add_blank_page(612, 792)
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def _encrypted_pdf(docx_free: bytes) -> bytes:
    from pypdf import PdfWriter
    w = PdfWriter()
    w.add_blank_page(612, 792)
    w.encrypt("secret")
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


def _zip_bomb(base: bytes) -> bytes:
    src = zipfile.ZipFile(io.BytesIO(base))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for n in src.namelist():
            z.writestr(n, src.read(n))
        z.writestr("word/media/bomb.bin", b"\x00" * (41 * 1024 * 1024))
    return buf.getvalue()


def _random_bytes() -> bytes:
    rnd = random.Random(7)
    return bytes(rnd.choice(range(1, 256)) for _ in range(4000))     # no NUL byte


OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 600


@pytest.mark.parametrize("name,make,status,reason", [
    ("cv.exe", lambda d: b"MZ\x90\x00" + b"\x00" * 200, 415, "type"),
    ("cv.pdf", lambda d: b"plain words pretending to be a PDF " * 5, 415, "type"),
    ("cv.docx", lambda d: _pdf_pages(1), 415, "type"),                     # renamed PDF
    ("cv.txt", lambda d: _random_bytes(), 415, "binary"),                  # fake .txt
    ("cv.txt", lambda d: b"\x89PNG\r\n\x1a\n" + b"x" * 300, 415, "type"),  # picture as .txt
    ("cv.doc", lambda d: OLE, 415, "doc"),
    ("cv.docx", lambda d: OLE, 422, "encrypted"),                          # protected Word
    ("cv.rtf", lambda d: b"{\\rtf1\\ansi Jordan Blake}", 415, "rtf"),
    ("cv.docm", lambda d: d, 415, "macro"),
    ("cv.pdf", lambda d: _encrypted_pdf(d), 422, "encrypted"),
    ("cv.pdf", lambda d: _pdf_pages(1), 422, "scanned"),
    ("cv.pdf", lambda d: _pdf_pages(7), 422, "pages"),
    ("cv.pdf", lambda d: b"%PDF-1.7\n not really a pdf", 422, "broken"),
    ("cv.docx", lambda d: b"PK\x03\x04 not really a zip", 422, "broken"),
    ("cv.docx", lambda d: _zip_bomb(d), 413, "size"),
    ("cv.txt", lambda d: b"a" * (5 * 1024 * 1024 + 10), 413, "size"),
    ("cv.txt", lambda d: b"", 400, "empty"),
])
def test_untrusted_files_are_refused_with_a_reason(client, rules_on, docx_en, name, make,
                                                    status, reason):
    r = _upload(client, name, make(docx_en))
    assert (r.status_code, r.get_json()["reason"]) == (status, reason)


@pytest.mark.parametrize("reason", ["doc", "rtf", "binary", "timeout", "busy", "origin",
                                    "hour_limit", "encrypted", "scanned", "macro"])
def test_every_refusal_has_an_english_and_arabic_message_in_the_builder(reason):
    """builder.js maps each reason to a T() string; T() strings must have an
    Arabic row (tests/test_labels.py checks the catalogue itself)."""
    from pathlib import Path
    js = (F.ROOT / "app/static/js/builder.js").read_text(encoding="utf-8")
    block = js[js.index("const IMPORT_REASON"): js.index("function importStep")]
    assert f"\n    {reason}: T(" in block


def test_utf16_text_without_a_bom_is_read(client, rules_on):
    r = _upload(client, "cv.txt", EN_OTHER.encode("utf-16-le"))
    assert r.status_code == 200 and r.get_json()["resume"]["name"] == "Jordan Blake"
    r = _again(client, "cv.txt", AR_OTHER.encode("utf-16-be"))
    assert r.status_code == 200 and r.get_json()["resume"]["name"] == "سامي ناصر"


def test_reading_stops_after_the_time_limit(client, rules_on, monkeypatch):
    def slow(*a, **k):
        time.sleep(1.5)
        return {}
    monkeypatch.setattr(importer, "PARSE_SECONDS", 0.2)
    monkeypatch.setattr(cv_import, "run_rules", slow)
    t0 = time.monotonic()
    r = client.post("/api/import", json={"text": EN_OTHER})
    assert r.status_code == 422 and r.get_json()["reason"] == "timeout"
    assert time.monotonic() - t0 < 1.4
    time.sleep(1.5)                       # let the stuck worker give its slot back


def test_the_cooperative_deadline_stops_a_slow_pdf_between_pages(monkeypatch):
    monkeypatch.setattr(importer, "_check_deadline",
                        lambda: (_ for _ in ()).throw(importer.CVImportError("t", 422,
                                                                             "timeout")))
    with pytest.raises(importer.CVImportError) as e:
        importer.read_upload("cv.pdf", _pdf_pages(2))
    assert e.value.code == "timeout"


def test_the_upload_stays_in_memory(client, rules_on, monkeypatch, docx_en):
    import werkzeug.wrappers.request as wreq

    def boom(*a, **k):
        raise AssertionError("the upload was spooled to a temporary file")
    monkeypatch.setattr(wreq, "default_stream_factory", boom)
    src = zipfile.ZipFile(io.BytesIO(docx_en))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:      # over the 500 KB spool
        for n in src.namelist():
            z.writestr(n, src.read(n))
        z.writestr("word/media/photo.bin", random.Random(3).randbytes(900 * 1024))
    r = _upload(client, "cv.docx", buf.getvalue())
    assert r.status_code == 200, r.get_json()


def test_no_cv_text_reaches_the_log(client, rules_on, docx_en, caplog):
    caplog.set_level("DEBUG")
    _upload(client, "cv.docx", docx_en)
    client.post("/api/import", json={"text": AR_OTHER})
    _again(client, "cv.txt", _random_bytes())
    logs = "\n".join(r.getMessage() for r in caplog.records)
    for secret in ("Wren", "Ashworth", "examplemail", "سامي", "sami.n", "Halden"):
        assert secret not in logs
    assert "import(rules)" in logs


def test_a_threads_worth_of_imports_does_not_leak_parse_slots(client, rules_on):
    """Every finished read gives its slot back (two slots in all)."""
    for _ in range(4):
        assert _again(client, "cv.txt", EN_OTHER.encode()).status_code == 200
    assert importer._PARSE_SLOTS.acquire(timeout=0.1) and importer._PARSE_SLOTS.acquire(
        timeout=0.1)
    importer._PARSE_SLOTS.release()
    importer._PARSE_SLOTS.release()


# ---- the session cookie ------------------------------------------------------------------

def test_the_session_cookie_is_samesite_lax_and_sign_up_and_in_still_work(client):
    assert client.application.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    r = client.post("/account/sign-up", data={"email": "lax@example.com",
                                             "password": "a-long-enough-pass-9"})
    assert r.status_code in (302, 303), r.status_code
    cookie = r.headers.get("Set-Cookie", "")
    assert "SameSite=Lax" in cookie and "HttpOnly" in cookie
    client.post("/account/sign-out")
    r = client.post("/account/sign-in", data={"email": "lax@example.com",
                                             "password": "a-long-enough-pass-9"})
    assert r.status_code in (302, 303) and "SameSite=Lax" in r.headers.get("Set-Cookie", "")


# ---- 5. Stage 2b (2026-11-30): longer word lists, stat chips, other layouts -------------------

@pytest.mark.parametrize("line,key", [
    ("Work History", "experience"), ("Professional Experience", "experience"),
    ("Employment", "experience"), ("PROFESSIONAL BACKGROUND", "experience"),
    ("المسيرة المهنية", "experience"), ("الخبرات العملية", "experience"),
    ("الخبرات السابقة", "experience"), ("Courses", "recognition"), ("الدورات", "recognition"),
    ("Certificates", "recognition"), ("الشهادات", "recognition"),
    ("الشهادات المعتمدة", "recognition"), ("الدورات والشهادات", "recognition"),
    ("Volunteering", "other"), ("التطوع", "other"), ("الأعمال التطوعية", "other"),
    ("Projects", "other"), ("المشاريع", "other"), ("Interests", "other"),
    ("الاهتمامات", "other"), ("Executive Summary", "summary"), ("نبذة تعريفية", "summary"),
    ("المؤهلات الأكاديمية", "education"), ("المؤهل الدراسي", "education"),
    ("Skill Set", "skills"), ("القدرات والمهارات", "skills"), ("IT Skills", "tools"),
    ("البرامج المستخدمة", "tools"), ("Languages Spoken", "languages"),
    ("بيانات الاتصال", "contact"), ("=== WORK HISTORY ===", "experience"),
    ("【 المهارات 】", "skills"), ("## Education", "education"),
])
def test_heading_variants(line, key):
    assert R._heading(line)[0] == key


@pytest.mark.parametrize("line,start,end,rest", [
    ("من 2018 إلى حتى الآن", "2018", "حتى الآن", ""),
    ("جانفي 2020 - الوقت الحالي", "جانفي 2020", "الوقت الحالي", ""),
    ("Jan 2020 - till date", "Jan 2020", "till date", ""),
    ("Nurse (2019 - 2021)", "2019", "2021", "Nurse"),
])
def test_dates_with_more_words(line, start, end, rest):
    got = R._find_dates(line)
    assert got[:2] == (start, end) and R._strip_edges(got[2]) == rest


@pytest.mark.parametrize("item,kind,lang,name,level", [
    ("French - Professional working proficiency", "language", "en", "French", "Fluent"),
    ("German (Working proficiency)", "language", "en", "German", "Conversational"),
    ("الإنجليزية: جيد جداً", "language", "ar", "الإنجليزية", "بطلاقة"),
    ("Excel - Competent", "skill", "en", "Excel", "Proficient"),
    ("Culturally Competent", "skill", "en", "Culturally Competent", ""),
])
def test_more_level_words(item, kind, lang, name, level):
    assert R._level_split(item, kind, lang) == (name, level)


@pytest.mark.parametrize("line,metric,label", [
    ("15+ Years Experience", "15+", "Years Experience"),
    ("40% Open Rate", "40%", "Open Rate"),
    ("$250K Ad Budget Managed", "$250K", "Ad Budget Managed"),
    ("2× Industry awards", "2×", "Industry awards"),
    ("$3.2M — Production budget", "$3.2M", "Production budget"),
    ("+٢٠٠ مشروع", "+٢٠٠", "مشروع"),
    ("٣٥٪ نمو المبيعات", "٣٥٪", "نمو المبيعات"),
    ("• +12 سنة خبرة", "+12", "سنة خبرة"),
])
def test_a_stat_line_is_a_chip(line, metric, label):
    assert R._chip(line, marked_only=True) == {"metric": metric, "label": label}


@pytest.mark.parametrize("line", [
    "221 Cedar Street",                       # no mark: a house number, not a figure
    "14 Designers led",                       # (a chip only inside Achievements)
    "2019 - 2021", "2021 Award winner", "+1 555 0113 482",
    "40% of the team moved to the new system.",      # a sentence
    "15+ years building brand systems for large retail clients",   # too long
    "5+ years 3 countries",                   # a second number
])
def test_these_header_lines_are_not_chips(line):
    assert R._chip(line, marked_only=True) is None


def test_chips_in_the_header_fill_achievements():
    cv = ("Nia Boateng\nProject Lead\nnia@example.com\n15+ Years Experience\n"
          "+٢٠٠ مشروع\n\nSUMMARY\nBuilds things.")
    out = cv_import.run_rules(cv, "en", "paste")["resume"]
    assert out["achievements"] == [{"metric": "15+", "label": "Years Experience"},
                                   {"metric": "+٢٠٠", "label": "مشروع"}]
    assert out["name"] == "Nia Boateng" and out["contact"]["address"] == ""


def test_an_achievements_section_takes_one_and_two_line_chips_four_at_most():
    cv = ("Nia Boateng\nnia@example.com\n\nKEY ACHIEVEMENTS\n14 Designers led\n4\n"
          "Brand systems shipped\n$3.2M Budget\n2× Awards\n30% Faster delivery\n"
          "Won the regional design prize for the second year.")
    res = cv_import.run_rules(cv, "en", "paste")
    assert [a["metric"] for a in res["resume"]["achievements"]] == ["14", "4", "$3.2M", "2×"]
    assert res["resume"]["achievements"][1]["label"] == "Brand systems shipped"
    left = "\n".join(res["could_not_place"])
    assert "30% Faster delivery" in left and "regional design prize" in left


def test_the_guard_drops_an_invented_chip_and_one_without_a_figure():
    data = {"achievements": [{"metric": "99+", "label": ""},
                             {"metric": "", "label": "Teams"},
                             {"metric": "5+", "label": "Teams"}]}
    clean, dropped = importer.verbatim_guard(data, "5+ Teams")
    assert clean["achievements"] == [{"metric": "5+", "label": "Teams"}] and dropped == 1


def test_dates_first_table_rows_make_entries():
    cv = ("Ola Berg\nola@example.com\n\nEXPERIENCE\n2019 – Present\nSenior Clerk\n"
          "Norvik Bank, Tessin\n• Closed the books.\n2015 – 2019\nClerk\nHalm & Co, Tessin\n"
          "• Filed returns.")
    exp = R.read(cv, "en", "docx")[0]["experience"]
    assert [(e["role"], e["company"], e["location"], e["start"]) for e in exp] == [
        ("Senior Clerk", "Norvik Bank", "Tessin", "2019"),
        ("Clerk", "Halm & Co", "Tessin", "2015")]
    assert [e["bullets"] for e in exp] == [["Closed the books."], ["Filed returns."]]


def test_a_level_on_its_own_line_joins_the_row_above():
    out = R.read("A B\na@example.com\nKEY SKILLS\nBudgeting\nExpert\nAudit\nAdvanced\n"
                 "LANGUAGES\nSpanish\nBasic", "en", "docx")[0]
    assert out["skills"] == [{"name": "Budgeting", "level": "Expert"},
                             {"name": "Audit", "level": "Advanced"}]
    assert out["languages"] == [{"name": "Spanish", "level": "Basic"}]


@pytest.mark.parametrize("line,title,detail", [
    ("Search Certification (2023)", "Search Certification", "2023"),
    ("Life Support, Resuscitation Council, 2022", "Life Support", "Resuscitation Council, 2022"),
])
def test_an_award_line_is_split_at_its_year(line, title, detail):
    assert R._recognition([line], []) == [{"title": title, "detail": detail}]


def test_persian_lookalike_letters_from_arabic_pdfs_are_folded_back():
    from app.cv_import.textfix import clean_lines
    right = "المسيرة المهنية"
    broken = right.replace("ي", "ی").replace("هن", "ھن")
    assert broken != right
    assert clean_lines(broken, "pdf") == [right]
    assert clean_lines(broken, "docx") == [broken]                 # only PDF text
    persian = broken + "\nگروه"                # real Persian: left alone
    assert clean_lines(persian, "pdf")[0] == broken


# THE HONEST NUMBER: fictional CVs in layouts that are not CVStand's (strict:
# every field they print counts). Measured 2026-11-30: 39.3% with the Stage 2a
# reader, 96.3% after 2b - but 2b's rules were fixed AGAINST these samples, so
# a stranger's CV will score lower. 80% is the owner's line.
SAMPLE_FLOOR = 0.80


def test_accuracy_on_fictional_cvs_in_other_layouts():
    ok_all = total_all = 0
    samples = F.samples()
    assert len(samples) >= 8
    assert {n.rsplit(".", 1)[1] for _, n, _, _ in samples} == {"pdf", "docx", "txt"}
    for key, name, blob, want in samples:
        kind, text = importer.read_upload(name, blob)
        got = cv_import.run_rules(text, want["lang"], kind)
        ok, total, miss = F.score(want, got["resume"], text, strict=True)
        assert got["lang"] == want["lang"], key
        assert ok / total >= SAMPLE_FLOOR, (key, miss)
        ok_all, total_all = ok_all + ok, total_all + total
    assert ok_all / total_all >= SAMPLE_FLOOR


# ---- Stage 2c (2026-12-02) ------------------------------------------------------------------

@pytest.mark.parametrize("raw,want", [
    ("مشروع٠٠٢+ سنة خبرة٢١+", "+٢٠٠ مشروع\n+١٢ سنة خبرة"),      # stat strip, digits reversed
    ("أنظمة الهوية البصرية95%", "أنظمة الهوية البصرية 95%"),     # a skill bar is NOT a chip
    (".قادت تصميم ثلاث مدارس حكومية", "قادت تصميم ثلاث مدارس حكومية."),
    ("+962 7 5550 1234 :الهاتف", "الهاتف: +962 7 5550 1234"),
    ("دبي· ديوان للتصميم", "ديوان للتصميم · دبي"),
    ("Acme· ديوان للتصميم", "Acme· ديوان للتصميم"),            # not all Arabic: left alone
    ("العنوان: إربد", "العنوان: إربد"),
])
def test_stage_2c_right_to_left_repairs(raw, want):
    assert repair_rtl_line(raw) == want


def test_pdf_text_keeps_the_pieces_pypdf_drops():
    """pypdf drops the run before a right-to-left/left-to-right switch: the
    "+" of the phone, a label's ":" and a sentence's final "."."""
    blob = (F.SAMPLES / "ar1.pdf").read_bytes()
    from pypdf import PdfReader
    plain = PdfReader(io.BytesIO(blob)).pages[0].extract_text()
    assert "+" not in plain.split("الهاتف")[0].splitlines()[-1]      # what pypdf alone gives
    kind, text = importer.read_upload("ar1.pdf", blob)
    got = cv_import.run_rules(text, "ar", kind)["resume"]
    assert got["contact"]["phone"] == "+962 7 5550 1234"
    assert [a["metric"] for a in got["achievements"]] == ["+٢٠٠", "+١٢"]
    assert "قادت تصميم ثلاث مدارس حكومية." in got["experience"][0]["bullets"]


@pytest.mark.parametrize("key", ["en1", "ar2"])
def test_two_column_name_and_title_after_the_sidebar(key):
    want = next(w for k, _, _, w in F.samples() if k == key)
    name, blob = next((n, b) for k, n, b, _ in F.samples() if k == key)
    kind, text = importer.read_upload(name, blob)
    got = cv_import.run_rules(text, want["lang"], kind)["resume"]
    assert importer._key(got["name"]) == importer._key(want["name"])
    assert got["title"] == want["title"]
    assert [x["name"] for x in got["languages"]] == [x["name"] for x in want["languages"]]


def test_a_sidebar_tail_that_is_not_a_name_stays_where_it_is():
    text = "\n".join(["Contact", "a@example.com", "Languages", "English (Native)",
                      "French (Fluent)", "Spanish (Basic)", "Profile", "I like maps."])
    got, _ = R.read(text, "en", "pdf")
    assert got["name"] == "" and len(got["languages"]) == 3
    text = text.replace("Spanish (Basic)", "Spanish (Basic)\nteam coaching\nmentoring")
    got, _ = R.read(text, "en", "pdf")
    assert got["name"] == ""                      # lower-case phrases are not a person's name


def test_no_wrong_extra_entries_on_the_tuning_samples():
    for key, name, blob, want in F.samples():
        kind, text = importer.read_upload(name, blob)
        got = cv_import.run_rules(text, want["lang"], kind)["resume"]
        assert F.extras(want, got) == [], key


def test_the_held_out_set_is_there_and_fictional():
    """The BLIND set is scored by tools/cv_import_accuracy.py --blind and never
    tuned against, so there is no accuracy floor on it here - only its shape."""
    import re as _re
    blind = F.samples(F.BLIND)
    kinds = [n.rsplit(".", 1)[1] for _, n, _, _ in blind]
    assert len(blind) == 6 and sum(k[:2] == "ar" for k, *_ in blind) == 3
    assert kinds.count("pdf") >= 3 and kinds.count("docx") >= 2 and kinds.count("txt") >= 1
    blind2 = F.samples(F.BLIND2)           # Stage 2d held-out set, same shape rules
    kinds2 = [n.rsplit(".", 1)[1] for _, n, _, _ in blind2]
    assert len(blind2) == 6 and sum(k[:2] == "ar" for k, *_ in blind2) == 3
    assert kinds2.count("pdf") >= 3 and kinds2.count("docx") >= 2 and kinds2.count("txt") >= 1
    for _, _, _, w in blind + blind2 + F.samples():
        assert _re.search(r"@example\.(com|org|net)$", w["contact"]["email"])
        assert "555" in w["contact"]["phone"].translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))


# ---- Stage 2d (2026-12-02): bilingual headings, Europass rows, numbered jobs ----------------

@pytest.mark.parametrize("line,key", [
    ("Experience / الخبرات", "experience"), ("اللغات| Languages", "languages"),
    ("/ الملف الشخصي Profile", "summary"), ("EDUCATION - التعليم", "education"),
    ("Training & Certificates / الدورات والشهادات", "recognition"),
    ("Skills / Tools", None), ("Sales / Marketing", None)])
def test_bilingual_headings(line, key):
    h = R._heading(line)
    assert (h[0] if h else None) == key


def test_numbered_jobs_and_role_fi_company():
    text = "\n".join(["Work Experience:", "1) Site Engineer at Calder, Ferrisvale (2019 - Present)",
                      "   - Poured a deck.", "2) Graduate at Northgate, Amberley (2016 - 2019)"])
    got, _ = R.read(text, "en", "txt")
    assert [(e["role"], e["company"], e["location"], e["start"]) for e in got["experience"]] == \
        [("Site Engineer", "Calder", "Ferrisvale", "2019"),
         ("Graduate", "Northgate", "Amberley", "2016")]
    ar = "\n".join(["الخبرات العملية:", "1) محاسب أول في شركة النخبة، الرياض (2018 - حتى الآن)",
                    "2) محاسب في مكتب الدقة، الخبر (2013 - 2018)"])
    got, _ = R.read(ar, "ar", "docx")
    assert [(e["role"], e["company"]) for e in got["experience"]] == \
        [("محاسب أول", "شركة النخبة"), ("محاسب", "مكتب الدقة")]
    # a numbered BULLET with no date range stays a bullet
    got, _ = R.read("Experience\nCook - Inn, Rye, 2019 - 2020\n1. Ran the grill.", "en", "txt")
    assert got["experience"][0]["bullets"] == ["Ran the grill."]


def test_unmarked_figure_tiles_only_as_a_run_of_two():
    base = ["Kai Rowe", "Planner", "kai@example.com"]
    got, _ = R.read("\n".join(base + ["12", "Years experience", "300", "New hires",
                                      "Summary", "Hi."]), "en", "pdf")
    assert got["achievements"] == [{"metric": "12", "label": "Years experience"},
                                   {"metric": "300", "label": "New hires"}]
    got, _ = R.read("\n".join(base + ["14", "Elm Street", "Summary", "Hi."]), "en", "pdf")
    assert got["achievements"] == []


def test_labelled_address_keeps_the_house_number():
    got, _ = R.read("Ana Ruiz\nAddress: Via Torrebella 22, Castelmare\nana@example.com", "en", "txt")
    assert got["contact"]["address"] == "Via Torrebella 22, Castelmare"


def test_europass_rows_need_several_strong_labels():
    normal = "\n".join(["Kai Rowe", "kai@example.com", "Experience",
                        "Cook - Inn, Rye, 2019 - 2020", "Responsibilities included the grill."])
    assert R._europass(normal.split("\n"), "pdf", "en") == normal.split("\n")
    rows = ["Dates", "2019 – Present", "Occupation or position held", "Cook",
            "Name and address of employer", "Inn, Rye", "Mother tongue(s)", "Italian",
            "Other language(s)", "English", "Self-assessment", "C1 Proficient user"]
    got, _ = R.read("\n".join(rows), "en", "docx")
    assert [(e["role"], e["company"], e["location"]) for e in got["experience"]] == \
        [("Cook", "Inn", "Rye")]
    assert got["languages"] == [{"name": "Italian", "level": "Native"},
                                {"name": "English", "level": "Fluent"}]


def test_europass_cefr_list_from_a_right_to_left_pdf():
    assert R._other_languages("C1 – ، الفرنسية B2 – الإنجليزية", "pdf") == \
        [("الإنجليزية", 2), ("الفرنسية", 1)]
    assert R._other_languages("English – B2, French (C1)", "docx") == \
        [("English", 2), ("French", 1)]


@pytest.mark.parametrize("raw,want", [
    ("(العربية )اللغة الأم", "العربية (اللغة الأم)"),
    ("الإنجليزية )بطلاقة(", "الإنجليزية (بطلاقة)"),
])
def test_stage_2d_mirrored_brackets(raw, want):
    assert repair_rtl_line(raw) == want


def test_stage_2d_value_split_by_its_number():
    from app.cv_import.textfix import repair_rtl_value
    assert repair_rtl_value("، طرابلس 9 شارع الكرمة") == "شارع الكرمة 9، طرابلس"
    assert repair_rtl_value("Via Torrebella 22, Castelmare") == "Via Torrebella 22, Castelmare"


def test_arabic_indic_digits_after_latin_text_keep_their_order():
    """pypdf reverses a neutral Arabic-Indic number only after right-to-left
    text; importer turns the other ones the same way so textfix's single
    rule puts every number back."""
    pieces = ["salma@example.com", "\n", "١٢", "\n", "سنة", "\n", "٠٠٣"]
    assert importer._digits_one_way(pieces)[2] == "٢١"
    assert importer._digits_one_way(pieces)[6] == "٠٠٣"
    kind, text = importer.read_upload("ar5.pdf", (F.SAMPLES / "ar5.pdf").read_bytes())
    got = cv_import.run_rules(text, "ar", kind)["resume"]
    assert [a["metric"] for a in got["achievements"]] == ["١٢", "٣٠٠"]
