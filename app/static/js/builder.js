/* CVStand builder — form generation, live preview, autosave, template drawer.
   Vanilla JS, no build step. */
(() => {
  "use strict";

  const S = window.__STATE__;
  const EP = S.endpoints;
  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  /* ---------- where the résumé lives ----------
     The BROWSER owns it. The server used to, in one global data/resume.json,
     which is right for a tool on your own machine and is the one thing that
     cannot survive a public URL: two visitors read and overwrite each other's
     document, with no bug anywhere in the code.

     localStorage instead — per browser by construction, no account needed to
     be safe, and the CV never reaches the server's disk. The server is handed
     the document only to render or export it, and keeps nothing.

     The page still ships #resume-data. It is the SEED, not the store: what a
     first-time visitor starts from. A stored résumé always wins over it.

     Reads and writes are wrapped because localStorage throws outright in some
     configurations (private windows, site data blocked) rather than returning
     null — an uncaught throw here would take the whole builder down at boot,
     for a feature the user could live without. */
  /* ONE RÉSUMÉ PER LANGUAGE (2026-10-07).

     There used to be one slot, "cvstand:resume", for both languages, and the
     page's seed (#resume-data: the demo CV in the chosen language) was used
     only while that slot was empty. So the document a visitor saw in Arabic
     depended on what they had last done in English:
       - one English edit, then العربية: the Arabic builder opened on the
         English text, headings in Arabic around it ("English text instead of
         Arabic");
       - an Arabic CV, then an English edit, then back: the English edit had
         overwritten the only copy, and the Arabic was gone ("Arabic details
         lost").
     Measured in Chromium before the fix, both every time. Each language now
     keeps its own document, and switching the header only chooses which one
     is open: nothing typed in one language is touched by work in the other.

     The language comes from the page (`doc_lang`, the header's choice), never
     from the cookie - see `docLang` below. */
  const LEGACY_STORE_KEY = "cvstand:resume";
  const STORE_LANG = JSON.parse($("#i18n-data").textContent).doc_lang || "en";
  const STORE_KEY = LEGACY_STORE_KEY + ":" + STORE_LANG;
  const TPL_KEY = "cvstand:template";

  function readStored(key) {
    try { return window.localStorage.getItem(key); } catch (_) { return null; }
  }
  function writeStored(key, value) {
    try { window.localStorage.setItem(key, value); return true; } catch (_) { return false; }
  }
  function removeStored(key) {
    try { window.localStorage.removeItem(key); } catch (_) { /* nothing to free */ }
  }

  /* The old shared slot moves, once, into the slot of the language it is
     WRITTEN in - read from its text, not its `lang`, because the old boot
     code re-stamped `lang` with whatever the header said, so an English CV
     opened once in Arabic says "ar". A slot that already has a document is
     never overwritten. */
  const ARABIC_LETTER = /[؀-ۿ]/;
  function writtenIn(doc) {
    const text = [doc.name, doc.title, doc.summary].filter((x) => typeof x === "string").join(" ");
    return ARABIC_LETTER.test(text) ? "ar" : "en";
  }
  (function adoptLegacySlot() {
    const raw = readStored(LEGACY_STORE_KEY);
    if (raw == null) return;
    try {
      const doc = JSON.parse(raw);
      if (doc && typeof doc === "object" && !Array.isArray(doc)) {
        const key = LEGACY_STORE_KEY + ":" + writtenIn(doc);
        if (readStored(key) == null && !writeStored(key, raw)) return;   // keep it if it cannot move
      }
    } catch (_) { /* corrupt: nothing to move */ }
    removeStored(LEGACY_STORE_KEY);
  })();

  const seed = JSON.parse($("#resume-data").textContent);
  let data = (() => {
    const raw = readStored(STORE_KEY);
    if (!raw) return seed;
    try {
      const parsed = JSON.parse(raw);
      /* A stored value that is not an object is corrupt, not empty. Falling
         back to the seed beats booting the form against a string. */
      return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : seed;
    } catch (_) { return seed; }
  })();
  /* PAPER SIZE (feature/paper-size). `data.paper` is "a4" or "letter"; a CV
     with no paper field is LETTER (it was approved on Letter - app/paper.py).
     A NEW CV - the seed, nothing stored for this language - starts on A4, or on
     Letter when the browser is en-US / en-CA. Set once here; after that it is
     the résumé's own value, saved and undone with it and sent with every
     render and export. */
  const PAPER_H = { a4: 1202, letter: 1100 };
  const paperKey = () => (data.paper === "a4" ? "a4" : "letter");
  const pageH = () => PAPER_H[paperKey()];
  const seedIsNew = $("#resume-data").dataset.new === "1";
  if (data === seed && seedIsNew && !data.paper) {
    const loc = String(navigator.language || "").toLowerCase().replace("_", "-");
    data = Object.assign({}, seed, { paper: loc === "en-us" || loc === "en-ca" ? "letter" : "a4" });
  }
  const catalogue = JSON.parse($("#catalogue-data").textContent);
  let templateKey = readStored(TPL_KEY) || S.templateKey;
  /* A key stored by an older build could name a template that no longer
     exists or was never ported; the drawer would then show nothing selected
     and the preview would 400. */
  if (!catalogue.some((t) => t.key === templateKey && t.ported)) templateKey = S.templateKey;

  /* THE BAR MUST NAME THE TEMPLATE THAT IS ACTUALLY RENDERING.
     `#tpl-label` is rendered by Jinja from the SERVER's meta, and on a
     deployment the server stores nothing - so it always says the server
     default while the preview uses `templateKey`, which came from
     localStorage. Measured on production: localStorage held `ats-t8` ("Big
     Type"), the preview rendered ats-t8, and the bar read "Editorial
     Redline", the deployed default. The exports used ats-t8 too, so the bar
     was the only thing lying.

     Reachable before the gallery button was fixed (switch in the drawer, then
     reload) but rare; now every "Use this" lands here, so it is painted on
     boot from the same value the preview uses. */
  function paintTemplateName(key) {
    const t = catalogue.find((x) => x.key === key);
    if (!t) return;
    $("#tpl-label").textContent = T(t.label);
    /* The chip's COLOUR was being swapped without its TEXT, so switching a
       Modern template for an ATS one left the bar reading "Modern" in an ATS
       colour until the page was reloaded. `lastChild` is the bare text node -
       textContent on the chip itself would delete the `.dot` span. */
    const chip = $(".builder-bar .tpl-name .chip");
    if (!chip) return;
    chip.className = "chip chip-" + t.category;
    chip.lastChild.textContent = t.category === "modern" ? T("Modern") : T("ATS");
  }

  /* Interface strings and level vocabularies, handed over by the server.
     Two different languages on purpose: T() follows the READER (the ui_lang
     cookie) while the level lists follow the RESUME, because a level word is
     stored in the document and printed on the page. See app/i18n.py.

     SKILL and LANGUAGE levels are separate lists. They used to be one list of
     eight, so a skill could be set to "Fluent" - a word LEVEL_DOTS does not
     map and which is not "unrated" either, so the macros drew five dots with
     zero filled beside it. */
  const I18N = JSON.parse($("#i18n-data").textContent);
  /* Folds the msgid the same way the server does (whitespace collapsed,
     lower-cased), because the two catalogues behind it are cased
     differently. English ships an empty table: the msgid IS the English
     string, so T() returning its argument is the whole English path. */
  const fold = (s) => String(s).trim().replace(/\s+/g, " ").toLowerCase();
  const T = (s) => (I18N.strings && I18N.strings[fold(s)]) || s;
  /* COPIES, not the payload's own arrays. The language control swaps these
     IN PLACE (see applyLevelVocab) so that SPEC's `options:` references stay
     live across a re-render; mutating the payload would corrupt the other
     language's list we are about to switch to. */
  const SKILL_LEVELS = I18N.levels.skill.slice();
  const LANGUAGE_LEVELS = I18N.levels.language.slice();
  /* The language of the DOCUMENT, handed down by the server, which is now
     the one the visitor chose in the header (app/routes.py::builder). It used
     to be a separate per-résumé setting with its own control in Basics; that
     control restated a choice already made and was removed on 2026-09-22.

     Read from the payload, never from the cookie: `builder.js` has no business
     parsing `document.cookie`, and a static guard in
     tests/test_document_language.py keeps it that way. */
  const docLang = I18N.doc_lang || "en";

  function applyLevelVocab(lang) {
    const lv = (I18N.levels_by_lang && I18N.levels_by_lang[lang]) || I18N.levels;
    SKILL_LEVELS.length = 0; SKILL_LEVELS.push.apply(SKILL_LEVELS, lv.skill);
    LANGUAGE_LEVELS.length = 0; LANGUAGE_LEVELS.push.apply(LANGUAGE_LEVELS, lv.language);
  }

  const F = (path, label, opts = {}) => Object.assign({ path, label }, opts);

  /* ---------- the cover letter (2026-10-18) ----------
     `data.cover_letter`, in the résumé document itself: so it is stored per
     language with the CV (cvstand:resume:<lang>), undone with it, and sent
     with it to every render and export. Off by default; `enabled` is the
     "Add a cover letter" box. The server draws it in the selected template's
     identity (app/letter.py). */
  const LETTER = JSON.parse($("#letter-data").textContent);
  const LIM = LETTER.limits;
  const letterOn = () => !!(data.cover_letter && data.cover_letter.enabled);

  const SPEC = [
    /* Shown only while the letter is on, first - right under its switch. */
    { id: "letter", title: T("Cover letter"), icon: true, when: letterOn,
      hint: T("Drawn in your template's colours and fonts. One page, after the CV."),
      fields: [
        F("cover_letter.recipient_name", T("Recipient name"), { max: LIM.field }),
        F("cover_letter.recipient_title", T("Recipient title"), { max: LIM.field }),
        F("cover_letter.company", T("Company"), { max: LIM.field }),
        F("cover_letter.company_address", T("Company address"), { type: "textarea", max: LIM.address }),
        F("cover_letter.date", T("Date"), { max: LIM.field }),
        F("cover_letter.subject", T("Subject / role"), { max: LIM.field }),
        F("cover_letter.greeting", T("Greeting"), { max: LIM.field }),
      ],
      list: { path: "cover_letter.paragraphs", label: T("Paragraph"), heading: T("Body paragraphs"), string: true, textarea: true,
              max: LIM.paragraph, most: LIM.paragraphs },
      fieldsAfter: [
        F("cover_letter.closing", T("Closing"), { max: LIM.field }),
        F("cover_letter.signature", T("Signature name"), { max: LIM.field, hint: T("Empty: your name from Basics") }),
      ] },
    { id: "basics", title: T("Basics"), fields: [
      F("name", T("Full name"), { ph: T("Wren Ashworth") }),
      F("title", T("Headline / role"), { ph: T("Creative Lead") }),
      F("summary", T("Professional summary"), { type: "textarea" }),
      F("summary_highlight", T("Phrase to highlight"), { hint: T("Must appear word-for-word in the summary above") }),
      F("photo_url", T("Photo"), { type: "photo" }),
    ]},
    { id: "contact", title: T("Contact"), fields: [
      F("contact.email", T("Email")),
      F("contact.phone", T("Phone")),
      F("contact.address", T("Location")),
      F("contact.site", T("Website")),
    ], list: { path: "contact.social", label: T("Social link"), item: [F("label", T("Label")), F("url", T("URL"))] } },
    { id: "achievements", title: T("Stat chips"), hint: T("Up to 4 appear on the résumé. A blank metric hides the whole chip."),
      list: { path: "achievements", label: T("Stat"), item: [F("metric", T("Metric"), { ph: "$3.2M"  /* a currency example, not a label */ }), F("label", T("Caption"), { ph: T("Budget owned") })] } },
    { id: "experience", title: T("Experience"),
      list: { path: "experience", label: T("Role"), titleKey: "role", bullets: true,
        item: [F("role", T("Job title")), F("company", T("Company")), F("location", T("Location")), F("start", T("Start")), F("end", T("End"))] } },
    { id: "education", title: T("Education"),
      list: { path: "education", label: T("Qualification"), titleKey: "degree", bullets: true,
        item: [F("degree", T("Degree")), F("school", T("School")), F("start", T("Start")), F("end", T("End")), F("gpa", T("GPA"))] } },
    { id: "recognition", title: T("Recognition"),
      list: { path: "recognition", label: T("Award"), titleKey: "title", item: [F("title", T("Title")), F("detail", T("Detail"))] } },
    { id: "skills", title: T("Skills"), hint: T("The level word shows as text and as a 5-dot level."),
      list: { path: "skills", label: T("Skill"), titleKey: "name",
        item: [F("name", T("Skill")), F("level", T("Level"), { type: "select", options: SKILL_LEVELS }), F("percent", T("Percent (bars/rings only)"), { type: "number" })] } },
    { id: "tools", title: T("Tools"), list: { path: "tools", label: T("Tool"), string: true } },
    { id: "languages", title: T("Languages"),
      list: { path: "languages", label: T("Language"), titleKey: "name", item: [F("name", T("Language")), F("level", T("Level"), { type: "select", options: LANGUAGE_LEVELS })] } },
    { id: "references", title: T("References"),
      list: { path: "references", label: T("Reference"), titleKey: "name",
        item: [F("name", T("Name")), F("title", T("Title")), F("phone", T("Phone")), F("email", T("Email"))] } },
    /* The Fonts controls are not a form section any more: they live in the
       ribbon above the preview (ribbonHTML below). */
  ];

  /* ---------- path helpers ---------- */
  function getPath(obj, path) {
    return path.split(".").reduce((o, k) => (o == null ? undefined : o[k]), obj);
  }
  function setPath(obj, path, val) {
    const keys = path.split(".");
    let o = obj;
    for (let i = 0; i < keys.length - 1; i++) {
      const k = keys[i], nextIsIdx = /^\d+$/.test(keys[i + 1]);
      if (o[k] == null) o[k] = nextIsIdx ? [] : {};
      o = o[k];
    }
    o[keys[keys.length - 1]] = val;
  }
  function ensureArray(path) {
    if (!Array.isArray(getPath(data, path))) setPath(data, path, []);
    return getPath(data, path);
  }

  /* ---------- form rendering ---------- */
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  function inputHTML(fld, path) {
    const val = getPath(data, path);
    const id = "f_" + path.replace(/\W/g, "_");
    if (fld.type === "photo") {
      return `<div class="field">
        <label for="${id}">${fld.label}</label>
        <div style="display:flex;gap:10px;align-items:center">
          <input type="file" id="${id}" accept="image/png,image/jpeg,image/webp" data-photo="${path}">
          ${val ? `<img src="${esc(val)}" alt="" style="width:44px;height:44px;border-radius:50%;object-fit:cover;border:1px solid var(--line)">` : ""}
          ${val ? `<button type="button" class="rm" data-clear-photo="${path}">${T("Remove")}</button>` : ""}
        </div>
      </div>`;
    }
    const max = fld.max ? ` maxlength="${fld.max}"` : "";
    if (fld.type === "textarea") {
      return `<div class="field"><label for="${id}">${fld.label}</label>
        <textarea id="${id}" name="${path}"${max}>${esc(val)}</textarea>
        ${fld.hint ? `<small style="color:var(--muted);font-size:11.5px">${fld.hint}</small>` : ""}</div>`;
    }
    if (fld.type === "select") {
      const opts = ['<option value=""></option>'].concat(
        (fld.options || []).map((o) => `<option${o === val ? " selected" : ""}>${esc(o)}</option>`)
      );
      const custom = val && !(fld.options || []).includes(val) ? `<option selected>${esc(val)}</option>` : "";
      return `<div class="field"><label for="${id}">${fld.label}</label>
        <select id="${id}" name="${path}">${opts.join("")}${custom}</select></div>`;
    }
    const t = fld.type === "number" ? "number" : "text";
    return `<div class="field"><label for="${id}">${fld.label}</label>
      <input type="${t}" id="${id}" name="${path}" value="${esc(val)}" ${fld.ph ? `placeholder="${esc(fld.ph)}"` : ""}${max}>
      ${fld.hint ? `<small style="color:var(--muted);font-size:11.5px">${fld.hint}</small>` : ""}</div>`;
  }

  function entryHTML(listCfg, idx) {
    const base = `${listCfg.path}.${idx}`;
    if (listCfg.string) {
      const max = listCfg.max ? ` maxlength="${listCfg.max}"` : "";
      const box = listCfg.textarea
        ? `<textarea name="${base}" aria-label="${esc(listCfg.label)} ${idx + 1}" rows="4"${max}>${esc(getPath(data, base))}</textarea>`
        : `<input type="text" name="${base}" value="${esc(getPath(data, base))}" placeholder="${esc(listCfg.label)}"${max}>`;
      return `<div class="bullet-row${listCfg.textarea ? " is-text" : ""}">
        ${box}
        <button type="button" data-act="rm" data-path="${listCfg.path}" data-idx="${idx}">×</button>
      </div>`;
    }
    const entry = getPath(data, base) || {};
    const title = listCfg.titleKey ? (entry[listCfg.titleKey] || `${listCfg.label} ${idx + 1}`) : `${listCfg.label} ${idx + 1}`;
    const pairs = listCfg.item;
    let inner = "";
    for (let i = 0; i < pairs.length; i += 2) {
      const a = pairs[i], b = pairs[i + 1];
      inner += b
        ? `<div class="grid-2">${inputHTML(a, base + "." + a.path)}${inputHTML(b, base + "." + b.path)}</div>`
        : inputHTML(a, base + "." + a.path);
    }
    let bullets = "";
    if (listCfg.bullets) {
      const arr = Array.isArray(entry.bullets) ? entry.bullets : [];
      bullets = `<div class="bullets"><label style="font-size:12px;font-weight:600;color:var(--muted)">${T("Bullet points")}</label>
        ${arr.map((b, bi) => `<div class="bullet-row">
          <input type="text" name="${base}.bullets.${bi}" value="${esc(b)}">
          <button type="button" data-act="rmbullet" data-path="${base}.bullets" data-idx="${bi}">×</button>
        </div>`).join("")}
        <button type="button" class="add" data-act="addbullet" data-path="${base}.bullets" style="margin-top:8px">${T("+ Add bullet")}</button></div>`;
    }
    return `<div class="entry">
      <div class="entry-head"><b>${esc(title)}</b>
        <button type="button" class="rm" data-act="rm" data-path="${listCfg.path}" data-idx="${idx}">${T("Remove")}</button></div>
      ${inner}${bullets}
    </div>`;
  }

  /* ---------- the font ribbon (docs/CVSTAND_FONT_CONTROLS.md §3.5) ----------
     ONE LINE above the preview (user, 2026-10-08, to give the template the
     height): Section -> Font -> Weight -> Size, with Undo and Default fonts
     before it and the labels toggle after. The Section select chooses which
     group - Name, Headings or Details - the three controls edit; they were
     three groups of three side by side until then. Same nine résumé keys,
     same options, same ids for the section on screen (#ty_<role>_<field>).
     The controls
     were a "Fonts" section at the bottom of the form until 2026-10-07; moved,
     not copied - same ids, same options, same résumé keys, so the preview,
     the PDF and the Word file read exactly what they read before. Every list
     comes from the server's registry for the DOCUMENT's language
     (#typography-data); nothing here knows a font name. "Template default"
     (null) is the first option of each and keeps the template as designed.

     The selects carry data-ty, never a `name`, so the form's input handler
     (which writes strings by path) never sees them; they have their own
     change handler below, which writes numbers and nulls. */
  const TY = JSON.parse($("#typography-data").textContent);
  const TY_KEYS = {
    name: ["font_name", "font_name_weight", "font_name_size"],
    heading: ["font_heading", "font_heading_weight", "font_heading_size"],
    body: ["font_body", "font_body_weight", "font_body_size"],
  };
  const TY_ALL = [].concat(TY_KEYS.name, TY_KEYS.heading, TY_KEYS.body);
  const TY_ROLE_TITLE = { name: "Name", heading: "Headings", body: "Details" };
  /* The Name font is null by default, meaning "Same as Headings" (the
     Headings font and weight); this reserved value is "Template default". */
  const NAME_TEMPLATE = "template";
  const TY_FIELD_TITLE = ["Font", "Weight", "Size"];
  /* Compact mode shows these instead of the words. Decorative: every control
     keeps its <label> for assistive technology, and a tooltip (title). */
  const TY_ICON = {
    font: '<span class="rb-ico-t" aria-hidden="true">Aa</span>',
    weight: '<span class="rb-ico-t rb-ico-b" aria-hidden="true">B</span>',
    size: '<svg class="rb-ico" viewBox="0 0 20 20" aria-hidden="true"><path d="M2.5 15 6 5h.8l3.5 10M3.6 11.6h5.6M14.5 4v12M12 6.5 14.5 4 17 6.5M12 13.5l2.5 2.5 2.5-2.5" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>',
  };
  const TY_SECTION_ICON = '<svg class="rb-ico" viewBox="0 0 20 20" aria-hidden="true"><path d="M3 4.5h14M3 10h14M3 15.5h14" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/><circle cx="6" cy="4.5" r="1.8" fill="currentColor"/><circle cx="13" cy="10" r="1.8" fill="currentColor"/><circle cx="8" cy="15.5" r="1.8" fill="currentColor"/></svg>';
  const TY_ROLES = ["name", "heading", "body"];
  /* Which group the controls edit. Not part of the résumé, so neither saved
     nor undone; it stays where the reader put it while they work. */
  let tyRole = "name";

  function tyFamily(role, name) {
    for (const g of TY.roles[role].groups) {
      for (const f of g.families) if (f.family === name) return f;
    }
    return null;
  }
  const tyNum = (v) => (v == null || v === "" ? null : Number(v));

  /* The font a group actually uses: for the Name, "Same as Headings"
     resolves to the Headings font (the two share their lists). */
  function tyEffective(role) {
    if (role !== "name") return tyFamily(role, data[TY_KEYS[role][0]]);
    if (data.font_name === NAME_TEMPLATE) return null;
    if (data.font_name == null) return tyFamily("name", data.font_heading);
    return tyFamily("name", data.font_name);
  }

  /* The Details at weight 200 below the print threshold: said whichever
     section is on screen, since the controls that caused it may not be. */
  function faintDetails() {
    const fam = tyEffective("body");
    const w = tyNum(data.font_body_weight), size = tyNum(data.font_body_size);
    const eff = size == null ? TY.roles.body.default_size : size;
    return !!fam && w === TY.light.weight && eff < TY.light.below_pt;
  }

  function tyRoleHTML(role) {
    const [fk, wk, sk] = TY_KEYS[role];
    const R = TY.roles[role];
    const fam = tyEffective(role);
    const w = tyNum(data[wk]), size = tyNum(data[sk]);
    const id = (f) => `ty_${role}_${f}`;
    const follows = role === "name" && data.font_name == null;     // Same as Headings
    const own = role === "name" && data.font_name !== NAME_TEMPLATE && !follows ? data.font_name : data[fk];
    const noChoice = follows ? T("Same as Headings") : T("Template default");

    const firstOpts = role === "name"
      ? `<option value="${NAME_TEMPLATE}"${data.font_name === NAME_TEMPLATE ? " selected" : ""}>${T("Template default")}</option>` +
        `<option value=""${follows ? " selected" : ""}>${T("Same as Headings")}</option>`
      : `<option value="">${T("Template default")}</option>`;
    const fontOpts = [firstOpts].concat(
      R.groups.map((g) => `<optgroup label="${esc(T(g.label))}">` +
        g.families.map((f) => `<option value="${esc(f.family)}"${own === f.family ? " selected" : ""}>${esc(f.family)}</option>`).join("") +
        `</optgroup>`)).join("");

    /* Weight follows the font: nothing to choose without one (a weight on
       the template's own face could be a faux bold), and a font with a
       single weight shows that weight, disabled, rather than hiding the
       control - the ribbon stays still (§3.5). Only weights the font really
       has are listed: the registry's offered_weights(). */
    let weightOpts, weightOff = false;
    if (!fam) {
      weightOpts = `<option value="">${noChoice}</option>`;
      weightOff = true;
    } else if (fam.single) {
      const only = fam.weights[0];
      weightOpts = `<option value="${only}">${only} — ${T("only weight")}</option>`;
      weightOff = true;
    } else {
      weightOpts = `<option value="">${noChoice}</option>` +
        fam.weights.map((x) => `<option value="${x}"${x === w ? " selected" : ""}>${x} — ${T(TY.weight_labels[String(x)])}</option>`).join("");
    }
    const sizeOpts = `<option value="">${T("Template default")}</option>` +
      R.sizes.map((x) => `<option value="${x}"${x === size ? " selected" : ""}>${x} ${T("pt")}</option>`).join("");

    /* The ribbon is INTERFACE, not résumé (user, 2026-10-18): its labels, its
       selects and the options inside them stay in the same face as the form
       fields beside them, whatever font is chosen. The font select used to
       draw its own value in the chosen face as a sample; that made the
       ribbon's own text change with every choice. The preview is the sample
       now - only it, the PDF and the Word file follow the chosen fonts. */
    const tag = fam && fam.playful ? `<small class="ty-tag">${T("Creative, best for design/creative roles")}</small>` : "";
    const faint = faintDetails()
      ? `<small class="ty-hint">${T("Very light text may look faint when printed.")}</small>` : "";

    const title = T(TY_ROLE_TITLE[role]);
    const section = `<div class="rb-ctl rb-section"><label for="ty_section" title="${esc(T("Section"))}">` +
      `<span class="rb-lbl">${T("Section")}</span>${TY_SECTION_ICON}</label>` +
      `<select id="ty_section" data-ty="section" title="${esc(T("Section"))}">` +
      TY_ROLES.map((r) => `<option value="${r}"${r === role ? " selected" : ""}>${T(TY_ROLE_TITLE[r])}</option>`).join("") +
      `</select></div>`;
    const ctl = (f, i, inner, extra) => {
      const lbl = T(TY_FIELD_TITLE[i]);
      return `<div class="rb-ctl rb-${f}"><label for="${id(f)}" title="${esc(lbl)}"><span class="rb-lbl">${lbl}</span>${TY_ICON[f]}</label>` +
        `<select id="${id(f)}" data-ty="${f}" data-role="${role}" title="${esc(title + " · " + lbl)}"${extra || ""}>${inner}</select></div>`;
    };
    return `<div class="ty-group" data-ty-role="${role}" role="group" aria-label="${esc(title)}">` +
      `${section}${ctl("font", 0, fontOpts)}` +
      `${ctl("weight", 1, weightOpts, weightOff ? " disabled" : "")}${ctl("size", 2, sizeOpts)}` +
      `${tag}${faint}</div>`;
  }

  /* Re-draw the groups in place, keeping keyboard focus on the control the
     user was on - a re-render must not throw them back to the start. */
  function refreshRibbon() {
    const box = $("#ribbon-groups");
    const active = document.activeElement;
    const keep = active && active.dataset && active.dataset.ty
      ? (active.dataset.ty === "section" ? "#ty_section"
        : `select[data-ty="${active.dataset.ty}"][data-role="${active.dataset.role}"]`) : null;
    box.innerHTML = tyRoleHTML(tyRole);
    if (keep) { const el = $(keep, box); if (el) el.focus(); }
    /* Nothing to reset when every choice is already the template's own. */
    $("#fonts-default").disabled = !TY_ALL.some((k) => data[k] != null);
  }

  /* LABELS OR ICONS. Labels beside the controls by default; the toggle hides
     them (icons + tooltips), and a narrow screen is compact whatever the
     toggle says - nine labelled controls do not fit a phone. The choice is a
     per-browser convenience, so it lives in localStorage, and a browser that
     stores nothing simply keeps the default. */
  const LABELS_KEY = "cvstand:ribbon-labels";
  const narrow = window.matchMedia("(max-width: 900px)");
  function applyRibbonMode() {
    const hidden = readStored(LABELS_KEY) === "hide";
    $("#ribbon").classList.toggle("is-compact", hidden || narrow.matches);
    const btn = $("#ribbon-labels");
    btn.hidden = narrow.matches;
    btn.setAttribute("aria-pressed", String(!hidden));
    const tip = hidden ? T("Show labels") : T("Hide labels");
    btn.title = tip;
    btn.setAttribute("aria-label", tip);
  }
  $("#ribbon-labels").addEventListener("click", () => {
    writeStored(LABELS_KEY, readStored(LABELS_KEY) === "hide" ? "show" : "hide");
    applyRibbonMode();
  });
  if (narrow.addEventListener) narrow.addEventListener("change", applyRibbonMode);

  /* ---------- undo (2026-10-07) ----------
     Every change the user makes in the builder - typing, a list entry or
     bullet added or removed, a photo, a font / weight / size, Default fonts,
     a template - first pushes a snapshot of the state it is about to change.
     Undo restores the last one: the résumé (`data`) and the template, which
     between them are everything the preview, the PDF and the Word file are
     made from - the exports POST exactly this state, so they follow an undo
     with no code of their own.

     Typing is coalesced: one step per burst in one field (a pause of more
     than UNDO_BURST_MS, or another field, starts a new step), the way a word
     processor undoes a word rather than a letter. At most UNDO_LIMIT steps
     are kept, oldest dropped first. The history lives for the page: it is a
     way back from a mistake, not a version store. */
  const UNDO_LIMIT = 100;
  const UNDO_BURST_MS = 1000;
  const undoStack = [];
  let undoBurst = { field: null, at: 0 };

  function snapshot() {
    return { data: JSON.stringify(data), templateKey };
  }
  function recordUndo(field) {
    const now = Date.now();
    if (field && undoBurst.field === field && now - undoBurst.at < UNDO_BURST_MS) {
      undoBurst.at = now;                    // same burst: the step is already saved
      return;
    }
    undoBurst = { field: field || null, at: now };
    undoStack.push(snapshot());
    if (undoStack.length > UNDO_LIMIT) undoStack.shift();
    paintUndo();
  }
  function paintUndo() {
    const btn = $("#undo-btn");
    btn.disabled = !undoStack.length;
    btn.title = undoStack.length ? T("Undo") + " (Ctrl+Z)" : T("Nothing to undo");
  }

  function undo() {
    const prev = undoStack.pop();
    if (!prev) return;
    undoBurst = { field: null, at: 0 };
    const focused = document.activeElement;
    const keepName = focused && focused.name ? focused.name : null;
    data = JSON.parse(prev.data);
    if (prev.templateKey !== templateKey) {
      templateKey = prev.templateKey;
      writeStored(TPL_KEY, templateKey);
      paintTemplateName(templateKey);
      markCurrent();
    }
    renderForm();
    syncLetterUI();
    refreshRibbon();
    applyPaper();
    paintUndo();
    if (keepName) {
      const el = $(`#resume-form [name="${CSS.escape(keepName)}"]`);
      if (el) el.focus();
    }
    clearTimeout(renderTimer);
    doRender();
    scheduleSave();
  }
  $("#undo-btn").addEventListener("click", undo);
  /* Ctrl+Z (Cmd+Z on a Mac) is THIS undo everywhere on the page, inside a
     text box too: the browser's own undo there would only rewind that one
     box, and its edit would then arrive as a new change. Ctrl+Shift+Z is
     left alone (redo is not offered). */
  document.addEventListener("keydown", (e) => {
    if (!(e.ctrlKey || e.metaKey) || e.shiftKey || e.altKey) return;
    if (e.key !== "z" && e.key !== "Z") return;
    /* Not while Import my CV is open: there Ctrl+Z belongs to its paste box,
       and the résumé behind the dialog must not change unseen. */
    const dlg = document.getElementById("import-dlg");
    if (dlg && dlg.open) return;
    e.preventDefault();
    undo();
  });

  /* DEFAULT FONTS: every Name / Headings / Details choice back to null, which
     is "this template's own face, weight and size" in whichever language the
     document is in - the template decides, so there is nothing to look up.
     One undo step. */
  $("#fonts-default").addEventListener("click", () => {
    if (!TY_ALL.some((k) => data[k] != null)) return;
    recordUndo();
    TY_ALL.forEach((k) => { data[k] = null; });
    refreshRibbon();
    scheduleRender();
    scheduleSave();
  });

  /* The server rendered these as template default because they are not
     offered for this document's language - after a language switch, most
     often. Clear them here too, so the stored résumé agrees with the page,
     and say so. Values are written as text, never as HTML. */
  function applyTypographyResets(resets) {
    const lines = [];
    resets.forEach((r) => {
      for (const role of Object.keys(TY_KEYS)) {
        const at = TY_KEYS[role].indexOf(r.key);
        if (at < 0) continue;
        data[r.key] = null;
        const v = at === 2 && r.value != null ? `${r.value} ${T("pt")}` : String(r.value);
        lines.push("• " + T(TY_ROLE_TITLE[role]) + " · " + T(TY_FIELD_TITLE[at]) + " — " + v);
      }
    });
    if (!lines.length) return;
    const box = $("#form-notice");
    box.textContent = "";
    const text = document.createElement("span");
    text.textContent = T("Some font choices are not available in this language and were reset to the template default:")
      + "\n" + lines.join("\n");
    const close = document.createElement("button");
    close.type = "button";
    close.textContent = T("Dismiss");
    close.addEventListener("click", () => { box.hidden = true; });
    box.append(text, close);
    box.hidden = false;
    refreshRibbon();
    scheduleSave();
  }

  const ENVELOPE = '<svg viewBox="0 0 20 20" aria-hidden="true" width="13" height="13"><rect x="2.5" y="4.5" width="15" height="11" rx="1.6" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="m3 5.5 7 5.5 7-5.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/></svg>';

  function sectionHTML(sec, n) {
    let body = "";
    const hint = sec.hint ? `<p style="font-size:12px;color:var(--muted);margin:12px 0 0">${sec.hint}</p>` : "";
    if (sec.icon) body += hint;                       // the letter says what it is first
    (sec.fields || []).forEach((f) => { body += inputHTML(f, f.path); });
    if (!sec.icon) body += hint;
    if (sec.list) {
      const arr = Array.isArray(getPath(data, sec.list.path)) ? getPath(data, sec.list.path) : [];
      if (sec.list.heading) body += `<div class="field"><label>${sec.list.heading}</label></div>`;
      body += `<div data-list="${sec.list.path}">`;
      arr.forEach((_, i) => { body += entryHTML(sec.list, i); });
      /* Composed, not one msgid per list: `sec.list.label` is ALREADY through
         T() where the section was declared, so translating only the verb keeps
         the two halves in one language. English is byte-identical — T("+ Add")
         returns "+ Add" — so the golden HTML gate does not move. */
      const full = sec.list.most && arr.length >= sec.list.most ? " disabled" : "";
      body += `</div><button type="button" class="add" data-act="add" data-path="${sec.list.path}"${full}>${T("+ Add")} ${sec.list.label.toLowerCase()}</button>`;
    }
    (sec.fieldsAfter || []).forEach((f) => { body += inputHTML(f, f.path); });
    const open = n <= 2 || sec.icon ? " open" : "";
    const badge = sec.icon ? `<span class="num">${ENVELOPE}</span>` : `<span class="num">${n}</span>`;
    return `<details class="sec${sec.icon ? " sec-letter" : ""}"${open}><summary>${badge}${sec.title}<span class="caret">›</span></summary>
      <div class="sec-body">${body}</div></details>`;
  }

  /* The sections on screen: the letter's only while it is on. The CV's keep
     their numbers 1-10 either way - the letter wears an envelope instead. */
  const visibleSpec = () => SPEC.filter((sec) => !sec.when || sec.when());

  function renderForm() {
    const openIds = new Set($$("#resume-form .sec[open]").map((d) => d.dataset.sid));
    const form = $("#resume-form");
    $$(".sec", form).forEach((n) => n.remove());
    const shown = visibleSpec();
    let html = "", n = 0;
    shown.forEach((sec) => { html += sectionHTML(sec, sec.icon ? 0 : ++n); });
    form.insertAdjacentHTML("beforeend", html);
    $$("#resume-form .sec").forEach((d, i) => {
      d.dataset.sid = shown[i].id;
      /* the letter opens itself when its box is ticked; otherwise every
         section keeps the open/closed state the user left it in */
      if (shown[i].icon && letterJustOn) d.open = true;
      else if (openIds.size) d.open = openIds.has(shown[i].id);
    });
    letterJustOn = false;
  }
  let letterJustOn = false;

  /* ---------- change handling ---------- */
  let renderTimer, saveTimer, savePending = false;
  function onChange(structural) {
    if (structural) renderForm();
    scheduleRender();
    scheduleSave();
  }
  function scheduleRender() {
    clearTimeout(renderTimer);
    renderTimer = setTimeout(doRender, 350);
  }
  function scheduleSave() {
    savePending = true;
    setSaveState("unsaved");
    clearTimeout(saveTimer);
    saveTimer = setTimeout(doSave, 900);
  }

  function coerce(name, raw) {
    if (name.endsWith(".percent")) return raw === "" ? undefined : Math.max(0, Math.min(100, parseInt(raw, 10) || 0));
    return raw;
  }

  $("#resume-form").addEventListener("input", (e) => {
    const el = e.target;
    if (el.dataset.photo !== undefined) return;
    if (!el.name) return;
    recordUndo("field:" + el.name);
    const v = coerce(el.name, el.value);
    if (v === undefined) {
      const keys = el.name.split(".");
      const parent = getPath(data, keys.slice(0, -1).join("."));
      if (parent) delete parent[keys[keys.length - 1]];
    } else {
      setPath(data, el.name, v);
    }
    // keep entry-head titles fresh without stealing focus
    const head = el.closest(".entry")?.querySelector(".entry-head b");
    const sec = SPEC.find((s) => s.list && el.name.startsWith(s.list.path + "."));
    if (head && sec && sec.list.titleKey && el.name.endsWith("." + sec.list.titleKey)) head.textContent = el.value || head.textContent;
    scheduleRender();
    scheduleSave();
  });

  $("#resume-form").addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-act]");
    if (!btn) return;
    const { act, path, idx } = btn.dataset;
    if (!["add", "rm", "addbullet", "rmbullet"].includes(act)) return;
    recordUndo();
    if (act === "add") {
      const sec = SPEC.find((s) => s.list && s.list.path === path);
      if (sec.list.most && ensureArray(path).length >= sec.list.most) { undoStack.pop(); paintUndo(); return; }
      const arr = ensureArray(path);
      arr.push(sec.list.string ? "" : (sec.list.bullets ? { bullets: [] } : {}));
    } else if (act === "rm") {
      ensureArray(path).splice(+idx, 1);
    } else if (act === "addbullet") {
      ensureArray(path).push("");
    } else if (act === "rmbullet") {
      ensureArray(path).splice(+idx, 1);
    } else return;
    onChange(true);
  });

  /* The ribbon: its selects have no `name`, so only this handler sees them. */
  $("#ribbon-groups").addEventListener("change", (e) => {
    const el = e.target.closest("select[data-ty]");
    if (!el) return;
    if (el.dataset.ty === "section") {
      tyRole = TY_ROLES.includes(el.value) ? el.value : "name";
      refreshRibbon();
      return;
    }
    recordUndo();
    const role = el.dataset.role;
    const [fk, wk, sk] = TY_KEYS[role];
    if (el.dataset.ty === "font") {
      /* Keep the nearest valid weight across a font change (§3.5: Montserrat
         900 -> Almarai gives 800). The table is the server's nearest_weight(). */
      const prev = tyNum(data[wk]);
      data[fk] = el.value || null;               // Name: "" = Same as Headings
      const fam = tyEffective(role);
      data[wk] = fam && !fam.single && prev != null ? fam.nearest[String(prev)] : null;
      /* A Name that follows the Headings follows a font change too: its own
         weight, if it has one, moves to the nearest the new font offers. */
      if (role === "heading" && data.font_name == null && data.font_name_weight != null) {
        const nf = tyEffective("name");
        data.font_name_weight = nf && !nf.single ? nf.nearest[String(data.font_name_weight)] : null;
      }
    } else if (el.dataset.ty === "weight") {
      data[wk] = tyNum(el.value);
    } else {
      data[sk] = tyNum(el.value);
    }
    refreshRibbon();
    scheduleRender();
    scheduleSave();
  });

  /* photo upload */
  $("#resume-form").addEventListener("change", async (e) => {
    const el = e.target;
    if (el.dataset.clearPhoto !== undefined) return;
    if (el.dataset.photo === undefined || !el.files || !el.files[0]) return;
    const fd = new FormData();
    fd.append("photo", el.files[0]);
    setSaveState("saving");
    /* A REJECTED UPLOAD HAS TO SAY SO. `/api/photo` answers a bad file with
       `abort(415)`, which is an HTML error page — so `res.json()` throws on the
       failure path. Catching and ignoring that (as this did) left the indicator
       reading T("Saving…") for ever and told the user nothing at all about why no
       photo appeared. Check the status before parsing, surface the reason, and
       always hand the save indicator back to whatever is actually true. */
    try {
      const res = await fetch(EP.photo, { method: "POST", body: fd });
      if (!res.ok) {
        /* The server names the reason (JSON `error`) because only it has read
           the bytes: "not a photo" and "damaged photo" both arrive as 415 and
           are not the same advice. The status-code fallback is for a failure
           upstream of the handler, where there is no reason to be had. */
        let reason = T("The photo could not be uploaded (error ") + res.status + ").";
        try {
          const j = await res.json();
          if (j && j.error) reason = j.error;
        } catch (_) { /* not JSON — keep the status-code wording */ }
        showErrors([reason]);
        el.value = "";                    // so the same file can be retried
        restoreSaveState();
        return;
      }
      const j = await res.json();
      showErrors(null);
      recordUndo();
      setPath(data, el.dataset.photo, j.url);
      onChange(true);
    } catch (_) {
      showErrors([T("The photo could not be uploaded — the server did not answer.")]);
      el.value = "";
      restoreSaveState();
    }
  });
  $("#resume-form").addEventListener("click", (e) => {
    const btn = e.target.closest("button[data-clear-photo]");
    if (!btn) return;
    recordUndo();
    setPath(data, btn.dataset.clearPhoto, "");
    onChange(true);
  });

  /* ---------- the document's language ---------- */
  /* Changing this changes the DOCUMENT, not the interface: `dir`, the section
     headings, the Arabic font sheet and which Word master the export takes all
     hang off `resume.lang`. The header switcher is the other language and is
     deliberately unrelated (app/i18n.py) - nothing in here reads the cookie.

     Until this control existed, `lang` was reachable only by hand-editing
     data/resume.json, so a bilingual user could type Arabic and had no way to
     say the résumé was Arabic: it rendered ltr with English headings. */

  /* The words already stored, paired with what they would become. The two
     vocabularies are index-aligned and strongest-first in both languages
     (labels.all_levels, gated by tests/test_document_language.py), so position
     is the translation. Anything the user typed themselves is not in either
     list and is left alone. */
  function levelRemapPlan(from, to) {
    const by = I18N.levels_by_lang || {};
    if (!by[from] || !by[to]) return [];
    const plan = [];
    [["skills", "skill"], ["languages", "language"]].forEach((pair) => {
      const arr = getPath(data, pair[0]);
      if (!Array.isArray(arr)) return;
      const src = by[from][pair[1]], dst = by[to][pair[1]];
      arr.forEach((entry, i) => {
        if (!entry || typeof entry !== "object") return;
        const at = src.indexOf(entry.level);
        if (at >= 0 && dst[at] && dst[at] !== entry.level) {
          plan.push({ path: pair[0] + "." + i + ".level", to: dst[at], from: entry.level });
        }
      });
    });
    return plan;
  }

  /* ---------- preview ---------- */
  const frame = $("#preview-frame");
  const stage = $("#preview-stage");
  const scroll = $("#preview-scroll");
  let zoom = "fit";

  async function doRender() {
    try {
      const res = await fetch(EP.render, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ data: stripPrivate(data), template_key: templateKey }),
      });
      if (res.status === 422) {
        const j = await res.json();
        showErrors(j.errors || [T("Invalid résumé data.")]);
        return;
      }
      /* Anything else non-OK is the server failing, not the network. The old
         code fell through to `res.json()`, which throws on an HTML error page,
         and the catch below then blamed the connection — a 500 reported itself
         as "could not reach", which is exactly the wrong place to look. */
      if (!res.ok) {
        showErrors([T("The preview could not be built (server error ") + res.status + ")."]);
        return;
      }
      showErrors(null);
      const j = await res.json();
      /* A résumé saved before Name and Headings were split: the server says
         which keys carry its old choices over (its headline size becomes the
         Name size). Applied silently - nothing the user sees changes. */
      if (j.migrations && j.migrations.length) {
        j.migrations.forEach((m) => { data[m.key] = m.value; });
        refreshRibbon();
        scheduleSave();
      }
      if (j.resets && j.resets.length) applyTypographyResets(j.resets);
      frame.srcdoc = j.doc;
      frame.onload = checkOverflow;
    } catch (_) {
      showErrors([T("Could not reach the preview service.")]);
      return;
    }
    renderLetter();
  }

  /* The letter's page, after the CV's, from the same résumé and template.
     A failure here says nothing of its own: the CV's render above has
     already reported whatever is wrong with the document. */
  const letterFrame = $("#letter-frame");
  const letterStage = $("#letter-stage");
  async function renderLetter() {
    if (!letterOn()) return;
    try {
      const res = await fetch(EP.render, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ data: stripPrivate(data), template_key: templateKey, doc: "letter" }),
      });
      if (!res.ok) return;
      const j = await res.json();
      letterFrame.srcdoc = j.doc;
      letterFrame.onload = async () => {
        await pinLetterhead();
        checkFit(letterFrame, $("#letter-warn"), T("The letter runs past one page — shorten it."));
      };
    } catch (_) { /* the CV's render reports the connection */ }
  }

  /* The letter's letterhead sits exactly where the CV's header does: when the
     CV needed a fit, the letter takes the CV's result for everything outside
     its body (autofit.js pinned(); the PDF export does the same server-side). */
  async function pinLetterhead() {
    try {
      const cw = frame.contentWindow, lw = letterFrame.contentWindow;
      if (!cw || !cw.ResumeAutofit || !lw || !lw.ResumeAutofit) return;
      const r = await cw.ResumeAutofit.ready;
      await lw.ResumeAutofit.ready;
      const t = lw.document.querySelector(".tpl");
      if (t && r && (r.density !== 1 || r.typeScale !== 1)) {
        t.setAttribute("data-header-fit", r.density + " " + r.typeScale);
        lw.ResumeAutofit.fit();
      }
    } catch (_) { /* the letter shows unpinned; the CV's check reports problems */ }
  }

  /* The document auto-fits itself (app/static/js/autofit.js) once its fonts
     have loaded; we just report the outcome. Three states:
       fitted at full spacing -> nothing to say
       fitted after compression -> an info note, so the user knows the layout
                                   was tightened and can trim if they'd rather
       still over at the floor -> the warning, as before
     Reading `.tpl.scrollHeight` directly is not equivalent: absolutely-placed
     panels never grow it, so it under-reports on 7 of the Modern layouts. */
  function checkOverflow() {
    checkFit(frame, $("#page-warn"),
      T("Content still runs past one page after auto-fit — trim it, or pick a denser layout."));
  }
  function checkFit(frame, warn, overText) {
    warn.hidden = true;
    let win;
    try { win = frame.contentWindow; } catch (_) { return; }
    if (!win || !win.ResumeAutofit) return;
    win.ResumeAutofit.ready.then((r) => {
      if (!r || r.error) return;
      if (!r.fitted) {
        warn.classList.remove("is-info");
        warn.textContent = overText;
        warn.hidden = false;
      } else if (r.compressed) {
        warn.classList.add("is-info");
        warn.textContent =
          T("Auto-fitted to one page — spacing tightened ") +
          Math.round((1 - r.density) * 100) + "%.";
        warn.hidden = false;
      }
    }).catch(() => {});
  }

  function stripPrivate(o) {
    const c = JSON.parse(JSON.stringify(o));
    Object.keys(c).forEach((k) => { if (k.startsWith("_")) delete c[k]; });
    return c;
  }

  function showErrors(list) {
    const box = $("#form-errors");
    if (!list || !list.length) { box.classList.remove("show"); box.textContent = ""; return; }
    box.textContent = T("Fix to update preview:") + "\n• " + list.join("\n• ");
    box.classList.add("show");
  }

  function applyZoom() {
    const avail = scroll.clientWidth - 64;
    let scale;
    if (zoom === "fit") scale = Math.min(1, avail / 850);
    else scale = zoom;
    [stage, letterStage].forEach((st) => {
      st.style.transform = `scale(${scale})`;
      st.style.marginBottom = `${(scale - 1) * pageH()}px`;
    });
    $("#zoom-lvl").textContent = zoom === "fit" ? T("Fit") : Math.round(scale * 100) + "%";
  }
  $$(".zoom button").forEach((b) => b.addEventListener("click", () => {
    const cur = zoom === "fit" ? Math.min(1, (scroll.clientWidth - 64) / 850) : zoom;
    if (b.dataset.zoom === "in") zoom = Math.min(1.5, cur + 0.1);
    else if (b.dataset.zoom === "out") zoom = Math.max(0.3, cur - 0.1);
    else zoom = "fit";
    applyZoom();
  }));
  window.addEventListener("resize", () => { if (zoom === "fit") applyZoom(); });

  /* The page the preview draws is the CV's paper: one CSS variable sizes the
     stage, its iframe and the drawer minis (app.css). */
  function applyPaper() {
    document.documentElement.style.setProperty("--page-h", pageH() + "px");
    $$("#paper-switch .rb-seg").forEach((b) => {
      b.setAttribute("aria-checked", String(b.dataset.paper === paperKey()));
    });
    applyZoom();
  }
  $("#paper-switch").addEventListener("click", (e) => {
    const b = e.target.closest(".rb-seg");
    if (!b || b.dataset.paper === paperKey()) return;
    recordUndo();
    data.paper = b.dataset.paper;
    applyPaper();
    scheduleRender();
    scheduleSave();
  });

  /* ---------- save ---------- */
  function setSaveState(kind) {
    const el = $("#save-state");
    el.className = "save-state" + (kind === "unsaved" ? " is-unsaved" : kind === "saving" ? " is-saving" : "");
    el.textContent = kind === "unsaved" ? T("Unsaved changes") : kind === "saving" ? T("Saving…") : T("Saved");
  }
  /* The photo upload borrows the indicator, so it needs a way to give it back
     without lying: T("Saved") only if no edit is still waiting on the debounce. */
  function restoreSaveState() { setSaveState(savePending ? "unsaved" : "saved"); }

  async function doSave() {
    setSaveState("saving");
    const payload = JSON.stringify(stripPrivate(data));

    /* The browser IS the save. It happens first and it is what the indicator
       reports, because it is the copy the user gets back on their next visit.
       A storage failure is a real "unsaved" — say so rather than showing
       "Saved" over a résumé that will not survive a refresh. */
    if (!writeStored(STORE_KEY, payload)) {
      savePending = true;
      setSaveState("unsaved");
      return;
    }
    savePending = false;
    setSaveState("saved");

    /* Mirror to the server only where the server keeps a résumé at all: the
       local single-user workflow, and the browser suite built on it. On a
       deployment this is off and the route refuses anyway, so a stale page
       cannot write the shared file. Its outcome deliberately does NOT move
       the indicator — the save already succeeded where it counts, and a
       failed mirror reporting "unsaved" would be a lie that makes the user
       retype work they have not lost. */
    if (!S.serverStore) return;
    try {
      await fetch(EP.saveResume, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: payload,
      });
    } catch (_) { /* the local copy stands */ }
  }

  /* ---------- template drawer ---------- */
  const drawer = $("#drawer"), scrim = $("#drawer-scrim");
  /* Switching template is the only builder action with no feedback path of its
     own — the form has #form-errors, exports alert, saving has the indicator —
     and the scrim is over #form-errors while the drawer is open. So it gets
     its own line, cleared whenever the drawer is reopened. */
  function showDrawerError(msg) {
    const box = $("#drawer-error");
    box.textContent = msg || "";
    box.hidden = !msg;
  }
  /* ---------- drawer minis ----------
     Each mini shows YOUR résumé in that layout, deliberately: you are picking
     a layout for your own content, and stock text would be a lie about how it
     will look. That used to be an <iframe src="/preview?template_key=…">,
     which worked only because the server held the one résumé. It no longer
     does, so each mini is rendered from the document in this browser instead.

     Two things keep that affordable. Renders are lazy — an IntersectionObserver
     fills a mini when it is about to be seen, so opening the drawer costs the
     handful on screen and not all 49. And they are cached for as long as the
     drawer stays open, then dropped when it closes, because by the next time
     it opens the résumé has probably changed and a cached mini would be
     showing text the user has since edited. */
  const miniDocs = new Map();
  let miniObserver = null;

  async function fillMini(frame) {
    const key = frame.dataset.mini;
    if (!key || frame.dataset.filled) return;
    frame.dataset.filled = "1";
    if (miniDocs.has(key)) { frame.srcdoc = miniDocs.get(key); return; }
    try {
      const res = await fetch(EP.render, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ data: stripPrivate(data), template_key: key }),
      });
      if (!res.ok) { delete frame.dataset.filled; return; }
      const j = await res.json();
      if (!j.ok) { delete frame.dataset.filled; return; }
      miniDocs.set(key, j.doc);
      frame.srcdoc = j.doc;
    } catch (_) {
      /* Leave the mini blank and let it retry on the next open. A failed
         thumbnail must not block choosing the template it belongs to. */
      delete frame.dataset.filled;
    }
  }

  function watchMinis() {
    if (miniObserver) miniObserver.disconnect();
    miniObserver = new IntersectionObserver((entries) => {
      entries.forEach((e) => { if (e.isIntersecting) fillMini(e.target); });
    }, { root: $("#drawer-body"), rootMargin: "200px" });
    $$("#drawer-body iframe[data-mini]").forEach((f) => miniObserver.observe(f));
  }

  function openDrawer() {
    showDrawerError(null);
    drawer.classList.add("is-open"); scrim.classList.add("is-open");
    drawer.setAttribute("aria-hidden", "false");
    buildDrawer();
    /* The résumé may have changed since the drawer was last open, so every
       mini is stale until proven otherwise. */
    miniDocs.clear();
    $$("#drawer-body iframe[data-mini]").forEach((f) => { delete f.dataset.filled; f.removeAttribute("srcdoc"); });
    watchMinis();
  }
  function closeDrawer() { drawer.classList.remove("is-open"); scrim.classList.remove("is-open"); drawer.setAttribute("aria-hidden", "true"); }
  $("#open-drawer").addEventListener("click", openDrawer);
  $("#close-drawer").addEventListener("click", closeDrawer);
  scrim.addEventListener("click", closeDrawer);

  function buildDrawer() {
    const body = $("#drawer-body");
    if (body.dataset.built) { markCurrent(); return; }
    const groups = { modern: [], ats: [] };
    catalogue.forEach((t) => groups[t.category].push(t));
    let html = "";
    [["modern", T("Modern")], ["ats", T("ATS-Friendly")]].forEach(([cat, label]) => {
      html += `<div class="grp-label">${label}</div>`;
      groups[cat].forEach((t) => {
        html += `<div class="drawer-item${t.key === templateKey ? " is-current" : ""}" data-key="${t.key}" ${t.ported ? "" : 'aria-disabled="true"'}>
          <div class="mini">${t.ported ? `<iframe data-mini="${t.key}" title="" scrolling="no"></iframe>` : ""}</div>
          <div class="info"><b>${esc(T(t.label))}</b><p>${esc(T(t.blurb))}</p>${t.ported ? "" : `<p style="color:var(--warn)">${T("Coming soon")}</p>`}</div>
        </div>`;
      });
    });
    body.innerHTML = html;
    body.dataset.built = "1";
    body.addEventListener("click", async (e) => {
      const item = e.target.closest(".drawer-item");
      if (!item || item.getAttribute("aria-disabled") === "true") return;
      const key = item.dataset.key;
      /* This used to end a failure with a bare `if (!res.ok) return;`, and had
         no catch at all around the fetch. Either way the drawer stayed open,
         the layout did not change and nothing was said — a failed switch was
         indistinguishable from clicking the template already selected, and a
         dropped connection became an unhandled rejection in the console. */
      /* The choice is the browser's, like the résumé. It is stored before
         anything is asked of the server, so a switch cannot fail for a reason
         the user cannot act on. */
      if (!writeStored(TPL_KEY, key)) {
        showDrawerError(T("The template could not be switched — this browser is not storing anything."));
        return;
      }
      showDrawerError(null);
      if (S.serverStore) {
        /* Mirror, for the local workflow. A failure here is not the user's
           problem: the switch has already happened. */
        try {
          await fetch(EP.setTemplate, {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ template_key: key }),
          });
        } catch (_) { /* the local choice stands */ }
      }
      if (key !== templateKey) recordUndo();
      templateKey = key;
      paintTemplateName(key);
      markCurrent();
      closeDrawer();
      doRender();
    });
  }
  function markCurrent() {
    $$("#drawer-body .drawer-item").forEach((n) => n.classList.toggle("is-current", n.dataset.key === templateKey));
  }

  /* ---------- download menu ---------- */
  const dlMenu = $("#dl-menu");
  $("#dl-toggle").addEventListener("click", (e) => { e.stopPropagation(); dlMenu.classList.toggle("is-open"); });
  document.addEventListener("click", () => dlMenu.classList.remove("is-open"));
  /* With a cover letter, PDF and Word each download the CV, the letter, or
     both in one file. "cv" whenever there is no letter: the menu is then
     exactly what it always was. */
  let dlPart = "cv";
  function paintParts() {
    $$("#dl-parts [data-part]").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.part === dlPart)));
  }
  $("#dl-parts").addEventListener("click", (e) => {
    e.stopPropagation();                    // choosing keeps the menu open
    const b = e.target.closest("[data-part]");
    if (!b) return;
    dlPart = b.dataset.part;
    paintParts();
  });
  /* The file name: the person's real name in any script ("ليلى_خليل.pdf"),
     as the server names it (app/filenames.py, Content-Disposition filename*).
     The old [^\w\-] rule kept ASCII only, so an Arabic name saved as "_.pdf".
     Lower case, as the builder always saved (Arabic has no case). The local
     rule below is the server's, for a response that carries no header. */
  function savedName(res, part, ext) {
    const cd = res.headers.get("Content-Disposition") || "";
    const star = /filename\*=UTF-8''([^;]+)/i.exec(cd);
    if (star) {
      try { return decodeURIComponent(star[1]).toLowerCase(); } catch (_) { /* fall through */ }
    }
    const plain = /filename="?([^";]+)"?/i.exec(cd);
    if (plain) return plain[1].toLowerCase();   // no filename*: the real name IS this ASCII one
    let stem = (data.name || "").normalize("NFC")
      .replace(/[<>:"\/\\|?*\u0000-\u001f\u007f‎‏‪-‮⁦-⁩]/g, " ")
      .trim().split(/\s+/).join("_").replace(/^[._]+|[._]+$/g, "").slice(0, 80)
      .replace(/[._]+$/, "").toLowerCase();
    if (!stem || /^(con|prn|aux|nul|com[0-9]|lpt[0-9])(\..*)?$/i.test(stem)) stem = "resume";
    return stem + ({ cv: "", letter: "_cover_letter", both: "_cv_and_cover_letter" })[part] + ext;
  }
  async function download(kind, url) {
    dlMenu.classList.remove("is-open");
    const part = letterOn() ? dlPart : "cv";
    await doSave();
    /* POST the document rather than saving it and asking the server to export
       "the" résumé. The old flow only worked because there was exactly one:
       with two visitors, the GET could hand you a PDF of somebody else's CV.
       Sending it also means the export always matches what is on screen —
       there is no window between the save and the read for them to disagree. */
    try {
      const res = await fetch(url, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(Object.assign({ data: stripPrivate(data), template_key: templateKey },
          part === "cv" ? {} : { part })),
      });
      if (!res.ok) {
        const txt = await res.text();
        alert(kind + T(" export failed.") + "\n\n" + txt.replace(/<[^>]+>/g, "").trim().slice(0, 300));
        return;
      }
      const blob = await res.blob();
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = savedName(res, part, kind === "PDF" ? ".pdf" : ".docx");
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    } catch (_) {
      alert(T("Could not download the ") + kind + " file.");
    }
  }
  $("#dl-pdf").addEventListener("click", (e) => { e.preventDefault(); download("PDF", EP.pdf); });
  $("#dl-docx").addEventListener("click", (e) => { e.preventDefault(); download("Word", EP.docx); });

  /* ---------- the cover letter: its box, the preview switch ---------- */
  const LETTER_TEXT = ["recipient_name", "recipient_title", "company", "company_address", "date",
                       "subject", "greeting", "closing", "signature"];
  function letterIsEmpty(cl) {
    if (!cl || typeof cl !== "object") return true;
    return !LETTER_TEXT.some((k) => typeof cl[k] === "string" && cl[k].trim()) &&
      !(Array.isArray(cl.paragraphs) && cl.paragraphs.some((x) => typeof x === "string" && x.trim()));
  }
  function today() {
    try {
      return new Date().toLocaleDateString(docLang === "ar" ? "ar" : "en-GB",
        { day: "numeric", month: "long", year: "numeric" });
    } catch (_) { return ""; }
  }
  function syncLetterUI() {
    const on = letterOn();
    $("#cl-toggle").checked = on;
    letterStage.hidden = !on;
    $("#doc-switch").hidden = !on;
    $("#dl-parts").hidden = !on;
    if (!on) {
      dlPart = "cv";
      paintParts();
      setDoc("cv", false);
      $("#letter-warn").hidden = true;
    }
  }
  /* Ticking the box the first time fills in the demo letter in the
     document's language, dated today, so there is something to edit; after
     that, unticking only hides the letter and ticking brings it back as it
     was. One undo step either way. */
  $("#cl-toggle").addEventListener("change", (e) => {
    recordUndo();
    if (e.target.checked) {
      if (letterIsEmpty(data.cover_letter)) {
        data.cover_letter = Object.assign(JSON.parse(JSON.stringify(LETTER.demo)), { enabled: true, date: today() });
      } else {
        data.cover_letter.enabled = true;
      }
      letterJustOn = true;
    } else if (data.cover_letter) {
      data.cover_letter.enabled = false;
    }
    renderForm();
    syncLetterUI();
    applyZoom();
    clearTimeout(renderTimer);
    doRender();
    scheduleSave();
    if (e.target.checked) setDoc("letter");
  });

  /* CV / Cover letter: the letter is its own page after the CV; the switch
     brings either one into view, and follows the reader's own scrolling. */
  function setDoc(which, scroll = true) {
    $$("#doc-switch [data-doc]").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.doc === which)));
    if (scroll) (which === "letter" ? letterStage : stage).scrollIntoView({ block: "start", behavior: "smooth" });
  }
  $("#doc-switch").addEventListener("click", (e) => {
    const b = e.target.closest("[data-doc]");
    if (b) setDoc(b.dataset.doc);
  });
  scroll.addEventListener("scroll", () => {
    if (letterStage.hidden) return;
    const mid = scroll.getBoundingClientRect().top + scroll.clientHeight / 2;
    setDoc(letterStage.getBoundingClientRect().top < mid ? "letter" : "cv", false);
  }, { passive: true });

  /* ---------- import my CV (2026-10-18) ----------
     A file or pasted text goes to /api/import, which reads it (the AI step
     only where the server has a key) and answers with the fields it found,
     every one checked word for word against the CV. They are SHOWN first;
     nothing in the résumé changes until the user picks Replace or Add, and
     that choice is one undo step like any other edit. */
  const importDlg = $("#import-dlg");
  const IMPORT_MAX = 5 * 1024 * 1024;
  let imported = null;
  /* The server's reasons, in the reader's language. Its own English message
     is the fallback for anything not listed. */
  const IMPORT_REASON = {
    empty: T("There is no CV text to read."),
    size: T("The file is larger than 5 MB."),
    type: T("Please choose a PDF, a Word (.docx) or a text (.txt) file."),
    macro: T("Word files with macros are not accepted. Save it as .docx first."),
    scanned: T("This PDF has no readable text - it looks like a scan or a picture. Try the Word file, or paste the text."),
    encrypted: T("This file is password-protected. Save a copy without the password and try again."),
    broken: T("This file could not be read - it may be damaged."),
    long: T("This is longer than a CV. Paste the CV part only."),
    pages: T("This is longer than a CV. Paste the CV part only."),
    encoding: T("This text file's encoding is not recognised. Save it as UTF-8."),
    doc: T("Old Word files (.doc) are not accepted. Open it in Word and save it as .docx first."),
    rtf: T("RTF files are not accepted. Save it as .docx or .txt first."),
    binary: T("This does not look like a text file. Choose the CV itself as a PDF, Word (.docx) or text (.txt) file."),
    timeout: T("This file took too long to read. Try the Word file, or paste the text."),
    busy: T("The reader is busy. Try again in a minute."),
    origin: T("This request did not come from CVStand. Reload the page and try again."),
    hour_limit: T("You have imported several CVs this hour. Try again later."),
    daily_limit: T("You have used today's imports. More tomorrow."),
    budget: T("The AI assistant is resting until next month."),
    not_configured: T("Import my CV is coming soon."),
    ai_failed: T("The CV could not be read this time. Nothing in your CV changed - try again in a minute."),
  };
  function importStep(which) {
    $("#import-pick").hidden = which !== "pick";
    $("#import-review").hidden = which !== "review";
    $("#import-confirm").hidden = which !== "confirm";
  }

  /* THE BACKUP (2026-11-29). "Replace my CV" first copies the whole current
     document (content AND design) to cvstand:resume-backup:<lang>, beside
     the CV itself and in the same storage, so it survives a reload, a closed
     tab and the end of the undo history. One copy: the CV as it was before
     the LAST replace. Restoring is itself undoable. */
  const BACKUP_KEY = "cvstand:resume-backup:" + STORE_LANG;
  function readBackup() {
    try {
      const b = JSON.parse(readStored(BACKUP_KEY) || "null");
      return b && b.resume && typeof b.resume === "object" ? b : null;
    } catch (_) { return null; }
  }
  function syncRestoreRow() {
    $("#import-restore-row").hidden = !readBackup();
  }
  function afterImportChange(message, withRestore) {
    renderForm();
    syncLetterUI();
    clearTimeout(renderTimer);
    doRender();
    scheduleSave();
    const box = $("#form-notice");
    box.textContent = "";
    const msg = document.createElement("span");
    msg.textContent = message;
    box.append(msg);
    if (withRestore) {
      const restore = document.createElement("button");
      restore.type = "button";
      restore.id = "import-restore-notice";
      restore.textContent = T("Restore");
      restore.addEventListener("click", restoreBackup);
      box.append(restore);
    }
    const close = document.createElement("button");
    close.type = "button";
    close.textContent = T("Dismiss");
    close.addEventListener("click", () => { box.hidden = true; });
    box.append(close);
    box.hidden = false;
  }
  function restoreBackup() {
    const b = readBackup();
    if (!b) return;
    recordUndo();
    data = JSON.parse(JSON.stringify(b.resume));
    if (importDlg.open) importDlg.close();
    afterImportChange(T("Your CV from before the import was restored. Undo (Ctrl+Z) takes you back to the imported one."), false);
  }
  function importError(msg) {
    const box = $("#import-error");
    box.textContent = msg || "";
    box.hidden = !msg;
  }
  function importBusy(on) {
    const b = $("#import-read");
    b.disabled = on;
    b.textContent = on ? T("Reading…") : T("Read my CV");
  }
  $("#import-btn").addEventListener("click", () => {
    imported = null;
    $("#import-file").value = "";
    $("#import-text").value = "";
    importError(null);
    importBusy(false);
    importStep("pick");
    syncRestoreRow();
    importDlg.showModal();
  });
  importDlg.addEventListener("click", (e) => {
    if (e.target.closest('[data-import="cancel"]')) importDlg.close();
  });

  $("#import-read").addEventListener("click", async () => {
    const file = $("#import-file").files[0];
    const text = $("#import-text").value.trim();
    importError(null);
    if (!file && !text) { importError(T("Choose a file or paste your CV text.")); return; }
    if (file && file.size > IMPORT_MAX) { importError(IMPORT_REASON.size); return; }
    importBusy(true);
    let res, j = null;
    try {
      if (file) {
        const fd = new FormData();
        fd.append("file", file);
        res = await fetch(EP.importCv, { method: "POST", body: fd });
      } else {
        res = await fetch(EP.importCv, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text }),
        });
      }
      try { j = await res.json(); } catch (_) { j = null; }
    } catch (_) {
      importBusy(false);
      importError(T("The server did not answer. Nothing in your CV changed."));
      return;
    }
    importBusy(false);
    if (!res.ok || !j || !j.ok) {
      importError((j && IMPORT_REASON[j.reason]) || (j && j.error) ||
        T("The CV could not be read (error ") + res.status + ").");
      return;
    }
    imported = j;
    showImportReview(j);
  });

  function importCount(R) {
    return ["achievements", "experience", "education", "skills", "tools", "languages", "recognition", "references"]
      .reduce((n, k) => n + (R[k] || []).length, 0) +
      ["name", "title", "summary"].filter((k) => R[k]).length +
      ["email", "phone", "address", "site"].filter((k) => R.contact && R.contact[k]).length;
  }

  function showImportReview(j) {
    const R = j.resume;
    const rows = [];
    const group = (title, items) => {
      const shown = items.filter((x) => x);
      if (shown.length) rows.push(`<section class="imp-group"><h4>${esc(title)}</h4>${shown.join("")}</section>`);
    };
    const line = (label, v) => (v ? `<div class="imp-row"><span class="imp-k">${esc(label)}</span><span class="imp-v">${esc(v)}</span></div>` : "");
    const join = (...xs) => xs.filter((x) => x).join(" · ");
    const range = (a, b) => (a || b ? [a, b].filter((x) => x).join(" – ") : "");
    const bullets = (bl) => (bl && bl.length ? `<ul>${bl.map((b) => `<li>${esc(b)}</li>`).join("")}</ul>` : "");
    const entry = (head, meta, bl) => `<div class="imp-entry"><b>${esc(head)}</b>${meta ? `<small>${esc(meta)}</small>` : ""}${bullets(bl)}</div>`;
    const chips = (xs) => (xs.length ? `<div class="imp-chips">${xs.map((x) => `<span>${esc(x)}</span>`).join("")}</div>` : "");
    const c = R.contact || {};
    group(T("Basics"), [line(T("Full name"), R.name), line(T("Headline / role"), R.title),
      line(T("Professional summary"), R.summary)]);
    group(T("Contact"), [line(T("Email"), c.email), line(T("Phone"), c.phone), line(T("Location"), c.address),
      line(T("Website"), c.site)].concat((c.social || []).map((s) => line(s.label || T("Social link"), s.url))));
    group(T("Stat chips"), [chips((R.achievements || []).map((a) => `${a.metric} ${a.label}`))]);
    group(T("Experience"), (R.experience || []).map((e) => entry(join(e.role, e.company), join(range(e.start, e.end), e.location), e.bullets)));
    group(T("Education"), (R.education || []).map((e) => entry(join(e.degree, e.school), join(range(e.start, e.end), e.gpa), e.bullets)));
    group(T("Skills"), [chips((R.skills || []).map((s) => (s.level ? `${s.name} — ${s.level}` : s.name)))]);
    group(T("Tools"), [chips(R.tools || [])]);
    group(T("Languages"), [chips((R.languages || []).map((s) => (s.level ? `${s.name} — ${s.level}` : s.name)))]);
    group(T("Recognition"), (R.recognition || []).map((e) => entry(e.title, e.detail, null)));
    group(T("References"), (R.references || []).map((e) => entry(e.name, join(e.title, e.phone, e.email), null)));
    $("#import-fields").innerHTML = rows.join("") ||
      `<p class="imp-none">${esc(T("Nothing that belongs on a CV was found in this text."))}</p>`;

    const other = j.lang !== docLang;
    const n = importCount(R);
    let summary;
    if (other) {
      summary = j.lang === "ar"
        ? T("This CV is written in Arabic. Switch the builder to العربية, then import it there.")
        : T("This CV is written in English. Switch the builder to English, then import it there.");
    } else {
      summary = T("Found %(n)s items. Nothing changes in your CV until you choose.").replace("%(n)s", n);
      if (j.dropped) summary += " " + T("%(n)s more were left out because they are not word for word in your CV.").replace("%(n)s", j.dropped);
    }
    $("#import-summary").textContent = summary;
    const unplaced = (j.could_not_place || []).join("\n\n");
    const box = $("#import-unplaced");
    $("#import-unplaced-text").value = unplaced;
    $("#import-copied").textContent = "";
    box.hidden = !unplaced;
    box.dataset.n = unplaced.split("\n").filter((s) => s.trim()).length;
    /* open on wide screens; on a phone it stays a one-line toggle so the
       found fields keep the room (2026-12-02) */
    box.open = !window.matchMedia("(max-width: 640px)").matches;
    unplacedLabel();
    $("#import-replace").disabled = $("#import-add").disabled = other || n === 0;
    importStep("review");
  }

  function unplacedLabel() {
    const box = $("#import-unplaced");
    const msg = box.open ? "Hide text we could not place (%(n)s)" : "Show text we could not place (%(n)s)";
    $("#import-unplaced-toggle").textContent = T(msg).replace("%(n)s", box.dataset.n || "0");
  }
  $("#import-unplaced").addEventListener("toggle", unplacedLabel);

  /* The clipboard API needs a secure context and permission; the old
     select-and-copy still works where it is refused. "Copied" is said only
     when one of the two really copied - otherwise the text stays selected. */
  $("#import-unplaced-copy").addEventListener("click", async () => {
    const box = $("#import-unplaced-text");
    let ok = true;
    try { await navigator.clipboard.writeText(box.value); }
    catch (_) { box.focus(); box.select(); ok = document.execCommand("copy"); }
    $("#import-copied").textContent = ok ? T("Copied") : T("Press Ctrl+C to copy the selected text.");
  });

  const CV_LISTS = ["achievements", "experience", "education", "skills", "tools", "languages", "recognition", "references"];
  function applyImport(mode) {
    if (!imported) return;
    const R = JSON.parse(JSON.stringify(imported.resume));
    if (mode === "replace") {
      /* the backup is written BEFORE anything changes; if the browser
         refuses to store it, nothing is replaced */
      if (!writeStored(BACKUP_KEY, JSON.stringify({ saved_at: new Date().toISOString(), resume: data }))) {
        const err = $("#import-review-error");
        err.textContent = T("Your current CV could not be backed up in this browser, so it was not replaced. Use Add instead, or free some browser storage.");
        err.hidden = false;
        importStep("review");
        return;
      }
    }
    recordUndo();
    if (mode === "replace") {
      /* The CV's CONTENT is replaced; its design is not: the template, the
         fonts, the language, the photo and the cover letter stay. The
         highlighted phrase belonged to the old text, so it goes; the stat
         chips are the imported ones (none if that CV had none). */
      ["name", "title", "summary"].forEach((k) => { data[k] = R[k] || ""; });
      data.contact = R.contact || {};
      CV_LISTS.forEach((k) => { data[k] = R[k] || []; });
      data.summary_highlight = "";
    } else {
      /* Add: fill what is empty, append every list - nothing is overwritten. */
      ["name", "title", "summary"].forEach((k) => {
        if (!(data[k] || "").trim() && R[k]) data[k] = R[k];
      });
      const c = (data.contact = data.contact || {});
      ["email", "phone", "address", "site"].forEach((k) => {
        if (!(c[k] || "").trim() && R.contact && R.contact[k]) c[k] = R.contact[k];
      });
      c.social = (Array.isArray(c.social) ? c.social : []).concat((R.contact && R.contact.social) || []);
      CV_LISTS.forEach((k) => { data[k] = (Array.isArray(data[k]) ? data[k] : []).concat(R[k] || []); });
    }
    importDlg.close();
    imported = null;
    afterImportChange(mode === "replace"
      ? T("Your CV was replaced with the imported one. Your old CV was backed up: Restore brings it back, and so does Undo (Ctrl+Z).")
      : T("The imported details were added to your CV. Undo (Ctrl+Z) takes them out again."), mode === "replace");
  }
  $("#import-replace").addEventListener("click", () => { $("#import-review-error").hidden = true; importStep("confirm"); });
  $("#import-confirm-back").addEventListener("click", () => importStep("review"));
  $("#import-confirm-yes").addEventListener("click", () => applyImport("replace"));
  $("#import-restore").addEventListener("click", restoreBackup);
  $("#import-add").addEventListener("click", () => applyImport("add"));

  /* ---------- boot ---------- */
  /* ADOPT THE CHOSEN LANGUAGE.

     `data` may be a résumé this browser stored under the other language -
     someone who wrote a CV, then switched the header. The app around them is
     already in the new language; the document has to follow, or the control
     that used to reconcile them is gone and nothing else can.

     The level words are remapped by POSITION, which is the translation: both
     vocabularies are ours, same length, strongest first (the invariant is
     gated in tests/test_document_language.py). Only values that are actually
     in the old vocabulary move - anything the user typed themselves is not in
     either list and is left exactly as written.

     Silently, and that is a deliberate change from the old control's
     `window.confirm`. A dialog is a reasonable thing to raise when the user
     just picked something; raising one unprompted on page load is not, and
     the remap is lossless - switch back and the words come back. */
  if ((data.lang || "en") !== docLang) {
    levelRemapPlan(data.lang || "en", docLang).forEach((c) => setPath(data, c.path, c.to));
    setPath(data, "lang", docLang);
  }
  applyLevelVocab(docLang);
  renderForm();
  syncLetterUI();
  refreshRibbon();
  applyRibbonMode();
  paintUndo();
  applyPaper();
  applyZoom();
  /* After T() exists and before anything is drawn: the bar is server-rendered
     from the server's meta, which on a deployment is not what `templateKey`
     resolved to. See paintTemplateName. */
  paintTemplateName(templateKey);
  doRender();
  setSaveState("saved");
})();
