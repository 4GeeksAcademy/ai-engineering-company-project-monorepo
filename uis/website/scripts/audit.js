#!/usr/bin/env node
/**
 * Auditoría estática de la web de Nexova Solutions.
 *
 * Comprueba, sin navegador, los invariantes que rompen la accesibilidad o la
 * validación cuando alguien edita el HTML a mano:
 *
 *  1. IDs duplicados.
 *  2. Cada `aria-describedby` / `aria-labelledby` apunta a IDs existentes.
 *  3. Cada `for` de <label> apunta a un control existente.
 *  4. Cada input/select/textarea tiene etiqueta (label, aria-label o
 *     aria-labelledby).
 *  5. Los 18 campos del formulario tienen su hueco `#<name>-error`.
 *  6. Jerarquía de encabezados sin saltos (h1 → h2 → h3).
 *  7. Las imágenes tienen `alt`.
 *  8. El JSON-LD es JSON válido y declara @type.
 *
 * Uso: node scripts/audit.js
 */
"use strict";

const fs = require("fs");
const path = require("path");

const ROOT = path.join(__dirname, "..");
const PAGES = ["index.html", "application.html"];

/** Campos que validation.js espera encontrar, con su hueco de error. */
const FORM_FIELDS = [
  "companyName",
  "companySector",
  "companySize",
  "country",
  "contactName",
  "contactRole",
  "email",
  "phone",
  "service",
  "seniorityLevel",
  "positionsCount",
  "englishLevel",
  "startDate",
  "budgetRange",
  "howDidYouFindUs",
  "jobDescription",
  "privacyConsent",
  "newsletterOptIn",
];

/**
 * Campos sin validación (siempre válidos) → no necesitan hueco de error.
 * `contactRole` sí lo necesita: valida la longitud máxima de 80 caracteres.
 */
const FIELDS_WITHOUT_ERROR_SLOT = new Set(["budgetRange", "howDidYouFindUs", "newsletterOptIn"]);

let failures = 0;
let checks = 0;

/**
 * @param {boolean} condition
 * @param {string} message
 * @param {string} [page]
 */
function check(condition, message, page) {
  checks += 1;
  if (!condition) {
    failures += 1;
    console.error("  ✗ " + (page ? "[" + page + "] " : "") + message);
  }
}

/**
 * @param {string} html
 * @returns {string[]}
 */
function collectIds(html) {
  const ids = [];
  const re = /\sid="([^"]+)"/g;
  let match;
  while ((match = re.exec(html)) !== null) {
    ids.push(match[1]);
  }
  return ids;
}

/**
 * Devuelve los valores de un atributo con lista separada por espacios.
 * @param {string} html
 * @param {string} attribute
 * @returns {string[]}
 */
function collectRefs(html, attribute) {
  const refs = [];
  const re = new RegExp("\\s" + attribute + '="([^"]+)"', "g");
  let match;
  while ((match = re.exec(html)) !== null) {
    match[1]
      .split(/\s+/)
      .filter(Boolean)
      .forEach((ref) => refs.push(ref));
  }
  return refs;
}

/**
 * @param {string} file
 */
