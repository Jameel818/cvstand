"""BLIND SET 2: six FICTIONAL CVs held out from the Stage 2d rule round
(2026-12-02). Written AFTER the 2d fixes, as people write CVs, and scored
ONCE; no rule may be changed because of them.

    venv/Scripts/python tools/make_cv_import_blind2.py

Same rules as tools/make_cv_import_samples.py: every person, employer, school,
place, email (example.* domains) and phone (555 blocks) is invented; files go
to tests/fixtures/cv_import_blind2/ and are committed with expected.json
(what a perfect reader would fill; levels in CVStand's own words, in the CV's
language).

  enc1 PDF   Europass 2020 style: personal line of labels, CAPS role - employer,
             "03/2018 - CURRENT - place", CEFR grid per language
  enc2 DOCX  ordinary: employer line first, then "Role | dates", inline lists
  enc3 TXT   "NAME:" / "POSITION:" labels, numbered jobs "1. Role, Employer - Place,
             Mar 2021 to date", inline "SKILLS: ..." lines
  arc1 PDF   Arabic, bilingual headings "WORK EXPERIENCE | الخبرة العملية", month names
  arc2 DOCX  Arabic label/value tables in a person's own words (not Europass wording)
  arc3 PDF   Arabic, "Heading:" lines, numbered jobs, Arabic-Indic digits throughout
"""
from __future__ import annotations

import json
from pathlib import Path

from make_cv_import_samples import _add, _doc, _li, _page, aw, edu, job, lv, person

HERE = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "cv_import_blind2"


