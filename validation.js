const validationRules = {
  nombre: {
    required: true,
    minLength: 3,
    pattern: /^[\p{L}\s]+$/u
  },
  email: {
    required: true,
    pattern: /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  },
  telefono: {
    required: true,
    minLength: 10,
    maxLength: 15,
    pattern: /^[\d\s\-+()]+$/
  },
  pais: {
    required: true
  },
  area: {
    required: true
  },
  experiencia: {
    required: true,
    type: 'number',
    min: 0,
    max: 70
  },
  linkedin: {
    pattern: /^https:\/\/(www\.)?linkedin\.com\//
  },
  oportunidad: {
    required: true
  },
  descripcion: {
    required: true,
    minLength: 20,
    maxLength: 500
  },
  disponibilidad: {
    required: true,
    type: 'date'
  }
};

const errorMessages = {
  nombre_required: 'El nombre es obligatorio',
  nombre_minLength: 'El nombre debe tener al menos 3 caracteres',
  nombre_pattern: 'El nombre solo puede contener letras y espacios',
  email_required: 'El email es obligatorio',
  email_pattern: 'Por favor ingresa un email válido',
  telefono_required: 'El teléfono es obligatorio',
  telefono_format: 'El teléfono debe tener formato válido (10-15 dígitos)',
  pais_required: 'Por favor selecciona un país',
  area_required: 'Por favor selecciona un área de interés',
  experiencia_required: 'Indica tus años de experiencia',
  experiencia_type: 'Los años de experiencia deben ser un número válido',
  experiencia_range: 'Los años de experiencia deben estar entre 0 y 70',
  linkedin_format: 'Introduce una URL válida de LinkedIn que comience por https://linkedin.com/ o https://www.linkedin.com/',
  oportunidad_required: 'Por favor selecciona un tipo de oportunidad',
  descripcion_required: 'La descripción de experiencia es obligatoria',
  descripcion_minLength: 'La descripción debe tener al menos 20 caracteres',
  descripcion_maxLength: 'La descripción no puede superar los 500 caracteres',
  disponibilidad_required: 'Indica tu disponibilidad',
  disponibilidad_type: 'Selecciona una fecha válida'
};

function validateField(fieldName, value) {
  const rules = validationRules[fieldName];
  if (!rules) {
    throw new Error(`No hay reglas de validación para el campo "${fieldName}".`);
  }

  const normalizedValue = String(value ?? '').trim();

  if (rules.required && !normalizedValue) {
    return { valid: false, errorKey: `${fieldName}_required` };
  }

  if (!normalizedValue) {
    return { valid: true, errorKey: '' };
  }

  if (rules.type === 'number') {
    const numberValue = Number(normalizedValue);
    if (!Number.isFinite(numberValue)) {
      return { valid: false, errorKey: 'experiencia_type' };
    }
    if (numberValue < rules.min || numberValue > rules.max) {
      return { valid: false, errorKey: 'experiencia_range' };
    }
  }

  if (rules.type === 'date') {
    const parsedDate = new Date(`${normalizedValue}T00:00:00Z`);
    if (Number.isNaN(parsedDate.getTime()) || parsedDate.toISOString().slice(0, 10) !== normalizedValue) {
      return { valid: false, errorKey: 'disponibilidad_type' };
    }
  }

  if (rules.pattern && !rules.pattern.test(normalizedValue)) {
    if (fieldName === 'telefono') {
      return { valid: false, errorKey: 'telefono_format' };
    }
    if (fieldName === 'linkedin') {
      return { valid: false, errorKey: 'linkedin_format' };
    }
    return { valid: false, errorKey: `${fieldName}_pattern` };
  }

  const valueLength = fieldName === 'telefono'
    ? normalizedValue.replace(/\D/g, '').length
    : normalizedValue.length;

  if (rules.minLength && valueLength < rules.minLength) {
    if (fieldName === 'telefono') {
      return { valid: false, errorKey: 'telefono_format' };
    }
    return { valid: false, errorKey: `${fieldName}_minLength` };
  }

  if (rules.maxLength && valueLength > rules.maxLength) {
    if (fieldName === 'telefono') {
      return { valid: false, errorKey: 'telefono_format' };
    }
    return { valid: false, errorKey: `${fieldName}_maxLength` };
  }

  return { valid: true, errorKey: '' };
}

const applicationForm = document.getElementById('applicationForm');
if (!applicationForm) {
  throw new Error('No se encontró el formulario #applicationForm.');
}

const formFields = Array.from(
  applicationForm.querySelectorAll('input[name], select[name], textarea[name]')
);
const successMessage = document.getElementById('formSuccess');
if (!successMessage) {
  throw new Error('No se encontró el elemento #formSuccess para mostrar el resultado.');
}

function debounce(func, delay) {
  let timeout;
  const debounced = function (...args) {
    clearTimeout(timeout);
    timeout = setTimeout(() => {
      timeout = undefined;
      func(...args);
    }, delay);
  };
  debounced.cancel = () => {
    clearTimeout(timeout);
    timeout = undefined;
  };
  return debounced;
}

