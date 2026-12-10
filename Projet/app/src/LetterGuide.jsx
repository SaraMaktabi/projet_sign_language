import React, { useEffect, useState } from "react";
import chart from "./assets/asl-alphabet-hd.png";
import "./letter-guide.css";

const handshapes = {
  A: [243, 36, "Close your fingers into a fist. Rest your thumb along the index-finger side.", "Keep the thumb beside the fist. S places it across the front."],
  B: [458, 36, "Hold four straight fingers together and fold your thumb across your palm.", "Keep the four fingers side by side."],
  C: [706, 36, "Curve your fingers and thumb toward each other, leaving an opening.", "Keep the tips apart. Closing the opening gives you O."],
  D: [946, 36, "Point your index finger upward. Curl the remaining fingers to meet your thumb.", "Check that only the index finger points up."],
  E: [1160, 36, "Fold your thumb across your palm and curl your four fingertips toward it.", "Keep your fingertips bent inward toward the thumb."],
  F: [1379, 36, "Touch your index fingertip to your thumb and extend the other three fingers.", "Look for a small circle between the thumb and index finger."],
  G: [1604, 36, "Extend the thumb and index finger sideways, with a gap between them. Curl the other fingers.", "Keep the pair pointing sideways. Q turns them down."],
  H: [306, 587, "Extend the index and middle fingers together and point them sideways.", "U uses a similar shape with those fingers pointing upward."],
  I: [585, 587, "Extend your little finger upward, with the other fingers folded.", "Hold the shape still. J adds a movement."],
  K: [1088, 587, "Lift your index finger, angle your middle finger out, and bring your thumb between them toward the middle finger.", "Look for the thumb between the two raised fingers."],
  L: [1340, 587, "Point your index finger upward and extend your thumb to the side.", "Leave an open corner between the thumb and index finger."],
  M: [1598, 587, "Tuck your thumb under the index, middle and ring fingers.", "Count three fingers over the thumb. N uses two."],
  N: [266, 1125, "Tuck your thumb under the index and middle fingers.", "Count two fingers over the thumb. M uses three."],
  O: [513, 1125, "Bring your curved fingertips together with your thumb to make a round opening.", "Let the fingertips meet the thumb. C leaves a gap."],
  P: [820, 1125, "Make the K handshape and turn it so the middle finger points downward.", "Keep the thumb near the middle finger as you turn your hand."],
  Q: [1134, 1125, "Make the G handshape, then point the index finger and thumb downward.", "The direction is the clue: downward for Q, sideways for G."],
  R: [1376, 1125, "Cross your middle finger over your upright index finger. Fold your ring and little fingers down.", "Check that the two raised fingers cross. Side by side, they look like U."],
  S: [1585, 1125, "Make a fist with your thumb lying across the front of the folded fingers.", "A keeps the thumb alongside the fist."],
  T: [245, 1671, "Fold your fingers into a fist with the tip of your thumb between the index and middle fingers.", "Check that the thumb tip shows between those first two fingers."],
  U: [455, 1671, "Hold your index and middle fingers upright and touching side by side. Fold the other two fingers.", "Keep the fingers together. Crossing them gives R; spreading them gives V."],
  V: [667, 1671, "Extend your index and middle fingers upward with a gap between them.", "The gap distinguishes V from U."],
  W: [882, 1671, "Raise your index, middle and ring fingers. Bring the little finger and thumb together.", "Check that three fingers are raised."],
  X: [1118, 1671, "Curl your index finger into a hook while keeping the other fingers folded.", "Make the bend in the index finger visible."],
  Y: [1394, 1671, "Extend your thumb and little finger. Fold the three middle fingers.", "Show both extended fingers clearly in your photo."],
};

export function Handshape({ letter }) {
  const [center, top] = handshapes[letter];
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
  return handshapes[letter][3];
}

export default function LetterGuide({ letters, practiceLetter, onChooseLetter }) {
  const [letter, setLetter] = useState(practiceLetter);
  useEffect(() => setLetter(practiceLetter), [practiceLetter]);
  const [, , description, tip] = handshapes[letter];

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
