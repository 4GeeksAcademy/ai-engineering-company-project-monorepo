"use client";

import "./knowledge.css";

import { useState } from "react";

export default function KnowledgePage() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function ask() {
    if (!question.trim() || loading) return;

    setLoading(true);
    setError("");
    setAnswer("");

    try {
      const response = await fetch(
        "/api/knowledge/query",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ question }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error("No se pudo obtener la respuesta.");
      }

      if (typeof data.answer !== "string" || !data.answer.trim()) {
        throw new Error("El asistente devolvio una respuesta vacia.");
      }

      setAnswer(data.answer.replace(/\*\*/g, "").replace(/\*/g, ""));
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Error de conexion. Intentalo de nuevo."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="knowledge-page mx-auto max-w-3xl p-8 text-gray-900 dark:text-gray-100">
      <h1 className="mb-2 text-3xl font-bold">
        Brasaland AI
      </h1>

      <p className="mb-6 text-gray-600 dark:text-gray-300">
        Asistente de conocimiento interno
      </p>

      <section className="rounded-xl border bg-white p-6 dark:bg-gray-900">
        <label htmlFor="question" className="font-semibold">
          ¿Qué necesitas consultar?
        </label>

        <textarea
          id="question"
          className="mt-3 w-full rounded-lg border p-4 dark:bg-gray-800"
          rows={4}
          maxLength={2000}
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="¿Cuántos puntos necesito para el nivel Oro?"
        />

        <button
          onClick={ask}
          disabled={loading || !question.trim()}
          className="mt-4 rounded-lg bg-red-800 px-5 py-3 text-white disabled:opacity-50"
        >
          {loading
            ? "Consultando documentos..."
            : "Consultar al asistente"}
        </button>

        <div aria-live="polite">
          {loading && (
            <p className="mt-4">
              Buscando información oficial de Brasaland...
            </p>
          )}

          {error && (
            <p role="alert" className="mt-4 text-red-600">
              {error}
            </p>
          )}

          {answer && (
            <article className="mt-6 rounded-lg bg-gray-100 p-5 dark:bg-gray-800">
              <h2 className="mb-3 text-xl font-semibold">
                Respuesta del asistente
              </h2>
              <p className="whitespace-pre-wrap">{answer}</p>
            </article>
          )}
        </div>
      </section>
    </main>
  );
}
