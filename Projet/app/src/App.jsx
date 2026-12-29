import React, { useEffect, useRef, useState } from "react";
import AuthPage from "./AuthPage.jsx";
import Home from "./Home.jsx";
import LearningAssistant from "./LearningAssistant.jsx";
import LetterGuide, { handshapeTip } from "./LetterGuide.jsx";
import PracticeNotes from "./PracticeNotes.jsx";
import PhotoInput from "./PhotoInput.jsx";
import Progress from "./Progress.jsx";
import SpellMessage from "./SpellMessage.jsx";
import { accountRequest } from "./account.js";
import {
  accountChangedKey, difficultLetters, isProgressChange, lockProgress,
  practiceSummary, readProgress, recordAttempt, startRound, transferGuestProgress, writeProgress,
} from "./practiceProgress.js";
import handshapes from "../../corpus/asl-lessons.json";

const LETTERS = Object.keys(handshapes).join("");

function guideLetterFromHash(hash) {
  const match = /^#alphabet\/([A-Z])$/.exec(hash);
  return match && LETTERS.includes(match[1]) ? match[1] : null;
}

function currentMode(hash) {
  if (hash === "#login" || hash === "#signup") return hash.slice(1);
  if (hash === "#exercice" || hash === "#alphabet" || guideLetterFromHash(hash)) return "learning";
  if (hash === "#progression") return "progress";
  if (hash === "#spell" || hash === "#reconnaissance") return "spell";
  return "home";
}

