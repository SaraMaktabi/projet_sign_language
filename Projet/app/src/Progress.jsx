import React from "react";
import "./progress.css";

export default function Progress({ letters, exercise, summary, difficult, onChooseLetter, onReview }) {
  const completed = summary.completed.length;
  const remaining = letters.length - completed;
  const progress = Math.round((completed / letters.length) * 100);
  const reviewing = exercise.review.length > 0;
  const finished = exercise.solved && !reviewing;

  return (
    <main className="progress-page">
        <div className="progress-heading">
          <h1>My progress</h1>
          <p>See how far you’ve come and choose a letter to practice next.</p>
        </div>

        <div className="progress-top">
          <section className="progress-banner" aria-labelledby="progress-exercise-title">
            <div className="progress-banner-copy">
              <h2 id="progress-exercise-title">{finished ? "Ready for another letter?" : `Try signing ${exercise.letter}.`}</h2>
              <p>{reviewing ? "Continue the letters from your review." : finished ? "Keep going with a new letter." : "Make the sign, take a photo, and check your answer."}</p>
              <a className="progress-button" href="#exercice" onClick={finished ? () => onChooseLetter() : undefined}>
                {reviewing ? "Resume review" : finished ? "New exercise" : "Resume exercise"} <span aria-hidden="true">↗</span>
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

        <div className="progress-metrics" aria-label="Practice results">
          <div className="progress-stat"><span>Letters signed</span><strong>{completed}</strong></div>
          <div className="progress-stat"><span>Letters left</span><strong>{remaining}</strong></div>
          <div className="progress-stat"><span>Practice points</span><strong>{summary.points}</strong></div>
        </div>

        <section className="targeted-review" aria-labelledby="targeted-review-title">
          <div className="targeted-review-heading">
            <div>
              <h2 id="targeted-review-title">Give tricky letters another try</h2>
              <p>{difficult.length
                ? "Start with the letters you’ve missed most often."
                : "Letters you miss in practice will appear here for another try."}</p>
            </div>
            {difficult.length > 0 && (
              <a className="progress-button" href="#exercice" onClick={onReview}>
                Review difficult letters <span aria-hidden="true">↗</span>
              </a>
            )}
          </div>
          {difficult.length > 0 && (
            <ul className="targeted-review-letters" aria-label="Letters to review">
              {difficult.slice(0, 5).map((letter) => {
                const entry = exercise.stats[letter];
                const missed = entry.attempts - entry.correct;
                return (
                  <li key={letter}>
                    <a href="#exercice" onClick={() => onChooseLetter(letter)} aria-label={`Practice the letter ${letter}, ${missed} missed`}>
                      <strong>{letter}</strong><span>{missed} missed</span>
                    </a>
                  </li>
                );
              })}
            </ul>
          )}
        </section>

        <section className="progress-alphabet" aria-labelledby="progress-alphabet-title">
          <div className="progress-alphabet-heading">
            <div><h2 id="progress-alphabet-title">Choose a letter</h2><p>Select a letter to start practicing.</p></div>
            <span className="progress-legend"><span aria-hidden="true">✓</span> Already signed</span>
          </div>
          <div className="progress-tiles">
            {[...letters].map((letter) => {
              const done = summary.completed.includes(letter);
              const stats = exercise.stats[letter];
              return (
                <a
                  className={`progress-tile${done ? " completed" : ""}`}
                  key={letter}
                  href="#exercice"
                  aria-label={`Practice the letter ${letter}${stats ? `, ${stats.correct} correct out of ${stats.attempts} attempts` : ""}`}
                  onClick={() => onChooseLetter(letter)}
                >
                  {letter}
                  {done && <span className="tile-check" aria-hidden="true">✓</span>}
                  {stats && <span className="tile-attempts" aria-hidden="true">{stats.correct}/{stats.attempts}</span>}
                </a>
              );
            })}
          </div>
        </section>
    </main>
  );
}
