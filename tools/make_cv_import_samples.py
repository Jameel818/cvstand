"""Eight FICTIONAL sample CVs in layouts that are NOT CVStand's, for measuring
the rule-based import honestly (Stage 2b, 2026-11-30).

    venv/Scripts/python tools/make_cv_import_samples.py

Every person, employer, school, address, email (example.* domains) and phone
number (555 blocks) is invented. The files are written to and committed in
tests/fixtures/cv_import_samples/, so tests and the accuracy tool need no Chromium; re-run it
only to change a sample (Chromium for the PDFs, python-docx for Word).
`EXPECTED` is what a perfect reader would fill; it is written out as
expected.json. Levels in it are CVStand's own words.

  en1 PDF   two columns, shaded sidebar, CAPS headings
  en2 DOCX  table layout, dates in the LEFT column
  en3 TXT   pasted style: "=== HEADING ===", mixed bullet symbols, labels
  en4 PDF   one column, dates in a left gutter, arrow bullets
  ar1 PDF   one column, figures strip under the name
  ar2 DOCX  one table, two columns (sidebar cell + main cell)
  ar3 DOCX  table layout, dates in their own column
  ar4 TXT   pasted style, mixed bullet symbols, labelled contact lines
Stage 2d (2026-12-02), the three families the first blind set showed weakest:
  ar5 PDF   Arabic, bilingual headings ("Experience / الخبرات"), "Skills:", unmarked figure tiles
  ar6 DOCX  Arabic, English headings ("WORK EXPERIENCE", "Technical Skills:")
  en5 DOCX  Europass label | value tables
  ar7 PDF   Europass label | value tables, Arabic
  en6 TXT   numbered jobs "1) Role at Company, Place (dates)", "Heading:" lines
  ar8 DOCX  numbered jobs "1) role في company، place (dates)", "Heading:" lines

    venv/Scripts/python tools/make_cv_import_samples.py ar5 ar6   # only these files
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "cv_import_samples"


def job(role, company, location, start, end, *bullets):
    return {"role": role, "company": company, "location": location, "start": start, "end": end,
            "bullets": list(bullets)}


def edu(degree, school, start, end):
    return {"degree": degree, "school": school, "start": start, "end": end}


def lv(*pairs):
    return [{"name": n, "level": lvl} for n, lvl in pairs]


def aw(*pairs):
    return [{"title": t, "detail": d} for t, d in pairs]


def chips(*pairs):
    return [{"metric": m, "label": lab} for m, lab in pairs]


def person(name, title, email, phone, address, summary, *, site="", experience=(), education=(),
           skills=(), tools=(), languages=(), recognition=(), achievements=()):
    return {"name": name, "title": title,
            "contact": {"email": email, "phone": phone, "address": address, "site": site},
            "summary": summary, "experience": list(experience), "education": list(education),
            "skills": list(skills), "tools": list(tools), "languages": list(languages),
            "recognition": list(recognition), "achievements": list(achievements),
            "references": []}


EXPECTED = {
    "en1": person(
        "Tamsin Okafor", "Operations Manager", "tamsin.okafor@example.com", "+1 555 0113 482",
        "Harrowgate Falls", "Operations manager who turns messy warehouse floors into calm, "
        "measured ones. Twelve years across retail and cold-chain logistics.",
        experience=[
            job("Operations Manager", "Veltrane Logistics", "Harrowgate Falls", "March 2020",
                "Present", "Cut order picking errors by a third in the first year.",
                "Led a team of 28 across two shifts."),
            job("Shift Supervisor", "Coldwell Foods", "Mapleton", "June 2015", "February 2020",
                "Introduced a handover checklist now used on every site.",
                "Trained 14 new starters each season.")],
        education=[edu("BSc Supply Chain Management", "University of Westmere", "2011", "2014")],
        skills=lv(("Process Mapping", ""), ("Inventory Control", ""), ("Team Coaching", ""),
                  ("Vendor Negotiation", "")),
        languages=lv(("English", "Native"), ("French", "Conversational")),
        recognition=aw(("Lean Practitioner Certificate", "Institute of Operations, 2019"))),
    "en2": person(
        "Devlin Marsh", "Senior Accountant", "devlin.marsh@example.org", "(555) 014-7730",
        "Port Ellery", "Chartered accountant focused on clean month-end closes and plain-language "
        "reporting for non-finance leaders.",
        experience=[
            job("Senior Accountant", "Brightwater Holdings", "Port Ellery", "2019", "Present",
                "Shortened month-end close from nine days to four.",
                "Mentored three junior accountants."),
            job("Accountant", "Sorrel & Pike", "Dunmore", "2015", "2019",
                "Prepared statutory accounts for forty small firms.")],
        education=[edu("BA Accounting and Finance", "Dunmore College", "2011", "2014")],
        skills=lv(("Financial Reporting", "Expert"), ("Budget Forecasting", "Advanced"),
                  ("Audit Preparation", "Proficient")),
        tools=["Xero", "SAP", "Power BI"],
        languages=lv(("English", "Native"), ("Spanish", "Basic")),
        recognition=aw(("Chartered Accountant", "National Accounting Board, 2017"))),
    "en3": person(
        "Priyanka Vale", "Digital Marketing Specialist", "p.vale@example.net", "555-0199-204",
        "Quillbrook", "Marketer who likes numbers as much as headlines. I plan, test and report "
        "campaigns for small consumer brands.", site="priyankavale.example.com",
        experience=[
            job("Digital Marketing Specialist", "Lumen Orchard", "Quillbrook", "Jan 2022",
                "Present", "Grew newsletter sign-ups from 2,000 to 11,000.",
                "Ran A/B tests on every paid campaign."),
            job("Marketing Assistant", "Fernway Studio", "Quillbrook", "Sep 2019", "Dec 2021",
                "Scheduled social content for six clients.")],
        education=[edu("Diploma in Marketing", "Quillbrook Institute", "2017", "2019")],
        skills=lv(("SEO", "Advanced"), ("Email Marketing", "Expert"),
                  ("Copywriting", "Proficient")),
        tools=["Google Analytics", "Mailchimp", "Canva"],
        languages=lv(("English", "Fluent"), ("Hindi", "Native")),
        recognition=aw(("Google Ads Search Certification", "2023")),
        achievements=chips(("15+", "Brand Campaigns"), ("40%", "Open Rate"),
                           ("$250K", "Ad Budget Managed"))),
    "en4": person(
        "Rowan Castellane", "Registered Nurse", "rowan.castellane@example.com", "+44 5550 118822",
        "Ashby Cross", "Ward nurse with a calm manner and a strong record in patient education "
        "and discharge planning.",
        experience=[
            job("Charge Nurse", "St Aldric Hospital", "Ashby Cross", "2021", "Present",
                "Coordinate care for a 30-bed medical ward.",
                "Reduced repeat admissions through discharge coaching."),
            job("Staff Nurse", "Millbank Clinic", "Linden", "2017", "2021",
                "Ran the weekly diabetes education group.")],
        education=[edu("BSc Nursing", "Linden University", "2014", "2017")],
        skills=lv(("Patient Assessment", ""), ("Wound Care", ""), ("Care Planning", ""),
                  ("Triage", "")),
        languages=lv(("English", "Native"), ("Welsh", "Conversational")),
        recognition=aw(("Advanced Life Support", "Resuscitation Council, 2022"))),
    "ar1": person(
        "هالة منصور الزين", "مهندسة معمارية", "hala.alzein@example.com", "+962 7 5550 1234",
        "إربد", "مهندسة معمارية تهتم بالمباني التعليمية وتكاليف التشغيل المنخفضة، مع خبرة في "
        "إدارة المواقع.",
        experience=[
            job("مهندسة معمارية أولى", "مكتب رواق للتصميم", "إربد", "2019", "حتى الآن",
                "قادت تصميم ثلاث مدارس حكومية.", "خفّضت استهلاك الطاقة في المشاريع بنسبة الربع."),
            job("مهندسة موقع", "شركة أعمدة للمقاولات", "الزرقاء", "2015", "2019",
                "أشرفت على تنفيذ مجمّع سكني من ستين وحدة.")],
        education=[edu("بكالوريوس هندسة العمارة", "جامعة الوادي", "2010", "2015")],
        skills=lv(("التصميم المستدام", "خبير"), ("إدارة المواقع", "متقدم"),
                  ("إعداد جداول الكميات", "متمكن")),
        languages=lv(("العربية", "اللغة الأم"), ("الإنجليزية", "بطلاقة")),
        recognition=aw(("شهادة الأبنية الخضراء", "المجلس الأهلي للبناء، 2021")),
        achievements=chips(("+٢٠٠", "مشروع"), ("+١٢", "سنة خبرة"))),
    "ar2": person(
        "طارق عبد الرحيم", "محلل بيانات", "tareq.ar@example.org", "0555 018 2244", "الدمام",
        "محلل بيانات يحوّل الأرقام المتفرقة إلى تقارير واضحة تساعد على القرار.",
        experience=[
            job("محلل بيانات", "شركة منارة للتقنية", "الدمام", "يناير 2021", "حتى الآن",
                "بنى لوحة متابعة أسبوعية يستخدمها قسم المبيعات.",
                "اختصر إعداد التقرير الشهري من يومين إلى ساعتين."),
            job("محلل مبتدئ", "مؤسسة سنابل التجارية", "الخبر", "مارس 2018", "ديسمبر 2020",
                "نظّف بيانات العملاء ووحّد سجلاتها.")],
        education=[edu("بكالوريوس نظم المعلومات", "جامعة الساحل", "2013", "2017")],
        skills=lv(("تحليل البيانات", "خبير"), ("إعداد التقارير", "متقدم"),
                  ("النمذجة الإحصائية", "متمكن")),
        tools=["Excel", "SQL", "Tableau"],
        languages=lv(("العربية", "اللغة الأم"), ("الإنجليزية", "محادثة")),
        recognition=aw(("دورة تحليل البيانات المتقدمة", "أكاديمية الأفق، 2022"))),
    "ar3": person(
        "ريم الحداد", "معلمة لغة عربية", "reem.haddad@example.com", "+20 555 010 7788",
        "المنصورة", "معلمة للمرحلة الإعدادية تعتمد القراءة الحرة ومسرحة الدروس لتقوية التعبير.",
        experience=[
            job("معلمة أولى", "مدرسة النخيل الخاصة", "المنصورة", "2020", "حتى الآن",
                "أسست نادي القراءة الأسبوعي.", "رفعت نسبة النجاح في مادة التعبير."),
            job("معلمة", "مدرسة الجسر", "طنطا", "2016", "2020",
                "أعدت بنك أسئلة للصف الثالث الإعدادي.")],
        education=[edu("ليسانس اللغة العربية وآدابها", "جامعة الدلتا الأهلية", "2012", "2016")],
        skills=lv(("إدارة الصف", ""), ("تصميم الاختبارات", ""), ("التعلم النشط", "")),
        languages=lv(("العربية", "اللغة الأم"), ("الفرنسية", "أساسي")),
        recognition=aw(("دبلوم التعلم النشط", "مركز المعرفة للتدريب، 2019"))),
    "ar4": person(
        "ماهر يوسف قاسم", "مدير مبيعات", "maher.qasem@example.net", "+971 55 555 9090", "العين",
        "مدير مبيعات بخبرة في بناء فرق صغيرة وتحقيق أهداف ربع سنوية واقعية.",
        experience=[
            job("مدير مبيعات", "شركة الواحة للتوزيع", "العين", "2018", "حتى الآن",
                "رفع المبيعات السنوية بنسبة الثلث.", "درّب فريقاً من تسعة مندوبين."),
            job("مندوب مبيعات", "مؤسسة الرمال", "أبوظبي", "2014", "2018",
                "كسب أربعين عميلاً جديداً.")],
        education=[edu("بكالوريوس إدارة الأعمال", "كلية المدينة", "2009", "2013")],
        skills=lv(("التفاوض", "خبير"), ("إدارة العملاء", "متقدم"), ("التخطيط", "متمكن")),
        languages=lv(("العربية", "اللغة الأم"), ("الإنجليزية", "بطلاقة")),
        recognition=aw(("شهادة إدارة المبيعات", "معهد التسويق الخليجي، 2020")),
        achievements=chips(("+٩", "مندوبين"), ("35%", "نمو المبيعات"))),
    # ---- Stage 2d tuning samples (2026-12-02): the three weak families ----------------
    "ar5": person(
        "سلمى فؤاد العطار", "أخصائية موارد بشرية", "salma.attar@example.com", "+966 55 555 3107",
        "الطائف", "أخصائية موارد بشرية تهتم بتجربة الموظف من أول مقابلة حتى آخر يوم عمل.",
        experience=[
            job("أخصائية موارد بشرية أولى", "شركة الريم للخدمات", "الطائف", "2020", "حتى الآن",
                "أعدت سياسة الإجازات الجديدة للشركة.",
                "خفضت مدة التوظيف من ستة أسابيع إلى ثلاثة."),
            job("منسقة توظيف", "مجموعة البيان التجارية", "جدة", "2016", "2020",
                "نظمت أكثر من مئة مقابلة شهرياً.")],
        education=[edu("بكالوريوس إدارة الموارد البشرية", "جامعة الحجاز", "2011", "2015")],
        skills=lv(("التوظيف والاختيار", "خبير"), ("تخطيط القوى العاملة", "متقدم"),
                  ("علاقات الموظفين", "متمكن")),
        languages=lv(("العربية", "اللغة الأم"), ("الإنجليزية", "بطلاقة")),
        recognition=aw(("شهادة أخصائي موارد بشرية معتمد", "جمعية الإدارة، 2019")),
        achievements=chips(("١٢", "سنة خبرة"), ("٣٠٠", "موظف جديد"))),
    "ar6": person(
        "يوسف ناصر الخطيب", "مهندس شبكات", "yousef.khatib@example.org", "+962 79 555 4418",
        "عمّان", "مهندس شبكات يحب الشبكات البسيطة التي لا يلاحظها أحد لأنها لا تتعطل.",
        experience=[
            job("مهندس شبكات أول", "شركة الأفق للاتصالات", "عمّان", "2019", "حتى الآن",
                "صمم شبكة الفروع الجديدة في ثلاث مدن.",
                "خفض انقطاع الخدمة إلى أقل من ساعة شهرياً."),
            job("فني شبكات", "مؤسسة الجسر الرقمي", "إربد", "2015", "2019",
                "ركّب وأدار أكثر من مئتي جهاز توجيه.")],
        education=[edu("بكالوريوس هندسة الاتصالات", "جامعة السهل التقنية", "2010", "2015")],
        skills=lv(("إعداد الشبكات", ""), ("أمن الشبكات", ""), ("مراقبة الأداء", "")),
        languages=lv(("العربية", "اللغة الأم"), ("الإنجليزية", "بطلاقة")),
        recognition=aw(("شهادة مهندس شبكات معتمد", "2018"))),
    "en5": person(
        "Ilaria Fennimore", "Logistics Coordinator", "ilaria.fennimore@example.net",
        "+39 555 018 4421", "Via Torrebella 22, Castelmare", "",
        experience=[
            job("Logistics Coordinator", "Porto Nuovo Freight", "Castelmare", "May 2019", "Present",
                "Planned weekly routes for 30 delivery vans.",
                "Cut fuel costs by 12% through quarterly route reviews."),
            job("Warehouse Administrator", "Delta Packaging", "Rivalta", "September 2014",
                "April 2019", "Kept stock records for 4,000 product lines.")],
        education=[edu("BSc Economics and Management", "University of Castelmare", "2010",
                       "2014")],
        skills=lv(("Route planning", ""), ("Stock control", ""), ("Supplier coordination", "")),
        tools=["SAP", "Excel", "Power BI"],
        languages=lv(("Italian", "Native"), ("English", "Fluent"), ("French", "Conversational")),
        recognition=aw(("Certified Logistics Associate", "2018"))),
    "ar7": person(
        "نادين سمير حداد", "مسؤولة تسويق", "nadine.haddad@example.com", "+961 3 555 207",
        "شارع الكرمة 9، طرابلس", "",
        experience=[
            job("مسؤولة تسويق", "شركة الميناء للأغذية", "طرابلس", "2018", "حتى الآن",
                "أطلقت حملتين سنويتين للعلامة التجارية.",
                "أدارت صفحات الشركة على وسائل التواصل."),
            job("منسقة مبيعات", "مؤسسة الأرز التجارية", "جبيل", "2014", "2018",
                "تابعت طلبات ستين متجراً.")],
        education=[edu("بكالوريوس إدارة الأعمال", "جامعة الشمال", "2010", "2014")],
        skills=lv(("تخطيط الحملات", ""), ("إدارة الميزانيات", "")),
        tools=["Canva", "Excel"],
        languages=lv(("العربية", "اللغة الأم"), ("الإنجليزية", "محادثة"),
                     ("الفرنسية", "بطلاقة"))),
    "en6": person(
        "Marcus Ellery-Dunn", "Civil Engineer", "m.ellerydunn@example.com", "+1 555 0142 337",
        "Ferrisvale", "Civil engineer with eight years on bridges and drainage schemes. I like "
        "tidy site diaries and early warnings.",
        experience=[
            job("Site Engineer", "Calder Bridgeworks", "Ferrisvale", "2019", "Present",
                "Supervised the deck pour for a 60 m footbridge.",
                "Kept the site diary used in two claims reviews."),
            job("Graduate Engineer", "Northgate Civils", "Amberley", "2016", "2019",
                "Designed culvert upgrades for six rural roads.")],
        education=[edu("BEng Civil Engineering", "Amberley Polytechnic", "2012", "2016")],
        skills=lv(("Drainage design", ""), ("Site supervision", ""), ("Quantity take-off", "")),
        tools=["AutoCAD", "Civil 3D", "MS Project"],
        languages=lv(("English", "Native"), ("Polish", "Conversational")),
        recognition=aw(("Site Safety Passport", "2020"), ("Temporary Works Coordinator", "2022"))),
    "ar8": person(
        "خالد عمر الشامي", "محاسب قانوني", "khaled.shami@example.com", "055 555 3390", "الرياض",
        "محاسب قانوني بخبرة عشر سنوات في التدقيق الداخلي وإعداد القوائم المالية.",
        experience=[
            job("محاسب أول", "شركة النخبة القابضة", "الرياض", "2018", "حتى الآن",
                "يعد القوائم المالية الفصلية.", "قاد مشروع الانتقال إلى نظام محاسبي جديد."),
            job("محاسب", "مكتب الدقة للتدقيق", "الخبر", "2013", "2018",
                "دقق حسابات أكثر من خمسين عميلاً.")],
        education=[edu("بكالوريوس المحاسبة", "جامعة الشرق", "2009", "2013")],
        skills=lv(("التدقيق الداخلي", "خبير"), ("إعداد الميزانيات", "متقدم"),
                  ("التحليل المالي", "متمكن")),
        tools=["Excel", "Oracle", "QuickBooks"],
        languages=lv(("العربية", "اللغة الأم"), ("الإنجليزية", "محادثة")),
        recognition=aw(("زمالة المحاسبين القانونيين", "2017"))),
}


# ---- PDF (HTML printed by Chromium) ----------------------------------------------------

def _li(items):
    return "<ul>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>"


def _page(lang, css, body):
    direction = "rtl" if lang == "ar" else "ltr"
    return (f"<!doctype html><html lang={lang} dir={direction}><meta charset=utf-8><style>"
            "@page{size:A4;margin:0}body{font:10.5pt Arial}h1{margin:0}"
            "h2{font-size:12pt;margin:5mm 0 2mm}h3{margin:2mm 0 0;font-size:11pt}"
            f"{css}</style><body>{body}</body></html>")


def html_en1(d):
    c = d["contact"]
    side = (f"<h2>CONTACT</h2><p>{c['phone']}<br>{c['email']}<br>{c['address']}</p>"
            "<h2>CORE COMPETENCIES</h2>" + _li(s["name"] for s in d["skills"]) +
            "<h2>LANGUAGES</h2>" +
            "".join(f"<p>{x['name']} ({x['level']})</p>" for x in d["languages"]))
    jobs = "".join(f"<h3>{e['role']}</h3><div>{e['company']} | {e['location']}</div>"
                   f"<div class=d>{e['start']} – {e['end']}</div>{_li(e['bullets'])}"
                   for e in d["experience"])
    ed = d["education"][0]
    main = (f"<h1>{d['name'].upper()}</h1><div>{d['title']}</div>"
            f"<h2>PROFILE</h2><p>{d['summary']}</p><h2>EMPLOYMENT HISTORY</h2>{jobs}"
            f"<h2>EDUCATION</h2><h3>{ed['degree']}</h3><div>{ed['school']}</div>"
            f"<div class=d>{ed['start']} – {ed['end']}</div><h2>CERTIFICATIONS</h2>" +
            "".join(f"<p>{r['title']} — {r['detail']}</p>" for r in d["recognition"]))
    return _page("en", "body{display:flex;margin:0}.s{width:62mm;background:#e9eef2;"
                 "padding:12mm 6mm;min-height:297mm}.m{flex:1;padding:12mm 9mm}.d{color:#667}",
                 f"<div class=s>{side}</div><div class=m>{main}</div>")


def _row(when, what):
    return f"<div class=r><div class=w>{when}</div><div>{what}</div></div>"


def html_en4(d):
    c = d["contact"]
    jobs = "".join(_row(f"{e['start']} - {e['end']}",
                        f"<b>{e['role']}</b><br>{e['company']}, {e['location']}" +
                        "".join(f"<div>▸ {b}</div>" for b in e["bullets"]))
                   for e in d["experience"])
    ed = d["education"][0]
    body = (f"<h1>{d['name']}</h1><div>{d['title']}</div>"
            f"<div>{c['address']} · {c['phone']} · {c['email']}</div>"
            f"<h2>Personal Statement</h2><p>{d['summary']}</p><h2>Career History</h2>{jobs}"
            "<h2>Education and Training</h2>" +
            _row(f"{ed['start']} - {ed['end']}", f"<b>{ed['degree']}</b><br>{ed['school']}") +
            "<h2>Clinical Skills</h2><p>" + " • ".join(s["name"] for s in d["skills"]) + "</p>"
            "<h2>Certificates</h2>" +
            "".join(f"<p>{r['title']}, {r['detail']}</p>" for r in d["recognition"]) +
            "<h2>Languages</h2><p>" +
            ", ".join(f"{x['name']}: {x['level']}" for x in d["languages"]) + "</p>"
            "<h2>Volunteering</h2><p>Weekend first-aid cover at community runs.</p>"
            "<h2>Interests</h2><p>Open-water swimming and choir.</p>")
    return _page("en", ".r{display:flex;gap:8mm;margin-bottom:4mm}.w{width:32mm;flex:none}"
                 "body{margin:14mm}h2{border-bottom:1px solid #999}", body)


def html_ar1(d):
    c = d["contact"]
    jobs = "".join(f"<h3>{e['role']}</h3><div>{e['company']}، {e['location']}</div>"
                   f"<div>{e['start']} – {e['end']}</div>{_li(e['bullets'])}"
                   for e in d["experience"])
    ed = d["education"][0]
    figures = "".join(f"<div>{a['metric']} {a['label']}</div>" for a in d["achievements"])
    body = (f"<h1>{d['name']}</h1><div>{d['title']}</div>"
            f"<div>البريد الإلكتروني: <bdi>{c['email']}</bdi></div>"
            f"<div>الهاتف: <bdi dir=ltr>{c['phone']}</bdi></div><div>العنوان: {c['address']}</div>"
            f"<div class=k>{figures}</div>"
            f"<h2>نبذة تعريفية</h2><p>{d['summary']}</p><h2>المسيرة المهنية</h2>{jobs}"
            f"<h2>المؤهلات الأكاديمية</h2><h3>{ed['degree']}</h3><div>{ed['school']}</div>"
            f"<div>{ed['start']} – {ed['end']}</div><h2>القدرات والمهارات</h2>" +
            _li(f"{s['name']}: {s['level']}" for s in d["skills"]) + "<h2>اللغات</h2>" +
            _li(f"{x['name']}: {x['level']}" for x in d["languages"]) +
            "<h2>الشهادات المعتمدة</h2>" +
            "".join(f"<p>{r['title']} — {r['detail']}</p>" for r in d["recognition"]) +
            "<h2>الأعمال التطوعية</h2><p>متطوعة في ترميم مكتبة الحي.</p>")
    return _page("ar", "body{margin:14mm}.k{display:flex;gap:14mm;margin:4mm 0;font-weight:bold}",
                 body)


def html_ar5(d):
    """Arabic CV, BILINGUAL headings ("Experience / الخبرات"), an English-only one,
    "Skills:" with a colon, a row of figure tiles with no + or %."""
    c = d["contact"]
    jobs = "".join(f"<h3>{e['role']}</h3><div>{e['company']}، {e['location']}</div>"
                   f"<div>{e['start']} – {e['end']}</div>{_li(e['bullets'])}"
                   for e in d["experience"])
    ed = d["education"][0]
    tiles = "".join(f"<div class=t><b>{a['metric']}</b><div>{a['label']}</div></div>"
                    for a in d["achievements"])
    body = (f"<h1>{d['name']}</h1><div>{d['title']}</div>"
            f"<div><bdi>{c['email']}</bdi> | <bdi dir=ltr>{c['phone']}</bdi> | {c['address']}</div>"
            f"<div class=k>{tiles}</div>"
            f"<h2>Profile / الملف الشخصي</h2><p>{d['summary']}</p>"
            f"<h2>Experience / الخبرات</h2>{jobs}"
            f"<h2>EDUCATION</h2><h3>{ed['degree']}</h3><div>{ed['school']}</div>"
            f"<div>{ed['start']} – {ed['end']}</div>"
            "<h2>Skills:</h2>" + _li(f"{s['name']} – {s['level']}" for s in d["skills"]) +
            "<h2>Languages | اللغات</h2>" +
            "".join(f"<p>{x['name']} ({x['level']})</p>" for x in d["languages"]) +
            "<h2>Training &amp; Certificates / الدورات والشهادات</h2>" +
            "".join(f"<p>{r['title']} — {r['detail']}</p>" for r in d["recognition"]))
    return _page("ar", "body{margin:14mm}.k{display:flex;gap:12mm;margin:4mm 0}"
                 ".t{text-align:center}.t b{font-size:16pt}", body)


def _kv_table(rows):
    return ("<table>" + "".join(f"<tr><td class=l>{k}</td><td>{v}</td></tr>" for k, v in rows)
            + "</table>")


def html_ar7(d):
    """Europass-style CV in Arabic: label | value rows in a two-column table."""
    c = d["contact"]
    parts = ["<h1>السيرة الذاتية</h1><h2>المعلومات الشخصية</h2>",
             _kv_table([("الاسم", d["name"]), ("العنوان", c["address"]),
                        ("الهاتف", f"<bdi dir=ltr>{c['phone']}</bdi>"),
                        ("البريد الإلكتروني", f"<bdi>{c['email']}</bdi>"),
                        ("الجنسية", "لبنانية"), ("تاريخ الميلاد", "1992/05/03")]),
             "<h2>الوظيفة المطلوبة</h2>", _kv_table([("المجال المهني", d["title"])]),
             "<h2>الخبرة المهنية</h2>"]
    sectors = ["الصناعات الغذائية", "تجارة الجملة"]
    for e, sec in zip(d["experience"], sectors):
        parts.append(_kv_table([("التواريخ", f"{e['start']} – {e['end']}"),
                                ("المهنة أو المنصب", e["role"]),
                                ("الأنشطة والمسؤوليات الرئيسية", "<br>".join(e["bullets"])),
                                ("اسم وعنوان صاحب العمل", f"{e['company']}، {e['location']}"),
                                ("نوع النشاط أو القطاع", sec)]))
    ed = d["education"][0]
    parts += ["<h2>التعليم والتدريب</h2>",
              _kv_table([("التواريخ", f"{ed['start']} – {ed['end']}"),
                         ("المؤهل الممنوح", ed["degree"]),
                         ("المواد الرئيسية", "التسويق، المحاسبة، الإحصاء"),
                         ("اسم ونوع المؤسسة التعليمية", ed["school"])]),
              "<h2>المهارات والكفاءات الشخصية</h2>",
              _kv_table([("اللغة الأم", "العربية"),
                         ("لغات أخرى", "الإنجليزية – B2، الفرنسية – C1"),
                         ("المهارات التنظيمية", "، ".join(s["name"] for s in d["skills"])),
                         ("مهارات الحاسوب", "، ".join(d["tools"])),
                         ("رخصة القيادة", "فئة B")])]
    return _page("ar", "body{margin:14mm}table{border-collapse:collapse;width:100%;"
                 "margin-bottom:4mm}td{vertical-align:top;padding:1mm 2mm}"
                 ".l{width:50mm;color:#555;border-left:1px solid #99a}", "".join(parts))


# ---- Word -------------------------------------------------------------------------------

def _doc():
    from docx import Document
    d = Document()
    d.core_properties.author = d.core_properties.last_modified_by = "sample"
    return d


def _add(holder, text, *, rtl=False, bold=False):
    from docx.oxml.ns import qn
    p = holder.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    if rtl:
        pr = p._p.get_or_add_pPr()
        pr.append(pr.makeelement(qn("w:bidi"), {}))
        rpr = run._r.get_or_add_rPr()
        rpr.append(rpr.makeelement(qn("w:rtl"), {}))
    return p


def _dated_table(doc, rows):
    """rows of (left cell text, [right cell paragraphs])."""
    t = doc.add_table(rows=len(rows), cols=2)
    for i, (left, lines) in enumerate(rows):
        t.cell(i, 0).text = left
        cell = t.cell(i, 1)
        cell.text = lines[0]
        for line in lines[1:]:
            cell.add_paragraph(line)


def docx_en2(d):
    doc = _doc()
    c = d["contact"]
    _add(doc, d["name"], bold=True)
    _add(doc, d["title"])
    _add(doc, f"E: {c['email']}  |  T: {c['phone']}  |  {c['address']}")

    def table(head, rows):
        _add(doc, head, bold=True)
        _dated_table(doc, rows)

    _add(doc, "EXECUTIVE SUMMARY", bold=True)
    _add(doc, d["summary"])
    table("PROFESSIONAL BACKGROUND",
          [(f"{e['start']} – {e['end']}",
            [e["role"], f"{e['company']}, {e['location']}"] + ["• " + b for b in e["bullets"]])
           for e in d["experience"]])
    table("ACADEMIC QUALIFICATIONS",
          [(f"{e['start']} – {e['end']}", [e["degree"], e["school"]]) for e in d["education"]])
    table("KEY SKILLS", [(s["name"], [s["level"]]) for s in d["skills"]])
    _add(doc, "IT SKILLS", bold=True)
    _add(doc, ", ".join(d["tools"]))
    table("LANGUAGES", [(x["name"], [x["level"]]) for x in d["languages"]])
    _add(doc, "PROFESSIONAL CERTIFICATIONS", bold=True)
    for r in d["recognition"]:
        _add(doc, f"{r['title']} – {r['detail']}")
    return doc


def docx_ar2(d):
    doc = _doc()
    c = d["contact"]
    t = doc.add_table(rows=1, cols=2)
    side, main = t.cell(0, 0), t.cell(0, 1)

    def a(holder, s, bold=False):
        _add(holder, s, rtl=True, bold=bold)

    a(side, "بيانات الاتصال", True)
    for line in (c["phone"], c["email"], c["address"]):
        a(side, line)
    a(side, "المهارات الشخصية والتقنية", True)
    for s in d["skills"]:
        a(side, f"{s['name']} ({s['level']})")
    a(side, "البرامج المستخدمة", True)
    a(side, "، ".join(d["tools"]))
    a(side, "اللغات", True)
    for x in d["languages"]:
        a(side, f"{x['name']} - {x['level']}")
    a(main, d["name"], True)
    a(main, d["title"])
    a(main, "نبذة شخصية", True)
    a(main, d["summary"])
    a(main, "الخبرات العملية", True)
    for e in d["experience"]:
        a(main, f"{e['role']} | {e['company']} | {e['location']}", True)
        a(main, f"{e['start']} - {e['end']}")
        for b in e["bullets"]:
            a(main, "• " + b)
    a(main, "المؤهلات العلمية", True)
    for e in d["education"]:
        a(main, e["degree"])
        a(main, e["school"])
        a(main, f"{e['start']} - {e['end']}")
    a(main, "الدورات التدريبية", True)
    for r in d["recognition"]:
        a(main, f"{r['title']} - {r['detail']}")
    return doc


def docx_ar3(d):
    doc = _doc()
    c = d["contact"]

    def a(s, bold=False):
        _add(doc, s, rtl=True, bold=bold)

    a(d["name"], True)
    a(d["title"])
    a(f"الجوال: {c['phone']}")
    a(f"البريد: {c['email']}")
    a(f"السكن: {c['address']}")
    a("الهدف الوظيفي", True)
    a(d["summary"])
    a("الخبرة العملية", True)
    _dated_table(doc, [(f"{e['start']} – {e['end']}",
                        [e["role"], f"{e['company']} – {e['location']}"] +
                        ["- " + b for b in e["bullets"]]) for e in d["experience"]])
    a("التعليم", True)
    _dated_table(doc, [(f"{e['start']} – {e['end']}", [e["degree"], e["school"]])
                       for e in d["education"]])
    a("المهارات", True)
    for s in d["skills"]:
        a("✓ " + s["name"])
    a("اللغات", True)
    a("، ".join(f"{x['name']}: {x['level']}" for x in d["languages"]))
    a("الشهادات", True)
    for r in d["recognition"]:
        a(f"{r['title']} — {r['detail']}")
    return doc


def _kv_rows(doc, rows, *, rtl=False):
    """A Europass label | value table; a value with a newline is several paragraphs."""
    t = doc.add_table(rows=len(rows), cols=2)
    for i, (k, v) in enumerate(rows):
        t.cell(i, 0).text = k
        cell = t.cell(i, 1)
        lines = v.split("\n")
        cell.text = lines[0]
        for line in lines[1:]:
            cell.add_paragraph(line)
    return t


def docx_en5(d):
    """Europass-style CV in English: section headings, then label | value rows."""
    doc = _doc()
    c = d["contact"]
    _add(doc, "Europass Curriculum Vitae", bold=True)
    _add(doc, "Personal information", bold=True)
    _kv_rows(doc, [("First name(s) / Surname(s)", d["name"]), ("Address", c["address"]),
                   ("Telephone(s)", c["phone"]), ("E-mail", c["email"]),
                   ("Nationality", "Italian"), ("Date of birth", "14/03/1990")])
    _kv_rows(doc, [("Desired employment / Occupational field", d["title"])])
    _add(doc, "Work experience", bold=True)
    sectors = ["Freight and logistics", "Packaging manufacture"]
    for e, sec in zip(d["experience"], sectors):
        _kv_rows(doc, [("Dates", f"{e['start']} – {e['end']}"),
                       ("Occupation or position held", e["role"]),
                       ("Main activities and responsibilities", "\n".join(e["bullets"])),
                       ("Name and address of employer", f"{e['company']}, {e['location']}"),
                       ("Type of business or sector", sec)])
    ed = d["education"][0]
    _add(doc, "Education and training", bold=True)
    _kv_rows(doc, [("Dates", f"{ed['start']} – {ed['end']}"),
                   ("Title of qualification awarded", ed["degree"]),
                   ("Principal subjects/occupational skills covered",
                    "Operations, statistics, accounting"),
                   ("Name and type of organisation providing education and training",
                    ed["school"])])
    _add(doc, "Personal skills and competences", bold=True)
    _kv_rows(doc, [("Mother tongue(s)", "Italian"),
                   ("Other language(s)", "English"), ("Self-assessment", "C1 Proficient user"),
                   ("Other language(s)", "French"), ("Self-assessment", "B1 Independent user"),
                   ("Organisational skills and competences",
                    "; ".join(s["name"] for s in d["skills"])),
                   ("Computer skills and competences", ", ".join(d["tools"])),
                   ("Driving licence", "B"),
                   ("Certificates", ", ".join(f"{r['title']}, {r['detail']}"
                                              for r in d["recognition"]))])
    return doc


def docx_ar6(d):
    """Arabic CV with ENGLISH headings, one typed "Heading:"."""
    doc = _doc()
    c = d["contact"]

    def a(s, bold=False):
        _add(doc, s, rtl=True, bold=bold)

    a(d["name"], True)
    a(d["title"])
    a(f"Mobile: {c['phone']}")
    a(f"Email: {c['email']}")
    a(f"العنوان: {c['address']}")
    a("PROFILE", True)
    a(d["summary"])
    a("WORK EXPERIENCE", True)
    for e in d["experience"]:
        a(f"{e['role']} – {e['company']}، {e['location']}", True)
        a(f"{e['start']} – {e['end']}")
        for b in e["bullets"]:
            a("- " + b)
    a("EDUCATION", True)
    for e in d["education"]:
        a(f"{e['degree']} – {e['school']} ({e['start']} – {e['end']})")
    a("Technical Skills:", True)
    a("، ".join(s["name"] for s in d["skills"]))
    a("LANGUAGES", True)
    a("العربية: اللغة الأم")
    a("الإنجليزية: جيد جداً")
    a("CERTIFICATIONS", True)
    for r in d["recognition"]:
        a(f"{r['title']} ({r['detail']})")
    return doc


def docx_ar8(d):
    """Arabic CV, numbered jobs "1) role في company، place (dates)", "Heading:" lines."""
    doc = _doc()
    c = d["contact"]

    def a(s, bold=False):
        _add(doc, s, rtl=True, bold=bold)

    a(d["name"], True)
    a(d["title"])
    a(f"الهاتف: {c['phone']}")
    a(f"البريد الإلكتروني: {c['email']}")
    a(f"مكان الإقامة: {c['address']}")
    a("")
    a("الملخص:", True)
    a(d["summary"])
    a("")
    a("الخبرات العملية:", True)
    for i, e in enumerate(d["experience"], 1):
        a(f"{i}) {e['role']} في {e['company']}، {e['location']} ({e['start']} - {e['end']})")
        for b in e["bullets"]:
            a("- " + b)
    a("")
    a("المؤهلات العلمية:", True)
    for i, e in enumerate(d["education"], 1):
        a(f"{i}) {e['degree']} - {e['school']} ({e['start']} - {e['end']})")
    a("")
    a("المهارات:", True)
    for s in d["skills"]:
        a(f"{s['name']} ({s['level']})")
    a("")
    a("البرامج:", True)
    a("، ".join(d["tools"]))
    a("")
    a("اللغات:", True)
    a("العربية: اللغة الأم")
    a("الإنجليزية: محادثة")
    a("")
    a("الشهادات:", True)
    for i, r in enumerate(d["recognition"], 1):
        a(f"{i}. {r['title']} ({r['detail']})")
    return doc


# ---- plain text -----------------------------------------------------------------------------

def txt_en3(d):
    c = d["contact"]
    L = [d["name"].upper(), d["title"], f"Email: {c['email']}", f"Mobile: {c['phone']}",
         f"Location: {c['address']}", f"Portfolio: {c['site']}", "",
         "=== ABOUT ME ===", d["summary"], "", "=== HIGHLIGHTS ==="]
    L += [f"{a['metric']} {a['label']}" for a in d["achievements"]]
    L += ["", "=== WORK HISTORY ==="]
    for e, mark in zip(d["experience"], ("*", "->")):
        L += [f"{e['role']} @ {e['company']}, {e['location']} ({e['start']} - {e['end']})"]
        L += [f"{mark} {b}" for b in e["bullets"]] + [""]
    L += ["=== EDUCATION ==="] + [f"{e['degree']}, {e['school']} ({e['start']} - {e['end']})"
                                  for e in d["education"]]
    L += ["", "=== SKILL SET ==="] + [f"o {s['name']} ({s['level']})" for s in d["skills"]]
    L += ["", "=== SOFTWARE PROFICIENCY ===", " / ".join(d["tools"])]
    L += ["", "=== LANGUAGES SPOKEN ==="] + [f"{x['name']} - {x['level']}" for x in d["languages"]]
    L += ["", "=== CERTIFICATES ==="] + [f"{r['title']} ({r['detail']})" for r in d["recognition"]]
    L += ["", "=== HOBBIES ===", "Film photography, baking"]
    return "\n".join(L)


def txt_ar4(d):
    c = d["contact"]
    L = [d["name"], d["title"], f"الهاتف المحمول: {c['phone']}",
         f"البريد الإلكتروني: {c['email']}", f"مكان الإقامة: {c['address']}", ""]
    L += [f"{a['metric']} {a['label']}" for a in d["achievements"]]
    L += ["", "【 الملخص الوظيفي 】", d["summary"], "", "【 الخبرات السابقة 】"]
    for e, mark in zip(d["experience"], ("■", "◆")):
        L += [f"{e['role']} - {e['company']}، {e['location']}",
              f"من {e['start']} إلى {e['end']}"]
        L += [f"{mark} {b}" for b in e["bullets"]] + [""]
    L += ["【 المؤهل الدراسي 】"] + [f"{e['degree']}، {e['school']}، {e['start']} - {e['end']}"
                                    for e in d["education"]]
    L += ["", "【 المهارات 】"] + [f"◆ {s['name']} : {s['level']}" for s in d["skills"]]
    L += ["", "【 اللغات 】"] + [f"{x['name']} : {x['level']}" for x in d["languages"]]
    L += ["", "【 الدورات والشهادات 】"] + [f"{r['title']} - {r['detail']}"
                                          for r in d["recognition"]]
    L += ["", "【 الاهتمامات 】", "الشطرنج، المشي"]
    return "\n".join(L)


def txt_en6(d):
    """Numbered jobs "1) Role at Company, Place (dates)", every heading "Heading:"."""
    c = d["contact"]
    L = [d["name"], d["title"], f"Phone: {c['phone']}", f"Email: {c['email']}",
         f"City: {c['address']}", "", "Profile:", d["summary"], "", "Work Experience:"]
    for i, e in enumerate(d["experience"], 1):
        L.append(f"{i}) {e['role']} at {e['company']}, {e['location']} "
                 f"({e['start']} - {e['end']})")
        L += [f"   - {b}" for b in e["bullets"]]
    L += ["", "Education:"]
    L += [f"{i}) {e['degree']} - {e['school']} ({e['start']} - {e['end']})"
          for i, e in enumerate(d["education"], 1)]
    L += ["", "Key Skills:", ", ".join(s["name"] for s in d["skills"])]
    L += ["", "Software:", ", ".join(d["tools"])]
    L += ["", "Languages:"] + [f"{x['name']} - {x['level']}" for x in d["languages"]]
    L += ["", "Certificates:"] + [f"{i}. {r['title']} ({r['detail']})"
                                  for i, r in enumerate(d["recognition"], 1)]
    return "\n".join(L)


FILES = {"en1": "pdf", "en2": "docx", "en3": "txt", "en4": "pdf",
         "ar1": "pdf", "ar2": "docx", "ar3": "docx", "ar4": "txt",
         # Stage 2d: Arabic with English/bilingual headings, Europass tables, numbered jobs
         "ar5": "pdf", "ar6": "docx", "en5": "docx", "ar7": "pdf", "en6": "txt", "ar8": "docx"}
STAGE_2D = ("ar5", "ar6", "en5", "ar7", "en6", "ar8")
_BUILDER = {"pdf": "html", "docx": "docx", "txt": "txt"}


def main(only: list[str] | None = None) -> None:
    """Writes expected.json and the files; keys on the command line rebuild
    only those files, so the committed files of the others keep their bytes."""
    (HERE / "expected.json").write_bytes(
        (json.dumps(EXPECTED, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    pages = {}
    for key, ext in FILES.items():
        if only and key not in only:
            continue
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
    import sys
    main(sys.argv[1:] or None)