EXPECTED = {
    "enc1": person(
        "Beatriz Calvão Moura", "", "beatriz.moura@example.com", "(+351) 555 014 902",
        "Rua das Flores 18, 4050-262 Porto (Portugal)",
        "Procurement officer who likes a clean supplier list and a contract nobody has to "
        "argue about. Eight years in shipping and food supply.",
        experience=[
            job("Procurement Officer", "Blueharbour Shipping", "Porto, Portugal", "03/2018",
                "CURRENT", "Negotiated framework contracts with 25 port suppliers.",
                "Cut average purchase order time from five days to two."),
            job("Buyer", "Nortemar Foods", "Braga, Portugal", "06/2014", "02/2018",
                "Managed seasonal buying for frozen seafood lines.")],
        education=[edu("Master in Supply Chain Management", "Universidade do Litoral", "09/2012",
                       "07/2014")],
        tools=["SAP MM", "Microsoft Excel", "Power BI", "Coupa"],
        languages=lv(("Portuguese", "Native"), ("English", "Fluent"),
                     ("Spanish", "Conversational"))),
    "enc2": person(
        "Morgan Achterberg", "Product Designer", "morgan.ach@example.net", "+31 555 0193 27",
        "Utrecht", "Product designer for mobility and booking apps. I sketch early, test with "
        "real users every sprint and keep design systems small enough to use.",
        site="morganach.example.com",
        experience=[
            job("Senior Product Designer", "Lanternfish Studio", "Utrecht", "Feb 2021", "Present",
                "Led the redesign of a ticketing app used by 2 million riders.",
                "Built a design system of 60 components with the front-end team."),
            job("Product Designer", "Corvid Mobility", "Rotterdam", "Aug 2017", "Jan 2021",
                "Ran fortnightly usability tests for the scooter rental app.")],
        education=[edu("MA Interaction Design", "Delft School of Design", "2015", "2017")],
        skills=lv(("Design systems", ""), ("Prototyping", ""), ("Usability testing", ""),
                  ("Workshop facilitation", "")),
        tools=["Figma", "Sketch", "Miro"],
        languages=lv(("Dutch", "Native"), ("English", "Fluent"), ("German", "Conversational")),
        recognition=aw(("Dutch Design Talent Award", "2019"))),
    "enc3": person(
        "Theo Varga", "Data Analyst", "theo.varga@example.org", "+36 555 012 448", "Szentkert",
        "Data analyst who turns messy sales and claims data into reports people actually read.",
        experience=[
            job("Data Analyst", "Brightmoor Retail", "Szentkert", "Mar 2021", "to date",
                "Built the weekly sales dashboard used by 40 store managers.",
                "Automated the stock report, saving a day each month."),
            job("Junior Analyst", "Kestrel Insurance", "Vasvar", "Jul 2018", "Feb 2021",
                "Cleaned ten years of claims data for a pricing review.")],
        education=[edu("MSc Applied Statistics", "Szentkert University", "2016", "2018"),
                   edu("BSc Mathematics", "Vasvar College", "2013", "2016")],
        skills=lv(("SQL", ""), ("Python", ""), ("Forecasting", ""), ("Data visualisation", "")),
        languages=lv(("Hungarian", "Native"), ("English", "Fluent"), ("German", "Basic"))),
    "arc1": person(
        "رنا مصطفى الدباغ", "مديرة مشاريع إنشائية", "rana.dabbagh@example.com",
        "+965 555 01 834", "الكويت",
        "مديرة مشاريع إنشائية بخبرة تزيد على اثنتي عشرة سنة في المباني التجارية والسكنية، "
        "أحرص على التسليم في الموعد دون تجاوز الميزانية.",
        experience=[
            job("مديرة مشاريع", "شركة الوادي للمقاولات", "الكويت", "يناير 2017", "الآن",
                "أدارت تنفيذ برجين تجاريين بقيمة إجمالية كبيرة.",
                "خفّضت أوامر التغيير بنسبة واضحة عبر مراجعة التصاميم مبكراً."),
            job("مهندسة موقع", "مجموعة الخليج الهندسية", "حولي", "مارس 2012", "ديسمبر 2016",
                "أشرفت على أعمال الهيكل الخرساني لمجمع سكني.")],
        education=[edu("بكالوريوس الهندسة المدنية", "جامعة الساحل الشرقي", "2007", "2012")],
        skills=lv(("إدارة العقود", ""), ("جدولة المشاريع", ""), ("ضبط التكاليف", "")),
        languages=lv(("العربية", "اللغة الأم"), ("الإنجليزية", "بطلاقة")),
        recognition=aw(("شهادة إدارة المشاريع الاحترافية (PMP)", "2019"))),
    "arc2": person(
        "عمر فاروق النجار", "فني صيانة طائرات", "omar.najjar@example.com", "+20 155 555 0617",
        "الإسكندرية، مصر", "",
        experience=[
            job("فني صيانة أول", "شركة النيل لخدمات الطيران", "القاهرة", "2019", "حتى الآن",
                "فحص المحركات قبل الإقلاع.", "إعداد تقارير الأعطال اليومية."),
            job("فني صيانة", "مؤسسة الأفق للطيران", "الإسكندرية", "2014", "2019",
                "صيانة أنظمة الهبوط.")],
        education=[edu("دبلوم هندسة صيانة الطائرات", "المعهد العالي للطيران المدني", "2010",
                       "2014")],
        skills=lv(("قراءة المخططات الفنية", ""), ("استخدام أجهزة الفحص غير الإتلافي", "")),
        languages=lv(("العربية", "اللغة الأم"), ("الإنجليزية", "بطلاقة"))),
    "arc3": person(
        "ليلى حسن العمر", "معلمة رياضيات", "layla.omar@example.net", "٠٥٥٥ ٠١٢ ٧٧٤", "الشارقة",
        "معلمة رياضيات للمرحلة المتوسطة، أربط الدروس بالحياة اليومية وأتابع كل طالبة على حدة.",
        experience=[
            job("معلمة رياضيات أولى", "مدرسة الأفق الدولية", "الشارقة", "٢٠١٨", "حتى الآن",
                "طورت خطة علاجية رفعت نتائج الصف الثامن.",
                "دربت ست معلمات جدد على التعلم بالمشاريع."),
            job("معلمة رياضيات", "مدرسة الرواد", "عجمان", "٢٠١٣", "٢٠١٨",
                "أسست نادي الرياضيات الأسبوعي.")],
        education=[edu("بكالوريوس الرياضيات", "جامعة الإمارات الأهلية", "٢٠٠٩", "٢٠١٣")],
        skills=lv(("التعليم المتمايز", ""), ("إدارة الصف", ""), ("التقييم المستمر", "")),
        languages=lv(("العربية", "اللغة الأم"), ("الإنجليزية", "محادثة")),
        recognition=aw(("دبلوم التعليم المهني", "٢٠١٦"))),
}


