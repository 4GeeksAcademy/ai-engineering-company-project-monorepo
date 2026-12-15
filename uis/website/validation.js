/**
 * Nexova Solutions — Validación del formulario de solicitud de talento
 *
 * Estrategia:
 *  - `novalidate` en el <form> desactiva los globos nativos del navegador para
 *    poder controlar el idioma, el texto y la ubicación de cada mensaje.
 *  - Cada campo se valida en `blur` (al salir) y en `input`/`change` (mientras
 *    se escribe), pero solo se muestra el error cuando el usuario ya ha
 *    interactuado con el campo o ha intentado enviar el formulario. Así no se
 *    le grita "error" a alguien que aún no ha terminado de escribir.
 *  - En `submit` se validan todos los campos; si hay errores, se bloquea el
 *    envío y se lleva el foco al primero. Si todo es correcto, se simula el
 *    envío y se muestra un mensaje de éxito en una región aria-live.
 *
 * Contrato de accesibilidad con el HTML:
 *  - Cada campo tiene un `name` y un `id` idénticos.
 *  - El mensaje de error de cada campo vive en `#<name>-error` y el input lo
 *    referencia con `aria-describedby="<name>-error"`.
 *  - El estado inválido se marca con `aria-invalid="true"`, que activa el
 *    estilo `aria-[invalid=true]:border-red-600` definido en Tailwind.
 */
