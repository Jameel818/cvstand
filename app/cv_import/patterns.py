"""The vocabulary the rule-based reader recognises: section headings, contact
labels, dates, levels. Basic lists (Stage 2a); extend them here - nothing
else in the package hard-codes a word.

Every list is matched against `norm()` of a line, so write entries in plain
lower case without diacritics, tatweel or trailing colons.
"""
from __future__ import annotations

import re
import unicodedata

from ..labels import LANGUAGE_LEVELS, SKILL_LEVELS

ARABIC = re.compile(r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]")
ARABIC_LETTER = r"[ء-يٮ-ۓ]"
_MARKS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ"
                    r"​-‏‪-‮⁦-⁩﻿]")


def norm(s: str) -> str:
    """Heading/label form: NFKC, lower case, no Arabic diacritics or tatweel,
    hamza-carrying alefs folded, '&' as 'and', edge punctuation dropped."""
    s = unicodedata.normalize("NFKC", s).casefold()
    s = _MARKS.sub("", s)
    s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    s = s.replace("&", " and ").replace("＆", " and ")
    s = re.sub(r"[\s ]+", " ", s)
    return s.strip(" :：-–—|•·*_.,،؛;/\\()[]{}\"'").strip()


def _n(words):
    return {norm(w) for w in words}


# ---- section headings -------------------------------------------------------------
# key -> spellings. "achievements" and "other" are real sections whose lines go
# to "Could not place this" (2a); they exist so their lines do not bleed into
# the section above them.