function auditPage(file) {
  const html = fs.readFileSync(path.join(ROOT, file), "utf8");
  const ids = collectIds(html);
  const idSet = new Set(ids);

  // 1. IDs duplicados
  const duplicates = ids.filter((id, index) => ids.indexOf(id) !== index);
  check(duplicates.length === 0, "IDs duplicados: " + [...new Set(duplicates)].join(", "), file);

  // 2. Referencias ARIA
  ["aria-describedby", "aria-labelledby", "aria-controls"].forEach((attribute) => {
    collectRefs(html, attribute).forEach((ref) => {
      check(idSet.has(ref), attribute + '="' + ref + '" no existe en el documento', file);
    });
  });

  // 3. Labels
  const labelFor = [];
  const forRe = /<label[^>]*\sfor="([^"]+)"/g;
  let forMatch;
  while ((forMatch = forRe.exec(html)) !== null) {
    labelFor.push(forMatch[1]);
  }
  labelFor.forEach((target) => {
    check(idSet.has(target), 'label for="' + target + '" no apunta a ningún control', file);
  });

  // 4. Controles etiquetados
  // Un control puede recibir su etiqueta de tres formas válidas:
  //   a) <label for="id">  → ya recogido en `labelFor`
  //   b) <label> ... <input> ... </label>  (label envolvente)
  //   c) aria-label / aria-labelledby
  const controlRe = /<(input|select|textarea)\b([^>]*)>/g;
  let controlMatch;
  let unlabeled = 0;
  while ((controlMatch = controlRe.exec(html)) !== null) {
    const attributes = controlMatch[2];
    if (/\stype="(hidden|submit|reset|button)"/.test(attributes)) {
      continue;
    }
    const idMatch = /\sid="([^"]+)"/.exec(attributes);
    const hasForLabel = idMatch && labelFor.includes(idMatch[1]);
    const hasAria = /\saria-label=|\saria-labelledby=/.test(attributes);

    // ¿Está dentro de un <label> envolvente? Buscamos el último <label ...>
    // abierto antes del control y comprobamos que no se haya cerrado.
    const before = html.slice(0, controlMatch.index);
    const lastOpen = before.lastIndexOf("<label");
    const lastClose = before.lastIndexOf("</label>");
    const hasWrappingLabel = lastOpen > lastClose;

    if (!hasForLabel && !hasAria && !hasWrappingLabel) {
      unlabeled += 1;
      const nameMatch = /\sname="([^"]+)"/.exec(attributes);
      console.error("      · control sin etiqueta: " + (nameMatch ? nameMatch[1] : attributes.trim()));
    }
  }
  check(unlabeled === 0, unlabeled + " control(es) sin etiqueta accesible", file);

  // 5. Jerarquía de encabezados
  const headingRe = /<h([1-6])\b/g;
  const levels = [];
  let headingMatch;
  while ((headingMatch = headingRe.exec(html)) !== null) {
    levels.push(Number(headingMatch[1]));
  }
  check(levels.length > 0, "no hay encabezados", file);
  check(levels[0] === 1, "el primer encabezado debería ser <h1> (es h" + levels[0] + ")", file);
  check(
    levels.filter((level) => level === 1).length === 1,
    "debería haber exactamente un <h1> (hay " + levels.filter((l) => l === 1).length + ")",
    file
  );
  for (let i = 1; i < levels.length; i += 1) {
    if (levels[i] - levels[i - 1] > 1) {
      check(false, "salto de encabezado: h" + levels[i - 1] + " → h" + levels[i], file);
      break;
    }
  }

  // 6. Alt en imágenes
  const imgRe = /<img\b([^>]*)>/g;
  let imgMatch;
  let missingAlt = 0;
  while ((imgMatch = imgRe.exec(html)) !== null) {
    if (!/\salt="/.test(imgMatch[1])) {
      missingAlt += 1;
    }
  }
  check(missingAlt === 0, missingAlt + " imagen(es) sin atributo alt", file);

  // 7. JSON-LD válido
  const ldRe = /<script[^>]*type="application\/ld\+json"[^>]*>([\s\S]*?)<\/script>/g;
  let ldMatch;
  let ldCount = 0;
  while ((ldMatch = ldRe.exec(html)) !== null) {
    ldCount += 1;
    try {
      const data = JSON.parse(ldMatch[1]);
      const nodes = data["@graph"] || [data];
      check(nodes.length > 0, "JSON-LD vacío", file);
      nodes.forEach((node) => {
        check(Boolean(node["@type"]), "nodo JSON-LD sin @type", file);
      });
    } catch (error) {
      check(false, "JSON-LD no es JSON válido: " + error.message, file);
    }
  }
  if (ldCount > 0) {
    console.log("  · " + file + ": " + ldCount + " bloque(s) JSON-LD validado(s)");
  }

  // 8. Contrato del formulario
  if (file === "application.html") {
    const hasForm = /id="application-form"/.test(html);
    check(hasForm, 'falta <form id="application-form">', file);

    FORM_FIELDS.forEach((name) => {
      const hasField = new RegExp('name="' + name + '"').test(html);
      check(hasField, 'falta el campo name="' + name + '"', file);
      if (!FIELDS_WITHOUT_ERROR_SLOT.has(name)) {
        check(idSet.has(name + "-error"), 'falta el hueco de error id="' + name + '-error"', file);
      }
    });

    check(idSet.has("form-status"), 'falta la región de estado id="form-status"', file);
    check(idSet.has("form-reset"), 'falta el botón de reset id="form-reset"', file);
    check(idSet.has("jobDescription-counter"), "falta el contador de caracteres", file);
    check(/<script[^>]*src="validation\.js"[^>]*defer/.test(html), "validation.js no se carga con defer", file);
    check(!/<form[^>]*\snovalidate/.test(html), "el <form> no debería llevar novalidate en el HTML (lo añade JS)", file);
  }
}