function capitalize(fieldName) {
  return fieldName.charAt(0).toUpperCase() + fieldName.slice(1);
}

function getField(fieldName) {
  const field = formFields.find((formField) => formField.name === fieldName);
  if (!field) {
    throw new Error(`No se encontró el campo "${fieldName}" en el formulario.`);
  }
  return field;
}

function updateDescribedBy(field, messageId, shouldDescribe) {
  const describedBy = new Set((field.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean));
  if (shouldDescribe) {
    describedBy.add(messageId);
  } else {
    describedBy.delete(messageId);
  }
  if (describedBy.size) {
    field.setAttribute('aria-describedby', Array.from(describedBy).join(' '));
  } else {
    field.removeAttribute('aria-describedby');
  }
}

function showError(fieldName, errorKey) {
  const field = getField(fieldName);
  const errorElement = document.getElementById(`error${capitalize(fieldName)}`);
  const successElement = document.getElementById(`success${capitalize(fieldName)}`);
  const message = errorMessages[errorKey];
  if (!errorElement || !successElement) {
    throw new Error(`Faltan elementos de feedback para el campo "${fieldName}".`);
  }
  if (!message) {
    throw new Error(`No hay un mensaje de error definido para "${errorKey}".`);
  }

  field.setAttribute('aria-invalid', 'true');
  updateDescribedBy(field, successElement.id, false);
  updateDescribedBy(field, errorElement.id, true);
  errorElement.textContent = `Error: ${message}`;
  errorElement.classList.remove('hidden');
  successElement.classList.add('hidden');
}

function showSuccess(fieldName) {
  const field = getField(fieldName);
  const errorElement = document.getElementById(`error${capitalize(fieldName)}`);
  const successElement = document.getElementById(`success${capitalize(fieldName)}`);
  if (!errorElement || !successElement) {
    throw new Error(`Faltan elementos de feedback para el campo "${fieldName}".`);
  }

  field.setAttribute('aria-invalid', 'false');
  updateDescribedBy(field, errorElement.id, true);
  updateDescribedBy(field, successElement.id, true);
  errorElement.textContent = '';
  errorElement.classList.add('hidden');
  successElement.classList.remove('hidden');
}

function showFieldError(fieldName, result) {
  if (result.valid) {
    showSuccess(fieldName);
  } else {
    showError(fieldName, result.errorKey);
  }
}

function clearAllErrors() {
  for (const field of formFields) {
    const suffix = capitalize(field.name);
    const errorElement = document.getElementById(`error${suffix}`);
    const successElement = document.getElementById(`success${suffix}`);
    if (!errorElement || !successElement) {
      throw new Error(`Faltan elementos de feedback para el campo "${field.name}".`);
    }

    field.setAttribute('aria-invalid', 'false');
    updateDescribedBy(field, errorElement.id, true);
    updateDescribedBy(field, successElement.id, false);
    errorElement.textContent = '';
    errorElement.classList.add('hidden');
    successElement.classList.add('hidden');
  }
  successMessage.classList.add('hidden');
}

function showSuccessMessage(message) {
  successMessage.textContent = message;
  successMessage.classList.remove('hidden');
  successMessage.focus();
}

function validateSingleField(field) {
  const result = validateField(field.name, field.value);
  showFieldError(field.name, result);
  return result.valid;
}

const debouncedValidations = new Map();
for (const field of formFields) {
  const debouncedValidation = debounce(() => validateSingleField(field), 500);
  debouncedValidations.set(field.name, debouncedValidation);

  field.addEventListener('blur', () => {
    field.dataset.touched = 'true';
    validateSingleField(field);
  });

  const handleChange = () => {
    successMessage.classList.add('hidden');
    field.dataset.touched = 'true';
    validateSingleField(field);
  };

  field.addEventListener('input', () => {
    successMessage.classList.add('hidden');
    field.dataset.touched = 'true';
    debouncedValidation();
  });
  field.addEventListener('change', handleChange);
}

const clearButton = document.getElementById('clearBtn');
if (!clearButton) {
  throw new Error('No se encontró el botón #clearBtn.');
}

clearButton.addEventListener('click', () => {
  for (const debouncedValidation of debouncedValidations.values()) {
    debouncedValidation.cancel();
  }
  clearAllErrors();
});

applicationForm.addEventListener('submit', (event) => {
  event.preventDefault();
  clearAllErrors();

  const form = event.target;
  const formData = new FormData(form);
  let hasErrors = false;
  let firstInvalidField = null;

  for (const [fieldName, value] of formData) {
    const result = validateField(fieldName, value);
    if (!result.valid) {
      showError(fieldName, result.errorKey);
      hasErrors = true;
      firstInvalidField ||= getField(fieldName);
    } else {
      showSuccess(fieldName);
    }
  }

  if (hasErrors) {
    firstInvalidField?.focus();
    return;
  }

  showSuccessMessage('¡Formulario validado con éxito! El envío es simulado; tus datos no se han enviado a un servidor.');
});