# ---- PDF -----------------------------------------------------------------------------------

def html_enc1(d):
    c = d["contact"]
    jobs = "".join(
        f"<div class=r>{e['role'].upper()} – {e['company'].upper()}</div>"
        f"<div class=g>{e['start']} – {e['end']} – {e['location']}</div>{_li(e['bullets'])}"
        for e in d["experience"])
    ed = d["education"][0]
    grid = ("<table><tr><td></td><th>LISTENING</th><th>READING</th><th>WRITING</th>"
            "<th>SPOKEN PRODUCTION</th><th>SPOKEN INTERACTION</th></tr>"
            "<tr><td><b>ENGLISH</b></td><td>C1</td><td>C1</td><td>B2</td><td>C1</td><td>C1</td></tr>"
            "<tr><td><b>SPANISH</b></td><td>B1</td><td>B2</td><td>A2</td><td>B1</td><td>B1</td></tr>"
            "</table>")
    body = (f"<h1>{d['name']}</h1>"
            "<p class=s><b>Nationality:</b> Portuguese &nbsp; <b>Date of birth:</b> 02/11/1991"
            " &nbsp; <b>Gender:</b> Female<br>"
            f"<b>Phone number:</b> {c['phone']} (Mobile) &nbsp; <b>Email address:</b> {c['email']}<br>"
            f"<b>Address:</b> {c['address']}</p>"
            f"<h2>ABOUT MYSELF</h2><p>{d['summary']}</p>"
            f"<h2>WORK EXPERIENCE</h2>{jobs}"
            f"<h2>EDUCATION AND TRAINING</h2><div class=r>{ed['degree'].upper()} – "
            f"{ed['school']}</div><div class=g>{ed['start']} – {ed['end']} – Porto, Portugal</div>"
            "<h2>LANGUAGE SKILLS</h2><p>Mother tongue(s): <b>PORTUGUESE</b></p>"
            f"<p>Other language(s):</p>{grid}"
            "<p class=s>Levels: A1 and A2: Basic user; B1 and B2: Independent user; "
            "C1 and C2: Proficient user</p>"
            "<h2>DIGITAL SKILLS</h2><p>" + " | ".join(d["tools"]) + "</p>"
            "<h2>DRIVING LICENCE</h2><p>Driving Licence: B</p>")
    return _page("en", "body{margin:14mm}h1{color:#1d3d8f}h2{color:#1d3d8f;"
                 "border-bottom:1px solid #1d3d8f}.r{font-weight:bold;margin-top:3mm}"
                 ".g{color:#555;font-size:9pt}.s{font-size:9pt}table{font-size:8.5pt}"
                 "th,td{padding:0 2mm;text-align:left}", body)