/**
 * Comprueba que el CSS compilado está al día y contiene las clases propias.
 *
 * El fallo silencioso clásico: se edita el HTML, se añade una utilidad nueva y
 * se olvida recompilar `dist/output.css`. El sitio se ve bien en local si el CSS
 * antiguo ya cubría casi todo, y roto en cuanto la clase es nueva.
 */
/**
 * Comprueba que cada utilidad de Tailwind usada en el HTML existe en el CSS
 * compilado.
 *
 * El fallo silencioso clásico: se edita el HTML, se añade una clase nueva y se
 * olvida recompilar `dist/output.css`. Comparar fechas de modificación no
 * sirve (Tailwind no reescribe el fichero si el resultado no cambia), así que
 * se comparan contenidos: ¿está esa clase en el CSS que se sirve?
 */
const CUSTOM_CLASSES = new Set([
  "skip-link",
  "bg-grid",
  "anchor-offset",
  "js-ready",
  // Marcadores de Tailwind que no generan reglas por sí mismos
  "group",
  "peer",
]);

/**
 * Escapa un nombre de clase como lo hace Tailwind en el selector generado.
 * @param {string} token
 * @returns {string}
 */
function cssEscape(token) {
  return token.replace(/([^a-zA-Z0-9_-])/g, "\\$1");
}

/**
 * @param {string} html
 * @returns {string[]} clases únicas usadas en el marcado
 */
function collectClasses(html) {
  const tokens = new Set();
  const re = /\sclass="([^"]*)"/g;
  let match;
  while ((match = re.exec(html)) !== null) {
    match[1]
      .split(/\s+/)
      .filter(Boolean)
      .forEach((token) => tokens.add(token));
  }
  return [...tokens];
}

function auditCompiledCss() {
  const compiled = path.join(ROOT, "dist", "output.css");

  if (!fs.existsSync(compiled)) {
    check(false, "falta dist/output.css — ejecuta `npm run css:build`", "css");
    return;
  }

  const css = fs.readFileSync(compiled, "utf8");
  check(css.trim().length > 0, "dist/output.css está vacío", "css");

  // 1. Las clases propias declaradas en input.css deben sobrevivir al compilado.
  ["skip-link", "bg-grid", "anchor-offset"].forEach((name) => {
    check(css.includes("." + name), "la clase propia ." + name + " no está en dist/output.css", "css");
  });

  // 2. Utilidades críticas para accesibilidad y estados de error.
  const critical = [
    ".aria-\\[invalid\\=true\\]\\:border-red-600", // estado inválido de los campos
    ".has-\\[\\:checked\\]\\:border-brand-600", // radios seleccionados con :has()
    ".sr-only", // texto solo para lectores de pantalla
  ];
  critical.forEach((selector) => {
    check(css.includes(selector), "falta el selector " + selector + " en dist/output.css", "css");
  });

  // 3. Toda clase usada en el marcado debe existir en el CSS compilado.
  const missing = new Set();
  PAGES.forEach((page) => {
    const html = fs.readFileSync(path.join(ROOT, page), "utf8");
    collectClasses(html).forEach((token) => {
      if (CUSTOM_CLASSES.has(token)) return;
      if (css.includes("." + cssEscape(token)) || css.includes("." + token)) return;
      missing.add(token);
    });
  });

  check(
    missing.size === 0,
    "clases usadas en el HTML que no están en dist/output.css (¿olvidaste `npm run css:build`?): " +
      [...missing].join(", "),
    "css"
  );

  console.log("→ dist/output.css (" + Math.round(css.length / 1024) + " KB)");
}

console.log("Auditoría de uis/website\n");

PAGES.forEach((page) => {
  console.log("→ " + page);
  auditPage(page);
});

auditCompiledCss();

console.log("\n" + checks + " comprobaciones, " + failures + " fallo(s).");
process.exit(failures === 0 ? 0 : 1);