HEADINGS: dict[str, set[str]] = {
    "summary": _n([
        "summary", "professional summary", "profile", "profile summary", "professional profile",
        "about", "about me", "objective", "career objective", "personal statement", "overview",
        "الملخص", "ملخص", "الملخص المهني", "ملخص مهني", "نبذة", "نبذة عني", "نبذة مهنية",
        "نبذه", "الملف الشخصي", "الهدف الوظيفي", "الهدف المهني", "التعريف", "عني",
        "executive summary", "career summary", "summary of qualifications", "career profile",
        "personal profile", "introduction", "bio", "who i am",
        "نبذة تعريفية", "نبذة شخصية", "نبذة مختصرة", "الملخص الوظيفي", "الملخص الشخصي",
        "ملخص تنفيذي", "الملخص التنفيذي", "من أنا", "مقدمة", "تعريف شخصي",
    ]),
    "experience": _n([
        "experience", "work experience", "professional experience", "employment",
        "employment history", "work history", "career history", "relevant experience",
        "experience and projects",
        "الخبرة", "الخبرات", "الخبرة العملية", "الخبرات العملية", "الخبرة المهنية",
        "الخبرات المهنية", "السجل الوظيفي", "الخبرات الوظيفية", "التاريخ الوظيفي", "الخبره",
        "professional background", "professional history", "career experience", "career",
        "positions held", "employment record", "job history", "industry experience",
        "المسيرة المهنية", "المسيرة الوظيفية", "الخبرات السابقة", "الخبرة الوظيفية",
        "التاريخ المهني", "السيرة المهنية", "المناصب السابقة", "الوظائف السابقة",
    ]),
    "education": _n([
        "education", "academic background", "education and training", "qualifications",
        "academic qualifications", "education and certifications", "education and qualifications",
        "التعليم", "المؤهلات", "المؤهلات العلمية", "المؤهل العلمي", "التعليم والشهادات",
        "التحصيل العلمي", "الدراسة", "التعليم والتدريب",
        "educational background", "academic history", "studies",
        "المؤهلات الأكاديمية", "المؤهل الدراسي", "المؤهلات الدراسية", "الخلفية العلمية",
        "الخلفية الأكاديمية", "الدراسات",
    ]),
    "skills": _n([
        "skills", "key skills", "core skills", "technical skills", "skills and expertise",
        "competencies", "core competencies", "expertise", "areas of expertise", "strengths",
        "المهارات", "المهارات الاساسية", "المهارات التقنية", "المهارات الفنية", "الكفاءات",
        "الكفاءات الاساسية", "مجالات الخبرة", "المهارات والكفاءات",
        "skill set", "skillset", "skills summary", "professional skills", "personal skills",
        "soft skills", "clinical skills", "abilities", "skills and abilities",
        "skills and competencies",
        "القدرات", "القدرات والمهارات", "المهارات والقدرات", "المهارات الشخصية",
        "المهارات الشخصية والتقنية", "المهارات المهنية", "الجدارات",
    ]),
    "tools": _n([
        "tools", "software", "tech stack", "technical stack", "toolkit", "technologies",
        "tools and software", "tools and technologies", "programs",
        "الادوات", "البرامج", "الحزمة التقنية", "التقنيات", "الادوات والبرامج", "البرمجيات",
        "it skills", "computer skills", "software skills", "software proficiency",
        "digital tools", "platforms",
        "البرامج المستخدمة", "مهارات الحاسوب", "مهارات الحاسب الآلي", "برامج الحاسوب",
    ]),
    "languages": _n([
        "languages", "language", "language skills", "اللغات", "اللغة", "المهارات اللغوية",
        "languages spoken", "spoken languages", "language proficiency",
        "إتقان اللغات", "اللغات التي أتقنها",
    ]),
    "recognition": _n([
        "awards", "honors", "honours", "awards and honors", "awards and honours",
        "certifications", "certificates", "certifications and awards", "licenses",
        "licenses and certifications", "courses", "training", "recognition",
        "الجوائز", "الشهادات", "الشهادات والجوائز", "الجوائز والشهادات", "التكريمات",
        "الشهادات المهنية", "الدورات", "الدورات التدريبية", "الشهادات والدورات",
        "professional certifications", "professional certificates", "accreditations",
        "courses and certifications", "training and certifications", "training courses",
        "professional development", "awards and certifications",
        "الشهادات المعتمدة", "الدورات والشهادات", "الدورات والورش", "البرامج التدريبية",
        "الشهادات والتراخيص", "الجوائز والتكريمات", "الإنجازات والجوائز",
    ]),
    "references": _n([
        "references", "referees", "reference", "المراجع", "المعرفون", "المعرفين", "المزكون",
        "التزكيات",
    ]),
    "contact": _n([
        "contact", "contact details", "contact information", "contact info",
        "personal information", "personal details", "personal info",
        "التواصل", "معلومات التواصل", "بيانات التواصل", "معلومات الاتصال", "الاتصال",
        "بيانات الاتصال", "contact me", "get in touch",
        "المعلومات الشخصية", "البيانات الشخصية",
    ]),
    "achievements": _n([
        "achievements", "key achievements", "highlights", "key highlights", "accomplishments",
        "ابرز الانجازات", "الانجازات", "اهم الانجازات",
        "career highlights", "key figures", "in numbers", "by the numbers", "key numbers",
        "أرقام وإنجازات", "إنجازات بالأرقام", "أبرز الأرقام",
    ]),
    "other": _n([
        "interests", "hobbies", "hobbies and interests", "volunteering", "volunteer experience",
        "projects", "publications", "memberships", "activities",
        "الهوايات", "الاهتمامات", "العمل التطوعي", "التطوع", "المشاريع", "المنشورات", "العضويات",
        "الانشطة",
        "volunteer work", "community service", "personal projects", "key projects",
        "extracurricular activities", "additional information",
        "الأعمال التطوعية", "الخبرات التطوعية", "الأنشطة التطوعية", "أهم المشاريع",
        "الأنشطة والهوايات", "الهوايات والاهتمامات", "معلومات إضافية",
    ]),
}

HEADINGS["skills"] |= _n(["personal skills and competences", "personal skills and competencies",
                          "المهارات والكفاءات الشخصية", "المهارات والكفاءات"])
HEADINGS["recognition"] |= _n(["training and certificates", "training and certifications",
                               "certificates and training", "certificates and courses"])

HEADING_OF: dict[str, str] = {w: k for k, ws in HEADINGS.items() for w in ws}