export default function App() {
  const [hash, setHash] = useState(() => window.location.hash);
  const [account, setAccount] = useState(undefined);
  const [loggingOut, setLoggingOut] = useState(false);
  const [accountError, setAccountError] = useState("");
  const sessionRequest = useRef(null);
  const mode = currentMode(hash);
  const authPage = mode === "login" || mode === "signup";

  useEffect(() => {
    function followHash() { setHash(window.location.hash); }
    window.addEventListener("hashchange", followHash);
    return () => window.removeEventListener("hashchange", followHash);
  }, []);

  useEffect(() => {
    async function loadSession() {
      sessionRequest.current?.abort();
      const controller = new AbortController();
      sessionRequest.current = controller;
      try {
        const user = await accountRequest("session", { signal: controller.signal });
        if (!controller.signal.aborted) setAccount(user);
      } catch {
        if (!controller.signal.aborted) setAccount((current) => current ?? null);
      }
    }
    function followAccount(event) {
      if (event.key === accountChangedKey) loadSession();
    }
    loadSession();
    window.addEventListener("storage", followAccount);
    return () => {
      sessionRequest.current?.abort();
      window.removeEventListener("storage", followAccount);
    };
  }, []);

  useEffect(() => {
    if (!authPage) return;
    window.scrollTo(0, 0);
    if (account) window.location.hash = "#progression";
  }, [account, authPage, mode]);

  function updateAccount(user) {
    sessionRequest.current?.abort();
    setAccount(user);
    setAccountError("");
    try {
      window.localStorage.setItem(accountChangedKey, String(Date.now()));
    } catch {
      // The current tab can sign in even when browser storage is disabled.
    }
  }

  async function signIn(action, details) {
    const user = await accountRequest(action, { body: details });
    if (action === "signup") await transferGuestProgress(user.id, LETTERS);
    updateAccount(user);
    window.location.hash = "#progression";
  }

  async function logOut() {
    setLoggingOut(true);
    setAccountError("");
    try {
      await accountRequest("logout");
      updateAccount(null);
    } catch (error) {
      setAccountError(error.message);
    } finally {
      setLoggingOut(false);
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
          <div className="site-account">
            {account ? (
              <>
                <span className="account-name" title={account.name}>{account.name}</span>
                <button type="button" className="site-account-action" onClick={logOut} disabled={loggingOut}>
                  {loggingOut ? "Logging out…" : "Log out"}
                </button>
              </>
            ) : account === null && (
              <>
                <a className="site-account-link" href="#login" aria-current={mode === "login" ? "page" : undefined}>Log in</a>
                <a className="site-account-action" href="#signup" aria-current={mode === "signup" ? "page" : undefined}>Sign up</a>
              </>
            )}
          </div>
        </div>
      </header>
      {accountError && <p className="shell account-error notice error" role="alert">{accountError}</p>}
      {account === undefined ? (
        <main className="shell account-loading" role="status">Opening Sign Letter…</main>
      ) : authPage ? (
        !account && <AuthPage key={mode} mode={mode} onSubmit={signIn} />
      ) : (
        <LearningArea
          key={account?.id ?? "guest"} owner={account?.id ?? "guest"}
          hash={hash} mode={mode} onReplaceHash={setHash}
        />
      )}
    </>
  );
}

function LearningArea({ owner, hash, mode, onReplaceHash }) {
  const [exercise, setExercise] = useState(() => readProgress(owner, LETTERS));
  const saved = useRef(exercise);
  const [photo, setPhoto] = useState(null);
  const [pending, setPending] = useState(false);
  const [result, setResult] = useState(null);
  const [assistantPrompt, setAssistantPrompt] = useState(null);
  const currentRequest = useRef(null);
  const guideLetter = guideLetterFromHash(hash);
  const summary = practiceSummary(exercise, LETTERS);
  const difficult = difficultLetters(exercise, LETTERS);

  useEffect(() => () => {
    currentRequest.current?.abort();
    currentRequest.current = null;
  }, []);

  useEffect(() => { changePhoto(null); }, [mode]);

  useEffect(() => {
    function followProgress(event) {
      if (!isProgressChange(event, owner)) return;
      const cleared = event.newValue === null;
      const latest = readProgress(owner, LETTERS, cleared ? undefined : saved.current);
      if (cleared || latest.round !== saved.current.round || latest.solved !== saved.current.solved) changePhoto(null);
      saved.current = latest;
      setExercise(latest);
    }
    window.addEventListener("storage", followProgress);
    return () => window.removeEventListener("storage", followProgress);
  }, [owner]);

  useEffect(() => {
    if (hash === "#reconnaissance") {
      window.history.replaceState(window.history.state, "", "#spell");
      onReplaceHash("#spell");
    }
    if (hash === "#assistant" || hash.startsWith("#assistant?")) {
      const question = new URLSearchParams(hash.slice("#assistant?".length)).get("question")?.slice(0, 500);
      window.history.replaceState(window.history.state, "", "#");
      onReplaceHash("");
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
  }, [hash, guideLetter, onReplaceHash]);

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

  function updateProgress(update) {
    function commit() {
      const current = readProgress(owner, LETTERS, saved.current);
      const next = update(current);
      if (next !== current) writeProgress(owner, next);
      saved.current = next;
      setExercise(next);
    }
    return lockProgress(owner, commit);
  }

  function startExercise(letter) {
    changePhoto(null);
    updateProgress((current) => startRound(current, LETTERS, letter));
  }

  function startReview() {
    changePhoto(null);
    updateProgress((current) => {
      const review = difficultLetters(current, LETTERS).slice(0, 5);
      return review.length ? startRound(current, LETTERS, review[0], review) : current;
    });
  }

  function nextExercise() {
    if (!exercise.review.length) return startExercise();
    changePhoto(null);
    updateProgress((current) => {
      const remaining = current.review.slice(1);
      if (remaining.length) return startRound(current, LETTERS, remaining[0], remaining);
      return { ...current, review: [] };
    });
    if (exercise.review.length === 1) window.location.hash = "#progression";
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
      let counted = false;
      await updateProgress((current) => {
        if (currentRequest.current !== controller) return current;
        const next = recordAttempt(current, exercise.round, letter);
        counted = next !== current;
        return next;
      });
      if (!counted || currentRequest.current !== controller) return;
      if (letter === exercise.letter) {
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
      {mode === "home" ? <Home onAskAssistant={openAssistant} /> : mode === "progress" ? (
        <Progress
          letters={LETTERS} exercise={exercise} summary={summary} difficult={difficult}
          onChooseLetter={startExercise} onReview={startReview}
        />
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
                {exercise.review.length > 0 && (
                  <p className="review-active">Targeted review · {exercise.review.length} {exercise.review.length === 1 ? "letter" : "letters"} left</p>
                )}
                <div className="exercise-summary">
                  <span className="letter-tile" aria-label={`Letter ${exercise.letter}`}>{exercise.letter}</span>
                  <div><span className="score-label">Practice points</span><strong className="score">{summary.points}</strong></div>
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
                <button className="button button-secondary" type="button" onClick={nextExercise}>
                  {exercise.review.length === 1 ? "Finish review" : exercise.review.length ? "Next review letter" : "Next letter"}{" "}
                  <span aria-hidden="true">→</span>
                </button>
              </div>
            </section>
          </div>
          <PracticeNotes letter={exercise.letter} score={summary.points} />
        </section>
      </main>}
      <LearningAssistant prompt={assistantPrompt} onPractice={startExercise} />
    </>
  );
}
