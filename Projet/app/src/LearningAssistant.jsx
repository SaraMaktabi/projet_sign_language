import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import { Handshape } from "./LetterGuide.jsx";
import "./learning-assistant.css";

const suggestions = [
  { label: "Compare R and U", question: "What is the difference between R and U?" },
  { label: "Help with my camera", question: "Why can't the camera detect my hand?" },
  { label: "Spell a word", question: "How do I add the same letter twice in Spell?" },
];

const launcherSize = 64;
const inset = 12;
const defaultPosition = { x: 1, y: 1 };
const positionKey = "sign-letter-assistant-position";
const movements = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };

function clamp(value, minimum, maximum) {
  return Math.min(Math.max(value, minimum), maximum);
}

function readPosition() {
  try {
    const stored = JSON.parse(window.localStorage.getItem(positionKey));
    if (Number.isFinite(stored?.x) && Number.isFinite(stored?.y)) {
      return { x: clamp(stored.x, 0, 1), y: clamp(stored.y, 0, 1) };
    }
  } catch {
    // Position remains movable for this session when storage is unavailable.
  }
  return defaultPosition;
}

function savePosition(position) {
  try {
    window.localStorage.setItem(positionKey, JSON.stringify(position));
  } catch {
    // Keep the position in memory if the browser restricts storage.
  }
}

function viewportBounds() {
  const viewport = window.visualViewport;
  const clientWidth = document.documentElement.clientWidth || window.innerWidth;
  const width = Math.min(viewport?.width || clientWidth, clientWidth);
  const height = viewport?.height || window.innerHeight;
  const left = (viewport?.offsetLeft ?? 0) + inset;
  const top = (viewport?.offsetTop ?? 0) + inset;
  return { left, top, right: left + width - 2 * inset, bottom: top + height - 2 * inset };
}

function dialogPlacement(bounds, launcher) {
  const gap = 12;
  const width = Math.min(420, bounds.right - bounds.left);
  const maxHeight = Math.min(600, bounds.bottom - bounds.top);
  const above = launcher.top - bounds.top - gap;
  const below = bounds.bottom - launcher.top - launcherSize - gap;
  const alignedLeft = clamp(launcher.left + launcherSize - width, bounds.left, bounds.right - width);

  if (Math.max(above, below) >= Math.min(355, maxHeight)) {
    const height = Math.min(maxHeight, Math.max(above, below));
    const top = above >= below ? launcher.top - gap - height : launcher.top + launcherSize + gap;
    return { left: alignedLeft, top, width, height };
  }

  if (launcher.left - bounds.left >= width + gap || bounds.right - launcher.left - launcherSize >= width + gap) {
    return {
      left: launcher.left - bounds.left >= width + gap
        ? launcher.left - width - gap : launcher.left + launcherSize + gap,
      top: clamp(launcher.top + launcherSize - maxHeight, bounds.top, bounds.bottom - maxHeight),
      width,
      height: maxHeight,
    };
  }

  return { left: alignedLeft, top: bounds.bottom - maxHeight, width, height: maxHeight };
}

function AssistantFace() {
  return (
    <span className="assistant-mascot" aria-hidden="true">
      <span className="assistant-face"><span className="assistant-eyes" /></span>
      <span className="assistant-sparkle" />
    </span>
  );
}

