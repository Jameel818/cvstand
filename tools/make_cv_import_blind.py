"""Six FICTIONAL CVs HELD OUT from tuning the rule-based import (Stage 2c,
2026-12-02). They measure how the reader does on layouts it was never fixed
against: score them, never change a rule because of them.

    venv/Scripts/python tools/make_cv_import_blind.py

Same rules as tools/make_cv_import_samples.py: every person, employer, school,
place, email (example.* domains) and phone (555 blocks) is invented; files go
to tests/fixtures/cv_import_blind/ and are committed with expected.json
(what a perfect reader would fill; levels in CVStand's own words, in the CV's
language).

  enb1 PDF   modern two-column: name + title in a coloured header band,
             sidebar on the RIGHT, dates right-aligned on the role line
  enb2 PDF   infographic: icon contact row, stat tiles, skill bars with level
             words, date timeline column, unmarked bullets, language "circles"
  enb3 DOCX  Europass-style label/value tables; name + title in a TEXT BOX
  arb1 PDF   Arabic two-column with an empty photo area, dates on the role line
  arb2 DOCX  Arabic Word with English (and bilingual) headings, "Present"
  arb3 TXT   Arabic pasted e-mail style: "Heading:" lines, numbered jobs,
             Arabic-Indic digits, inline lists
"""
from __future__ import annotations

import json
from pathlib import Path

from make_cv_import_samples import _add, _doc, _li, _page, aw, chips, edu, job, lv, person

HERE = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "cv_import_blind"


