#!/usr/bin/env node
/**
 * Pruebas de comportamiento de validation.js contra el HTML real.
 *
 * Carga application.html en jsdom, ejecuta validation.js dentro de ese DOM y
 * simula la interacción del usuario. No usa frameworks: son aserciones sobre
 * el estado observable del DOM (mensajes, aria-invalid, región de estado).
 *
 * Uso: node scripts/test-validation.js
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { JSDOM } = require("jsdom");

const ROOT = path.join(__dirname, "..");

let passed = 0;
const failures = [];

/**
 * Monta una página limpia con el HTML y el JS reales.
 * @returns {{ document: Document, window: Window }}
 */
function mount() {
  const html = fs.readFileSync(path.join(ROOT, "application.html"), "utf8");
  const script = fs.readFileSync(path.join(ROOT, "validation.js"), "utf8");

  const dom = new JSDOM(html, {
    url: "http://localhost:3000/application.html",
    runScripts: "outside-only",
    pretendToBeVisual: true,
  });

  // jsdom no implementa scrollIntoView.
  dom.window.HTMLElement.prototype.scrollIntoView = function () {};

  dom.window.eval(script);
  return { document: dom.window.document, window: dom.window };
}

/**
 * @param {Document} document
 * @param {string} name
 */
function field(document, name) {
  return document.querySelector('[name="' + name + '"]');
}

/**
 * @param {Document} document
 * @param {string} name
 */
function errorBox(document, name) {
  return document.getElementById(name + "-error");
}

/**
 * Escribe en un campo y dispara el evento indicado.
 * @param {Window} window
 * @param {HTMLElement} element
 * @param {string} value
 * @param {"input"|"change"} [eventName]
 */
function type(window, element, value, eventName) {
  element.value = value;
  element.dispatchEvent(new window.Event(eventName || "input", { bubbles: true }));
}

/**
 * Equivale a salir del campo.
 * @param {Window} window
 * @param {HTMLElement} element
 */
function blur(window, element) {
  element.dispatchEvent(new window.Event("blur", { bubbles: true }));
}

/**
 * @param {Window} window
 * @param {number} ms
 * @returns {Promise<void>}
 */