def html_arc1(d):
    c = d["contact"]
    jobs = "".join(f"<h3>{e['role']}</h3><div>{e['company']} — {e['location']}</div>"
                   f"<div class=g>{e['start']} – {e['end']}</div>{_li(e['bullets'])}"
                   for e in d["experience"])
    ed = d["education"][0]
    body = (f"<h1>{d['name']}</h1><div class=t>{d['title']}</div>"
            f"<div><bdi>{c['email']}</bdi> &nbsp;|&nbsp; <bdi dir=ltr>{c['phone']}</bdi>"
            f" &nbsp;|&nbsp; {c['address']}</div>"
            f"<h2>PROFILE | الملف المهني</h2><p>{d['summary']}</p>"
            f"<h2>WORK EXPERIENCE | الخبرة العملية</h2>{jobs}"
            f"<h2>EDUCATION | التعليم</h2><p>{ed['degree']} — {ed['school']}، "
            f"{ed['start']} – {ed['end']}</p>"
            "<h2>SKILLS | المهارات</h2><p>" + " • ".join(s["name"] for s in d["skills"]) + "</p>"
            "<h2>LANGUAGES | اللغات</h2><p>العربية: اللغة الأم &nbsp;|&nbsp; الإنجليزية: ممتازة</p>"
            "<h2>CERTIFICATIONS | الشهادات</h2>" +
            "".join(f"<p>{r['title']} – {r['detail']}</p>" for r in d["recognition"]))
    return _page("ar", "body{margin:14mm}h1{color:#7a2e2e}.t{font-size:12pt;color:#555}"
                 "h2{color:#7a2e2e;border-bottom:2px solid #e3c9c9}.g{color:#777}", body)


def html_arc3(d):
    c = d["contact"]
    L = [f"<h1>{d['name']}</h1><div>{d['title']}</div>",
         f"<div>الهاتف: {c['phone']}</div><div>البريد: <bdi>{c['email']}</bdi></div>",
         f"<div>المدينة: {c['address']}</div>",
         f"<h2>الملخص:</h2><p>{d['summary']}</p><h2>الخبرات:</h2>"]
    for i, e in zip("١٢", d["experience"]):
        L.append(f"<p class=j>{i}. {e['role']} – {e['company']}، {e['location']} "
                 f"({e['start']} – {e['end']})</p>")
        L += [f"<div>- {b}</div>" for b in e["bullets"]]
    ed = d["education"][0]
    L.append(f"<h2>التعليم:</h2><p>{ed['degree']} – {ed['school']} ({ed['start']} – {ed['end']})</p>")
    L.append("<h2>المهارات:</h2><p>" + "، ".join(s["name"] for s in d["skills"]) + "</p>")
    L.append("<h2>اللغات:</h2><p>العربية (اللغة الأم)، الإنجليزية (جيد)</p>")
    L.append("<h2>الدورات:</h2>" + "".join(f"<p>١. {r['title']} ({r['detail']})</p>"
                                            for r in d["recognition"]))
    return _page("ar", "body{margin:16mm}h2{font-size:11.5pt}.j{font-weight:bold;margin:3mm 0 1mm}",
                 "".join(L))


# ---- Word ----------------------------------------------------------------------------------

def docx_enc2(d):
    doc = _doc()
    c = d["contact"]
    _add(doc, d["name"].upper(), bold=True)
    _add(doc, d["title"])
    _add(doc, f"{c['email']} • {c['phone']} • {c['address']} • {c['site']}")
    _add(doc, "PROFESSIONAL SUMMARY", bold=True)
    _add(doc, d["summary"])
    _add(doc, "EXPERIENCE", bold=True)
    for e in d["experience"]:
        _add(doc, f"{e['company']} — {e['location']}", bold=True)
        _add(doc, f"{e['role']} | {e['start']} – {e['end']}")
        for b in e["bullets"]:
            _add(doc, "• " + b)
    _add(doc, "EDUCATION", bold=True)
    for e in d["education"]:
        _add(doc, f"{e['degree']} — {e['school']}, {e['start']} – {e['end']}")
    _add(doc, "SKILLS", bold=True)
    _add(doc, " · ".join(s["name"] for s in d["skills"]))
    _add(doc, "TOOLS", bold=True)
    _add(doc, ", ".join(d["tools"]))
    _add(doc, "LANGUAGES", bold=True)
    _add(doc, "Dutch (native), English (fluent), German (intermediate)")
    _add(doc, "AWARDS", bold=True)
    for r in d["recognition"]:
        _add(doc, f"{r['title']}, {r['detail']}")
    return doc


