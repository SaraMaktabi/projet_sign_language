import React from "react";
import "./progress.css";

export default function Progress({ letters, exercise, onChooseLetter }) {
  const completed = exercise.completed.length;
  const remaining = letters.length - completed;
  const progress = Math.round((completed / letters.length) * 100);

  return (
    <main className="progress-page">
        <div className="progress-heading">
          <h1>My progress</h1>
          <p>See how far you’ve come and choose a letter to practice next.</p>
        </div>

        <div className="progress-top">
          <section className="progress-banner" aria-labelledby="progress-exercise-title">
            <div className="progress-banner-copy">
              <h2 id="progress-exercise-title">{exercise.solved ? "Ready for another letter?" : `Try signing ${exercise.letter}.`}</h2>
              <p>{exercise.solved ? "Keep going with a new letter." : "Make the sign, take a photo, and check your answer."}</p>
              <a className="progress-button" href="#exercice" onClick={() => exercise.solved && onChooseLetter()}>
                {exercise.solved ? "New exercise" : "Resume exercise"} <span aria-hidden="true">↗</span>
              </a>
            </div>
            <div className="progress-letter-art" aria-hidden="true">
              <span className="progress-art-dot" />
              <span className="progress-art-shadow" />
              <span className="progress-art-letter">{exercise.letter}</span>
              <span className="progress-art-spark">✦</span>
            </div>
          </section>

          <section className="progress-summary" aria-labelledby="progress-title">
            <h2 id="progress-title">ASL alphabet</h2>
            <strong>{progress}%</strong>
            <progress aria-label="Letters signed" value={completed} max={letters.length} />
            <p>{completed} of {letters.length} letters signed.</p>
          </section>
        </div>

        <div className="progress-metrics" aria-label="Session results">
          <div className="progress-stat"><span>Letters signed</span><strong>{completed}</strong></div>
          <div className="progress-stat"><span>Letters left</span><strong>{remaining}</strong></div>
          <div className="progress-stat"><span>Session points</span><strong>{exercise.score}</strong></div>
        </div>

        <section className="progress-alphabet" aria-labelledby="progress-alphabet-title">
          <div className="progress-alphabet-heading">
            <div><h2 id="progress-alphabet-title">Choose a letter</h2><p>Select a letter to start practicing.</p></div>
            <span className="progress-legend"><span aria-hidden="true">✓</span> Already signed</span>
          </div>
          <div className="progress-tiles">
            {[...letters].map((letter) => {
              const done = exercise.completed.includes(letter);
              return (
                <a
                  className={`progress-tile${done ? " completed" : ""}`}
                  key={letter}
                  href="#exercice"
                  aria-label={`Practice the letter ${letter}${done ? ", already signed" : ""}`}
                  onClick={() => onChooseLetter(letter)}
                >
                  {letter}{done && <span aria-hidden="true">✓</span>}
                </a>
              );
            })}
          </div>
        </section>
    </main>
  );
}