# ---- Europass-style label | value rows (Stage 2d) -------------------------------------
# role -> the row labels that name it. Matched at the START of a line (the value
# follows on the same line or on the next ones). STRONG roles are the labels
# only a label/value CV uses: two different ones turn the reading on.
EUROPASS: dict[str, list[str]] = {
    "name": ["first name(s) / surname(s)", "surname(s) / first name(s)", "first name / surname",
             "surname / first name", "full name", "name", "الاسم الكامل", "الاسم واللقب",
             "اللقب والاسم", "الاسم"],
    "address": ["address(es)", "address", "العنوان"],
    "phone": ["telephone(s)", "telephone", "mobile", "phone", "رقم الهاتف", "الهاتف", "الجوال"],
    "email": ["e-mail", "email", "البريد الإلكتروني", "البريد الالكتروني"],
    "site": ["website", "الموقع الإلكتروني"],
    "title": ["desired employment / occupational field", "desired employment",
              "occupational field", "job applied for", "position applied for", "preferred job",
              "الوظيفة المطلوبة", "الوظيفة المرغوبة", "المجال المهني"],
    "dates": ["dates", "period", "التواريخ", "الفترة"],
    "role": ["occupation or position held", "position held", "job title",
             "المهنة أو المنصب", "المنصب أو المهنة", "المنصب", "المسمى الوظيفي"],
    "bullets": ["main activities and responsibilities", "main activities", "responsibilities",
                "الأنشطة والمسؤوليات الرئيسية", "المهام والمسؤوليات الرئيسية", "المهام والمسؤوليات",
                "المسؤوليات"],
    "employer": ["name and address of employer", "employer name and address", "employer",
                 "اسم وعنوان صاحب العمل", "صاحب العمل", "جهة العمل"],
    "degree": ["title of qualification awarded", "qualification awarded", "qualification",
               "المؤهل الممنوح", "عنوان المؤهل الممنوح", "المؤهل"],
    "school": ["name and type of organisation providing education and training",
               "name and type of organization providing education and training",
               "organisation providing education and training", "institution",
               "اسم ونوع المؤسسة التعليمية", "اسم المؤسسة التعليمية", "المؤسسة التعليمية"],
    "native": ["mother tongue(s)", "mother tongue", "اللغة الأم", "اللغات الأم"],
    "other_lang": ["other language(s)", "other languages", "لغات أخرى", "اللغات الأخرى"],
    "self": ["self-assessment", "european level", "التقييم الذاتي", "المستوى"],
    "skills": ["organisational skills and competences", "organizational skills",
               "organisational skills", "job-related skills", "technical skills and competences",
               "social skills and competences", "communication skills",
               "organisational / managerial skills", "المهارات التنظيمية", "المهارات الوظيفية",
               "المهارات الفنية", "المهارات التقنية", "المهارات الاجتماعية", "مهارات التواصل"],
    "tools": ["computer skills and competences", "computer skills", "digital skills",
              "digital competence", "مهارات الحاسوب", "المهارات الرقمية", "مهارات الحاسب الآلي"],
    "recognition": ["certificates", "certifications", "honours and awards", "الشهادات"],
    "skip": ["nationality", "date of birth", "gender", "sex", "place of birth", "marital status",
             "type of business or sector", "business or sector", "sector",
             "principal subjects/occupational skills covered", "principal subjects",
             "level in national or international classification", "driving licence",
             "driving license", "الجنسية", "تاريخ الميلاد", "مكان الميلاد", "الحالة الاجتماعية",
             "الجنس", "نوع النشاط أو القطاع", "القطاع", "المواد الرئيسية", "رخصة القيادة"],
}
EUROPASS_STRONG = {"title", "role", "bullets", "employer", "degree", "school", "native",
                   "other_lang"}
# CEFR self-assessment -> CVStand language level index (C = fluent, B = conversational,
# A = basic); written as the CV's own level word by the reader
CEFR = re.compile(r"(?<![A-Za-z])([ABC])\s?([12])(?![0-9])")
CEFR_LEVEL = {"C": 1, "B": 2, "A": 3}
CEFR_WORDS = {"proficient user": 1, "independent user": 2, "basic user": 3}

# ---- contact labels ----------------------------------------------------------------
# A label line ("PHONE", "البريد الإلكتروني") names the value on the next line or
# after a colon; the label itself is never content.