def docx_arc2(d):
    doc = _doc()
    c = d["contact"]

    def a(s, bold=False):
        _add(doc, s, rtl=True, bold=bold)

    def table(rows):
        t = doc.add_table(rows=len(rows), cols=2)
        for i, (k, v) in enumerate(rows):
            t.cell(i, 0).text = k
            lines = v.split("\n")
            t.cell(i, 1).text = lines[0]
            for line in lines[1:]:
                t.cell(i, 1).add_paragraph(line)

    a("السيرة الذاتية", True)
    a("البيانات الشخصية", True)
    table([("الاسم", d["name"]), ("المسمى الوظيفي", d["title"]), ("الجوال", c["phone"]),
           ("البريد الإلكتروني", c["email"]), ("العنوان", c["address"]), ("الجنسية", "مصري"),
           ("الحالة الاجتماعية", "متزوج")])
    a("الخبرات العملية", True)
    for e in d["experience"]:
        table([("الفترة", f"{e['start']} – {e['end']}"), ("المسمى الوظيفي", e["role"]),
               ("جهة العمل", f"{e['company']} – {e['location']}"),
               ("المهام", "\n".join(e["bullets"]))])
        a("")
    a("المؤهلات العلمية", True)
    ed = d["education"][0]
    table([("الفترة", f"{ed['start']} – {ed['end']}"), ("المؤهل", ed["degree"]),
           ("الجهة", ed["school"])])
    a("اللغات", True)
    table([("العربية", "اللغة الأم"), ("الإنجليزية", "جيد جداً")])
    a("المهارات", True)
    for s in d["skills"]:
        a(s["name"])
    return doc


# ---- plain text ----------------------------------------------------------------------------

def txt_enc3(d):
    c = d["contact"]
    L = [f"NAME: {d['name']}", f"POSITION: {d['title']}",
         f"CONTACT: {c['email']} / {c['phone']} / {c['address']}", "", "OBJECTIVE:",
         d["summary"], "", "EMPLOYMENT:"]
    for i, e in enumerate(d["experience"], 1):
        L.append(f"{i}. {e['role']}, {e['company']} - {e['location']}, {e['start']} to "
                 f"{e['end'].replace('to ', '')}")
        L += [f"   * {b}" for b in e["bullets"]]
    L += ["", "EDUCATION:"]
    L += [f"{i}. {e['degree']}, {e['school']}, {e['start']}-{e['end']}"
          for i, e in enumerate(d["education"], 1)]
    L += ["", "SKILLS: " + ", ".join(s["name"] for s in d["skills"]), "",
          "LANGUAGES: Hungarian (mother tongue), English (C1), German (A2)", "",
          "INTERESTS:", "Chess, trail running"]
    return "\n".join(L)


FILES = {"enc1": "pdf", "enc2": "docx", "enc3": "txt",
         "arc1": "pdf", "arc2": "docx", "arc3": "pdf"}
_BUILDER = {"pdf": "html", "docx": "docx", "txt": "txt"}


def main() -> None:
    HERE.mkdir(parents=True, exist_ok=True)
    (HERE / "expected.json").write_bytes(
        (json.dumps(EXPECTED, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    pages = {}
    for key, ext in FILES.items():
        out = globals()[f"{_BUILDER[ext]}_{key}"](EXPECTED[key])
        if ext == "pdf":
            pages[key] = out
        elif ext == "docx":
            out.save(HERE / f"{key}.docx")
        else:
            (HERE / f"{key}.txt").write_bytes(out.encode("utf-8"))
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        for key, html in pages.items():
            page.set_content(html)
            page.pdf(path=str(HERE / f"{key}.pdf"), print_background=True,
                     prefer_css_page_size=True)
        browser.close()


if __name__ == "__main__":
    main()
