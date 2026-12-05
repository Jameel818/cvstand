"""The label catalogue: every fixed English string the 49 resume templates
print, and its Arabic counterpart.

Phase 3 of the bilingual work. Before this, ~270 label occurrences in ~50
spellings were hardcoded in the .j2 files, so an Arabic resume rendered Arabic
CONTENT under English HEADINGS.

Three decisions, each made to protect the English output:

1. **The message id IS the English string.** `t('Work Experience')` returns
   'Work Experience' verbatim when the document is English. So English is
   character-identical BY CONSTRUCTION, not because 80 hand-written mappings
   were each checked. The golden HTML gate proves it, but the design is what
   makes the proof cheap: there is no English table to get wrong.

   This is also why the templates' inconsistent phrasing is preserved rather
   than normalised. `Work Experience`, `WORK EXPERIENCE` and `PROFESSIONAL
   EXPERIENCE` stay exactly as each template wrote them.

2. **Lookup folds case and whitespace.** Arabic has no letter case, so the ~40
   casing variants collapse to one Arabic entry each: `SKILLS`, `Skills` and
   `skills` are one row, not three. That keeps the Arabic side at ~50 rows
   instead of ~80 and makes a missing translation obvious.

3. **A missing translation renders English, never raises.** A resume must not
   500 because a label was not translated (the project rule that produced
   `normalize()`'s degrade paths). Coverage is enforced at TEST time instead —
   `tests/test_labels.py` scans the templates and fails on any msgid this
   catalogue does not carry, so the gap is caught in CI rather than in a user's
   PDF.

Why a ContextVar and not `@jinja2.pass_context`
-----------------------------------------------
`t()` needs to know the document language. Reading it from the Jinja context
(`ctx['r'].lang`) works in a template but NOT inside a macro: every template
does `{% import "_macros.j2" as m %}` WITHOUT `with context`, so an imported
macro gets a fresh context in which `r` does not exist. A `pass_context`
version would therefore return English inside any macro that ever used it —
silently, with no error, which is this project's signature failure mode.

`_LANG` is set by `rendering.canvas_html()` around the render and reset after.
A ContextVar is per-thread (and per-task), so Flask's threaded server cannot
leak one request's language into another's.
"""
from __future__ import annotations

from contextvars import ContextVar

from markupsafe import Markup

# Set by rendering.canvas_html() for the duration of one render.
_LANG: ContextVar[str] = ContextVar("resume_lang", default="en")


def _key(text: str) -> str:
    """Lookup key: whitespace-collapsed and case-folded (see decision 2)."""
    return " ".join(text.split()).casefold()


# Msgids whose text carries markup, so `t()` must return Markup rather than let
# autoescape turn the tag into visible text. Deliberately tiny and explicit —
# these are the only three labels in the catalogue that are not plain text, all
# of them two-line headings where the line break sits INSIDE the phrase.
# They cannot be split into two t() calls: Arabic word order differs, so the
# break falls in a different place.
_MARKUP_MSGIDS = frozenset(
    _key(s)
    for s in (
        "PERSONAL<br>INFORMATION",
        "EDUCATION &amp;<br>QUALIFICATIONS",
        "PORTRAIT<br>PLACEHOLDER",
    )
)


# English (folded) -> Arabic.
#
# Grouped by the section they head. Several English spellings intentionally map
# to the same Arabic string where the distinction is only English register
# ("Tools" / "Tooling"); where the distinction is real it is preserved
# ("Location" is a place, "Website" is a URL — both would be "الموقع" if
# translated word-for-word, so the second is disambiguated).
_AR: dict[str, str] = {
    # --- experience -------------------------------------------------------
    "experience": "الخبرة",
    "work experience": "الخبرة العملية",
    "professional experience": "الخبرة المهنية",
    # --- education --------------------------------------------------------
    "education": "التعليم",
    "educational history": "المسيرة التعليمية",
    "education and certifications": "التعليم والشهادات",
    "education, tools & credentials": "التعليم والأدوات والمؤهلات",
    "education &amp;<br>qualifications": "التعليم<br>والمؤهلات",
    # --- skills -----------------------------------------------------------
    "skills": "المهارات",
    "personal skills": "المهارات الشخصية",
    "technical skills": "المهارات التقنية",
    "technical": "التقنيات",
    "creative & technical skills": "المهارات الإبداعية والتقنية",
    "core competencies": "الكفاءات الأساسية",
    "capabilities": "القدرات",
    "expertise": "مجالات الخبرة",
    # --- tools ------------------------------------------------------------
    "tools": "الأدوات",
    "tooling": "الأدوات",
    "software": "البرمجيات",
    "systems": "الأنظمة",
    "studio": "الاستوديو",
    # --- languages --------------------------------------------------------
    "languages": "اللغات",
    "language": "اللغة",
    # --- summary ----------------------------------------------------------
    "summary": "نبذة",
    "professional summary": "نبذة مهنية",
    "profile": "الملف الشخصي",
    "about me": "نبذة عني",
    "career objective": "الهدف المهني",
    # --- credentials ------------------------------------------------------
    "certifications": "الشهادات",
    "training": "التدريب",
    "key achievements": "أبرز الإنجازات",
    "recognition": "التقدير",
    "awards": "الجوائز",
    "references": "المراجع",
    # --- contact ----------------------------------------------------------
    "contact": "التواصل",
    "personal<br>information": "المعلومات<br>الشخصية",
    "email": "البريد الإلكتروني",
    "email:": "البريد الإلكتروني:",
    "phone": "الهاتف",
    "phone:": "الهاتف:",
    "location": "الموقع",
    "address": "العنوان",
    "website": "الموقع الإلكتروني",
    "web": "الويب",
    "portfolio": "الأعمال",
    "link": "الرابط",
    "publications and education": "المنشورات والتعليم",
    "technical stack": "الحزمة التقنية",
    "tools & languages": "الأدوات واللغات",
    "gpa": "المعدل التراكمي",
    "education & certifications": "التعليم والشهادات",
    "tools:": "الأدوات:",
    "languages:": "اللغات:",
    "resume": "سيرة ذاتية",
    # --- misc -------------------------------------------------------------
    "also": "أيضاً",
    "photo": "صورة",
    "portrait<br>placeholder": "صورة<br>شخصية",
}


def t(text: str) -> str:
    """Translate a fixed template label for the document being rendered.

    English (or any untranslated msgid) returns `text` unchanged — see the
    module docstring for why that is the whole English-safety argument.
    """
    out = text if _LANG.get() != "ar" else _AR.get(_key(text), text)
    return Markup(out) if _key(text) in _MARKUP_MSGIDS else out


def set_lang(lang: str):
    """Bind the language for the current render. Returns the ContextVar token;
    pass it to `_LANG.reset()` to restore. `rendering.canvas_html()` owns this.
    """
    return _LANG.set(lang)


def reset_lang(token) -> None:
    _LANG.reset(token)


def translation_for(text: str) -> str | None:
    """The Arabic string for an English msgid, or None. For tests/tooling."""
    return _AR.get(_key(text))


# Conjunction and list separator, per language. Three ATS templates compose a
# trailing catch-all heading from whichever optional sections a resume has
# ("Certifications, Tools & Languages"), so the PUNCTUATION is as
# language-dependent as the words: Arabic joins with an Arabic comma and the
# conjunction "و". Translating only the words would leave "الشهادات, الأدوات &
# اللغات" - half-translated, and in the wrong script for the separator.
_JOIN = {
    "en": {"sep": ", ", "conj": " %s "},
    "ar": {"sep": "، ", "conj": " و "},
}


def join_labels(parts, conj: str = "&") -> str:
    """Join already-translated label words into one composed heading.

    `conj` is the ENGLISH conjunction the template wrote - ats/t4 uses "and"
    where ats/t12 and ats/t14 use "&" - and is honoured verbatim in English so
    the existing output does not move. Arabic ignores it and uses "و" for both,
    because the distinction is an English register choice with no counterpart.
    """
    parts = [p for p in parts if p]
    if not parts:
        return ""
    if len(parts) == 1:
        return parts[0]
    rules = _JOIN["ar" if _LANG.get() == "ar" else "en"]
    joiner = rules["conj"] if _LANG.get() == "ar" else rules["conj"] % conj
    return rules["sep"].join(parts[:-1]) + joiner + parts[-1]


