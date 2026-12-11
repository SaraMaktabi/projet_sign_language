import React, { useEffect, useRef, useState } from "react";
import { Handshape } from "./LetterGuide.jsx";
import "./learning-assistant.css";

const suggestions = [
  { label: "Compare two signs", question: "What is the difference between R and U?" },
  { label: "Fix a camera attempt", question: "Why can't the camera detect my hand?" },
  { label: "Spell a word", question: "How do I add the same letter twice in Spell?" },
];

export default function LearningAssistant({ initialQuestion, exchange, onExchange, onPractice }) {
  const [question, setQuestion] = useState(initialQuestion || exchange?.question || "");
  const [submitted, setSubmitted] = useState(initialQuestion ? null : exchange);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const request = useRef(null);

  useEffect(() => () => {
    const controller = request.current;
    request.current = null;
    controller?.abort();
  }, []);

  async function ask(value) {
    const text = value.trim();
    if (!text || request.current) return;
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 45_000);
    request.current = controller;
    setQuestion(text);
    setSubmitted(null);
    setError("");
    setPending(true);

    try {
      const response = await fetch("/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: text }),
        signal: controller.signal,
      });
      if (!response.ok) throw new Error("Couldn't get an answer");
      const answer = await response.json();
      if (request.current === controller) {
        const next = { question: text, ...answer };
        setSubmitted(next);
        onExchange(next);
      }
    } catch {
      if (request.current === controller) {
        setError(controller.signal.aborted
          ? "That took too long. Try asking again."
          : "The assistant couldn’t load an answer. Try again in a moment.");
      }
    } finally {
      window.clearTimeout(timeout);
      if (request.current === controller) {
        request.current = null;
        setPending(false);
      }
    }
  }

  return (
    <main className="assistant-page" aria-labelledby="assistant-title">
      <div className="assistant-layout">
        <div className="assistant-intro">
          <h1 id="assistant-title">Learning <em>Assistant.</em></h1>
          <p>Stuck on a handshape? Get a tip from the lessons and try the sign while it’s fresh.</p>
          <div className="assistant-suggestions" aria-labelledby="assistant-suggestions-title">
            <h2 id="assistant-suggestions-title">Try a question</h2>
            {suggestions.map(({ label, question: example }) => (
              <button key={label} type="button" disabled={pending} onClick={() => ask(example)}>
                <span><strong>{label}</strong><span>{example}</span></span>
                <span aria-hidden="true">↗</span>
              </button>
            ))}
          </div>
        </div>

        <section className="assistant-sheet" aria-label="Ask the Learning Assistant">
          <form onSubmit={(event) => { event.preventDefault(); ask(question); }}>
            <label htmlFor="assistant-question">What are you working on?</label>
            <textarea
              id="assistant-question"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="How do I sign A?"
              maxLength={500}
              rows={3}
              required
            />
            <button className="landing-cta" type="submit" disabled={pending || !question.trim()}>
              Ask assistant <span aria-hidden="true">↗</span>
            </button>
          </form>

          {pending && <p className="assistant-status" role="status">Looking through the lesson notes…</p>}
          {error && <p className="notice error" role="alert">{error}</p>}
          {submitted && (
            <div className="assistant-response">
              <div aria-live="polite">
                <h2>{submitted.mode === "guide" ? "From the lesson notes" : "Your answer"}</h2>
                <p className="assistant-answer">{submitted.answer}</p>
              </div>
              {submitted.practice_letters.length > 0 && (
                <div className="assistant-practice-links">
                  {submitted.practice_letters.map((letter) => (
                    <a key={letter} href="#exercice" onClick={() => onPractice(letter)}>
                      <Handshape letter={letter} />
                      <span>Practice {letter} <span aria-hidden="true">↗</span></span>
                    </a>
                  ))}
                </div>
              )}
              {submitted.sources.length > 0 && (
                <div className="assistant-sources">
                  <h3>Sources</h3>
                  <ul>
                    {submitted.sources.map(({ id, title, url }) => (
                      <li key={id}><a href={url}>{title} <span aria-hidden="true">↗</span></a></li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