EXPECTED = {
    "enb1": person(
        "Odessa Brightwell", "UX Researcher", "odessa.b@example.com", "+1 555 0142 778",
        "Larkspur Bay", "Researcher who helps product teams stop guessing. I plan studies that "
        "fit a sprint and turn findings into decisions.", site="odessabrightwell.example.com",
        experience=[
            job("Senior UX Researcher", "Halcyon Apps", "Larkspur Bay", "April 2021", "Present",
                "Set up a monthly research panel of 300 customers.",
                "Cut onboarding drop-off by a fifth after two studies."),
            job("UX Researcher", "Northpine Software", "Glenmoor", "August 2017", "March 2021",
                "Ran more than 90 moderated usability sessions.")],
        education=[edu("MSc Human-Computer Interaction", "Glenmoor University", "2015", "2017")],
        skills=lv(("Usability Testing", "Expert"), ("Survey Design", "Advanced"),
                  ("Journey Mapping", "Proficient")),
        languages=lv(("English", "Native"), ("Portuguese", "Fluent")),
        recognition=aw(("Research Excellence Award", "Halcyon Apps, 2023"))),
    "enb2": person(
        "Caspian Ferreira", "Product Analyst", "caspian.ferreira@example.net", "(555) 016-2290",
        "Westbridge", "Analyst who builds the reports people actually open. Comfortable from raw "
        "tables to the board slide.",
        experience=[
            job("Product Analyst", "Quorra Retail", "Westbridge", "2020", "Present",
                "Built the weekly trading dashboard used by twelve buyers.",
                "Moved reporting from spreadsheets to one shared model."),
            job("Junior Data Analyst", "Fieldmark Insights", "Ostend Vale", "2017", "2020",
                "Cleaned survey data for national retail studies.")],
        education=[edu("BSc Mathematics", "Ostend Vale University", "2014", "2017")],
        skills=lv(("SQL", "Expert"), ("Python", "Advanced"), ("Data Visualisation", "Advanced"),
                  ("Experiment Design", "Proficient")),
        tools=["Tableau", "dbt", "Looker"],
        languages=lv(("English", "Native"), ("Portuguese", "Conversational")),
        recognition=aw(("Analytics Team of the Year", "Quorra Retail, 2022")),
        achievements=chips(("8+", "Years Experience"), ("120", "Dashboards Built"),
                           ("35%", "Faster Reporting"))),
    "enb3": person(
        "Ines Halloway", "Logistics Coordinator", "ines.halloway@example.com", "+353 555 0187",
        "Kestrel Bay", "Coordinator who keeps vans moving and paperwork right first time.",
        experience=[
            job("Logistics Coordinator", "Northvale Freight", "Kestrel Bay", "2019", "Present",
                "Plan daily routes for a fleet of 22 vans.",
                "Handle customs paperwork for EU shipments."),
            job("Warehouse Administrator", "Pellam Stores", "Dunross", "2015", "2019",
                "Kept stock records for three sites.")],
        education=[edu("BA Business Studies", "Dunross Institute of Technology", "2012", "2015")],
        skills=lv(("Route Planning", ""), ("Inventory Management", ""),
                  ("Customs Compliance", "")),
        tools=["SAP", "Excel", "Transporeon"],
        languages=lv(("English", "Native"), ("German", "Conversational")),
        recognition=aw(("Certificate in Freight Forwarding", "Irish Logistics Institute, 2020"))),
    "arb1": person(
        "ليلى سعيد العمري", "أخصائية موارد بشرية", "layla.omari@example.com", "+966 55 555 0134",
        "جدة", "أخصائية موارد بشرية تركّز على التوظيف العادل وتطوير الموظفين الجدد في الشركات "
        "المتوسطة.",
        experience=[
            job("أخصائية موارد بشرية أولى", "شركة البيان للخدمات", "جدة", "سبتمبر 2021",
                "حتى الآن", "أعادت تصميم مسار تعريف الموظفين الجدد.",
                "خفّضت مدة التوظيف إلى ثلاثة أسابيع."),
            job("منسقة توظيف", "مجموعة الأفق القابضة", "مكة المكرمة", "يناير 2018", "أغسطس 2021",
                "نسّقت مقابلات أكثر من مئتي مرشح سنوياً.")],
        education=[edu("بكالوريوس إدارة الموارد البشرية", "جامعة الشاطئ", "2013", "2017")],
        skills=lv(("التوظيف والاختيار", "خبير"), ("علاقات الموظفين", "متقدم"),
                  ("تخطيط التدريب", "متمكن")),
        languages=lv(("العربية", "اللغة الأم"), ("الإنجليزية", "بطلاقة")),
        recognition=aw(("شهادة أخصائي موارد بشرية معتمد", "معهد الإدارة الحديثة، 2020"))),
    "arb2": person(
        "يوسف خالد النجار", "مهندس شبكات", "yousef.najjar@example.net", "+962 79 555 0147",
        "عمّان", "مهندس شبكات يبني شبكات مستقرة للفروع ويوثّق كل تغيير بوضوح.",
        experience=[
            job("مهندس شبكات أول", "شركة جسور للاتصالات", "عمّان", "2019", "Present",
                "صمّم شبكة الفروع لأربعين موقعاً.", "خفّض أعطال الربط الشهرية إلى النصف."),
            job("مهندس دعم فني", "مؤسسة النبع للأنظمة", "إربد", "2015", "2019",
                "تابع بلاغات الأعطال لأكثر من خمسين عميلاً.")],
        education=[edu("بكالوريوس هندسة الاتصالات", "جامعة البلقاء الحديثة", "2010", "2015")],
        skills=lv(("تصميم الشبكات", "خبير"), ("أمن الشبكات", "متقدم"), ("حل المشكلات", "متمكن")),
        tools=["Cisco IOS", "Wireshark", "FortiGate"],
        languages=lv(("العربية", "اللغة الأم"), ("English", "بطلاقة")),
        recognition=aw(("CCNP Enterprise", "Cisco, 2021"))),
    "arb3": person(
        "سارة محمود الشامي", "محاسبة قانونية", "sara.shami@example.org", "٠٥٥٥ ٠١٩ ٣٣٢١",
        "الشارقة", "محاسبة قانونية بخبرة في الشركات التجارية الصغيرة والمتوسطة وإعداد الإقرارات "
        "الضريبية.",
        experience=[
            job("محاسبة رئيسية", "شركة الندى للتجارة", "الشارقة", "٢٠٢٠", "الآن",
                "أعدّت القوائم المالية الربعية.", "أدارت ملف ضريبة القيمة المضافة."),
            job("محاسبة", "مكتب الرازي للتدقيق", "دبي", "٢٠١٦", "٢٠٢٠",
                "راجعت حسابات أكثر من ثلاثين عميلاً.")],
        education=[edu("بكالوريوس محاسبة", "جامعة الشارقة الأهلية", "٢٠١٢", "٢٠١٦")],
        skills=lv(("التدقيق الداخلي", ""), ("إعداد الموازنات", ""), ("التحليل المالي", "")),
        tools=["Excel", "QuickBooks"],
        languages=lv(("العربية", "اللغة الأم"), ("الإنجليزية", "محادثة")),
        recognition=aw(("زمالة المحاسبين القانونيين", "المعهد العربي للمحاسبة، ٢٠١٩"))),
}


