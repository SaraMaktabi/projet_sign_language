import React, { useEffect, useRef, useState } from "react";
import Home from "./Home.jsx";
import LearningAssistant from "./LearningAssistant.jsx";
import LetterGuide, { handshapeTip } from "./LetterGuide.jsx";
import PracticeNotes from "./PracticeNotes.jsx";
import PhotoInput from "./PhotoInput.jsx";
import Progress from "./Progress.jsx";
import SpellMessage from "./SpellMessage.jsx";
import handshapes from "../../corpus/asl-lessons.json";

const LETTERS = Object.keys(handshapes).join("");

function chooseLetter(previous) {
  const available = LETTERS.replace(previous, "");
  return available[Math.floor(Math.random() * available.length)];
}

function guideLetterFromHash(hash) {
  const match = /^#alphabet\/([A-Z])$/.exec(hash);
  return match && LETTERS.includes(match[1]) ? match[1] : null;
}

function currentMode(hash) {
  if (hash === "#exercice" || hash === "#alphabet" || guideLetterFromHash(hash)) return "learning";
  if (hash === "#progression") return "progress";
  if (hash === "#spell" || hash === "#reconnaissance") return "spell";
  return "home";
}

export default function App() {
  const [hash, setHash] = useState(() => window.location.hash);
  const mode = currentMode(hash);
  const [exercise, setExercise] = useState(() => ({
    letter: chooseLetter(""), round: 1, score: 0, solved: false, completed: [],
  }));
  const [photo, setPhoto] = useState(null);
  const [pending, setPending] = useState(false);
  const [result, setResult] = useState(null);
  const [assistantPrompt, setAssistantPrompt] = useState(null);
  const currentRequest = useRef(null);
  const guideLetter = guideLetterFromHash(hash);

  useEffect(() => () => currentRequest.current?.abort(), []);

  useEffect(() => {
    function followHash() {
      const nextHash = window.location.hash;
      if (currentMode(nextHash) !== mode) changePhoto(null);
      setHash(nextHash);
    }
    window.addEventListener("hashchange", followHash);
    return () => window.removeEventListener("hashchange", followHash);
  }, [mode]);

  useEffect(() => {
    if (hash === "#reconnaissance") window.history.replaceState(window.history.state, "", "#spell");
    if (hash === "#assistant" || hash.startsWith("#assistant?")) {
      const question = new URLSearchParams(hash.slice("#assistant?".length)).get("question")?.slice(0, 500);
      window.history.replaceState(window.history.state, "", "#");
      setHash("");
      openAssistant(question);
      return;
    }
    const sectionHash = guideLetter ? "#alphabet" : hash;
    const anchor = ["#exercice", "#alphabet", "#parcours"].includes(sectionHash)
      ? document.getElementById(sectionHash.slice(1))
      : null;
    if (anchor) {
      anchor.scrollIntoView();
      if (hash === "#exercice") document.getElementById("practice-title")?.focus({ preventScroll: true });
    }
    else window.scrollTo(0, 0);
  }, [hash, guideLetter]);

  function openAssistant(question = "") {
    setAssistantPrompt({ question });
  }

  function changePhoto(nextPhoto) {
    currentRequest.current?.abort();
    currentRequest.current = null;
    setPhoto(nextPhoto);
    setPending(false);
    setResult(null);
  }

  function startExercise(letter) {
    changePhoto(null);
    setExercise((current) => ({
      ...current,
      letter: letter ?? chooseLetter(current.letter),
      round: current.round + 1,
      solved: false,
    }));
  }

  async function predict() {
    if (!photo || currentRequest.current || exercise.solved) return;
    const upload = new FormData();
    upload.append("file", photo);
    const controller = new AbortController();
    const timeout = window.setTimeout(() => controller.abort(), 20_000);
    currentRequest.current = controller;
    setPending(true);
    setResult(null);

    try {
      const response = await fetch("/predict/landmarks", {
        method: "POST",
        body: upload,
        signal: controller.signal,
      });
      const body = await response.json();
      if (currentRequest.current !== controller) return;
      if (!response.ok) {
        setResult({
          kind: "warning",
          message: {
            400: "Couldn’t read that image. Try a JPEG or PNG.",
            422: "No hand detected. Keep your whole hand in frame and try again.",
            503: "The recognition model is unavailable.",
          }[response.status] ?? "Couldn’t analyze that photo. Try again.",
          question: response.status === 422 ? "Why can't the camera detect my hand?" : null,
        });
        return;
      }

      const letter = body.letter;
      if (typeof letter !== "string" || letter.length !== 1 || !LETTERS.includes(letter)) {
        throw new Error("Invalid response");
      }
      if (letter === exercise.letter) {
        setExercise((current) => ({
          ...current,
          solved: true,
          score: current.score + 1,
          completed: current.completed.includes(letter) ? current.completed : [...current.completed, letter],
        }));
        setResult({ kind: "success", message: "Nice work! You earned 1 point." });
      } else {
        setResult({
          kind: "warning",
          message: `The model recognized ${letter}. Try signing ${exercise.letter} again.`,
          tip: handshapeTip(exercise.letter),
          question: `How do I tell ${exercise.letter} and ${letter} apart?`,
        });
      }
    } catch {
      if (currentRequest.current === controller) {
        setResult({
          kind: "error",
          message: controller.signal.aborted
            ? "The request timed out. Try again."
            : "Can’t reach the recognition service. Make sure FastAPI is running.",
        });
      }
    } finally {
      window.clearTimeout(timeout);
      if (currentRequest.current === controller) {
        currentRequest.current = null;
        setPending(false);
      }
    }
  }

  return (
    <>
      <header className="site-header">
        <div className="shell header-content">
          <a className="wordmark" href="#"><span className="brand-mark" aria-hidden="true">S</span>Sign Letter</a>
          <nav className="site-nav" aria-label="Main navigation">
            <a href="#" aria-current={mode === "home" ? "page" : undefined}>Home</a>
            <a href="#progression" aria-current={mode === "progress" ? "page" : undefined}>Progress</a>
            <a href="#alphabet" aria-current={mode === "learning" ? "page" : undefined}>Learn &amp; Practice</a>
            <a href="#spell" aria-current={mode === "spell" ? "page" : undefined}>Spell</a>
          </nav>
        </div>
      </header>

      {mode === "home" ? <Home onAskAssistant={openAssistant} /> : mode === "progress" ? (
        <Progress letters={LETTERS} exercise={exercise} onChooseLetter={startExercise} />
      ) : mode === "spell" ? (
        <SpellMessage letters={LETTERS} />
      ) : <main className="learning-page">
        <LetterGuide
          letters={LETTERS}
          practiceLetter={exercise.letter}
          guideLetter={guideLetter}
          onChooseLetter={startExercise}
        />
        <section id="exercice" className="practice-page" aria-labelledby="practice-title">
          <div className="intro practice-intro">
            <h2 id="practice-title" tabIndex={-1}>From handshape to hands-on.</h2>
            <p>Make the target sign and check it with a photo.</p>
          </div>

          <div id="practice-studio" className="workspace">
            <PhotoInput key={exercise.round} photo={photo} onPhoto={changePhoto} targetLetter={exercise.letter} />
            <section className="panel result-panel" aria-labelledby="result-title">
              <div className="panel-heading" aria-live="polite">
                <h2 id="result-title">Letter to sign</h2>
                <div className="exercise-summary">
                  <span className="letter-tile" aria-label={`Letter ${exercise.letter}`}>{exercise.letter}</span>
                  <div><span className="score-label">Session score</span><strong className="score">{exercise.score}</strong></div>
                </div>
                <a className="practice-notes-link" href="#alphabet">Browse all handshapes ↗</a>
              </div>

              <div className="result-body" aria-live="polite" aria-busy={pending}>
                {pending ? (
                  <p className="muted">Analyzing your photo…</p>
                ) : result ? (
                  <div className={`notice ${result.kind}`}>
                    <p>{result.message}</p>
                    {result.tip && <p className="practice-result-tip">{result.tip}</p>}
                    {result.question && (
                      <button className="practice-notes-link assistant-inline-link" type="button"
                        onClick={() => openAssistant(result.question)}>
                        Ask the assistant <span aria-hidden="true">↗</span>
                      </button>
                    )}
                  </div>
                ) : (
                  <p className="muted">{photo ? "Your photo is ready." : "Add a photo of your hand to get started."}</p>
                )}
              </div>

              <div className="action-stack">
                <button className="button button-primary" type="button" onClick={predict}
                  disabled={!photo || pending || exercise.solved}>
                  Check my sign
                </button>
                <button className="button button-secondary" type="button" onClick={() => startExercise()}>
                  Next letter <span aria-hidden="true">→</span>
                </button>
              </div>
            </section>
          </div>
          <PracticeNotes letter={exercise.letter} score={exercise.score} />
        </section>
      </main>}
      <LearningAssistant prompt={assistantPrompt} onPractice={startExercise} />
    </>
  );
}