# ---------------------------------------------------------------------------
# The APP SHELL catalogue (phase 6).
#
# Separate from the document catalogue above, and resolved against a separate
# language, because they answer different questions:
#
#   `t()`      what language is the RESUME written in?  (resume["lang"])
#   `ui_t()`   what language does this PERSON read?     (the ui_lang cookie)
#
# Someone editing an English resume from an Arabic interface is an ordinary
# case, so the two must be able to disagree. That was one of the four
# assumptions recorded when the bilingual plan was written.
#
# Lookup falls through to the document catalogue, which is not a shortcut but
# the point: the builder's section headings ARE the resume's section headings
# ("Experience", "Skills", "Education"), and a person should not see one word
# in the form and a different one on the page.
_UI_AR: dict[str, str] = {
    # --- header / footer chrome ------------------------------------------
    # "CVStand" is the product name and is NOT translated - a brand does
    # not change script when the interface does.
    # --- search: page titles, meta descriptions (app/seo.py) ---------------
    # Titles read "<this> | <Brand>". The Arabic is written for what Arabic
    # searchers type (سيرة ذاتية، نموذج، قوالب), not translated word for word.
    # Reviewed as a set in docs/SEO_COPY.md - change both together.
    "CV Maker – Designer & ATS-Friendly Templates":
        "إنشاء سيرة ذاتية احترافية بالعربي والإنجليزي",
    # `{name}` placeholders are filled AFTER translation by the `fill` filter
    # (app/pricing.py): counts from app/registry.py, prices from PLANS. The
    # Arabic uses the *_ar values, which carry number agreement (ar_count).
    "CV Templates – {total} Modern & ATS Designs":
        "نماذج سيرة ذاتية جاهزة – {total_ar}",
    "ATS CV Templates That Pass Screening":
        "قوالب سيرة ذاتية متوافقة مع ATS",
    "Modern CV Templates – Designer Layouts":
        "قوالب سيرة ذاتية حديثة بتصميم احترافي",
    "CV Builder – Write, Preview, Export PDF & Word":
        "صانع السيرة الذاتية – PDF و Word",
    "CV builder": "منشئ السيرة الذاتية",
    # The site-wide description has two forms: PAYMENTS_LIVE off says nothing
    # about price or "free"; on, it names the lowest price.
    "Build a polished CV in minutes — in English or Arabic. {total} designer and ATS-friendly templates, with PDF and Word download.":
        "أنشئ سيرتك الذاتية بالعربي أو بالإنجليزي خلال دقائق. {total_ar} بين تصاميم احترافية وقوالب متوافقة مع أنظمة ATS، مع التحميل بصيغتي PDF و Word.",
    "Build a polished CV in minutes — in English or Arabic. {total} designer and ATS-friendly templates. Download PDF and Word from {price}.":
        "أنشئ سيرتك الذاتية بالعربي أو بالإنجليزي خلال دقائق. {total_ar} بين تصاميم احترافية وقوالب متوافقة مع أنظمة ATS، وتحميل PDF و Word ابتداءً من {price}.",
    "Browse {total} ready-made CV templates — modern designer layouts and clean ATS formats. Pick one and fill it in online.":
        "تصفّح {total_ar} للسيرة الذاتية: تصاميم حديثة وقوالب ATS بسيطة. اختر قالباً واملأه مباشرة.",
    "CV Maker Pricing – Passes from {price}":
        "أسعار إنشاء السيرة الذاتية – باقات تبدأ من {price}",
    "Day, week or month pass. All {total} CV templates, PDF and Word downloads, Arabic and English. No subscription, no auto-renewal.":
        "باقة يوم أو أسبوع أو شهر: جميع القوالب الـ{total}، وتحميل PDF و Word، بالعربية والإنجليزية. بلا اشتراك ولا تجديد تلقائي.",
    "Single-column CV templates built to be read by applicant tracking systems. Clean structure, real text, PDF and Word export.":
        "قوالب سيرة ذاتية بعمود واحد تقرأها أنظمة تتبّع المتقدمين (ATS) بسهولة، مع تصدير PDF و Word.",
    "Designer CV templates with skill graphics and clear hierarchy, in English or Arabic, ready to fill in and export.":
        "قوالب سيرة ذاتية بتصميم احترافي ورسوم للمهارات، بالعربي أو بالإنجليزي، جاهزة للتعبئة والتصدير.",
    "Write your CV and cover letter side by side with a live preview, then download as PDF or Word.":
        "اكتب سيرتك الذاتية ورسالة التغطية مع معاينة فورية، ثم حمّلها بصيغة PDF أو Word.",
    # The tagline. Disambiguates "Stand" -- see app/brand.py. The Arabic is
    # not a literal translation: it says "catches the eye", which carries
    # the stand-out sense with no booth reading available at all.
    "Make your CV stand out.":
        "اجعل سيرتك الذاتية تلفت الأنظار.",
    "Templates": "القوالب",
    "How it works": "كيف يعمل",
    "Families": "العائلات",
    "Build my résumé": "أنشئ سيرتي الذاتية",
    "Designer résumé layouts, your content, exported to PDF and Word.":
        "تصاميم احترافية للسيرة الذاتية، بمحتواك أنت، وتصدير إلى PDF وWord.",
    "Product": "المنتج",
    "All templates": "كل القوالب",
    "Modern family": "عائلة مودرن",
    "ATS-friendly family": "العائلة المتوافقة مع أنظمة التوظيف",
    "Open the builder": "افتح المنشئ",
    "About": "عن التطبيق",
    "FAQ": "الأسئلة الشائعة",
    "Built as a single-user tool. Your résumé stays on this machine.":
        "أداة لمستخدم واحد. سيرتك الذاتية تبقى على هذا الجهاز.",

    # --- landing: hero ----------------------------------------------------
    "Modern & ATS-friendly": "مودرن ومتوافقة مع أنظمة التوظيف",
    "Your résumé,": "سيرتك الذاتية،",
    "designed": "بتصميم احترافي",
    "and done in minutes.": "وجاهزة خلال دقائق.",
    "Browse templates": "تصفّح القوالب",
    "Modern designs": "تصاميم مودرن",
    "Modern layouts": "تصاميم مودرن",
    "ATS-friendly layouts": "تصاميم متوافقة مع أنظمة التوظيف",
    "Export formats": "صيغ التصدير",
    "Content model, every design": "محتوى واحد لكل التصاميم",

    # --- landing: hero (2026-11-16 hook points) ----------------------------
    # Shown in BOTH PAYMENTS_LIVE states: no price, no "free".
    "Create standout CVs in minutes — {modern} Modern designer templates and {ats} ATS templates built to pass applicant tracking systems.":
        "أنشئ سيراً ذاتية مميزة خلال دقائق: {modern_ar} بتصميم احترافي، و{ats_ar} مع أنظمة التوظيف الإلكترونية (ATS).",
    "Two styles: eye-catching Modern designs, or clean ATS formats that recruiters' software can read":
        "نوعان من القوالب: تصاميم عصرية لافتة، أو قوالب ATS بسيطة تقرؤها برامج التوظيف",
    "Download as PDF and Word (.docx)": "تحميل بصيغتي PDF و Word",
    "Write in Arabic, English, or both": "اكتب سيرتك بالعربية أو الإنجليزية أو كليهما",
    "Start now": "ابدأ الآن",
    "Open the builder, add your details, and download your CV as a PDF or Word file.":
        "افتح المنشئ، وأضف بياناتك، ونزّل سيرتك الذاتية بصيغة PDF أو Word.",
    "Your résumé is saved in this browser and reloads where you left off.":
        "تُحفظ سيرتك الذاتية في هذا المتصفح، وتعود إليها من حيث توقفت.",
    "Modern or ATS — which should I pick?": "مودرن أم ATS — أيّهما أختار؟",
    "Modern for roles where people and design matter; ATS when you apply through online job portals.":
        "مودرن للوظائف التي يقرأ فيها الناس سيرتك ويهمّ فيها التصميم، و ATS عند التقديم عبر بوابات التوظيف الإلكترونية.",
    # Where the CV is stored. Two true answers: the local tool and a
    # deployment (SERVER_STORE), the same split as the footer line.
    "It stays on this computer: in this browser and in the app’s data file on this machine. It is not sent anywhere else.":
        "تبقى على هذا الجهاز: في هذا المتصفح وفي ملف بيانات التطبيق على هذا الحاسوب، ولا تُرسَل إلى أي مكان آخر.",
    "Not on our server. Your CV is saved in this browser, on this device only, and your account does not keep a copy. When you download, your browser sends the CV to our server, which builds the PDF or Word file and keeps nothing. Clearing your browser data deletes the CV, so keep a downloaded copy.":
        "لا نحفظها على خادمنا. تُحفظ سيرتك الذاتية في هذا المتصفح وعلى هذا الجهاز فقط، ولا يحتفظ حسابك بنسخة منها. عند التحميل يرسل متصفحك السيرة إلى خادمنا ليُنشئ ملف PDF أو Word، ولا يحتفظ بشيء منها. مسح بيانات المتصفح يحذف السيرة، فاحتفظ بنسخة محمّلة.",
    "Use your email address and a password.": "استخدم بريدك الإلكتروني وكلمة مرور.",

    # --- pricing (only while PAYMENTS_LIVE is on; app/pricing.py) -----------
    # No row states a price: `{price}` and `{price_words}` are filled from PLANS.
    # U+00A0 before the dash: it stays on the line it ends (tools/outline_text.py).
    "Your professional CV —": "سيرتك الذاتية الاحترافية —",
    "starting at just {price}": "ابتداءً من {price_words} فقط",
    "Pay once — no subscription, no auto-renewal, no hidden fees":
        "ادفع مرة واحدة — بلا اشتراك ولا تجديد تلقائي ولا رسوم خفية",
    "Pricing": "الأسعار",
    "One payment. No subscription.": "دفعة واحدة. بلا اشتراك.",
    "Build and preview for free. Buy a pass when you are ready to download.":
        "أنشئ سيرتك وعاينها مجاناً، واشترِ باقة عندما تكون جاهزاً للتحميل.",
    "Build and preview for free. Download with a pass from {price}.":
        "أنشئ سيرتك وعاينها مجاناً، وحمّلها بباقة تبدأ من {price}.",
    "Most popular": "الأكثر طلباً",
    "Day pass": "باقة يوم",
    "Week pass": "باقة أسبوع",
    "Month pass": "باقة شهر",
    "{per_day} per day": "{per_day} في اليوم",
    "All {total} templates · PDF + Word · Arabic & English":
        "جميع القوالب الـ{total} · PDF و Word · العربية والإنجليزية",
    "What's free?": "ما المجاني؟",
    "Building and previewing your CV.": "إنشاء سيرتك الذاتية ومعاينتها.",
    "What does a pass unlock?": "ماذا تتيح الباقة؟",
    "Downloads (PDF and Word) for as long as the pass lasts.":
        "تحميل سيرتك بصيغتي PDF و Word طوال مدة الباقة.",
    "What happens when it ends?": "ماذا يحدث عند انتهائها؟",
    "Your CVs stay saved in this browser. Buy a new pass to download again.":
        "تبقى سيرك الذاتية محفوظة في هذا المتصفح. اشترِ باقة جديدة لتحمّلها مرة أخرى.",
    "Will I be charged again?": "هل سيُخصم المبلغ مني مرة أخرى؟",
    "No. There is no subscription and no auto-renewal.": "لا. لا يوجد اشتراك ولا تجديد تلقائي.",
    "Can I get a refund?": "هل يمكنني استرداد المبلغ؟",
    "Yes, a full refund if nothing was downloaded with the pass.":
        "نعم، تستردّ المبلغ كاملاً إذا لم تحمّل أي ملف بالباقة.",
    "Building and previewing your CV is free and needs no account. Your account holds your pass.":
        "إنشاء سيرتك الذاتية ومعاينتها مجاني ولا يحتاج إلى حساب. يحفظ حسابك باقتك.",

    # --- accounts (Stage 3) -----------------------------------------------
    # An account is only needed for the PAID features; the free tier stays
    # sign-up-free, and the intro line below says so in both languages.
    "Sign in": "تسجيل الدخول",
    "Sign out": "تسجيل الخروج",
    "Create your account": "إنشاء حساب",
    "Create account": "إنشاء الحساب",
    "Create one": "أنشئ حساباً",
    "Email": "البريد الإلكتروني",
    "Password": "كلمة المرور",
    "Already have an account?": "لديك حساب بالفعل؟",
    "No account yet?": "ليس لديك حساب؟",
    "At least 10 characters. A short phrase you will remember beats a short password.":
        "١٠ أحرف على الأقل. عبارة قصيرة تتذكّرها خير من كلمة مرور قصيرة.",
    "That email and password do not match.":
        "البريد الإلكتروني وكلمة المرور غير متطابقين.",
    "Forgotten your password? Password reset is not available yet — get in touch and we will sort it out.":
        "نسيت كلمة المرور؟ خاصية الاستعادة غير متاحة بعد — تواصل معنا وسنتولّى الأمر.",

    # Raised by app/auth.py and rendered through t() by account.html. These
    # are msgids, so they must match the raise sites BYTE FOR BYTE — see
    # test_auth.py::test_auth_messages_are_all_translated, which reads them
    # out of the module rather than trusting this list.
    "Enter your email address.": "أدخل بريدك الإلكتروني.",
    "That does not look like an email address.": "هذا لا يبدو بريداً إلكترونياً صحيحاً.",
    "That email address is too long.": "هذا البريد الإلكتروني طويل جداً.",
    "Choose a password.": "اختر كلمة مرور.",
    "Use at least 10 characters — a short phrase is easier to remember and harder to guess than a short password.":
        "استخدم ١٠ أحرف على الأقل — عبارة قصيرة أسهل في التذكّر وأصعب في التخمين من كلمة مرور قصيرة.",
    "Use at least 10 characters.": "استخدم ١٠ أحرف على الأقل.",
    "That password is too long.": "كلمة المرور طويلة جداً.",
    "There is already an account with that email.": "يوجد حساب بهذا البريد الإلكتروني بالفعل.",

    # --- landing: families ------------------------------------------------
    "Two families": "عائلتان",
    "Pick the right tool for where the résumé is going.":
        "اختر ما يناسب الجهة التي سترسل إليها سيرتك الذاتية.",
    "Every layout is fed by the same content, so you can move between them without redoing your work.":
        "كل التصاميم تعتمد المحتوى نفسه، فتنتقل بينها دون إعادة أي عمل.",
    "Modern": "مودرن",
    "Colour, structure, personality": "لون وبنية وشخصية",
    "Two-column designs with sidebars, photos, skill graphics and accent palettes. Built to be sent as a PDF and to stand out in a pile.":
        "تصاميم بعمودين مع أشرطة جانبية وصور ورسوم للمهارات وألوان مميزة. مُعدّة لتُرسل بصيغة PDF ولتلفت النظر بين غيرها.",
    "layouts": "تصميماً",
    "Explore Modern →": "استعرض مودرن ←",
    "ATS-Friendly": "متوافقة مع أنظمة التوظيف",
    "Single column, parse-safe": "عمود واحد، سهلة القراءة آلياً",
    "One clean column, canonical section headings, real text for every skill and level. Made to survive applicant-tracking systems and job-portal uploads.":
        "عمود واحد واضح، وعناوين أقسام قياسية، ونص حقيقي لكل مهارة ومستوى. مُعدّة لتجتاز أنظمة تتبّع المتقدمين وبوابات التوظيف.",
    "Explore ATS →": "استعرض المتوافقة ←",

    # --- landing: why it works --------------------------------------------
    "Why it works": "لماذا ينجح",
    "Everything you need to ship a résumé you're proud of.":
        "كل ما تحتاجه لتخرج بسيرة ذاتية تفخر بها.",
    "Live preview": "معاينة مباشرة",
    "Every keystroke re-renders the page. What you see is exactly what exports.":
        "كل حرف تكتبه يعيد رسم الصفحة. ما تراه هو نفسه ما يُصدَّر.",
    "One content model": "محتوى واحد",
    "Type your experience once. Try it in any of the": "اكتب خبرتك مرة واحدة. جرّبها في أيٍّ من",
    "designs instantly.": "تصميماً فوراً.",
    "ATS-safe option": "خيار متوافق مع أنظمة التوظيف",
    "The ATS family is single-column with parse-safe headings and selectable skill levels.":
        "العائلة المتوافقة بعمود واحد، بعناوين سهلة القراءة آلياً ومستويات مهارات قابلة للتحديد.",
    "PDF & Word": "PDF وWord",
    "Pixel-accurate PDF from a real browser engine, plus an editable .docx.":
        "ملف PDF بدقة تامة من محرك متصفح حقيقي، مع ملف ‎.docx‎ قابل للتحرير.",
    "Photo support": "دعم الصور",
    "Drop in a headshot — it's cropped square and placed cleanly where the design expects it.":
        "أضف صورتك الشخصية — تُقصّ مربّعة وتوضع بدقة حيث يتوقعها التصميم.",
    "Nothing to lose": "لا شيء يضيع",

    # --- landing: three steps ---------------------------------------------
    "Three steps": "ثلاث خطوات",
    "From blank to finished in one sitting.": "من صفحة فارغة إلى سيرة مكتملة في جلسة واحدة.",
    "Add your details": "أضف بياناتك",
    "Work through the guided sections — contact, experience, skills, education. Add and reorder entries as you go.":
        "امضِ في الأقسام الموجّهة — التواصل والخبرة والمهارات والتعليم. أضف المدخلات ورتّبها كما تشاء.",
    "Choose a design": "اختر تصميماً",
    "Open the template drawer and switch families or layouts. Your content flows into each one automatically.":
        "افتح لوحة القوالب وبدّل بين العائلات أو التصاميم. ينتقل محتواك إلى كلٍّ منها تلقائياً.",
    "Download": "تنزيل",
    "Export a PDF for sending, or a Word file for portals that ask for one. Come back and tweak anytime.":
        "صدّر ملف PDF للإرسال، أو ملف Word للبوابات التي تطلبه. وعُد للتعديل متى شئت.",

    # --- landing: FAQ -----------------------------------------------------
    "Questions": "أسئلة",
    "Good to know.": "معلومات مفيدة.",
    "Send a": "أرسل تصميم",
    "Is the Word export the same as the PDF?": "هل تصدير Word مطابق لملف PDF؟",
    "It preserves the palette, type pairing, section order and skill levels, but Word can't reproduce every visual detail (gradient rings become dot grids, some spacing shifts). The PDF is the pixel-accurate version.":
        "يحافظ على الألوان واقتران الخطوط وترتيب الأقسام ومستويات المهارات، لكن Word لا يستطيع إعادة إنتاج كل تفصيل بصري (الحلقات المتدرجة تصبح شبكات نقاط، وتتغير بعض المسافات). ملف PDF هو النسخة الدقيقة تماماً.",
    "Do you store my résumé?": "هل تحتفظون بسيرتي الذاتية؟",
    "Can I use my own photo?": "هل يمكنني استخدام صورتي؟",
    "Yes, on the Modern layouts that include a photo. It's cropped to a square and resized on upload.":
        "نعم، في تصاميم مودرن التي تتضمن صورة. تُقصّ مربّعة ويُعدَّل حجمها عند الرفع.",
    "Build your résumé now.": "أنشئ سيرتك الذاتية الآن.",

    # --- gallery ----------------------------------------------------------
    "Modern templates": "قوالب مودرن",
    "ATS-friendly templates": "القوالب المتوافقة مع أنظمة التوظيف",
    "Colour, sidebars and skill graphics. Best sent as a PDF.":
        "ألوان وأشرطة جانبية ورسوم للمهارات. الأفضل إرسالها بصيغة PDF.",
    "Single column, parse-safe headings, selectable skill levels. Best for job portals.":
        "عمود واحد، وعناوين سهلة القراءة آلياً، ومستويات مهارات قابلة للتحديد. الأنسب لبوابات التوظيف.",
    "Two families, one content model. Pick a layout to open it in the builder.":
        "عائلتان ومحتوى واحد. اختر تصميماً لفتحه في المنشئ.",
    "All": "الكل",
    "Soon": "قريباً",
    "Preview coming soon": "المعاينة قريباً",
    "Selected": "محدَّد",
    "Use this": "استخدم هذا",
    "Coming soon": "قريباً",
    "preview": "معاينة",

    # --- builder chrome ---------------------------------------------------
    "Saved": "تم الحفظ",
    "Saving…": "جارٍ الحفظ…",
    "Unsaved changes": "تغييرات غير محفوظة",
    "PDF": "PDF",
    "Pixel-accurate, for sending": "بدقة تامة، للإرسال",
    "Word (.docx)": "‎Word (.docx)‎",
    "Editable, for job portals": "قابل للتحرير، لبوابات التوظيف",
    # The two exports differ on purpose: Word has two layouts shared by all 49
    # templates (themed per template), the PDF is the template itself.
    "Word: editable version · PDF: exact design":
        "Word: نسخة قابلة للتحرير · PDF: التصميم الدقيق",
    "Fill in what applies. Empty sections are hidden from the résumé automatically.":
        "املأ ما ينطبق عليك. الأقسام الفارغة تُخفى من السيرة تلقائياً.",
    "Fit": "ملاءمة",
    "Content runs past one page — trim to fit, or pick a denser layout.":
        "المحتوى يتجاوز صفحة واحدة — اختصره ليناسبها، أو اختر تصميماً أكثر كثافة.",
    "Choose a template": "اختر قالباً",
    "Zoom in": "تكبير",
    "Zoom out": "تصغير",
    "Résumé preview": "معاينة السيرة الذاتية",
    "Close": "إغلاق",
    # The builder's field/list label, indefinite for the same reason as "Role".
    # The résumé section heading is `_AR["language"]` = "اللغة" and is separate.
    "Language": "لغة",

    # --- builder form: sections and fields --------------------------------
    # Anything not here falls through to the DOCUMENT catalogue, which is the
    # point: the form's section names are the resume's section headings.
    "Basics": "الأساسيات",
    "Stat chips": "بطاقات الأرقام",
    "Up to 4 appear on the résumé. A blank metric hides the whole chip.":
        "تظهر أربع بطاقات كحد أقصى. القيمة الفارغة تخفي البطاقة كاملة.",
    "The level word shows as text and as a 5-dot level.":
        "كلمة المستوى تظهر كنص وكخمس نقاط.",
    "Must appear word-for-word in the summary above":
        "يجب أن تظهر حرفياً في النبذة أعلاه",
    "Full name": "الاسم الكامل",
    "Headline / role": "المسمى الوظيفي",
    "Professional summary": "نبذة مهنية",
    "Phrase to highlight": "عبارة للتمييز",
    "Photo": "الصورة",
    "Social link": "رابط اجتماعي",
    "Label": "التسمية",
    "URL": "الرابط",
    "Stat": "رقم",
    "Metric": "القيمة",
    "Caption": "الوصف",
    # Indefinite, because these three are COMPOSED into the add button
    # ("+ إضافة وظيفة"). With the article the button read "add THE job". They
    # are also the entry-title fallback ("وظيفة 1"), which wants the indefinite
    # too. The résumé HEADINGS keep their article and live in `_AR`, untouched.
    "Role": "وظيفة",
    "Job title": "المسمى الوظيفي",
    "Company": "الشركة",
    "Start": "من",
    "End": "إلى",
    "Qualification": "مؤهل",
    "Degree": "الدرجة",
    "School": "المؤسسة التعليمية",
    "Award": "جائزة",
    "Title": "العنوان",
    "Detail": "التفاصيل",
    "Skill": "مهارة",
    "Level": "المستوى",
    "Percent (bars/rings only)": "النسبة (للأشرطة والحلقات فقط)",
    "Tool": "أداة",
    "Reference": "مُعرِّف",
    "Name": "الاسم",
    # --- builder: example placeholders --------------------------------
    "Wren Ashworth": "ورين آشورث",
    "Creative Lead": "مديرة إبداعية",
    "Budget owned": "الميزانية المُدارة",

    # --- builder: status, errors and alerts ---------------------------
    # "Modern" / "ATS-Friendly" were repeated here, identically, and are
    # defined once with the family blurbs above. A dict literal accepts a
    # repeated key and silently keeps the LAST, so the copy that renders is
    # whichever sits lower in the file.
    "Invalid résumé data.": "بيانات السيرة الذاتية غير صالحة.",
    "Could not reach the preview service.": "تعذّر الوصول إلى خدمة المعاينة.",
    "The preview could not be built (server error ": "تعذّر إنشاء المعاينة (خطأ في الخادم ",
    "The photo could not be uploaded (error ": "تعذّر رفع الصورة (خطأ ",
    "The photo could not be uploaded — the server did not answer.":
        "تعذّر رفع الصورة — لم يستجب الخادم.",
    # The template choice lives in localStorage now, so the way a switch fails
    # is no longer "the server said no" — it is a browser that stores nothing
    # (a private window, or site data blocked).
    "The template could not be switched — this browser is not storing anything.":
        "تعذّر تغيير القالب — هذا المتصفح لا يحفظ أي بيانات.",
    # The gallery's version of the same failure. Separate msgid because the
    # gallery SELECTS a template and the drawer SWITCHES one - the reader is
    # at a different point in the journey and "switched" would be wrong there.
    "The template could not be selected — this browser is not storing anything.":
        "تعذّر اختيار القالب — هذا المتصفح لا يحفظ أي بيانات.",
    # Shown instead of the single-user line when the server keeps no résumé
    # (CVSTAND_SERVER_STORE=0). Not a slogan — it is literally what the
    # deployed app does, and in this market it is worth saying plainly.
    "Your résumé stays in your browser. It is never stored on our server.":
        "تبقى سيرتك الذاتية في متصفحك. ولا تُحفظ على خادمنا إطلاقاً.",
    # The install manifest's description. "CVStand" itself is deliberately
    # NOT in the catalogue: a brand names itself the same way in both
    # languages, like the language switcher's own labels above.
    "Build a résumé in minutes — 49 designer layouts, PDF and Word.":
        "أنشئ سيرتك الذاتية في دقائق — ٤٩ تصميماً احترافياً، بصيغتَي PDF وWord.",
    "Content still runs past one page after auto-fit — trim it, or pick a denser layout.":
        "المحتوى ما زال يتجاوز صفحة واحدة بعد الملاءمة التلقائية — اختصره أو اختر تصميماً أكثر كثافة.",
    "Auto-fitted to one page — spacing tightened ":
        "تمت الملاءمة في صفحة واحدة — قُلّصت المسافات بنسبة ",
    "Fix to update preview:": "صحّح ما يلي لتحديث المعاينة:",
    "Could not download the ": "تعذّر تنزيل ",
    " export failed.": " فشل التصدير.",
    "Add": "إضافة",
    "Remove": "حذف",
    # The builder's form is generated in the browser, so these four lived as
    # English literals in builder.js and were invisible to the miss detector -
    # `test_no_label_is_still_hardcoded` walks `_template_files()`, which is
    # Jinja only and has never scanned JS. An Arabic user saw them in English.
    "Bullet points": "النقاط",
    "+ Add bullet": "+ إضافة نقطة",
    # Composed with an already-translated list label ("+ Add" + " " + "Role"),
    # so only the verb is a msgid. See the note at its call site.
    "+ Add": "+ إضافة",

    # --- builder: the DOCUMENT's language (not the interface's) -------------
    # `Résumé language` and its hint lived here until 2026-09-22, alongside
    # `Translate the level words already chosen? `. All three belonged to a
    # control in Basics that let a résumé carry a language of its own. It
    # restated the choice already made in the header, so it was removed; the
    # document follows the interface now and the remap it used to offer runs
    # on boot without asking. Rows removed with it: a translation nothing
    # renders is a dead row, and tests/test_labels.py fails on one.

    # --- the template catalogue (gallery cards + the builder's drawer) ------
    # 49 layout names and 49 one-line blurbs live as English tuples in
    # `registry.py`, and the gallery printed them raw - so an Arabic reader met
    # 49 English cards under an Arabic heading. The msgid is still the English
    # string, so `registry.py` stays the single source of the catalogue and the
    # two cannot drift apart silently: `test_catalogue_has_no_dead_rows` scans
    # `app/**.py` and fails any row whose English no longer appears there.
    #
    # SIX NAMES ARE TYPEFACE PROPER NOUNS - "Fraunces Stack", "Mono Tech",
    # "Wide Caps" (Anton), "Accent Bar" (Archivo), "Serif Executive" and
    # "Centred Serif". A font's name is not a word, so it is NOT transliterated:
    # that is exactly the defect that makes `sample_resume_ar.json` read as
    # English spelled in Arabic letters. Each is translated by what the face
    # DOES on the page ("Fraunces Stack" -> a classical stacked masthead), which
    # also keeps it clear of the equal-strings gate in
    # `test_arabic_differs_from_english_for_every_shell_msgid`.

    # The card chip only. "Modern" and "ATS-Friendly" are the SAME msgids the
    # landing page's family blurbs already define, so they are not repeated
    # here - the copy added with this block said "أنظمة التتبع" where the
    # established vocabulary says "أنظمة التوظيف", and being lower in the file
    # it would have won and split the app's term for ATS in two.
    "ATS": "أنظمة التوظيف",

    # skill-graphic patterns, printed on the card's foot chip
    "dot-grid": "شبكة نقاط",
    "bars": "أشرطة",
    "rings": "حلقات",
    "inline": "في السطر",

    # --- MODERN: names -----------------------------------------------------
    "Editorial Redline": "خط التحرير الأحمر",
    "Navy & Gold": "كحلي وذهبي",
    "Yellow Photo Rail": "شريط الصورة الأصفر",
    "Ribbon Sidebar": "شريط جانبي بأوشحة",
    "Rounded Dark": "داكن بحواف دائرية",
    "Centred Symmetric": "متوسط متماثل",
    "Poster Band": "شريط الملصق",
    "Interlocking Blocks": "كتل متشابكة",
    "Boxed Sections": "أقسام مؤطرة",
    "FinTech Elite": "نخبة التقنية المالية",
    "Colour Header Rail": "شريط ترويسة ملوّن",
    "Typographic Mono": "طباعة أحادية",
    "Band Timeline": "شريط بمسار زمني",
    "Offset Plaque": "لوحة مزاحة",
    "Forest & Amber": "أخضر غابي وكهرماني",
    "Charcoal Rings": "حلقات فحمية",
    "Two-Tone Ribbon": "وشاح بلونين",
    "Interlocking Block": "كتلة متشابكة",
    "Label Gutter": "هامش التسميات",
    "Cotton & Cherry": "قطني وكرزي",
    "Rounded Card Shell": "إطار بطاقة دائري",
    "Vertical Rail Rings": "حلقات بشريط رأسي",
    "Spine Timeline": "مسار زمني بعمود",
    "Hard-Edged Sidebar": "شريط جانبي حاد الحواف",

    # --- MODERN: blurbs ----------------------------------------------------
    "Pure white, hairlines only, chartreuse redline marker":
        "أبيض خالص، وخطوط رفيعة فقط، وعلامة تحرير بلون ليموني",
    "Navy sidebar with a gold band, numeric skill bars":
        "شريط جانبي كحلي مع شريط ذهبي، وأشرطة مهارات رقمية",
    "Heavy display heads over a yellow photo rail":
        "عناوين عريضة فوق شريط صورة أصفر",
    "Ribbon-header sidebar, references block, dot levels":
        "شريط جانبي بعناوين وشاحية، وقسم للمعرّفين، ومستويات بالنقاط",
    "Rounded dark sidebar, black pill headers, coral sliders":
        "شريط جانبي داكن دائري، وعناوين سوداء بيضاوية، ومؤشرات مرجانية",
    "Centred header, symmetric two-column body, bar levels":
        "ترويسة متوسطة، ومتن من عمودين متماثلين، ومستويات بالأشرطة",
    "Poster masthead over a two-tone body, early-career":
        "ترويسة كالملصق فوق متن بلونين، لبداية المسيرة المهنية",
    "Navy and pale-blue interlocking blocks, dot-grid levels":
        "كتل متشابكة بالكحلي والأزرق الفاتح، ومستويات بشبكة نقاط",
    "Yellow boxed-section rail with boxed entries":
        "شريط أقسام مؤطرة بالأصفر مع مدخلات مؤطرة",
    "Editorial sidebar tuned for finance leadership":
        "شريط جانبي تحريري مهيأ لقيادات القطاع المالي",
    "Photo rail plus a colour header block, dot levels":
        "شريط صورة مع كتلة ترويسة ملوّنة، ومستويات بالنقاط",
    "Full-bleed typographic mono with ring skill diagrams":
        "طباعة أحادية ممتدة بالكامل مع حلقات لمستويات المهارات",
    "Colour band over a single-column timeline, finance":
        "شريط ملوّن فوق مسار زمني بعمود واحد، للقطاع المالي",
    "Offset plaque with flag headers, graphic-design":
        "لوحة مزاحة بعناوين كالأعلام، للتصميم الجرافيكي",
    "Forest sidebar, amber band, seam photo, skill bars":
        "شريط جانبي أخضر غابي، وشريط كهرماني، وصورة على الحد، وأشرطة مهارات",
    "Charcoal rail with a ring cluster, circular levels":
        "شريط فحمي مع تجمّع حلقات، ومستويات دائرية",
    "Two-tone ribbon banners, photo top-right":
        "لافتات وشاحية بلونين، والصورة في الأعلى",
    "Interlocking two-tone block with a straddling photo":
        "كتلة متشابكة بلونين مع صورة متداخلة بينهما",
    "Label-gutter editorial, product management":
        "تحرير بهامش تسميات، لإدارة المنتجات",
    "Cotton sidebar, cherry rail, dot-grid expertise":
        "شريط جانبي قطني، وشريط كرزي، وخبرات بشبكة نقاط",
    "Rounded card shell with pill headers, dot levels":
        "إطار بطاقة دائري بعناوين بيضاوية، ومستويات بالنقاط",
    "Vertical RESUME rail, bold type, circular rings":
        "شريط رأسي بكلمة السيرة، وخط عريض، وحلقات دائرية",
    "Spine timeline with pill tags, software engineering":
        "مسار زمني بعمود مع وسوم بيضاوية، لهندسة البرمجيات",
    "Hard-edged sidebar, block headers, gold skill rings":
        "شريط جانبي حاد الحواف، وعناوين كتلية، وحلقات مهارات ذهبية",

    # --- ATS: names --------------------------------------------------------
    "Tech Lead": "قائد تقني",
    "Data Scientist": "عالم بيانات",
    "Portal Standard": "معيار بوابات التوظيف",
    "Sectioned Plum": "أقسام برقوقية",
    "Rule Stack": "خطوط متراصة",
    "Accent Band": "شريط لوني",
    "Big Type": "خط كبير",
    "Ledger": "دفتر الأستاذ",
    "Marker": "قلم التظليل",
    "Caps Tick": "عناوين بعلامات صح",
    "Serif Executive": "تنفيذي بخط مذيّل",
    "Mono Tech": "تقني بخط أحادي",
    "Numbered": "مرقّم",
    "Split Rule": "خط مجزّأ",
    "Fraunces Stack": "ترويسة كلاسيكية متراصة",
    "Wide Caps": "أحرف كبيرة عريضة",
    "Indent Rule": "خط بإزاحة",
    "Ochre Ledger": "دفتر بلون المغرة",
    "Centred Serif": "مذيّل متوسط",
    "Mono Label": "تسميات أحادية",
    "Accent Bar": "شريط لوني ممتد",
    "Open Air": "فضاء مفتوح",
    "Narrow Two-Tone": "ضيّق بلونين",
    "Dense Career": "مسيرة مكثّفة",

    # --- ATS: blurbs -------------------------------------------------------
    "Signal blue, rule-to-margin heads, dot-grid levels":
        "أزرق إشاري، وعناوين بخطوط ممتدة إلى الهامش، ومستويات بشبكة نقاط",
    "Teal accent, grouped skill levels, metric lines":
        "لمسة فيروزية، ومستويات مهارات مجمّعة، وأسطر بالأرقام",
    "The safest single column — dot-grid levels, plain rules":
        "أكثر التصاميم أمانًا بعمود واحد — مستويات بشبكة نقاط وخطوط بسيطة",
    "Pure white, redline marker, ATS-safe port of Modern 1":
        "أبيض خالص، وعلامة تحرير حمراء، نسخة متوافقة مع أنظمة التتبع من مودرن ١",
    "Sectioned editorial, plum accent, bar levels":
        "تحرير مقسّم، ولمسة برقوقية، ومستويات بالأشرطة",
    "Steel accent, hairline sections, quiet structure":
        "لمسة فولاذية، وأقسام بخطوط رفيعة، وبنية هادئة",
    "Full-width navy masthead over a linear body":
        "ترويسة كحلية بعرض الصفحة فوق متن خطّي",
    "No rules — space-only structure, inline skill run":
        "بلا خطوط — بنية بالمسافات وحدها، ومهارات في سطر متصل",
    "Double rules, tabular dates, serif masthead":
        "خطوط مزدوجة، وتواريخ بمحاذاة جدولية، وترويسة بخط مذيّل",
    "Pure white, hairlines only, one highlight swipe":
        "أبيض خالص، وخطوط رفيعة فقط، ومسحة تظليل واحدة",
    "Teal accent, tick-marked section labels":
        "لمسة فيروزية، وتسميات أقسام بعلامات صح",
    "Ink only, executive register, generous leading":
        "حبر فقط، وطابع تنفيذي، وتباعد أسطر سخي",
    "Monospace labels, signal blue, engineering register":
        "تسميات بخط أحادي، وأزرق إشاري، وطابع هندسي",
    "Numbered sections, rust accent, flush-left":
        "أقسام مرقّمة، ولمسة صدئة، ومحاذاة إلى بداية السطر",
    "Plum accent, label-then-rule section heads":
        "لمسة برقوقية، وعناوين أقسام بتسمية يتبعها خط",
    "Fraunces masthead, terracotta accent, double-rule heads":
        "ترويسة بخط كلاسيكي، ولمسة طينية، وعناوين بخطين",
    "Anton masthead, forest accent, hairline-only":
        "ترويسة بخط عريض، ولمسة خضراء غابية، وخطوط رفيعة فقط",
    "Indigo accent, left border marking each section":
        "لمسة نيلية، وحد جانبي يميّز كل قسم",
    "Mono dates, right-hand rule column, warm neutral":
        "تواريخ بخط أحادي، وعمود خطوط جانبي، وحياد دافئ",
    "Burgundy accent, centred masthead, quiet register":
        "لمسة عنابية، وترويسة متوسطة، وطابع هادئ",
    "Cyan on slate, monospace headings, engineering":
        "سماوي على رمادي أردوازي، وعناوين بخط أحادي، للهندسة",
    "One full-bleed crimson band, Archivo black masthead":
        "شريط قرمزي واحد ممتد، وترويسة بخط أسود عريض",
    "Teal accent, no rules at all, space-only structure":
        "لمسة فيروزية، بلا خطوط إطلاقًا، وبنية بالمسافات وحدها",
    "Olive accent, condensed type, tight rules":
        "لمسة زيتونية، وخط مضغوط، وخطوط متقاربة",
    "Steel blue, built for long multi-role histories":
        "أزرق فولاذي، مصمّم للمسيرات الطويلة متعددة الأدوار",

    # --- builder: the Fonts section (docs/CVSTAND_FONT_CONTROLS.md) -------
    "Fonts": "الخطوط",
    "Headings": "عناوين الأقسام",
    "Same as Headings": "مثل عناوين الأقسام",
    "Details": "التفاصيل",
    "Font": "الخط",
    "Weight": "السماكة",
    "Size": "الحجم",
    "Template default": "افتراضي القالب",
    "only weight": "السماكة الوحيدة",
    "pt": "نقطة",
    "Creative, best for design/creative roles": "إبداعي، الأنسب لوظائف التصميم والإبداع",
    "Very light text may look faint when printed.":
        "قد يبدو النص الرفيع جداً باهتاً عند الطباعة.",
    "Some font choices are not available in this language and were reset to the template default:":
        "بعض خيارات الخطوط غير متاحة في هذه اللغة، فأُعيدت إلى افتراضي القالب:",
    "Dismiss": "إخفاء",
    # error pages (2026-10-08)
    "Home": "الرئيسية",
    "Page not found": "الصفحة غير موجودة",
    "That page does not exist. It may have moved, or the link is mistyped.":
        "هذه الصفحة غير موجودة. ربما نُقلت، أو أن الرابط مكتوب بشكل خاطئ.",
    "Something went wrong": "حدث خطأ ما",
    "The server could not finish this request. Please try again.":
        "تعذّر على الخادم إكمال هذا الطلب. يُرجى المحاولة مرة أخرى.",
    # the ribbon above the preview (2026-10-07): commands and the labels toggle
    "Section": "القسم",
    "Undo": "تراجع",
    "Nothing to undo": "لا يوجد ما يُتراجع عنه",
    "Default fonts": "الخطوط الافتراضية",
    "Reset Name, Headings and Details to this template's own fonts":
        "إعادة الاسم وعناوين الأقسام والتفاصيل إلى خطوط هذا القالب الأصلية",
    "Show labels": "إظهار التسميات",
    "Hide labels": "إخفاء التسميات",
    # paper size (feature/paper-size): the ribbon's A4 / Letter switch
    "Paper size": "حجم الورق",
    # The paper's own name, kept Latin like "A4" (user: «حجم الورق: A4 / Letter»)
    "Letter": "Letter",
    "A4: the international paper size": "A4: مقاس الورق الدولي",
    "US Letter: the USA and Canada": "Letter: مقاس الولايات المتحدة وكندا",
    # the cover letter (2026-10-18)
    "Add a cover letter": "أضف خطاب تقديم",
    "Cover letter": "خطاب التقديم",
    "CV": "السيرة الذاتية",
    "CV + cover letter": "السيرة + خطاب التقديم",
    "What to download": "ما الذي تريد تنزيله",
    "Cover letter preview": "معاينة خطاب التقديم",
    "Drawn in your template's colours and fonts. One page, after the CV.":
        "يُرسم بألوان قالبك وخطوطه، في صفحة واحدة بعد السيرة الذاتية.",
    "Recipient name": "اسم المرسَل إليه",
    "Recipient title": "منصب المرسَل إليه",
    "Company address": "عنوان الشركة",
    "Date": "التاريخ",
    "Subject / role": "الموضوع / الوظيفة",
    "Greeting": "التحية",
    "Paragraph": "فقرة",
    "Body paragraphs": "فقرات الخطاب",
    "Closing": "الختام",
    "Signature name": "الاسم في التوقيع",
    "Empty: your name from Basics": "إن تُرك فارغاً: اسمك من الأساسيات",
    "The letter runs past one page — shorten it.": "الخطاب أطول من صفحة واحدة — اختصره.",
    # Import my CV (2026-10-18)
    "Import my CV": "استيراد سيرتي الذاتية",
    "Cancel": "إلغاء",
    "Upload a PDF, Word (.docx) or text file, up to %(n)s MB, or paste your CV below.":
        "ارفع ملف PDF أو Word ‏(.docx) أو ملفاً نصياً، حتى %(n)s ميغابايت، أو الصق سيرتك الذاتية في الأسفل.",
    "CV file": "ملف السيرة الذاتية",
    "…or paste the text of your CV": "…أو الصق نص سيرتك الذاتية",
    "Your CV text is sent to Anthropic to read it; files are not stored.":
        "يُرسَل نص سيرتك الذاتية إلى Anthropic لقراءته؛ ولا تُحفَظ الملفات.",
    "Read my CV": "اقرأ سيرتي الذاتية",
    "Reading…": "جارٍ القراءة…",
    "Check what was found": "راجع ما عُثر عليه",
    "Add to my CV": "أضِف إلى سيرتي",
    "Replace my CV": "استبدل سيرتي",
    "We could not place this text — copy anything you need":
        "تعذّر علينا وضع هذا النص — انسخ ما تحتاج إليه",
    "Press Ctrl+C to copy the selected text.": "اضغط Ctrl+C لنسخ النص المحدد.",
    "Show text we could not place (%(n)s)": "اعرض النص الذي تعذّر وضعه (%(n)s)",
    "Hide text we could not place (%(n)s)": "أخفِ النص الذي تعذّر وضعه (%(n)s)",
    "Copy": "نسخ",
    "Copied": "تم النسخ",
    "Choose a file or paste your CV text.": "اختر ملفاً أو الصق نص سيرتك الذاتية.",
    "The server did not answer. Nothing in your CV changed.":
        "لم يستجب الخادم. لم يتغيّر شيء في سيرتك الذاتية.",
    "The CV could not be read (error ": "تعذّرت قراءة السيرة الذاتية (خطأ ",
    "Nothing that belongs on a CV was found in this text.":
        "لم يُعثر في هذا النص على شيء يخص السيرة الذاتية.",
    "This CV is written in Arabic. Switch the builder to العربية, then import it there.":
        "هذه السيرة الذاتية مكتوبة بالعربية. حوّل المنشئ إلى العربية، ثم استوردها هناك.",
    "This CV is written in English. Switch the builder to English, then import it there.":
        "هذه السيرة الذاتية مكتوبة بالإنجليزية. حوّل المنشئ إلى English، ثم استوردها هناك.",
    "Found %(n)s items. Nothing changes in your CV until you choose.":
        "عُثر على %(n)s عنصراً. لن يتغيّر شيء في سيرتك حتى تختار.",
    "%(n)s more were left out because they are not word for word in your CV.":
        "واستُبعد %(n)s غيرها لأنها لا ترد حرفياً في سيرتك الذاتية.",
    "There is no CV text to read.": "لا يوجد نص سيرة ذاتية لقراءته.",
    "The file is larger than 5 MB.": "حجم الملف أكبر من 5 ميغابايت.",
    "Please choose a PDF, a Word (.docx) or a text (.txt) file.":
        "يُرجى اختيار ملف PDF أو Word ‏(.docx) أو ملف نصي (.txt).",
    "Word files with macros are not accepted. Save it as .docx first.":
        "لا تُقبل ملفات Word التي تحتوي على وحدات ماكرو. احفظه بصيغة ‎.docx أولاً.",
    "This PDF has no readable text - it looks like a scan or a picture. Try the Word file, or paste the text.":
        "لا يحتوي ملف PDF هذا على نص قابل للقراءة — يبدو صورة أو مستنداً ممسوحاً. جرّب ملف Word، أو الصق النص.",
    "This file could not be read - it may be damaged.": "تعذّرت قراءة هذا الملف — ربما يكون تالفاً.",
    "This is longer than a CV. Paste the CV part only.": "هذا أطول من سيرة ذاتية. الصق جزء السيرة الذاتية فقط.",
    "This text file's encoding is not recognised. Save it as UTF-8.":
        "لم يُتعرَّف على ترميز هذا الملف النصي. احفظه بترميز UTF-8.",
    "You have used today's imports. More tomorrow.": "استنفدت عمليات الاستيراد لهذا اليوم. المزيد غداً.",
    "The AI assistant is resting until next month.": "المساعد الذكي متوقف حتى الشهر القادم.",
    "Import my CV is coming soon.": "استيراد السيرة الذاتية قريباً.",
    "The CV could not be read this time. Nothing in your CV changed - try again in a minute.":
        "تعذّرت قراءة السيرة الذاتية هذه المرة. لم يتغيّر شيء في سيرتك — حاول مرة أخرى بعد دقيقة.",
    "The imported details were added to your CV. Undo (Ctrl+Z) takes them out again.":
        "أُضيفت التفاصيل المستوردة إلى سيرتك الذاتية. التراجع (Ctrl+Z) يزيلها.",
    # Import my CV, rule-based reader + Replace safeguards (2026-11-29)
    "Your file is read on our server to fill in your CV, then discarded. It is not stored or sent to anyone.":
        "يُقرأ ملفك على خادمنا لملء سيرتك الذاتية ثم يُحذف. لا يُحفَظ ولا يُرسَل إلى أي جهة.",
    "Restore my CV from before the last import": "استعد سيرتي الذاتية كما كانت قبل آخر استيراد",
    "Replace your current CV?": "هل تريد استبدال سيرتك الذاتية الحالية؟",
    "This will replace your current CV with the imported one. A copy of your current CV is kept in this browser first, so you can restore it; Undo (Ctrl+Z) also brings it back.":
        "سيؤدي هذا إلى استبدال سيرتك الذاتية الحالية بالمستوردة. تُحفَظ نسخة من سيرتك الحالية في هذا المتصفح أولاً لتتمكن من استعادتها، كما يعيدها التراجع (Ctrl+Z).",
    "Back": "رجوع",
    "Restore": "استعادة",
    "Your CV was replaced with the imported one. Your old CV was backed up: Restore brings it back, and so does Undo (Ctrl+Z).":
        "استُبدلت سيرتك الذاتية بالمستوردة. حُفظت نسخة من سيرتك السابقة: زر الاستعادة يعيدها، وكذلك التراجع (Ctrl+Z).",
    "Your CV from before the import was restored. Undo (Ctrl+Z) takes you back to the imported one.":
        "استُعيدت سيرتك الذاتية كما كانت قبل الاستيراد. التراجع (Ctrl+Z) يعيدك إلى المستوردة.",
    "Your current CV could not be backed up in this browser, so it was not replaced. Use Add instead, or free some browser storage.":
        "تعذّر حفظ نسخة من سيرتك الحالية في هذا المتصفح، لذلك لم تُستبدل. استخدم الإضافة بدلاً من ذلك، أو أفرغ بعض مساحة تخزين المتصفح.",
    "This file is password-protected. Save a copy without the password and try again.":
        "هذا الملف محمي بكلمة مرور. احفظ نسخة منه بلا كلمة مرور ثم حاول مرة أخرى.",
    "Old Word files (.doc) are not accepted. Open it in Word and save it as .docx first.":
        "لا تُقبل ملفات Word القديمة ‏(.doc). افتحه في Word واحفظه بصيغة ‎.docx أولاً.",
    "RTF files are not accepted. Save it as .docx or .txt first.":
        "لا تُقبل ملفات RTF. احفظه بصيغة ‎.docx أو ‎.txt أولاً.",
    "This does not look like a text file. Choose the CV itself as a PDF, Word (.docx) or text (.txt) file.":
        "لا يبدو هذا ملفاً نصياً. اختر السيرة الذاتية نفسها بصيغة PDF أو Word ‏(.docx) أو ملف نصي (.txt).",
    "This file took too long to read. Try the Word file, or paste the text.":
        "استغرقت قراءة هذا الملف وقتاً طويلاً. جرّب ملف Word، أو الصق النص.",
    "The reader is busy. Try again in a minute.": "القارئ مشغول. حاول مرة أخرى بعد دقيقة.",
    "Request refused": "تم رفض الطلب",
    "This request did not come from CVStand. Reload the page and try again.":
        "لم يصدر هذا الطلب من CVStand. أعد تحميل الصفحة وحاول مرة أخرى.",
    "You have imported several CVs this hour. Try again later.":
        "استوردت عدة سير ذاتية خلال هذه الساعة. حاول مرة أخرى لاحقاً.",
    # account settings: your data, clear this browser, delete (2026-12-05)
    "Your account": "حسابك",
    "Delete my account": "حذف حسابي",
    "Your account has been deleted": "تم حذف حسابك",
    "Your CVs and settings have been cleared from this browser.":
        "تم مسح سيرك الذاتية وإعداداتك من هذا المتصفح.",
    "Clear every CV CVStand saved in this browser? This cannot be undone.":
        "هل تريد مسح كل السير الذاتية التي حفظها CVStand في هذا المتصفح؟ لا يمكن التراجع عن ذلك.",
    "Signed in as": "مسجّل الدخول باسم",
    "Your data": "بياناتك",
    "On our server we keep your email address, a scrambled form of your password and the date you joined. If you use AI import, we also keep a daily count of uses. Your CVs are stored in your browser, not on our server.":
        "نحتفظ على خادمنا ببريدك الإلكتروني، وبكلمة المرور في صورة مُعمّاة، وبتاريخ انضمامك. وإذا استخدمت الاستيراد بالذكاء الاصطناعي نحتفظ أيضاً بعدد يومي لمرات الاستخدام. أما سيرك الذاتية فمحفوظة في متصفحك، لا على خادمنا.",
    "Download my data": "تنزيل بياناتي",
    "This browser": "هذا المتصفح",
    "Remove the CVs and settings CVStand saved in this browser. Other browsers and devices are not affected.":
        "أزل السير الذاتية والإعدادات التي حفظها CVStand في هذا المتصفح. لا يتأثر أي متصفح أو جهاز آخر.",
    "Clear my CVs from this browser": "مسح سيري الذاتية من هذا المتصفح",
    "Permanently delete your account and everything our server keeps under it.":
        "احذف حسابك نهائياً مع كل ما يحتفظ به خادمنا تحته.",
    "Privacy Policy": "سياسة الخصوصية",
    "This permanently deletes your account: your email address, your password and every record our server keeps under it. You will be signed out. This cannot be undone.":
        "سيؤدي هذا إلى حذف حسابك نهائياً: بريدك الإلكتروني وكلمة المرور وكل سجل يحتفظ به خادمنا تحته، وسيتم تسجيل خروجك. لا يمكن التراجع عن ذلك.",
    "Your CVs are stored in your browser, not on our server. Leave the box below ticked to clear them from this browser too and to remove their photos from our server.":
        "سيرك الذاتية محفوظة في متصفحك، لا على خادمنا. أبقِ الخيار أدناه محدَّداً لمسحها من هذا المتصفح أيضاً وإزالة صورها من خادمنا.",
    "If you have paid us, the payment provider keeps the payment record for as long as the law requires, and any time left on your pass is lost.":
        "إذا كنت قد دفعت لنا، فإن مزوّد الدفع يحتفظ بسجل الدفع للمدة التي يفرضها القانون، وتضيع أي مدة متبقية من باقتك.",
    "Type the email address of this account to confirm.":
        "اكتب البريد الإلكتروني لهذا الحساب للتأكيد.",
    "To confirm, type your email address": "للتأكيد، اكتب بريدك الإلكتروني",
    "Also clear my CVs from this browser and remove their photos from our server":
        "امسح أيضاً سيري الذاتية من هذا المتصفح وأزل صورها من خادمكم",
    "Delete my account permanently": "حذف حسابي نهائياً",
    "Your account and its records have been removed from our server, and you have been signed out.":
        "أُزيل حسابك وسجلاته من خادمنا، وتم تسجيل خروجك.",
    "Your CVs are still saved in this browser. You can clear them now.":
        "ما زالت سيرك الذاتية محفوظة في هذا المتصفح، ويمكنك مسحها الآن.",
    "Back to the home page": "العودة إلى الصفحة الرئيسية",
    # legal pages (app/legal.py)
    "Legal": "معلومات قانونية",
    "Last updated": "آخر تحديث",
    "Terms of Use": "شروط الاستخدام",
    "Refund Policy": "سياسة الاسترداد",
    "Cookie notice": "ملفات تعريف الارتباط",
    "Contact": "تواصل معنا",
    # font groups (registry.GROUP_LABEL)
    "Sans": "بلا زوائد",
    "Serif": "بزوائد",
    "Display": "عناوين عريضة",
    "Kufi / Sans": "كوفي / بلا زوائد",
    "Modern / stylised": "حديث / مزخرف",
    "Naskh": "نسخ",
    "Calligraphic": "خطّي (رقعة)",
    "Display / Playful": "عناوين / مرح",
    # weight names (registry.WEIGHT_LABEL)
    "Thin": "نحيف جداً",
    "ExtraLight": "رفيع جداً",
    "Light": "رفيع",
    "Regular": "عادي",
    "Medium": "متوسط",
    "SemiBold": "شبه عريض",
    "Bold": "عريض",
    "ExtraBold": "عريض جداً",
    "Black": "أسود",
}


