import React, { useEffect, useRef, useState } from "react";
import PhotoInput from "./PhotoInput.jsx";

const LETTERS = "ABCDEFGHIKLMNOPQRSTUVWXY";

function chooseLetter(previous) {
  const available = LETTERS.replace(previous, "");
  return available[Math.floor(Math.random() * available.length)];
}

export default function App() {
  const [mode, setMode] = useState("recognition");
  const [exercise, setExercise] = useState(() => ({
    letter: chooseLetter(""), round: 1, score: 0, solved: false,
  }));
  const [photo, setPhoto] = useState(null);
  const [pending, setPending] = useState(false);
  const [result, setResult] = useState(null);
  const currentRequest = useRef(null);
  const isExercise = mode === "exercise";

  useEffect(() => () => currentRequest.current?.abort(), []);

  function changePhoto(nextPhoto) {
    currentRequest.current?.abort();
    currentRequest.current = null;
    setPhoto(nextPhoto);
    setPending(false);
    setResult(null);
  }

  function changeMode(nextMode) {
    if (nextMode === mode) return;
    changePhoto(null);
    setMode(nextMode);
  }

  function nextLetter() {
    changePhoto(null);
    setExercise((current) => ({
      ...current,
      letter: chooseLetter(current.letter),
      round: current.round + 1,
      solved: false,
    }));
  }

  async function predict() {
    if (!photo || currentRequest.current || (isExercise && exercise.solved)) return;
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
          message: typeof body.detail === "string" ? body.detail : "Impossible d’analyser cette photo.",
        });
        return;
      }

      const letter = body.letter;
      if (typeof letter !== "string" || letter.length !== 1 || !LETTERS.includes(letter)) {
        throw new Error("Réponse invalide");
      }
      if (!isExercise) {
        setResult({ kind: "success", letter, message: "Lettre proposée" });
      } else if (letter === exercise.letter) {
        setExercise((current) => ({ ...current, solved: true, score: current.score + 1 }));
        setResult({ kind: "success", message: "Bravo, tu gagnes 1 point !" });
      } else {
        setResult({ kind: "warning", message: `Le modèle a proposé ${letter}. Réessaie la lettre ${exercise.letter}.` });
      }
    } catch {
      if (currentRequest.current === controller) {
        setResult({
          kind: "error",
          message: controller.signal.aborted
            ? "L’analyse prend trop de temps. Réessaie."
            : "L’API de reconnaissance ne répond pas. Vérifie qu’elle est lancée.",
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
          <div className="wordmark"><span className="brand-mark" aria-hidden="true">S</span>Sign Letter</div>
          <div className="segments mode-switch" role="group" aria-label="Mode de l’application">
            <button type="button" aria-pressed={!isExercise} onClick={() => changeMode("recognition")}>
              Reconnaissance
            </button>
            <button type="button" aria-pressed={isExercise} onClick={() => changeMode("exercise")}>
              Exercice
            </button>
          </div>
        </div>
      </header>

      <main className="shell">
        <div className="intro">
          <h1>{isExercise ? "Entraîne-toi à signer" : "Reconnais une lettre"}</h1>
          <p>{isExercise
            ? "Fais le geste demandé et vérifie ta réponse avec une photo."
            : "Prends ou importe une photo pour reconnaître l’une des 24 lettres statiques de l’ASL."}</p>
        </div>

        <div className="workspace">
          <PhotoInput key={isExercise ? `exercise-${exercise.round}` : "recognition"} photo={photo} onPhoto={changePhoto} />
          <section className="panel result-panel" aria-labelledby="result-title">
            <div className="panel-heading" aria-live="polite">
              {isExercise ? (
                <>
                  <h2 id="result-title">Lettre à signer</h2>
                  <div className="exercise-summary">
                    <span className="letter-tile" aria-label={`Lettre ${exercise.letter}`}>{exercise.letter}</span>
                    <div><span className="score-label">Score de session</span><strong className="score">{exercise.score}</strong></div>
                  </div>
                </>
              ) : <h2 id="result-title">Résultat</h2>}
            </div>

            <div className="result-body" aria-live="polite" aria-busy={pending}>
              {pending ? (
                <p className="muted">Analyse de la photo…</p>
              ) : result ? (
                result.letter ? (
                  <div className="prediction">
                    <span>{result.message}</span>
                    <strong>{result.letter}</strong>
                  </div>
                ) : <p className={`notice ${result.kind}`}>{result.message}</p>
              ) : (
                <p className="muted">{photo ? "La photo est prête." : "Ajoute une photo de ta main pour commencer."}</p>
              )}
            </div>

            <div className="action-stack">
              <button
                className="button button-primary"
                type="button"
                onClick={predict}
                disabled={!photo || pending || (isExercise && exercise.solved)}
              >
                {isExercise ? "Vérifier mon geste" : "Reconnaître la lettre"}
              </button>
              {isExercise && (
                <button className="button button-secondary" type="button" onClick={nextLetter}>
                  Lettre suivante <span aria-hidden="true">→</span>
                </button>
              )}
            </div>
          </section>
        </div>
      </main>
    </>
  );
}
