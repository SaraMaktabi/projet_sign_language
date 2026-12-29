import React, { useEffect, useState } from "react";
import chart from "./assets/asl-alphabet-hd.png";
import handshapes from "../../corpus/asl-lessons.json";
import "./letter-guide.css";

export function Handshape({ letter }) {
  const { center, top } = handshapes[letter];
  const left = Math.max(0, center - 125);
  return (
    <div
      className="guide-handshape"
      role="img"
      aria-label={`ASL handshape for ${letter}`}
      style={{
        backgroundImage: `url("${chart}")`,
        backgroundPosition: `${left / 1670 * 100}% ${top / 2476 * 100}%`,
      }}
    />
  );
}

export function handshapeTip(letter) {
  return handshapes[letter].tip;
}

export default function LetterGuide({ letters, practiceLetter, guideLetter, onChooseLetter }) {
  const [letter, setLetter] = useState(guideLetter ?? practiceLetter);
  useEffect(() => setLetter(guideLetter ?? practiceLetter), [guideLetter, practiceLetter]);
  const { description, tip } = handshapes[letter];

  return (
    <section className="guide-page" id="alphabet" aria-labelledby="learn-title">
      <div className="guide-heading">
        <div>
          <h1 id="learn-title">See it. Sign it.</h1>
          <p>Explore all 24 handshapes, then check your sign in the practice studio below.</p>
        </div>
        <a className="guide-jump" href="#exercice">Jump to practice <span aria-hidden="true">↓</span></a>
      </div>
      <div className="guide-layout">
        <section className="guide-index" aria-labelledby="guide-index-title">
          <h2 id="guide-index-title">Choose a letter</h2>
          <div className="guide-letter-grid">
            {[...letters].map((value) => (
              <button type="button" key={value} aria-pressed={letter === value} onClick={() => setLetter(value)}>
                {value}
              </button>
            ))}
          </div>
          <p>J and Z use movement. These cards cover the 24 static letters.</p>
        </section>
        <article className="guide-card" aria-labelledby="guide-card-title">
          <div className="guide-art"><Handshape letter={letter} /></div>
          <div className="guide-instructions">
            <h2 id="guide-card-title">How to sign {letter}</h2>
            <p>{description}</p>
            <div className="guide-tip"><strong>Look for this</strong><p>{tip}</p></div>
            <a className="landing-cta" href="#exercice" onClick={() => onChooseLetter(letter)}>
              Practice {letter} <span aria-hidden="true">↗</span>
            </a>
          </div>
        </article>
      </div>
      <section className="guide-compare" aria-labelledby="guide-compare-title">
        <div>
          <h2 id="guide-compare-title">R or U? Check the crossing.</h2>
          <p>Both signs lift the same two fingers. Look closely at how they meet.</p>
        </div>
        {[["R", "Fingers crossed"], ["U", "Fingers side by side"]].map(([value, caption]) => (
          <button type="button" key={value} onClick={() => { setLetter(value); window.scrollTo(0, 0); }}>
            <Handshape letter={value} /><strong>{value}</strong><span>{caption}</span>
          </button>
        ))}
      </section>
      <p className="guide-sources">
        <a href="https://www.lifeprint.com/asl101/fingerspelling/abc.htm" target="_blank" rel="noreferrer">ASL University reference</a>
        <a href="https://commons.wikimedia.org/wiki/File:Asl_alphabet_gallaudet.svg" target="_blank" rel="noreferrer">Handshape drawings · Wikimedia Commons</a>
      </p>
    </section>
  );
}