def _as_html(text: str) -> Markup:
    """Escape a catalogue string the way HTML text is escaped - and no further.

    Jinja's autoescape also turns `'` into `&#39;` and `"` into `&#34;`, which
    is correct for untrusted data and wrong here: these strings are OUR OWN, and
    escaping the apostrophe in "it's free" changes the shell's bytes for no
    safety gain. So `&`, `<`, `>` and `"` are escaped (the first three for text
    nodes, `"` so the result is also safe inside a double-quoted attribute) and
    the apostrophe is left alone.

    Only ever applied to a string that IS in the catalogue - i.e. one this
    project wrote. An unknown msgid falls through to normal autoescaping.
    """
    return Markup(text.replace("&", "&amp;").replace("<", "&lt;")
                      .replace(">", "&gt;").replace('"', "&quot;"))


def ui_t(text: str, lang: str = "en") -> str:
    """Translate an app-shell string for the reader's interface language.

    Falls through to the document catalogue so a form label and the heading it
    produces cannot disagree. Like `t()`, an untranslated string renders in
    English rather than raising - the interface must not 500 over a missing
    label - and coverage is enforced by tests instead.
    """
    key = _key(text)
    known = text in _UI_AR or key in _UI_AR or key in _AR
    if lang != "ar":
        return _as_html(text) if known else text
    out = _UI_AR.get(text) or _UI_AR.get(key) or _AR.get(key)
    return _as_html(out) if out else (_as_html(text) if known else text)


