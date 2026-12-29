import React, { useCallback, useEffect, useRef, useState } from "react";
import PhotoInput from "./PhotoInput.jsx";
import "./spelling.css";

async function readLetter(image, signal) {
  const body = new FormData();
  body.append("file", image, image.name || "frame.jpg");
  const response = await fetch("/predict/landmarks", {
    method: "POST",
    body,
    signal: AbortSignal.any([signal, AbortSignal.timeout(12_000)]),
  });
  if (response.status === 422) return null;
  if (!response.ok) throw new Error("Couldn’t recognize this photo.");
  return (await response.json()).letter;
}

function newGate() {
  return { letter: "", matches: 0, empty: 0, locked: false };
}

export default function SpellMessage({ letters }) {
  const [mode, setMode] = useState("photo");
  const [photo, setPhoto] = useState(null);
  const [message, setMessage] = useState("");
  const [candidate, setCandidate] = useState(null);
  const [pending, setPending] = useState(false);
  const [status, setStatus] = useState("");
  const manualRequest = useRef(null);
  const gate = useRef(newGate());
  const live = mode === "live";

  useEffect(() => () => manualRequest.current?.abort(), []);

  function changePhoto(nextPhoto) {
    manualRequest.current?.abort();
    manualRequest.current = null;
    setPhoto(nextPhoto);
    setCandidate(null);
    setPending(false);
    setStatus("");
  }

  function changeMode(nextMode) {
    if (nextMode === mode) return;
    changePhoto(null);
    gate.current = newGate();
    setMode(nextMode);
  }

  async function checkPhoto() {
    if (!photo || manualRequest.current) return;
    const controller = new AbortController();
    manualRequest.current = controller;
    setPending(true);
    setCandidate(null);
    setStatus("");
    try {
      const letter = await readLetter(photo, controller.signal);
      if (controller.signal.aborted) return;
      if (typeof letter === "string" && letter.length === 1 && letters.includes(letter)) setCandidate(letter);
      else setStatus("No hand detected. Frame your whole hand and try again.");
    } catch {
      if (!controller.signal.aborted) setStatus("Couldn’t check this photo. Try again.");
    } finally {
      if (manualRequest.current === controller) {
        manualRequest.current = null;
        setPending(false);
      }
    }
  }

  const scanFrame = useCallback(async (image, signal) => {
    let letter;
    try {
      letter = await readLetter(image, signal);
    } catch {
      if (!signal.aborted) setStatus("Recognition is unavailable. Check the API and try again.");
      return;
    }
    if (signal.aborted) return;
    const current = gate.current;
    if (!letter) {
      current.letter = "";
      current.matches = 0;
      current.empty += 1;
      if (current.empty >= 2) current.locked = false;
      setStatus(current.locked ? "Keep your hand lowered for a moment." : "Ready for the next letter.");
      return;
    }
    if (typeof letter !== "string" || letter.length !== 1 || !letters.includes(letter)) return;
    current.empty = 0;
    if (current.locked) {
      setStatus("Lower your hand before signing the next letter.");
      return;
    }
    current.matches = current.letter === letter ? current.matches + 1 : 1;
    current.letter = letter;
    if (current.matches === 3) {
      current.locked = true;
      setMessage((text) => text + letter);
      setStatus(`Added ${letter}. Lower your hand to continue.`);
    } else {
      setStatus(`Hold ${letter} steady…`);
    }
  }, [letters]);

  function addCandidate() {
    if (!candidate) return;
    setMessage((text) => text + candidate);
    changePhoto(null);
    setStatus(`Added ${candidate}. Take another photo.`);
  }

  return (
    <main className="spell-page">
      <div className="spell-intro">
        <h1>Spell a message</h1>
        <p>Sign one letter at a time and watch your message take shape.</p>
        <div className="segments" role="group" aria-label="Spelling mode">
          <button type="button" aria-pressed={!live} onClick={() => changeMode("photo")}>Photo by photo</button>
          <button type="button" aria-pressed={live} onClick={() => changeMode("live")}>Live webcam</button>
        </div>
      </div>

      <div className="workspace spell-workspace">
        <PhotoInput key={mode} photo={photo} onPhoto={changePhoto} onLiveFrame={live ? scanFrame : null} />
        <section className="panel spell-compose" aria-labelledby="spell-output-title">
          <h2 id="spell-output-title">Your message</h2>
          <textarea aria-labelledby="spell-output-title" value={message} placeholder="Your letters will appear here…"
            onChange={(event) => setMessage(event.target.value)} />
          <div className="spell-controls">
            <button type="button" className="button button-secondary" disabled={!message || message.endsWith(" ")}
              onClick={() => setMessage((text) => text + " ")}>Space</button>
            <button type="button" className="button button-secondary" disabled={!message}
              onClick={() => setMessage((text) => [...text].slice(0, -1).join(""))}>Undo</button>
            <button type="button" className="button button-secondary" disabled={!message}
              onClick={() => setMessage("")}>Clear</button>
          </div>
          <p className="spell-note">You can also type directly here, including J, Z and punctuation.</p>
          {!live && <div className="spell-controls">
            <button type="button" className="button button-primary" onClick={checkPhoto} disabled={!photo || pending}>
              {pending ? "Checking…" : "Check letter"}
            </button>
            {candidate && (
              <button type="button" className="button button-secondary" onClick={addCandidate}>Add {candidate}</button>
            )}
          </div>}
          <p className="spell-status" aria-live="polite">{status || (live
            ? "Hold each sign steady, then lower your hand before the next letter."
            : "Check a photo, then add the suggested letter.")}</p>
        </section>
      </div>
    </main>
  );
}
