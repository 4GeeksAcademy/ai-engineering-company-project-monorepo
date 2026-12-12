// Asistente comercial (/knowledge): POST /knowledge/query (hito 24). La API devuelve solo
// {"answer"}, redactado por el modelo a partir de la base de conocimiento de TrackFlow. Aquí se
// traduce cada fallo a un mensaje claro: un error nunca debe parecer una respuesta vacía.

import { ApiError, backofficeFetch } from "./auth";

export const MAX_QUESTION_CHARS = 1000;
// Buscar + generar con el LLM tarda varios segundos: más margen que los 30 s por defecto.
export const KNOWLEDGE_TIMEOUT_MS = 60000;

/** Preguntas de ejemplo del CONTEXT-14, una por documento de la base de conocimiento. */
export const EXAMPLE_QUESTIONS = [
  "¿Cuál es la ventana de devolución estándar?",
  "¿Qué transportista cubre mejor Aragón rural?",
  "¿Podemos garantizar los plazos de entrega en Black Friday?",
  "Un cliente con 80 m³ pide descuento en almacenamiento, ¿qué le digo?",
] as const;

/** Mensaje para el usuario según el código de estado de la API. */
export function knowledgeErrorMessage(status: number): string {
  if (status === 0) return "No se pudo conectar con el servidor. Comprueba tu conexión e inténtalo de nuevo.";
  if (status === 422) return "La pregunta no es válida: escribe entre 1 y 1 000 caracteres.";
  if (status === 502) return "El modelo que redacta las respuestas no respondió. Inténtalo de nuevo en unos segundos.";
  if (status === 503) return "El asistente no está disponible ahora mismo (base de conocimiento o modelo sin configurar). Avisa al equipo técnico.";
  return "Ha ocurrido un problema en el servidor. Inténtalo de nuevo en unos minutos.";
}

/** Valida la pregunta antes de enviarla. Devuelve el texto limpio o lanza ApiError(422). */
export function normalizeQuestion(question: string): string {
  const trimmed = question.trim();
  if (!trimmed || trimmed.length > MAX_QUESTION_CHARS) throw new ApiError(422, knowledgeErrorMessage(422));
  return trimmed;
}

export async function askKnowledgeBase(question: string): Promise<string> {
  const body = JSON.stringify({ question: normalizeQuestion(question) });
  let response: Response;
  try {
    response = await backofficeFetch("/knowledge/query", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
      timeoutMs: KNOWLEDGE_TIMEOUT_MS,
    });
  } catch (error) {
    if (error instanceof ApiError && error.status === 0) throw new ApiError(0, knowledgeErrorMessage(0));
    throw error;   // SessionExpiredError: la pantalla redirige al login
  }
  if (!response.ok) throw new ApiError(response.status, knowledgeErrorMessage(response.status));
  const data = await response.json().catch(() => null);
  const answer = typeof data?.answer === "string" ? data.answer.trim() : "";
  if (!answer) throw new ApiError(500, knowledgeErrorMessage(500));
  return answer;
}