# ---- PDF ------------------------------------------------------------------------------------

def html_enb1(d):
    c = d["contact"]
    jobs = "".join(f"<div class=rw><b>{e['role']}</b><span>{e['start']} – {e['end']}</span></div>"
                   f"<div><i>{e['company']}</i>, {e['location']}</div>{_li(e['bullets'])}"
                   for e in d["experience"])
    ed = d["education"][0]
    side = (f"<h2>Contact</h2><p>{c['phone']}<br>{c['email']}<br>{c['address']}<br>{c['site']}</p>"
            "<h2>Skills</h2>" +
            "".join(f"<div>{s['name']}</div><div class=lv>{s['level']}</div>" for s in d["skills"])
            + "<h2>Languages</h2>" +
            "".join(f"<p>{x['name']} ({x['level']})</p>" for x in d["languages"]) +
            "<h2>Awards</h2>" +
            "".join(f"<p><b>{r['title']}</b><br>{r['detail']}</p>" for r in d["recognition"]))
    main = (f"<h2>Professional Summary</h2><p>{d['summary']}</p><h2>Work Experience</h2>{jobs}"
            f"<h2>Education</h2><div class=rw><b>{ed['degree']}</b>"
            f"<span>{ed['start']} – {ed['end']}</span></div><div>{ed['school']}</div>")
    css = ("body{margin:0}.band{background:#1f4e5f;color:#fff;padding:10mm 12mm}"
           ".band h1{font-size:24pt}.cols{display:flex}.m{flex:1;padding:4mm 10mm}"
           ".s{width:64mm;background:#eef2f4;padding:4mm 7mm;min-height:250mm}"
           ".rw{display:flex;justify-content:space-between;margin-top:3mm}.lv{color:#557;"
           "font-size:9pt;margin-bottom:2mm}")
    return _page("en", css, f"<div class=band><h1>{d['name']}</h1><div>{d['title']}</div></div>"
                            f"<div class=cols><div class=m>{main}</div><div class=s>{side}</div>"
                            "</div>")


def html_enb2(d):
    c = d["contact"]
    tiles = "".join(f"<div class=t><div class=n>{a['metric']}</div><div>{a['label']}</div></div>"
                    for a in d["achievements"])
    bars = "".join(f"<div class=b><span class=bn>{s['name']}</span><span class=bar></span>"
                   f"<span>{s['level']}</span></div>" for s in d["skills"])
    jobs = "".join(f"<div class=tl><div class=w>{e['start']} — {e['end']}</div><div>"
                   f"<b>{e['role']}</b><div>{e['company']} · {e['location']}</div>" +
                   "".join(f"<div>{b}</div>" for b in e["bullets"]) + "</div></div>"
                   for e in d["experience"])
    ed = d["education"][0]
    langs = "".join(f"<div class=c><div class=o>{x['name']}</div><div>{x['level']}</div></div>"
                    for x in d["languages"])
    body = (f"<h1>{d['name']}</h1><div class=ti>{d['title']}</div>"
            f"<div class=ct><span>✉ {c['email']}</span><span>☎ {c['phone']}</span>"
            f"<span>⌂ {c['address']}</span></div><div class=tiles>{tiles}</div>"
            f"<h2>Profile</h2><p>{d['summary']}</p><h2>Experience</h2>{jobs}"
            f"<h2>Education</h2><div class=tl><div class=w>{ed['start']} — {ed['end']}</div>"
            f"<div><b>{ed['degree']}</b><div>{ed['school']}</div></div></div>"
            f"<h2>Skills</h2>{bars}<h2>Tools</h2><div class=pills>" +
            "".join(f"<span>{t}</span>" for t in d["tools"]) + "</div>"
            f"<h2>Languages</h2><div class=lc>{langs}</div><h2>Awards</h2>" +
            "".join(f"<p>{r['title']} · {r['detail']}</p>" for r in d["recognition"]))
    css = ("body{margin:12mm}h1{font-size:26pt;color:#3a2d6b}.ti{font-size:13pt}"
           ".ct{display:flex;gap:8mm;margin:3mm 0}.tiles{display:flex;gap:6mm;margin:4mm 0}"
           ".t{border:1px solid #c9c2e6;border-radius:3mm;padding:3mm 5mm;text-align:center}"
           ".n{font-size:20pt;font-weight:bold;color:#3a2d6b}h2{color:#3a2d6b;"
           "border-left:4px solid #3a2d6b;padding-left:2mm}.tl{display:flex;gap:6mm;"
           "margin-bottom:3mm}.w{width:30mm;flex:none;color:#666}.b{display:flex;gap:4mm;"
           "align-items:center;margin:1mm 0}.bn{width:40mm}.bar{width:50mm;height:3mm;"
           "background:#3a2d6b;display:inline-block}.pills{display:flex;gap:3mm}"
           ".pills span{border:1px solid #3a2d6b;border-radius:9px;padding:0 3mm}"
           ".lc{display:flex;gap:10mm}.c{text-align:center}.o{border:2px solid #3a2d6b;"
           "border-radius:50%;width:24mm;height:24mm;line-height:24mm}")
    return _page("en", css, body)