CONTACT_LABELS: dict[str, str] = {}
for _k, _ws in {
    "phone": ["phone", "mobile", "tel", "telephone", "cell", "phone number", "mobile number",
              "الهاتف", "هاتف", "الجوال", "جوال", "الموبايل", "رقم الهاتف", "رقم الجوال", "الهاتف المحمول"],
    "email": ["email", "e-mail", "mail", "email address", "البريد الالكتروني", "البريد",
              "الايميل", "بريد الكتروني"],
    "site": ["website", "web", "portfolio", "site", "homepage", "الموقع الالكتروني",
             "الموقع الشخصي", "معرض الاعمال"],
    "address": ["location", "address", "city", "based in", "العنوان", "المدينة", "الموقع",
                "مكان الاقامة", "الاقامة", "السكن", "مقر الإقامة"],
    "social": ["linkedin", "github", "behance", "dribbble", "twitter", "x", "لينكد ان", "لينكدان"],
}.items():
    for _w in _ws:
        CONTACT_LABELS[norm(_w)] = _k

# ---- template text that is not the person's ----------------------------------------
# CVStand's own empty-photo box, in both languages (labels.py), split where the
# template breaks the line.
PLACEHOLDERS = _n(["portrait placeholder", "portrait", "placeholder", "صورة شخصية", "صورة",
                   "شخصية", "photo", "your photo"])

# ---- dates ---------------------------------------------------------------------------

_EN_MONTHS = ("january|february|march|april|may|june|july|august|september|october|november|"
              "december|jan|feb|mar|apr|jun|jul|aug|sept|sep|oct|nov|dec")
# Two Arabic month sets: Egypt/Gulf (يناير...) and Levant/Iraq (كانون الثاني...).
_AR_MONTHS = ("يناير|فبراير|مارس|ابريل|أبريل|إبريل|مايو|يونيو|يونيه|يوليو|يوليه|اغسطس|أغسطس|"
              "سبتمبر|اكتوبر|أكتوبر|نوفمبر|ديسمبر|"
              "كانون الثاني|كانون الأول|كانون الاول|شباط|آذار|اذار|نيسان|أيار|ايار|حزيران|تموز|"
              "آب|اب|أيلول|ايلول|تشرين الأول|تشرين الاول|تشرين الثاني|"
              "جانفي|فيفري|أفريل|ماي|جوان|جويلية|أوت|غشت|شتنبر|نونبر|دجنبر")
MONTH = rf"(?:{_EN_MONTHS}|{_AR_MONTHS})\.?"
# Western and Arabic-Indic digits (Python's \d covers both; the year anchor
# spells out the first two so "4123" is not a year).
YEAR = r"(?:(?:19|20|١٩|٢٠|۱۹|۲۰)\d\d)(?!\d)"
DATE = rf"(?:{MONTH}\s*,?\s*{YEAR}|\d{{1,2}}\s*[/.\-]\s*{YEAR}|{YEAR}\s*[/.\-]\s*\d{{1,2}}(?!\d)|{YEAR})"
PRESENT = (r"(?:present|current|currently|now|today|to date|till date|ongoing|"
           r"حتى الآن|حتى الان|حتى اليوم|إلى اليوم|الوقت الحالي|إلى الآن|الى الان|للآن|حاليا|حالياً|الآن|الان|مستمر)")
_SEP = r"\s*(?:[–—\-~]|to|until|till|إلى|الى|حتى|ـ)\s*"
RANGE = re.compile(rf"(?P<start>{DATE}){_SEP}(?P<end>{DATE}|{PRESENT})", re.I)
SINGLE = re.compile(rf"(?P<date>{DATE})", re.I)
YEAR_RE = re.compile(YEAR)

# ---- contact values --------------------------------------------------------------------

EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
URL = re.compile(
    r"(?:https?://|www\.)[^\s|,،;]+|"
    r"\b[A-Za-z0-9][A-Za-z0-9\-]*(?:\.[A-Za-z0-9\-]+)*\.(?:com|net|org|io|dev|me|co|ai|app|info|"
    r"biz|edu|gov|uk|ae|sa|eg|jo|qa|kw|om|bh|lb|ma|tn|dz|iq|sy|ps|ly|sd|ye|de|fr|ca|au|in|nl|"
    r"es|it|tr|pk|link|page|site|design|studio|tech)\b(?:/[^\s|,،;]*)?", re.I)
