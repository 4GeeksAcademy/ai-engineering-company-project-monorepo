/**
 * Archivo: validation.js
 * Propósito: Lógica de validación del formulario de aplicación de Brasaland
 * 
 * Este archivo contiene todas las funciones y reglas de validación para:
 * - Validación en tiempo real (mientras el usuario escribe)
 * - Validación al perder el foco (blur)
 * - Validación completa al enviar el formulario
 * - Mensajes de error específicos y útiles
 * - Gestión de estados visuales (error, éxito, etc.)
 * 
 * Campos a validar:
 * - Nombre completo (texto, mínimo 3 caracteres)
 * - Email (formato válido)
 * - Teléfono (10-15 dígitos)
 * - País (selección obligatoria)
 * - Área de Interés (selección obligatoria)
 * - Años de Experiencia (número entre 0 y 70)
 * - LinkedIn (URL opcional)
 * - Tipo de Oportunidad (selección obligatoria)
 * - Descripción de Experiencia (texto, 20-500 caracteres)
 * - Disponibilidad (fecha)
 * 
 * Se implementará en las próximas fases del Hito 1.
 */