def html_arb1(d):
    c = d["contact"]
    jobs = "".join(f"<div class=rw><b>{e['role']}</b><span>{e['start']} – {e['end']}</span></div>"
                   f"<div>{e['company']} | {e['location']}</div>{_li(e['bullets'])}"
                   for e in d["experience"])
    ed = d["education"][0]
    side = ("<div class=ph></div>"
            f"<h2>التواصل</h2><p><bdi dir=ltr>{c['phone']}</bdi><br>{c['email']}<br>"
            f"{c['address']}</p><h2>المهارات</h2>" +
            "".join(f"<div class=rw><span>{s['name']}</span><span>{s['level']}</span></div>"
                    for s in d["skills"]) + "<h2>اللغات</h2>" +
            "".join(f"<div class=rw><span>{x['name']}</span><span>{x['level']}</span></div>"
                    for x in d["languages"]) + "<h2>الدورات</h2>" +
            "".join(f"<p>{r['title']}<br>{r['detail']}</p>" for r in d["recognition"]))
    main = (f"<h1>{d['name']}</h1><div>{d['title']}</div><h2>الملخص المهني</h2>"
            f"<p>{d['summary']}</p><h2>الخبرة المهنية</h2>{jobs}<h2>التعليم</h2>"
            f"<div class=rw><b>{ed['degree']}</b><span>{ed['start']} – {ed['end']}</span></div>"
            f"<div>{ed['school']}</div>")
    css = ("body{margin:0;display:flex}.s{width:66mm;background:#f3efe6;padding:10mm 6mm;"
           "min-height:297mm}.m{flex:1;padding:12mm 9mm}.ph{width:32mm;height:38mm;"
           "background:#d8d2c4;margin:0 auto 4mm;border-radius:2mm}.rw{display:flex;"
           "justify-content:space-between;gap:4mm;margin-top:2mm}")
    return _page("ar", css, f"<div class=s>{side}</div><div class=m>{main}</div>")


# ---- Word -------------------------------------------------------------------------------------

def _text_box(doc, lines):
    """A floating Word text box (VML, what Word writes for compatibility)
    holding `lines` - Word shows it; a plain paragraph walk never sees it."""
    from docx.oxml import parse_xml
    paras = "".join(f'<w:p><w:r><w:rPr>{"<w:b/><w:sz w:val=\"36\"/>" if i == 0 else ""}</w:rPr>'
                    f"<w:t>{t}</w:t></w:r></w:p>" for i, t in enumerate(lines))
    xml = ('<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
           'xmlns:v="urn:schemas-microsoft-com:vml"><w:r><w:pict>'
           '<v:shape id="tb1" type="#_x0000_t202" style="position:absolute;margin-left:0;'
           'margin-top:0;width:420pt;height:60pt;z-index:1" filled="f" stroked="f">'
           f"<v:textbox><w:txbxContent>{paras}</w:txbxContent></v:textbox></v:shape>"
           "</w:pict></w:r></w:p>")
    doc.element.body.insert(0, parse_xml(xml))


def _label_table(doc, rows):
    t = doc.add_table(rows=0, cols=2)
    for label, values in rows:
        r = t.add_row().cells
        r[0].text = label
        values = [values] if isinstance(values, str) else values
        r[1].text = values[0]
        for v in values[1:]:
            r[1].add_paragraph(v)


