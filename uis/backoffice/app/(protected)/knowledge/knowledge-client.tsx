"use client";

import { FormEvent, useState } from "react";
import { SessionExpiredError } from "../../lib/auth";
import { EXAMPLE_QUESTIONS, MAX_QUESTION_CHARS, askKnowledgeBase } from "../../lib/knowledge";
import { errorMessage } from "../../lib/inventory";
import { Alert, AlertState, REFRESH_BUTTON_CLASS, SUBMIT_BUTTON_CLASS } from "../../ui/inventory-ui";

// Asistente comercial (hito 24, CONTEXT-14): los account managers del equipo de Miguel Torres
// preguntan en lenguaje natural y reciben la respuesta que redacta el modelo con la base de
// conocimiento de TrackFlow (SLA, devoluciones, transportistas, almacenamiento).
// Tres estados que nunca se confunden: cargando, error (alerta roja) y respuesta.

type Exchange = { question: string; answer: string };

export function KnowledgeClient() {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [alert, setAlert] = useState<AlertState>(null);
  const [current, setCurrent] = useState<Exchange | null>(null);
  const [history, setHistory] = useState<Exchange[]>([]);

  async function ask(text: string) {
    if (loading) return;
    setLoading(true);
    setAlert(null);
    try {
      const answer = await askKnowledgeBase(text);
      const exchange = { question: text.trim(), answer };
      if (current) setHistory((previous) => [current, ...previous].slice(0, 5));
      setCurrent(exchange);
      setQuestion("");
    } catch (error) {
      if (error instanceof SessionExpiredError) return;   // el guard de sesión lleva al login
      setAlert({ type: "error", message: errorMessage(error) });
    } finally {
      setLoading(false);
    }
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void ask(question);
  }

  const remaining = MAX_QUESTION_CHARS - question.length;

  return (
    <main className="mx-auto w-full max-w-4xl px-4 py-8 md:px-6 md:py-10">
      <section aria-labelledby="page-title">
        <p className="mb-2 text-sm font-bold uppercase tracking-widest text-cyan-700">Comercial · Base de conocimiento</p>
        <h1 id="page-title" className="text-3xl font-black tracking-tight text-slate-900 md:text-4xl">Asistente comercial</h1>
        <p className="mt-3 max-w-3xl text-slate-600">
          Pregunta como lo haría un cliente: SLA de entrega, devoluciones, transportistas o tarifas de almacenamiento. La
          respuesta sale solo de los acuerdos estándar de TrackFlow; si algo no está documentado, el asistente te lo dirá.
        </p>
      </section>

      <form onSubmit={onSubmit} aria-labelledby="ask-title" className="mt-6 rounded-2xl border border-cyan-200 bg-white p-5 shadow-sm md:p-6">
        <h2 id="ask-title" className="sr-only">Hacer una pregunta</h2>
        <label htmlFor="knowledge-question" className="block text-sm font-semibold text-slate-700">Tu pregunta</label>
        <textarea
          id="knowledge-question"
          name="question"
          rows={3}
          maxLength={MAX_QUESTION_CHARS}
          value={question}
          disabled={loading}
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              void ask(question);
            }
          }}
          placeholder="Ej.: ¿Cuál es la ventana de devolución estándar?"
          className="mt-2 w-full rounded-xl border border-slate-300 px-4 py-3 text-slate-900 focus:border-cyan-600 focus:outline-none focus:ring-4 focus:ring-cyan-100 disabled:bg-slate-50"
        />
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <p className="text-xs text-slate-500">Intro para enviar · Mayús + Intro para una línea nueva · {remaining} caracteres disponibles</p>
          <button type="submit" className={SUBMIT_BUTTON_CLASS} disabled={loading || !question.trim()}>
            {loading ? "Consultando…" : "Preguntar"}
          </button>
        </div>
        <div className="mt-4 flex flex-wrap gap-2" aria-label="Preguntas de ejemplo">
          {EXAMPLE_QUESTIONS.map((example) => (
            <button key={example} type="button" className={REFRESH_BUTTON_CLASS} disabled={loading} onClick={() => void ask(example)}>
              {example}
            </button>
          ))}
        </div>
      </form>

      <Alert id="knowledge-alert" alert={alert} wrapperClass="mt-4" />

      {loading && (
        <p role="status" aria-live="polite" className="mt-6 rounded-2xl border border-cyan-200 bg-cyan-50 p-5 text-cyan-900">
          Buscando en la base de conocimiento y redactando la respuesta…
        </p>
      )}

      {current && !loading && (
        <section aria-labelledby="answer-title" data-testid="knowledge-answer" className="mt-6 rounded-2xl border border-cyan-200 bg-white p-5 shadow-sm md:p-6">
          <h2 id="answer-title" className="text-sm font-semibold uppercase tracking-wide text-slate-500">Respuesta</h2>
          <p className="mt-1 text-sm italic text-slate-600">«{current.question}»</p>
          <div className="mt-4 whitespace-pre-line leading-relaxed text-slate-900">{current.answer}</div>
        </section>
      )}

      {history.length > 0 && (
        <section aria-labelledby="history-title" className="mt-8">
          <h2 id="history-title" className="text-sm font-semibold uppercase tracking-wide text-slate-500">Preguntas anteriores</h2>
          <ul className="mt-3 space-y-3">
            {history.map((item, index) => (
              <li key={`${index}-${item.question}`} className="rounded-xl border border-slate-200 bg-white p-4">
                <p className="text-sm font-semibold text-slate-700">{item.question}</p>
                <p className="mt-2 whitespace-pre-line text-sm text-slate-600">{item.answer}</p>
              </li>
            ))}
          </ul>
        </section>
      )}
    </main>
  );
}
