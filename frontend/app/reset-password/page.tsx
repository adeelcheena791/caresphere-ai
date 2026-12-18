"use client";
import { useEffect, useState } from "react";
import { api } from "../lib/api";

/** Opened from the link in the reset email. The code is after "#" in the
 *  address, so it never reaches a server log, and it is removed from the
 *  address bar as soon as the page opens. */
export default function ResetPassword() {
  const [token, setToken] = useState<string | null>(null);
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [linkBad, setLinkBad] = useState(false);

  useEffect(() => {
    const found = new URLSearchParams(window.location.hash.slice(1)).get("token");
    setToken(found || "");
    if (found) history.replaceState(null, "", window.location.pathname);
  }, []);

  const strength = password.length >= 12 ? "Strong" : password.length >= 8 ? "Good" : password.length ? "Too short" : "";

  async function submit(e: React.FormEvent) {
    e.preventDefault(); setError("");
    if (password.length < 8) return setError("Use at least 8 characters.");
    if (password !== confirm) return setError("The two passwords are not the same.");
    setBusy(true);
    try {
      await api("/auth/password-reset/confirm", { method: "POST", body: { token, new_password: password } });
      window.location.href = "/login?reset=1";
    } catch (err) {
      const text = err instanceof Error ? err.message : "Something went wrong. Please try again.";
      setError(text);
      if (/link/i.test(text)) setLinkBad(true);
      setBusy(false);
    }
  }

  return <main className="reset-page">
    <a className="brand" href="/"><span className="logo">♡<b>+</b></span><span>CareSphere AI<small>Your AI Health Companion</small></span></a>
    <section className="auth-panel reset-card">
      <h2>Choose a new password</h2>
      {token === null ? <p>Loading…</p> : !token ? <>
        <p className="error">This link is not complete. Open the newest email we sent and tap the button in it, or ask for a new link.</p>
        <a className="auth-submit" href="/login?forgot=1">Ask for a new link →</a>
      </> : <form className="auth-form" onSubmit={submit}>
        <p>After this, you will be signed out on every device and can sign in with the new password.</p>
        <label>New password<span className="pass-wrap"><input value={password} onChange={e => setPassword(e.target.value)} type={show ? "text" : "password"}
          required minLength={8} maxLength={128} autoComplete="new-password" autoFocus />
          <button type="button" aria-label={show ? "Hide password" : "Show password"} onClick={() => setShow(!show)}>{show ? "🙈" : "👁"}</button></span></label>
        {strength && <small className={`reset-strength ${strength === "Too short" ? "weak" : ""}`}>Strength: {strength}</small>}
        <label>Type it again<input value={confirm} onChange={e => setConfirm(e.target.value)} type={show ? "text" : "password"} required autoComplete="new-password" /></label>
        <p className="small-print">At least 8 characters. A short sentence you will remember is strong, for example "green tea at seven".</p>
        {error && <p className="error" role="alert">{error}</p>}
        {linkBad ? <a className="auth-submit" href="/login?forgot=1">Ask for a new link →</a>
          : <button className="auth-submit" disabled={busy}>{busy ? "Please wait…" : "Save new password →"}</button>}
      </form>}
      <p className="small-print"><a href="/login">Back to sign in</a></p>
    </section>
  </main>;
}