function wait(window, ms) {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

/**
 * @param {string} description
 * @param {() => (void|Promise<void>)} fn
 */
async function test(description, fn) {
  try {
    await fn();
    passed += 1;
    console.log("  ✓ " + description);
  } catch (error) {
    failures.push({ description, message: error.message });
    console.log("  ✗ " + description + " → " + error.message);
  }
}

/**
 * @param {boolean} condition
 * @param {string} message
 */
function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

/**
 * @param {string|number} actual
 * @param {string|number} expected
 * @param {string} label
 */
function assertEqual(actual, expected, label) {
  assert(actual === expected, label + ': esperado "' + expected + '", obtenido "' + actual + '"');
}

/**
 * @param {number} offsetDays
 * @returns {string} fecha local en formato YYYY-MM-DD
 */
function isoDate(offsetDays) {
  const date = new Date();
  date.setDate(date.getDate() + offsetDays);
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return date.getFullYear() + "-" + month + "-" + day;
}

/**
 * Rellena el formulario con datos válidos.
 * @param {Document} document
 * @param {Window} window
 */
function fillValid(document, window) {
  type(window, field(document, "companyName"), "Grupo Lumen SL");
  field(document, "companySector").value = "tecnologia";
  field(document, "companySize").value = "51-250";
  field(document, "country").value = "espana";
  type(window, field(document, "contactName"), "Ana Torres");
  type(window, field(document, "email"), "ana.torres@example.com");
  type(window, field(document, "phone"), "+34 600 123 456");
  document.getElementById("service-headhunting").checked = true;
  field(document, "seniorityLevel").value = "mandos-medios";
  type(window, field(document, "positionsCount"), "3");
  field(document, "englishLevel").value = "b2";
  type(window, field(document, "startDate"), isoDate(30));
  type(
    window,
    field(document, "jobDescription"),
    "Necesitamos cubrir tres perfiles de ingeniería de datos para el equipo de plataforma."
  );
  field(document, "privacyConsent").checked = true;
}

async function main() {
  console.log("Pruebas de validation.js\n");

  console.log("Inicialización");

  await test("oculta los mensajes de error al cargar", () => {
    const { document } = mount();
    ["companyName", "email", "phone", "startDate"].forEach((name) => {
      const box = errorBox(document, name);
      assert(box, "no existe el hueco #" + name + "-error");
      assert(box.classList.contains("hidden"), "el error de " + name + " debería empezar oculto");
      assertEqual(box.textContent, "", "el error de " + name + " debería estar vacío");
    });
  });

  await test("añade novalidate al formulario desde JS", () => {
    const { document } = mount();
    assert(
      document.getElementById("application-form").hasAttribute("novalidate"),
      "el formulario debería llevar novalidate tras inicializar"
    );
  });

  await test("marca el documento con js-ready", () => {
    const { document } = mount();
    assert(document.documentElement.classList.contains("js-ready"), "falta la clase js-ready");
  });

  await test("fija el mínimo del selector de fecha a hoy", () => {
    const { document } = mount();
    const value = field(document, "startDate").getAttribute("min");
    assert(/^\d{4}-\d{2}-\d{2}$/.test(value), "min debería ser una fecha ISO, es: " + value);
  });

  await test("inicializa el contador de caracteres", () => {
    const { document } = mount();
    assertEqual(
      document.getElementById("jobDescription-counter").textContent,
      "0 / 800 caracteres",
      "contador inicial"
    );
  });

  console.log("\nValidación al salir del campo");

  await test("empresa vacía muestra error", () => {
    const { document, window } = mount();
    const input = field(document, "companyName");
    blur(window, input);
    const box = errorBox(document, "companyName");
    assert(!box.classList.contains("hidden"), "el error debería verse");
    assertEqual(box.textContent, "Escribe el nombre de tu empresa.", "mensaje");
    assertEqual(input.getAttribute("aria-invalid"), "true", "aria-invalid");
  });

  await test("empresa con solo números se rechaza", () => {
    const { document, window } = mount();
    const input = field(document, "companyName");
    type(window, input, "12345");
    blur(window, input);
    assert(
      errorBox(document, "companyName").textContent.includes("letra"),
      "debería pedir al menos una letra"
    );
  });

  await test("empresa válida limpia el error", () => {
    const { document, window } = mount();
    const input = field(document, "companyName");
    type(window, input, "12345");
    blur(window, input);
    assert(errorBox(document, "companyName").textContent !== "", "debería haber error primero");

    type(window, input, "Grupo Lumen SL");
    const box = errorBox(document, "companyName");
    assert(box.classList.contains("hidden"), "el error debería ocultarse");
    assertEqual(box.textContent, "", "el mensaje debería vaciarse");
    assert(input.getAttribute("aria-invalid") === null, "aria-invalid debería desaparecer");
  });

  await test("email sin arroba se rechaza", () => {
    const { document, window } = mount();
    const input = field(document, "email");
    type(window, input, "ana.torres.example.com");
    blur(window, input);
    assert(
      errorBox(document, "email").textContent.includes("email válido"),
      "debería indicar email no válido"
    );
  });

  await test("email con espacios se rechaza", () => {
    const { document, window } = mount();
    const input = field(document, "email");
    type(window, input, "ana torres@example.com");
    blur(window, input);
    assert(
      errorBox(document, "email").textContent.includes("espacios"),
      "debería rechazar espacios"
    );
  });

  await test("email correcto es válido", () => {
    const { document, window } = mount();
    const input = field(document, "email");
    type(window, input, "ana.torres@example.com");
    blur(window, input);
    assert(errorBox(document, "email").classList.contains("hidden"), "no debería haber error");
  });

  await test("teléfono con letras se rechaza", () => {
    const { document, window } = mount();
    const input = field(document, "phone");
    type(window, input, "600 CALL ME");
    blur(window, input);
    assert(errorBox(document, "phone").textContent !== "", "debería haber error");
  });

  await test("teléfono con pocos dígitos se rechaza", () => {
    const { document, window } = mount();
    const input = field(document, "phone");
    type(window, input, "+34 6");
    blur(window, input);
    assert(
      errorBox(document, "phone").textContent.includes("al menos 7 dígitos"),
      "debería pedir 7 dígitos"
    );
  });

  await test("teléfono español con formato es válido", () => {
    const { document, window } = mount();
    const input = field(document, "phone");
    type(window, input, "+34 600 123 456");
    blur(window, input);
    assert(errorBox(document, "phone").classList.contains("hidden"), "no debería haber error");
  });

  await test("teléfono estadounidense con formato es válido", () => {
    const { document, window } = mount();
    const input = field(document, "phone");
    type(window, input, "+1 (305) 555-0142");
    blur(window, input);
    assert(errorBox(document, "phone").classList.contains("hidden"), "no debería haber error");
  });

  await test("fecha pasada se rechaza", () => {
    const { document, window } = mount();
    const input = field(document, "startDate");
    type(window, input, isoDate(-5));
    blur(window, input);
    assert(
      errorBox(document, "startDate").textContent.includes("anterior a hoy"),
      "debería rechazar fechas pasadas"
    );
  });

  await test("fecha futura es válida", () => {
    const { document, window } = mount();
    const input = field(document, "startDate");
    type(window, input, isoDate(30));
    blur(window, input);
    assert(
      errorBox(document, "startDate").classList.contains("hidden"),
      "no debería haber error"
    );
  });

  await test("posiciones con decimales se rechazan", () => {
    const { document, window } = mount();
    const input = field(document, "positionsCount");
    type(window, input, "3.5");
    blur(window, input);
    assert(
      errorBox(document, "positionsCount").textContent.includes("número entero"),
      "debería pedir entero"
    );
  });

  await test("más de 200 posiciones se rechaza con mensaje de contacto", () => {
    const { document, window } = mount();
    const input = field(document, "positionsCount");
    type(window, input, "250");
    blur(window, input);
    assert(
      errorBox(document, "positionsCount").textContent.includes("200"),
      "debería mencionar el límite de 200"
    );
  });

  await test("descripción corta indica cuántos caracteres llevas", () => {
    const { document, window } = mount();
    const input = field(document, "jobDescription");
    type(window, input, "Necesito gente");
    blur(window, input);
    const message = errorBox(document, "jobDescription").textContent;
    assert(message.includes("30"), "debería mencionar el mínimo de 30, mensaje: " + message);
    assert(message.includes("14"), "debería indicar 14 caracteres, mensaje: " + message);
  });

  await test("descripción de solo espacios cuenta como vacía", () => {
    const { document, window } = mount();
    const input = field(document, "jobDescription");
    type(window, input, "                    ");
    blur(window, input);
    assertEqual(
      errorBox(document, "jobDescription").textContent,
      "Cuéntanos qué necesitas cubrir.",
      "mensaje"
    );
  });

  await test("el contador refleja los caracteres y avisa del exceso", () => {
    const { document, window } = mount();
    type(window, field(document, "jobDescription"), "a".repeat(810));
    const counter = document.getElementById("jobDescription-counter");
    assert(counter.textContent.indexOf("810 / 800") === 0, "contador: " + counter.textContent);
    assert(counter.classList.contains("text-red-700"), "debería marcarse en rojo");
  });

  await test("sin servicio seleccionado hay error en el grupo", () => {
    const { document, window } = mount();
    const radio = document.getElementById("service-headhunting");
    blur(window, radio);
    const box = errorBox(document, "service");
    assert(!box.classList.contains("hidden"), "el error del grupo debería verse");
    assertEqual(
      box.textContent,
      "Selecciona la línea de negocio que necesitas.",
      "mensaje de servicio"
    );
  });

  await test("elegir un servicio limpia el error del grupo", () => {
    const { document, window } = mount();
    const radio = document.getElementById("service-headhunting");
    blur(window, radio);
    assert(
      !errorBox(document, "service").classList.contains("hidden"),
      "debería haber error antes"
    );

    radio.checked = true;
    radio.dispatchEvent(new window.Event("change", { bubbles: true }));
    assert(
      errorBox(document, "service").classList.contains("hidden"),
      "el error debería ocultarse"
    );
    assertEqual(radio.getAttribute("aria-invalid"), null, "aria-invalid del radio");
  });

  await test("los campos sin regla de error no tienen hueco de error", () => {
    const { document, window } = mount();
    ["budgetRange", "howDidYouFindUs", "newsletterOptIn"].forEach((name) => {
      const input = field(document, name);
      assert(input, "falta el campo " + name);
      blur(window, input);
      assert(!document.getElementById(name + "-error"), name + " no debería tener hueco de error");
    });
  });

  await test("el cargo opcional solo falla si excede 80 caracteres", () => {
    const { document, window } = mount();
    const input = field(document, "contactRole");
    type(window, input, "a".repeat(81));
    blur(window, input);
    assert(
      errorBox(document, "contactRole").textContent.indexOf("80") !== -1,
      "debería mencionar el límite de 80"
    );

    type(window, input, "Directora de Personas");
    assert(
      errorBox(document, "contactRole").classList.contains("hidden"),
      "un cargo normal debería limpiar el error"
    );
  });

  console.log("\nEnvío del formulario");

  await test("enviar vacío bloquea y señala los campos", () => {
    const { document, window } = mount();
    document
      .getElementById("application-form")
      .dispatchEvent(new window.Event("submit", { bubbles: true, cancelable: true }));

    const status = document.getElementById("form-status");
    assert(!status.classList.contains("hidden"), "la región de estado debería verse");
    assertEqual(status.getAttribute("role"), "status", "rol de la región");
    assert(
      document.querySelectorAll('[aria-invalid="true"]').length > 0,
      "algún campo debería marcarse inválido"
    );
  });

  await test("el aviso global usa singular con un solo campo pendiente", () => {
    const { document, window } = mount();
    fillValid(document, window);
    type(window, field(document, "jobDescription"), "corto");

    document
      .getElementById("application-form")
      .dispatchEvent(new window.Event("submit", { bubbles: true, cancelable: true }));

    const status = document.getElementById("form-status");
    assert(status.textContent.indexOf("1 campo") !== -1, "mensaje: " + status.textContent);
  });

  await test("un formulario válido muestra el mensaje de éxito", async () => {
    const { document, window } = mount();
    fillValid(document, window);

    document
      .getElementById("application-form")
      .dispatchEvent(new window.Event("submit", { bubbles: true, cancelable: true }));

    // El código espera 450 ms antes de confirmar el envío.
    await wait(window, 700);

    const status = document.getElementById("form-status");
    assert(!status.classList.contains("hidden"), "el estado debería verse");
    assert(
      status.textContent.indexOf("Solicitud enviada") !== -1,
      "mensaje: " + status.textContent
    );
    assert(
      status.textContent.indexOf("dos días laborables") !== -1,
      "debería indicar el plazo"
    );
  });

  await test("un formulario válido no deja campos marcados como inválidos", async () => {
    const { document, window } = mount();
    fillValid(document, window);
    document
      .getElementById("application-form")
      .dispatchEvent(new window.Event("submit", { bubbles: true, cancelable: true }));
    await wait(window, 700);
    assertEqual(document.querySelectorAll('[aria-invalid="true"]').length, 0, "campos inválidos");
  });

  console.log("\nReset");

  await test("el reset limpia errores y contador", async () => {
    const { document, window } = mount();
    const input = field(document, "companyName");
    type(window, input, "A");
    blur(window, input);
    assert(errorBox(document, "companyName").textContent !== "", "debería haber error antes");

    document
      .getElementById("form-reset")
      .dispatchEvent(new window.Event("click", { bubbles: true, cancelable: true }));

    await wait(window, 100);

    const box = errorBox(document, "companyName");
    assert(box.classList.contains("hidden"), "el error debería ocultarse tras reset");
    assertEqual(box.textContent, "", "el mensaje debería vaciarse");
    assertEqual(
      document.getElementById("jobDescription-counter").textContent,
      "0 / 800 caracteres",
      "contador tras reset"
    );
  });

  console.log("\n" + passed + " prueba(s) superada(s), " + failures.length + " fallo(s).");
  if (failures.length > 0) {
    failures.forEach((f) => console.error("  ✗ " + f.description + ": " + f.message));
    process.exitCode = 1;
  }
}

main().catch((error) => {
  console.error("Error inesperado en las pruebas:", error);
  process.exitCode = 1;
});
