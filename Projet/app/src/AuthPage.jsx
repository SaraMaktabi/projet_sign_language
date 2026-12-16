import React, { useState } from "react";
import portrait from "./assets/signing-portrait.png";
import "./account.css";

export default function AuthPage({ mode, onSubmit }) {
  const signup = mode === "signup";
  const [showPassword, setShowPassword] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    if (pending) return;
    const details = Object.fromEntries(new FormData(event.currentTarget));
    setPending(true);
    setError("");
    try {
      await onSubmit(mode, details);
    } catch (failure) {
      setError(failure.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <main className="account-page">
      <div className="account-layout">
        <section className="account-story" aria-labelledby="account-story-title">
          <div className="account-story-copy">
            <h2 id="account-story-title">{signup ? "Make practice your own." : "Pick up where you left off."}</h2>
            <p>Keep track of the letters you sign and come back to the ones you want to try again.</p>
          </div>
          <div className="account-art" aria-hidden="true">
            <img src={portrait} width="1254" height="1254" alt="" />
            <span className="account-orbit account-orbit-first" />
            <span className="account-orbit account-orbit-second" />
          </div>
        </section>

        <section className="account-card" aria-labelledby="account-title">
          <div className="account-heading">
            <h1 id="account-title">{signup ? "Create your account" : "Log in"}</h1>
            <p>{signup ? "Save your practice on this browser." : "Open your saved practice and review your letters."}</p>
          </div>
          <form className="account-form" onSubmit={submit} aria-busy={pending}>
            {signup && (
              <label className="account-field">
                <span>Your name</span>
                <input name="name" autoComplete="name" maxLength={60} required />
              </label>
            )}
            <label className="account-field">
              <span>Email</span>
              <input name="email" type="email" autoComplete="email" maxLength={254} required />
            </label>
            <div className="account-field">
              <label htmlFor="account-password">Password</label>
              <div className="password-control">
                <input
                  id="account-password"
                  name="password"
                  type={showPassword ? "text" : "password"}
                  autoComplete={signup ? "new-password" : "current-password"}
                  minLength={signup ? 8 : 1}
                  maxLength={128}
                  aria-describedby={signup ? "password-hint" : undefined}
                  required
                />
                <button
                  type="button"
                  className="password-toggle"
                  aria-controls="account-password"
                  onClick={() => setShowPassword((visible) => !visible)}
                >{showPassword ? "Hide" : "Show"}</button>
              </div>
              {signup && <p id="password-hint">Use at least 8 characters.</p>}
            </div>
            {error && <p className="notice error" role="alert">{error}</p>}
            <button className="button button-primary account-submit" disabled={pending}>
              {pending ? (signup ? "Creating your account…" : "Logging in…") : (signup ? "Sign up" : "Log in")}
              {!pending && <span aria-hidden="true">↗</span>}
            </button>
          </form>
          <div className="account-links">
            <p>{signup ? "Already have an account?" : "New to Sign Letter?"}{" "}
              <a href={signup ? "#login" : "#signup"}>{signup ? "Log in" : "Sign up"}</a>
            </p>
            <a className="account-guest" href="#progression">Continue as guest</a>
          </div>
        </section>
      </div>
    </main>
  );
}
