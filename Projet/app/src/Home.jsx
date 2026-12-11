import React from "react";
import hero from "./assets/signing-portrait.png";
import stickers from "./assets/sign-stickers.png";
import communication from "./assets/communication-collage.png";
import "./landing.css";

const steps = [
  { title: "Pick a letter", description: "Pick a letter from the alphabet and see which ones you’ve already signed.", href: "#progression", action: "View my progress", mark: "Aa" },
  { title: "Make the sign", description: "Match the target letter to earn a point.", href: "#exercice", action: "Start practicing", mark: "+1" },
  { title: "Spell a message", description: "Put your signs together to spell a word or a sentence.", href: "#spell", action: "Open Spell", mark: "↗" },
];

export default function Home({ onAskAssistant }) {
  return (
    <main className="landing">
      <section className="landing-hero" aria-labelledby="landing-title">
        <div className="landing-copy">
          <p className="landing-label">ASL alphabet</p>
          <h1 id="landing-title">
            Small signs, <span>big steps.</span>
          </h1>
          <p className="landing-summary">
            Learn the 24 static letters of the ASL alphabet. Make a sign, snap a photo, and see what the model recognizes.
          </p>
          <div className="landing-actions">
            <a className="landing-cta" href="#progression">
              View my progress <span aria-hidden="true">↗</span>
            </a>
            <a className="landing-text-link" href="#exercice">Start practicing</a>
          </div>
        </div>
        <figure className="landing-figure">
          <img src={hero} width="1254" height="1254" alt="An illustrated face framed by expressive hands and colorful shapes." fetchPriority="high" />
          <div className="hero-orbits" aria-hidden="true">
            <span className="hero-orbit orbit-upper">
              <span className="orbit-dot" /><span className="orbit-dot dot-offset" />
            </span>
            <span className="hero-orbit orbit-lower">
              <span className="orbit-dot" /><span className="orbit-dot dot-offset" />
            </span>
          </div>
        </figure>
      </section>

      <section id="parcours" className="landing-path" aria-labelledby="path-title">
        <h2 id="path-title">Pick it. Sign it. Try again.</h2>
        <div className="landing-steps">
          {steps.map(({ title, description, href, action, mark }) => (
            <article key={title}>
              <span className="step-mark" aria-hidden="true">{mark}</span>
              <h3>{title}</h3>
              <p>{description}</p>
              <a href={href}>{action} <span aria-hidden="true">↗</span></a>
            </article>
          ))}
        </div>
      </section>

      <section className="learning-notebook" aria-labelledby="notebook-title">
        <div className="notebook-inner">
          <div className="notebook-spread">
            <figure className="notebook-photo notebook-photo-left">
              <img src={stickers} width="1254" height="1254" alt="A set of illustrated hand shapes on pink, orange, green and lavender backgrounds." loading="lazy" />
              <figcaption>Hand shapes</figcaption>
            </figure>
            <div className="notebook-intro">
              <h2 id="notebook-title">The practice notebook</h2>
              <p>Where does your thumb go? Which fingers stay folded? Pick one detail to focus on, then give the sign another try.</p>
              <div className="notebook-labels">
                <a href="#progression">Pick a letter <span aria-hidden="true">↗</span></a>
                <a href="#exercice">Try the sign <span aria-hidden="true">↗</span></a>
                <a href="#spell">Spell a word <span aria-hidden="true">↗</span></a>
              </div>
            </div>
            <figure className="notebook-photo notebook-photo-right">
              <img src={communication} width="1402" height="1122" alt="An illustrated person beside a large ear, sound patterns, and a question mark." loading="lazy" />
              <figcaption>Ways to communicate</figcaption>
            </figure>
          </div>

          <div className="notebook-folders">
            <article className="notebook-folder sign-folder">
              <span className="folder-tab">Sign practice</span>
              <div>
                <h3>Give it another go.</h3>
                <p>Choose a letter, make the sign, and see what the model recognizes. Each correct answer earns a point.</p>
                <a href="#exercice">Start practicing <span aria-hidden="true">↗</span></a>
              </div>
              <div className="practice-preview" aria-hidden="true"><span>A</span><span>S</span><span>L</span></div>
            </article>
            <article className="notebook-folder assistant-folder">
              <span className="folder-tab">Quick help</span>
              <div>
                <h3>Learning Assistant</h3>
                <p>Compare two letters, fix a camera attempt, or ask what to practice when a sign feels tricky.</p>
                <button className="assistant-inline-link" type="button" onClick={() => onAskAssistant()}>
                  Ask the assistant <span aria-hidden="true">↗</span>
                </button>
              </div>
              <div className="assistant-note">
                <strong>Try asking</strong>
                <p>How do I tell R and U apart?</p>
              </div>
            </article>
          </div>
        </div>
      </section>
    </main>
  );
}