def docx_enb3(d):
    doc = _doc()
    c = d["contact"]
    _add(doc, "")
    _add(doc, "")
    _add(doc, "PERSONAL INFORMATION", bold=True)
    _label_table(doc, [("Address", c["address"]), ("Telephone", c["phone"]),
                       ("E-mail", c["email"])])
    _add(doc, "PERSONAL STATEMENT", bold=True)
    _add(doc, d["summary"])
    _add(doc, "WORK EXPERIENCE", bold=True)
    for e in d["experience"]:
        _label_table(doc, [("Dates", f"{e['start']} – {e['end']}"),
                           ("Occupation or position held", e["role"]),
                           ("Name and address of employer", f"{e['company']}, {e['location']}"),
                           ("Main activities and responsibilities", e["bullets"])])
    _add(doc, "EDUCATION AND TRAINING", bold=True)
    for e in d["education"]:
        _label_table(doc, [("Dates", f"{e['start']} – {e['end']}"),
                           ("Title of qualification awarded", e["degree"]),
                           ("Name of organisation providing education", e["school"])])
    _add(doc, "PERSONAL SKILLS", bold=True)
    _label_table(doc, [("Mother tongue(s)", "English"),
                       ("Other language(s)", "German – Intermediate"),
                       ("Job-related skills", ", ".join(s["name"] for s in d["skills"])),
                       ("Computer skills", ", ".join(d["tools"]))])
    _add(doc, "ADDITIONAL INFORMATION", bold=True)
    _label_table(doc, [("Certifications", f"{r['title']} – {r['detail']}")
                       for r in d["recognition"]])
    _text_box(doc, [d["name"], d["title"]])
    return doc


def docx_arb2(d):
    doc = _doc()
    c = d["contact"]

    def a(s, bold=False):
        _add(doc, s, rtl=True, bold=bold)

    a(d["name"], True)
    a(d["title"])
    a(f"{c['address']} | {c['phone']} | {c['email']}")
    a("PROFESSIONAL SUMMARY", True)
    a(d["summary"])
    a("الخبرات العملية - Work Experience", True)
    for e in d["experience"]:
        a(f"{e['role']} – {e['company']} – {e['location']}", True)
        a(f"{e['start']} - {e['end']}")
        for b in e["bullets"]:
            a("• " + b)
    a("EDUCATION", True)
    for e in d["education"]:
        a(f"{e['degree']}، {e['school']} ({e['start']} - {e['end']})")
    a("المهارات Skills", True)
    for s in d["skills"]:
        a(f"{s['name']} – {s['level']}")
    a("Technical Tools", True)
    a(", ".join(d["tools"]))
    a("Languages اللغات", True)
    a("العربية: اللغة الأم")
    a("English: Fluent")
    a("Certifications", True)
    for r in d["recognition"]:
        a(f"{r['title']} – {r['detail']}")
    return doc


# ---- plain text -------------------------------------------------------------------------------

def txt_arb3(d):
    c = d["contact"]
    e1, e2 = d["experience"]
    ed = d["education"][0]
    L = [d["name"], d["title"], f"جوال: {c['phone']} - بريد: {c['email']}",
         f"الإقامة: {c['address']}", "", "نبذة:", d["summary"], "", "الخبرات:",
         f"1) {e1['role']} في {e1['company']} - {e1['location']} ({e1['start']} - {e1['end']})"]
    L += [f"- {b}" for b in e1["bullets"]]
    L += [f"2) {e2['role']} في {e2['company']} - {e2['location']} ({e2['start']} - {e2['end']})"]
    L += [f"- {b}" for b in e2["bullets"]]
    L += ["", "التعليم:", f"{ed['degree']} - {ed['school']} - {ed['start']} إلى {ed['end']}", "",
          "المهارات: " + "، ".join(s["name"] for s in d["skills"]),
          "البرامج: " + "، ".join(d["tools"]),
          "اللغات: العربية (اللغة الأم)، الإنجليزية (جيد)", "", "الشهادات:"]
    L += [f"- {r['title']}، {r['detail']}" for r in d["recognition"]]
    L += ["", "مع خالص التحية"]
    return "\n".join(L)


FILES = {"enb1": "pdf", "enb2": "pdf", "enb3": "docx", "arb1": "pdf", "arb2": "docx",
         "arb3": "txt"}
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