def ui_catalogue(lang: str) -> dict[str, str]:
    """Every shell string in one dict, for handing to builder.js.

    The form is generated in the browser, so its labels cannot go through a
    Jinja call; the page ships the table instead. Built from the SAME source as
    `ui_t`, so the two can never drift.

    Keyed by the FOLDED msgid, and the client folds before looking up. The two
    catalogues are cased differently - `_UI_AR` holds the string as written
    ("Full name") while `_AR` holds it folded ("contact") - so a table keyed by
    either one alone misses half its entries. That is not hypothetical: it
    shipped for one render, and the builder's Contact section stayed in English
    while Basics translated.

    English returns an EMPTY table on purpose. The msgid IS the English string,
    so there is nothing to look up, and shipping an identity mapping would only
    create a second place for English to drift.
    """
    if lang == "en":
        return {}
    out: dict[str, str] = {}
    for src in (_AR, _UI_AR):
        for k in src:
            out[_key(k)] = ui_t(k, lang)
    return out


# ---------------------------------------------------------------------------
# Level vocabularies, per DOCUMENT language.
#
# These are not interface strings: whatever the user picks is STORED in
# `skills[].level` / `languages[].level` and printed on the resume, so they
# follow the document's language, not the reader's. Someone writing an English
# resume from an Arabic interface must not end up with an Arabic level word on
# an otherwise English page.
#
# Split into two lists, which the builder previously did not do. It offered one
# combined list of eight, so a SKILL could be set to "Fluent" - a word
# `LEVEL_DOTS` does not map, which is not "unrated" either, so the macros drew a
# five-dot row with zero filled: a graphic asserting "none" beside the word
# "Fluent". Separating them makes that unreachable from the UI. (Data already
# stored that way is untouched; see RESUME_HERE.md.)
#
# The skill words are exactly `schema.LEVEL_DOTS`'s keys in each language, so a
# level picked here always maps to a dot count.
SKILL_LEVELS = {
    "en": ["Expert", "Advanced", "Proficient", "Foundational"],
    "ar": ["خبير", "متقدم", "متمكن", "أساسي"],
}

LANGUAGE_LEVELS = {
    "en": ["Native", "Fluent", "Conversational", "Basic"],
    "ar": ["اللغة الأم", "بطلاقة", "محادثة", "أساسي"],
}


def levels_for(lang: str) -> dict[str, list[str]]:
    lang = lang if lang in SKILL_LEVELS else "en"
    return {"skill": SKILL_LEVELS[lang], "language": LANGUAGE_LEVELS[lang]}


def all_levels() -> dict[str, dict[str, list[str]]]:
    """Every document language's vocabularies at once, for builder.js.

    `levels_for()` answers "what words does THIS document offer" and is what
    the form's dropdowns are built from. This answers a different question:
    when the user changes the document's language in the builder, the page has
    to re-offer the OTHER language's words - and translate the ones already
    stored - without a round trip.

    The translation is positional: the two lists in a pair are the same length
    and ordered strongest-first in both languages, so index i means the same
    level in either. `tests/test_document_language.py` gates that invariant,
    because it is the only thing making the client-side remap correct.
    """
    return {lang: levels_for(lang) for lang in SKILL_LEVELS}
