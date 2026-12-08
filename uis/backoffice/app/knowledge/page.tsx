"use client";

import { FormEvent, useState } from "react";
import { Sidebar } from "@/components/sidebar";
import { ApiRequestError, authFetch, readApiResponse } from "@/lib/auth";
import "./knowledge.css";

type KnowledgeResponse = { answer: string };

const exampleQuestions = [
  "What should a new patient bring to their first appointment?",
  "Is there a cancellation charge 12 hours before an appointment?",
  "Which insurance plans are accepted in the UK?",
];

export default function KnowledgePage() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function submitQuestion(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const submittedQuestion = question.trim();
    if (!submittedQuestion) return;

    setLoading(true);
    setError("");
    setAnswer("");
    try {
      const response = await authFetch("/knowledge/query", {
        method: "POST",
        body: JSON.stringify({ question: submittedQuestion }),
      });
      const result = await readApiResponse<KnowledgeResponse>(
        response,
        "Unable to get a policy answer. Check your connection and try again.",
      );
      setAnswer(result.answer);
    } catch (cause) {
      setError(
        cause instanceof ApiRequestError
          ? cause.message
          : "Unable to get a policy answer. Check your connection and try again.",
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="workspace-shell">
      <Sidebar />
      <main className="workspace-main knowledge-page">
        <header className="operations-header knowledge-header">
          <div>
            <p className="operations-kicker">Patient experience</p>
            <h1>Policy assistant</h1>
            <p>
              Clear answers for clinic coordinators, grounded in HealthCore
              policy.
            </p>
          </div>
        </header>

        <div className="knowledge-layout">
          <section
            className="knowledge-question"
            aria-labelledby="knowledge-question-title"
          >
            <h2 id="knowledge-question-title">Ask a policy question</h2>
            <form onSubmit={submitQuestion}>
              <label htmlFor="knowledge-question">Question</label>
              <textarea
                id="knowledge-question"
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                maxLength={1000}
                rows={5}
                required
                placeholder="Ask about coverage, appointments, referrals, or first visits"
              />
              <p className="knowledge-privacy">
                Use policy questions only. Do not enter patient names or other
                identifying details.
              </p>
              <button type="submit" disabled={loading || !question.trim()}>
                {loading ? "Searching policies..." : "Get answer"}
              </button>
            </form>

            <div className="knowledge-examples">
              <h3>Common questions</h3>
              {exampleQuestions.map((example) => (
                <button
                  key={example}
                  type="button"
                  onClick={() => setQuestion(example)}
                >
                  {example}
                </button>
              ))}
            </div>
          </section>

          <section
            className="knowledge-response"
            aria-labelledby="knowledge-response-title"
            aria-live="polite"
          >
            <h2 id="knowledge-response-title">Answer</h2>
            {loading && <p role="status">Checking the policy documents...</p>}
            {error && (
              <p className="knowledge-error" role="alert">
                {error}
              </p>
            )}
            {answer && <p className="knowledge-answer">{answer}</p>}
            {!loading && !error && !answer && (
              <p className="knowledge-empty">Your answer will appear here.</p>
            )}
          </section>
        </div>
      </main>
    </div>
  );
}