export default function LearningAssistant({ prompt, onPractice }) {
  const [position, setPosition] = useState(readPosition);
  const [bounds, setBounds] = useState(viewportBounds);
  const [open, setOpen] = useState(false);
  const [moving, setMoving] = useState(false);
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState([]);
  const launcher = useRef(null);
  const dialog = useRef(null);
  const heading = useRef(null);
  const transcript = useRef(null);
  const lastTurn = useRef(null);
  const previousFocus = useRef(null);
  const drag = useRef(null);
  const avoidClick = useRef(false);
  const request = useRef(null);
  const nextId = useRef(0);
  const pending = turns.some((turn) => turn.pending);

  const travelX = Math.max(0, bounds.right - bounds.left - launcherSize);
  const travelY = Math.max(0, bounds.bottom - bounds.top - launcherSize);
  const anchor = { left: bounds.left + position.x * travelX, top: bounds.top + position.y * travelY };

  useEffect(() => {
    const viewport = window.visualViewport;
    const update = () => setBounds(viewportBounds());
    window.addEventListener("resize", update);
    viewport?.addEventListener("resize", update);
    viewport?.addEventListener("scroll", update);
    update();
    return () => {
      window.removeEventListener("resize", update);
      viewport?.removeEventListener("resize", update);
      viewport?.removeEventListener("scroll", update);
    };
  }, []);

  useEffect(() => () => {
    const controller = request.current;
    request.current = null;
    controller?.abort();
  }, []);

  useEffect(() => {
    if (!prompt) return;
    if (!dialog.current?.contains(document.activeElement)) previousFocus.current = document.activeElement;
    if (prompt.question) setQuestion(prompt.question);
    setOpen(true);
  }, [prompt]);

  useEffect(() => {
    if (open) heading.current?.focus({ preventScroll: true });
  }, [open, prompt]);

  useLayoutEffect(() => {
    const log = transcript.current;
    const latest = lastTurn.current;
    if (open && log && latest) {
      log.scrollTop += latest.getBoundingClientRect().top - log.getBoundingClientRect().top - 16;
    }
  }, [open, turns]);

  function close() {
    setOpen(false);
    const target = previousFocus.current;
    const restore = target?.isConnected && target !== document.body ? target : launcher.current;
    restore?.focus({ preventScroll: true });
  }

  function toggle(event) {
    if (avoidClick.current && event.detail > 0) {
      avoidClick.current = false;
      return;
    }
    if (open) close();
    else {
      previousFocus.current = event.currentTarget;
      setOpen(true);
    }
  }

  function movePosition(start, dx, dy) {
    return {
      x: clamp(start.x + dx / (travelX || 1), 0, 1),
      y: clamp(start.y + dy / (travelY || 1), 0, 1),
    };
  }

  function beginDrag(event) {
    if (!event.isPrimary || event.button !== 0) return;
    avoidClick.current = false;
    drag.current = { id: event.pointerId, x: event.clientX, y: event.clientY, start: position };
    event.currentTarget.setPointerCapture(event.pointerId);
  }

  function dragLauncher(event) {
    const active = drag.current;
    if (active?.id !== event.pointerId) return;
    const dx = event.clientX - active.x;
    const dy = event.clientY - active.y;
    if (!active.position && Math.hypot(dx, dy) < 7) return;
    active.position = movePosition(active.start, dx, dy);
    setMoving(true);
    setPosition(active.position);
  }

  function finishDrag(event) {
    const active = drag.current;
    if (active?.id !== event.pointerId) return;
    drag.current = null;
    if (active.position) {
      avoidClick.current = true;
      savePosition(active.position);
      setMoving(false);
    }
  }

  function launcherKey(event) {
    if (event.key === "Escape" && open) {
      close();
      return;
    }
    const direction = movements[event.key];
    if (!direction && event.key !== "Home") return;
    event.preventDefault();
    const next = direction ? movePosition(position, direction[0] * 24, direction[1] * 24) : defaultPosition;
    setPosition(next);
    savePosition(next);
  }

  async function ask(value, retryId) {
    const text = value.trim();
    if (!text || request.current) return;
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 45_000);
    request.current = controller;
    const id = retryId ?? ++nextId.current;
    const waiting = { id, question: text, pending: true };
    setTurns((current) => retryId ? current.map((turn) => turn.id === id ? waiting : turn) : [...current, waiting]);
    setQuestion((current) => current.trim() === text ? "" : current);

    let outcome;
    try {
      const response = await fetch("/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: text }),
        signal: controller.signal,
      });
      if (!response.ok) throw new Error("Couldn't get an answer");
      outcome = { reply: await response.json() };
    } catch {
      outcome = { error: controller.signal.aborted
        ? "That took too long. Try sending your question again."
        : "The assistant couldn’t load an answer. Try again in a moment." };
    } finally {
      window.clearTimeout(timeout);
      if (request.current === controller) {
        request.current = null;
        setTurns((current) => current.map((turn) => turn.id === id ? { id, question: text, ...outcome } : turn));
      }
    }
  }

  return (
    <div className="assistant-widget">
      <button
        ref={launcher}
        className={`assistant-launcher${moving ? " is-moving" : ""}`}
        type="button"
        aria-label={open ? "Close Learning Assistant" : "Open Learning Assistant"}
        aria-describedby="assistant-move-hint"
        aria-expanded={open}
        aria-controls={open ? "assistant-dialog" : undefined}
        title="Drag to move. Click to chat."
        style={{ ...anchor, width: launcherSize, height: launcherSize }}
        onPointerDown={beginDrag}
        onPointerMove={dragLauncher}
        onPointerUp={finishDrag}
        onPointerCancel={finishDrag}
        onLostPointerCapture={finishDrag}
        onKeyDown={launcherKey}
        onClick={toggle}
      >
        <AssistantFace />
      </button>
      <span id="assistant-move-hint" className="assistant-visually-hidden">
        Drag to move, or use the arrow keys. Press Home to move it back to the corner.
      </span>

      {open && (
        <section
          id="assistant-dialog"
          ref={dialog}
          className="assistant-dialog"
          role="dialog"
          aria-labelledby="assistant-title"
          style={dialogPlacement(bounds, anchor)}
          onKeyDown={(event) => {
            if (event.key === "Escape") {
              event.stopPropagation();
              close();
            }
          }}
        >
          <header className="assistant-chat-header">
            <AssistantFace />
            <h2 id="assistant-title" ref={heading} tabIndex={-1}>Learning Assistant</h2>
            <button className="assistant-close" type="button" aria-label="Close chat" onClick={close}>×</button>
          </header>

          <div className="assistant-log" ref={transcript} role="log" aria-label="Conversation">
            {turns.length === 0 && (
              <div className="assistant-welcome">
                <p>Stuck on a sign? Ask about a handshape, a camera attempt, or spelling a word.</p>
                <div className="assistant-suggestions" role="group" aria-label="Suggested questions">
                  {suggestions.map(({ label, question: example }) => (
                    <button key={label} type="button" onClick={() => ask(example)}>{label} <span aria-hidden="true">↗</span></button>
                  ))}
                </div>
              </div>
            )}
            {turns.map((turn, index) => (
              <article className="assistant-turn" key={turn.id} ref={index === turns.length - 1 ? lastTurn : undefined}>
                <p className="assistant-question"><span className="assistant-visually-hidden">You: </span>{turn.question}</p>
                {turn.pending && <p className="assistant-status" role="status">Looking through the lesson notes…</p>}
                {turn.error && (
                  <div className="assistant-error">
                    <p>{turn.error}</p>
                    {index === turns.length - 1 && <button type="button" disabled={pending}
                      onClick={() => ask(turn.question, turn.id)}>Retry</button>}
                  </div>
                )}
                {turn.reply && (
                  <div className="assistant-response">
                    <p className="assistant-answer"><span className="assistant-visually-hidden">Assistant: </span>{turn.reply.answer}</p>
                    {turn.reply.practice_letters.length > 0 && (
                      <div className="assistant-practice-links">
                        {turn.reply.practice_letters.map((letter) => (
                          <a key={letter} href="#exercice" onClick={() => { onPractice(letter); setOpen(false); }}>
                            <Handshape letter={letter} />
                            <span>Practice {letter} <span aria-hidden="true">↗</span></span>
                          </a>
                        ))}
                      </div>
                    )}
                    {turn.reply.sources.length > 0 && (
                      <div className="assistant-sources">
                        <h3>Sources</h3>
                        <ul>
                          {turn.reply.sources.map(({ id, title, url }) => (
                            <li key={id}>
                              {url.startsWith("#")
                                ? <a href={url} onClick={() => setOpen(false)}>{title} <span aria-hidden="true">↗</span></a>
                                : <a href={url} target="_blank" rel="noreferrer">{title} <span aria-hidden="true">↗</span></a>}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}
              </article>
            ))}
          </div>

          <form className="assistant-composer" onSubmit={(event) => { event.preventDefault(); ask(question); }}>
            <label className="assistant-visually-hidden" htmlFor="assistant-question">Ask the Learning Assistant</label>
            <textarea
              id="assistant-question"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                  event.preventDefault();
                  ask(question);
                }
              }}
              placeholder="Ask a question…"
              maxLength={500}
              rows={2}
              required
            />
            <button className="assistant-send" type="submit" disabled={pending || !question.trim()}>Send <span aria-hidden="true">↑</span></button>
          </form>
        </section>
      )}
    </div>
  );
}
