import React from "react";
import { handshapeTip } from "./LetterGuide.jsx";
import "./practice.css";

export default function PracticeNotes({ letter, score }) {
  return (
    <section className="practice-notes" aria-labelledby="practice-notes-title">
      <h2 id="practice-notes-title">Make your next attempt count.</h2>
      <div className="practice-tip-grid">
        <article>
          <h3>Look closely at {letter}</h3>
          <p>{handshapeTip(letter)}</p>
        </article>
        <article>
          <h3>Frame your whole hand</h3>
          <p>Keep your wrist and fingertips visible. Face the light and hold your hand still for the photo.</p>
        </article>
        <article>
          <h3>Fix one detail at a time</h3>
          <p>If the model suggests another letter, check your thumb, fingertips or palm direction before trying again.</p>
        </article>
      </div>
      <div className="practice-review">
        <div>
          <h2>Build your own practice round.</h2>
          <p>Visit Progress to revisit a letter or choose one you haven’t signed yet.</p>
        </div>
        <div className="practice-review-actions">
          <strong>{score} practice {score === 1 ? "point" : "points"}</strong>
          <a className="landing-cta" href="#progression">Choose a letter ↗</a>
        </div>
      </div>
    </section>
  );
}