(function () {
  "use strict";

  var form = document.getElementById("application-form");
  if (!form) {
    return;
  }

  // A partir de aquí controlamos nosotros la validación: desactivamos los
  // globos nativos del navegador para poder mostrar mensajes en español,
  // junto al campo y con el texto que queremos.
  form.setAttribute("novalidate", "");
  document.documentElement.classList.add("js-ready");
  var statusRegion = document.getElementById("form-status");
  var submitButton = form.querySelector('button[type="submit"]');
  var resetButton = document.getElementById("form-reset");
  var descriptionField = document.getElementById("jobDescription");
  var descriptionCounter = document.getElementById("jobDescription-counter");
  var startDateField = document.getElementById("startDate");

  var DESCRIPTION_MIN = 30;
  var DESCRIPTION_MAX = 800;

  /** Campos con los que el usuario ya ha interactuado o que ya se han enviado. */
  var touched = new Set();

  /** Marca si el usuario ya intentó enviar el formulario al menos una vez. */
  var submitAttempted = false;

  // ---------------------------------------------------------------------------
  // Utilidades
  // ---------------------------------------------------------------------------

  /**
   * Devuelve el primer elemento con ese nombre (o null).
   * @param {string} name
   * @returns {HTMLElement|null}
   */
  function byName(name) {
    return form.elements.namedItem(name);
  }

  /**
   * Devuelve la lista de elementos de un grupo de radios.
   * @param {string} name
   * @returns {HTMLInputElement[]}
   */
  function radioGroup(name) {
    return Array.prototype.slice.call(form.querySelectorAll('input[type="radio"][name="' + name + '"]'));
  }

  /**
   * @param {string} name
   * @returns {HTMLElement|null}
   */
  function errorElement(name) {
    return document.getElementById(name + "-error");
  }

  /**
   * Normaliza el valor de un campo de texto: recorta extremos y colapsa espacios.
   * @param {string} value
   * @returns {string}
   */
  function normalize(value) {
    return String(value || "").replace(/\s+/g, " ").trim();
  }

  /**
   * Cuenta caracteres tras normalizar, para que 30 espacios no cuenten como
   * una descripción válida.
   * @param {string} value
   * @returns {number}
   */
  function countChars(value) {
    return normalize(value).length;
  }

  /**
   * Devuelve la fecha de hoy en formato ISO corto (YYYY-MM-DD) en hora local,
   * para que la comparación no se desplace por la zona horaria.
   * @returns {string}
   */
  function todayISO() {
    var now = new Date();
    var month = String(now.getMonth() + 1).padStart(2, "0");
    var day = String(now.getDate()).padStart(2, "0");
    return now.getFullYear() + "-" + month + "-" + day;
  }

  // ---------------------------------------------------------------------------
  // Reglas de validación
  // Cada función devuelve un mensaje de error, o "" si el campo es válido.
  // ---------------------------------------------------------------------------

  /**
   * @param {string} value
   * @returns {string}
   */
  function validateCompanyName(value) {
    var text = normalize(value);
    if (text === "") {
      return "Escribe el nombre de tu empresa.";
    }
    if (text.length < 2) {
      return "El nombre de la empresa debe tener al menos 2 caracteres.";
    }
    if (text.length > 120) {
      return "El nombre no puede superar los 120 caracteres.";
    }
    if (!/[a-záéíóúüñç]/i.test(text)) {
      return "El nombre de la empresa debe incluir al menos una letra.";
    }
    return "";
  }

  /**
   * @param {string} value
   * @returns {string}
   */
  function validateSelect(value) {
    return normalize(value) === "" ? "Selecciona una opción de la lista." : "";
  }

  /**
   * @param {string} value
   * @returns {string}
   */
  function validateContactName(value) {
    var text = normalize(value);
    if (text === "") {
      return "Indica la persona de contacto.";
    }
    if (text.length < 2) {
      return "El nombre debe tener al menos 2 caracteres.";
    }
    if (text.length > 80) {
      return "El nombre no puede superar los 80 caracteres.";
    }
    if (/\d/.test(text)) {
      return "El nombre no puede contener números.";
    }
    return "";
  }

  /**
   * Campo opcional: solo se valida la longitud si el usuario escribió algo.
   * @param {string} value
   * @returns {string}
   */
  function validateOptionalRole(value) {
    var text = normalize(value);
    if (text !== "" && text.length > 80) {
      return "El cargo no puede superar los 80 caracteres.";
    }
    return "";
  }

  /**
   * @param {string} value
   * @returns {string}
   */
  function validateEmail(value) {
    var text = normalize(value);
    if (text === "") {
      return "Escribe tu email de contacto.";
    }
    if (/\s/.test(text)) {
      return "El email no puede contener espacios.";
    }
    if (!/^[^\s@]+@[^\s@]+\.[a-z]{2,}$/i.test(text)) {
      return "Introduce un email válido, por ejemplo nombre@empresa.com.";
    }
    if (text.length > 254) {
      return "El email es demasiado largo.";
    }
    return "";
  }

  /**
   * Acepta formatos de España y Estados Unidos: "+34 600 000 000",
   * "+1 (305) 000-0000", "600000000".
   * @param {string} value
   * @returns {string}
   */
  function validatePhone(value) {
    var text = normalize(value);
    if (text === "") {
      return "Escribe un teléfono de contacto.";
    }
    if (!/^\+?[0-9\s().-]+$/.test(text)) {
      return "El teléfono solo admite números, espacios, guiones, puntos y paréntesis.";
    }
    var digits = text.replace(/\D/g, "");
    if (digits.length < 7) {
      return "El teléfono debe tener al menos 7 dígitos.";
    }
    if (digits.length > 15) {
      return "El teléfono no puede superar los 15 dígitos.";
    }
    return "";
  }

  /**
   * Grupo de radios obligatorio: comprueba que haya una opción seleccionada.
   * @returns {string}
   */
  function validateService() {
    var options = radioGroup("service");
    var selected = options.some(function (input) {
      return input.checked;
    });
    return selected ? "" : "Selecciona la línea de negocio que necesitas.";
  }

  /**
   * @param {string} value
   * @returns {string}
   */
  function validatePositionsCount(value) {
    var text = normalize(value);
    if (text === "") {
      return "Indica cuántas posiciones necesitas cubrir.";
    }
    if (!/^\d+$/.test(text)) {
      return "Introduce un número entero, sin decimales ni letras.";
    }
    var count = parseInt(text, 10);
    if (count < 1) {
      return "Debe haber al menos una posición.";
    }
    if (count > 200) {
      return "Para más de 200 posiciones, escríbenos y lo vemos en una llamada.";
    }
    return "";
  }

  /**
   * @param {string} value
   * @returns {string}
   */
  function validateStartDate(value) {
    var text = normalize(value);
    if (text === "") {
      return "Indica una fecha objetivo de incorporación.";
    }
    if (!/^\d{4}-\d{2}-\d{2}$/.test(text)) {
      return "Introduce una fecha válida.";
    }
    var parsed = new Date(text + "T00:00:00");
    if (isNaN(parsed.getTime())) {
      return "Introduce una fecha válida.";
    }
    if (text < todayISO()) {
      return "La fecha no puede ser anterior a hoy.";
    }
    return "";
  }

  /**
   * @param {string} value
   * @returns {string}
   */
  function validateDescription(value) {
    var length = countChars(value);
    if (length === 0) {
      return "Cuéntanos qué necesitas cubrir.";
    }
    if (length < DESCRIPTION_MIN) {
      return "Añade algo más de contexto: al menos " + DESCRIPTION_MIN + " caracteres (llevas " + length + ").";
    }
    if (length > DESCRIPTION_MAX) {
      return "La descripción no puede superar los " + DESCRIPTION_MAX + " caracteres (llevas " + length + ").";
    }
    return "";
  }

  /**
   * @param {boolean} checked
   * @returns {string}
   */
  function validateConsent(checked) {
    return checked ? "" : "Debes aceptar la política de privacidad para enviar la solicitud.";
  }

  /**
   * Registro de validadores indexado por el atributo `name` del campo.
   * El mensaje de error de cada uno se pinta en `#<name>-error`.
   * @type {Object<string, function(HTMLElement): string>}
   */
  var validators = {
    companyName: function (el) {
      return validateCompanyName(el.value);
    },
    companySector: function (el) {
      return validateSelect(el.value);
    },
    companySize: function (el) {
      return validateSelect(el.value);
    },
    country: function (el) {
      return validateSelect(el.value);
    },
    contactName: function (el) {
      return validateContactName(el.value);
    },
    contactRole: function (el) {
      return validateOptionalRole(el.value);
    },
    email: function (el) {
      return validateEmail(el.value);
    },
    phone: function (el) {
      return validatePhone(el.value);
    },
    service: function () {
      return validateService();
    },
    seniorityLevel: function (el) {
      return validateSelect(el.value);
    },
    positionsCount: function (el) {
      return validatePositionsCount(el.value);
    },
    englishLevel: function (el) {
      return validateSelect(el.value);
    },
    startDate: function (el) {
      return validateStartDate(el.value);
    },
    budgetRange: function () {
      // Opcional: cualquier valor del select es válido.
      return "";
    },
    howDidYouFindUs: function () {
      // Opcional: cualquier valor del select es válido.
      return "";
    },
    jobDescription: function (el) {
      return validateDescription(el.value);
    },
    privacyConsent: function (el) {
      return validateConsent(el.checked);
    },
    newsletterOptIn: function () {
      // Opcional: nunca invalida el formulario.
      return "";
    }
  };

  // ---------------------------------------------------------------------------
  // Pintado de errores
  // ---------------------------------------------------------------------------

  /**
   * @param {string} name
   * @param {string} message
   */
  function showError(name, message) {
    var box = errorElement(name);
    if (box) {
      box.textContent = message;
      box.classList.remove("hidden");
    }

    if (name === "service") {
      radioGroup(name).forEach(function (input) {
        input.setAttribute("aria-invalid", "true");
      });
      return;
    }

    var field = byName(name);
    if (field && field.setAttribute) {
      field.setAttribute("aria-invalid", "true");
    }
  }

  /**
   * @param {string} name
   */
  function clearError(name) {
    var box = errorElement(name);
    if (box) {
      box.textContent = "";
      box.classList.add("hidden");
    }

    if (name === "service") {
      radioGroup(name).forEach(function (input) {
        input.removeAttribute("aria-invalid");
      });
      return;
    }

    var field = byName(name);
    if (field && field.removeAttribute) {
      field.removeAttribute("aria-invalid");
    }
  }

  /**
   * Valida un campo y pinta u oculta su error.
   * @param {string} name
   * @param {{force?: boolean}} [options] `force` muestra el error aunque el
   *   campo no se haya tocado todavía (se usa al enviar).
   * @returns {boolean} `true` si el campo es válido.
   */
  function validateField(name, options) {
    var validator = validators[name];
    if (!validator) {
      return true;
    }

    var field = name === "service" ? radioGroup(name)[0] : byName(name);
    if (!field) {
      return true;
    }

    var message = validator(field);
    var shouldShow = options && options.force ? true : touched.has(name) || submitAttempted;

    if (message) {
      if (shouldShow) {
        showError(name, message);
      }
      return false;
    }

    clearError(name);
    return true;
  }

  /**
   * Valida todos los campos y devuelve los nombres de los inválidos.
   * @returns {string[]}
   */
  function validateAll() {
    return Object.keys(validators).filter(function (name) {
      return !validateField(name, { force: true });
    });
  }

  /**
   * Lleva el foco al primer campo inválido, respetando el orden del documento.
   * @param {string[]} invalidNames
   */
  function focusFirstInvalid(invalidNames) {
    if (invalidNames.length === 0) {
      return;
    }

    var first = invalidNames[0];
    var target = first === "service" ? radioGroup(first)[0] : byName(first);

    if (target && typeof target.focus === "function") {
      target.focus();
      target.scrollIntoView({ block: "center", behavior: "smooth" });
    }
  }

  // ---------------------------------------------------------------------------
  // Región de estado global
  // ---------------------------------------------------------------------------

  /**
   * @param {"success"|"error"} kind
   * @param {string} message
   */
  function showStatus(kind, message) {
    if (!statusRegion) {
      return;
    }

    var base = ["rounded-lg", "border-l-4", "p-4", "text-sm", "font-medium"];
    var success = ["border-green-600", "bg-green-50", "text-green-900"];
    var error = ["border-red-600", "bg-red-50", "text-red-900"];
    var remove = kind === "success" ? error : success;

    base.concat(success, error).forEach(function (cls) {
      statusRegion.classList.remove(cls);
    });
    remove.forEach(function (cls) {
      statusRegion.classList.remove(cls);
    });

    base.concat(kind === "success" ? success : error).forEach(function (cls) {
      statusRegion.classList.add(cls);
    });

    statusRegion.textContent = message;
    statusRegion.classList.remove("hidden");
  }

  function hideStatus() {
    if (!statusRegion) {
      return;
    }
    statusRegion.textContent = "";
    statusRegion.classList.add("hidden");
  }

  // ---------------------------------------------------------------------------
  // Contador de caracteres de la descripción
  // ---------------------------------------------------------------------------

  function updateCounter() {
    if (!descriptionField || !descriptionCounter) {
      return;
    }

    var length = countChars(descriptionField.value);
    descriptionCounter.textContent = length + " / " + DESCRIPTION_MAX + " caracteres";

    var overLimit = length > DESCRIPTION_MAX;
    var underMinimum = length > 0 && length < DESCRIPTION_MIN;

    descriptionCounter.classList.toggle("text-red-700", overLimit);
    descriptionCounter.classList.toggle("font-semibold", overLimit);
    descriptionCounter.classList.toggle("text-navy-500", !overLimit && !underMinimum);
    descriptionCounter.classList.toggle("text-navy-700", underMinimum);
  }

  // ---------------------------------------------------------------------------
  // Listeners
  // ---------------------------------------------------------------------------

  /**
   * @param {Event} event
   */
  function handleInteraction(event) {
    var target = event.target;
    if (!target || !target.name || !validators[target.name]) {
      return;
    }

    if (event.type === "blur" || event.type === "change") {
      touched.add(target.name);
    }

    if (event.type === "input" && target.name === "jobDescription") {
      updateCounter();
    }

    // Mientras escribe en un campo ya tocado, el error se actualiza en vivo.
    if (touched.has(target.name) || submitAttempted) {
      validateField(target.name);
    }

    // Si el usuario corrige un campo, ocultamos el aviso global de error.
    if (statusRegion && !statusRegion.classList.contains("hidden")) {
      hideStatus();
    }
  }

  form.addEventListener("blur", handleInteraction, true);
  form.addEventListener("input", handleInteraction);
  form.addEventListener("change", handleInteraction);

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    submitAttempted = true;

    var invalid = validateAll();

    if (invalid.length > 0) {
      showStatus(
        "error",
        invalid.length === 1
          ? "Hay 1 campo que necesita tu atención. Revísalo antes de enviar."
          : "Hay " + invalid.length + " campos que necesitan tu atención. Revísalos antes de enviar."
      );
      focusFirstInvalid(invalid);
      return;
    }

    // Envío simulado: aquí iría la llamada a la API de Nexova.
    if (submitButton) {
      submitButton.disabled = true;
      submitButton.setAttribute("aria-busy", "true");
    }

    window.setTimeout(function () {
      if (submitButton) {
        submitButton.disabled = false;
        submitButton.removeAttribute("aria-busy");
      }

      showStatus(
        "success",
        "Solicitud enviada. Gracias por confiar en Nexova Solutions: te responderemos en un plazo máximo de dos días laborables."
      );

      resetForm();
      submitAttempted = false;

      if (statusRegion) {
        statusRegion.focus({ preventScroll: true });
        statusRegion.scrollIntoView({ block: "center", behavior: "smooth" });
      }
    }, 450);
  });

  // ---------------------------------------------------------------------------
  // Reset
  // ---------------------------------------------------------------------------

  function resetForm() {
    touched.clear();
    Object.keys(validators).forEach(clearError);
    updateCounter();
  }

  if (resetButton) {
    resetButton.addEventListener("click", function () {
      // El reset nativo se ejecuta en el mismo tick; limpiamos justo después.
      window.setTimeout(function () {
        resetForm();
        hideStatus();
        submitAttempted = false;
        var firstName = byName("companyName");
        if (firstName && typeof firstName.focus === "function") {
          firstName.focus();
        }
      }, 0);
    });
  }

  // ---------------------------------------------------------------------------
  // Inicialización
  // ---------------------------------------------------------------------------

  if (startDateField) {
    // `min` en el input nativo ayuda a los selectores de fecha del móvil.
    startDateField.setAttribute("min", todayISO());
  }

  var yearHolders = document.querySelectorAll("#current-year");
  Array.prototype.forEach.call(yearHolders, function (el) {
    el.textContent = String(new Date().getFullYear());
  });

  statusRegion && statusRegion.setAttribute("tabindex", "-1");

  updateCounter();
})();
