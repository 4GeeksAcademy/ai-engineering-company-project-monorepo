# Nexova Solutions public website

Static two-page site that materialises the public presence of **Nexova Solutions** (HR and talent-acquisition consultancy, founded 2011, Valencia + Miami) as described in [`BRIEFING.es.md`](../../BRIEFING.es.md): a commercial landing page and a talent-request form for client companies.

> _Versión en español: [README.es.md](./README.es.md)._

## Goal

- Present the three service lines: **headhunting**, **outsourced support teams** and **corporate training**.
- Convert visits into qualified leads through an accessible form with real-time validation.
- Provide an SEO foundation with **Schema.org** markup (`EmploymentAgency` + `WebSite`).

## Stack

| Piece             | Version   | Why                                                                     |
| ----------------- | --------- | ----------------------------------------------------------------------- |
| **Tailwind CSS**  | 4.x (CLI) | CSS-first configuration via `@theme`; no `tailwind.config.js`.          |
| **http-server**   | 14.x      | Zero-build static server for testing in Codespaces.                     |
| **jsdom**         | 31.x      | Runs `validation.js` against the real HTML in Node (browserless tests). |
| **html-validate** | 11.x      | HTML5 specification and ARIA validation.                                |

No framework, no bundler, no transpiler: plain HTML, CSS and JS.

## Getting started

```bash
cd uis/website
npm install            # Tailwind CLI, http-server and the verification tools
npm run css:build      # compiles input.css -> dist/output.css
npm run serve          # http-server . -p 3000 -a 0.0.0.0 -c-1
```

The site is served at **http://localhost:3000/index.html**.

> **Codespaces:** in the _Ports_ tab, set port `3000` visibility to **Public** so external audits (PageSpeed Insights, web Lighthouse) can reach it.

While developing:

```bash
npm run css:watch      # rebuilds Tailwind on save
```

## Verification

```bash
npm run audit          # custom static audit (HTML / ARIA / JS contracts)
npm run lint:html      # html-validate on both pages
npm test               # 31 jsdom behaviour tests
npm run check          # all of the above + CSS rebuild
```

Expected `npm run check` output:

```
110 comprobaciones, 0 fallo(s).
31 prueba(s) superada(s), 0 fallo(s).
Done in ~200ms
```

### What `scripts/audit.js` covers

A dependency-free audit that checks the contracts which break silently while editing HTML:

- Duplicate IDs.
- Existing targets for `aria-describedby`, `aria-labelledby` and `aria-controls`.
- Every `<label for="...">` resolves to a real control.
- Every control has an accessible name (`for`, `aria-label`/`aria-labelledby`, or a wrapping `<label>`).
- Heading hierarchy: exactly one `h1`, no level jumps.
- Every `<img>` has `alt`.
- JSON-LD parses and every node declares `@type`.
- Form contract: the 18 fields, their error slots, `#form-status`, `#form-reset`, the counter and `validation.js` with `defer`.
- **Compiled CSS coverage:** every class used in the HTML exists in `dist/output.css` (catches the classic "I added a class and forgot to rebuild"). It compares content, not timestamps: Tailwind does not rewrite the file when the result is unchanged.

### What `scripts/test-validation.js` covers

Loads `application.html` and `validation.js` in jsdom and exercises the real behaviour: initialisation, field-level validation on blur, submit blocking, success messaging and reset.

## File map

```
uis/website/
├── index.html               # Landing: services, method, sectors, contact
├── application.html         # Talent-request form (3 fieldsets, 18 fields)
├── input.css                # Tailwind source: @theme tokens + base + utilities
├── styles.css               # Only what Tailwind cannot express (print, counter, inputs)
├── validation.js            # Real-time validation + submit handling
├── dist/
│   └── output.css           # Compiled, minified CSS (this IS committed)
├── assets/
│   ├── logo-mark.svg        # 40×40 brand mark
│   └── hero-shortlist.svg   # Hero illustration
├── scripts/
│   ├── audit.js             # Static audit
│   └── test-validation.js   # jsdom test suite
├── .htmlvalidate.json       # html-validate configuration
└── .gitignore               # node_modules/, logs
```

> **Important:** `dist/output.css` **is committed** (it is the CSS the site serves — there is no production build); `node_modules/` is **not**.

## Form contract

Every validated field obeys three invariants that `audit.js` enforces and that must be preserved when adding fields:

1. **`name` = `id`** — same identifier, so `validation.js` can find the control by name.
2. **`aria-describedby="<name>-error"`** — points at the field's error container.
3. **`<p id="<name>-error" role="alert" class="... hidden ...">`** — `validation.js` toggles the `hidden` class and sets `aria-invalid="true"`, which activates the Tailwind variant `aria-[invalid=true]:border-red-600`.

Deliberate exceptions (`budgetRange`, `howDidYouFindUs`, `newsletterOptIn`): they can never fail, so they carry no error slot. `contactRole` is optional but still enforces a maximum length of 80 characters.

**Graceful degradation:** `novalidate` is **not** present in the HTML. `validation.js` injects it on start-up. If the JS fails to load, the browser validates natively through `required`, `minlength` and `maxlength`.

## Design decisions

- **Mobile-first:** base styles target mobile; `sm:`, `md:` and `lg:` add complexity. No hand-written media queries.
- **Accessibility:** skip link, `<fieldset>`/`<legend>`, radio groups with `role="radiogroup"`, per-field `role="alert"`, `role="status"` for the global result, `aria-live` on the counter and focus moved to the first invalid field.
- **Contrast:** the `navy`/`brand` palette is chosen to exceed 4.5:1 on normal text.
- **Reduced motion:** `@media (prefers-reduced-motion: reduce)` disables transitions and smooth scrolling.
- **SEO:** `lang="es"`, canonical, Open Graph, Twitter Card and JSON-LD with `EmploymentAgency` (founded 2011, 120 employees, Valencia and Miami offices, three services) plus `WebSite`.

## Contact data

Phone numbers, email and canonical domain are **placeholders**, centralised for replacement:

| Datum            | Current value                       |
| ---------------- | ----------------------------------- |
| Valencia phone   | `+34 960 000 000`                   |
| Miami phone      | `+1 (305) 000-0000`                 |
| Email            | `hola@nexova-solutions.com`         |
| Canonical domain | `https://www.nexova-solutions.com/` |

Replace them in `index.html` (the `#contacto` section and the JSON-LD), `application.html` (aside) and the `canonical`/`og:url` tags of both pages.