PHONE = re.compile(r"(?:\+|00)?\(?[\d٠-٩۰-۹](?:[\d٠-٩۰-۹ ().\-]{5,}[\d٠-٩۰-۹])")
SOCIAL_SITES = {"linkedin": "LinkedIn", "github": "GitHub", "behance": "Behance",
                "dribbble": "Dribbble", "twitter.com": "X", "x.com": "X",
                "instagram": "Instagram", "gitlab": "GitLab", "medium.com": "Medium"}


def is_phone(s: str) -> bool:
    digits = sum(c.isdigit() for c in s)
    if digits < 7 or digits > 16:
        return False
    return not RANGE.fullmatch(s.strip())


# ---- stat chips ("15+ Years Experience", "+200 projects" in either digits) --------
# A figure, then a short caption. CHIP_MARK is what makes a figure a headline
# figure rather than a house number: a plus, a percent, a times sign, money, K/M.
_FIG = r"\d+(?:[.,٫٬]\d+)*"
CHIP_METRIC = (r"(?P<metric>\+?\s?[$€£]?" + _FIG +
               r"(?:\s?(?:million|bn)\b|[KMkm](?![A-Za-z]))?"
               r"(?:\s?[%٪×+]|x(?![A-Za-z]))*)")
CHIP = re.compile(CHIP_METRIC + r"(?:\s*[—–\-:|]\s*|\s+)(?P<label>.+)")
CHIP_ALONE = re.compile(CHIP_METRIC)
CHIP_MARK = re.compile(r"[+%٪×$€£]|\d\s?(?:[KMkm]|x|million|bn)(?![A-Za-z])")
MAX_CHIPS = 4          # the schema's row (schema.normalize shows four)

# ---- levels ---------------------------------------------------------------------------
# A level word the CV wrote -> CVStand's own word in the CV's language. Only
# words that clearly ARE a level; anything else stays part of the name.

def _lv(pairs):
    return {norm(k): v for k, v in pairs}


SKILL_LEVEL_WORDS = {
    "en": _lv([("highly proficient", 1), ("competent", 2), ("working knowledge", 3),
               ("novice", 3), ("expert", 0), ("master", 0), ("advanced", 1), ("proficient", 2),
               ("intermediate", 2), ("good", 2), ("foundational", 3), ("basic", 3),
               ("beginner", 3), ("elementary", 3)]),
    "ar": _lv([("محترف", 0), ("محترفة", 0), ("خبير", 0), ("خبيرة", 0), ("متقدم", 1), ("متقدمة", 1), ("متمكن", 2),
               ("متمكنة", 2), ("متوسط", 2), ("جيد", 2), ("اساسي", 3), ("مبتدئ", 3)]),
}
LANGUAGE_LEVEL_WORDS = {
    "en": _lv([("first language", 0), ("full professional proficiency", 1),
               ("professional working proficiency", 1), ("working proficiency", 2),
               ("limited working proficiency", 2), ("elementary proficiency", 3),
               ("native", 0), ("mother tongue", 0), ("native speaker", 0), ("bilingual", 0),
               ("fluent", 1), ("professional", 1), ("advanced", 1), ("conversational", 2),
               ("intermediate", 2), ("good", 2), ("basic", 3), ("beginner", 3),
               ("elementary", 3)]),
    "ar": _lv([("جيد جدا", 1), ("متقدم", 1), ("اللغة الأم", 0), ("لغة أم", 0), ("اللغة الام", 0), ("الأم", 0), ("بطلاقة", 1),
               ("طلاقة", 1), ("ممتاز", 1), ("محادثة", 2), ("جيد", 2), ("متوسط", 2),
               ("أساسي", 3), ("مبتدئ", 3)]),
}


def level_word(kind: str, index: int, lang: str) -> str:
    table = SKILL_LEVELS if kind == "skill" else LANGUAGE_LEVELS
    return table["ar" if lang == "ar" else "en"][index]


# ---- degrees (to tell an education line from an award in a combined section) ----------
DEGREE = re.compile(
    r"\b(?:b\.?a|b\.?sc?|m\.?a|m\.?sc?|mba|ph\.?d|bachelor|master|masters|diploma|doctorate|"
    r"associate|degree|bsc|msc|beng|meng|llb|llm|md|high school|a-levels?)\b|"
    r"بكالوريوس|ماجستير|دكتوراه|دبلوم|ليسانس|الثانوية|شهادة الثانوية|إجازة في", re.I)
