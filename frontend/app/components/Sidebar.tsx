"use client";
import { useEffect, useState } from "react";
import { hasToken, renewSession, signOut } from "../lib/api";

// [name, address, icon]. To add a page, add one line here.
const pages: [string, string, string][] = [
  ["Dashboard", "/dashboard", "🏠"], ["Ask AI", "/ask", "💬"], ["Speaking Avatar", "/voice", "🎤"], ["Gym Coach", "/gym", "🏋️"],
  ["My Health", "/health", "❤️"], ["Weather", "/weather", "🌤️"], ["Nearby Care", "/nearby", "📍"], ["Doctors", "/doctors", "👩‍⚕️"], ["Reports", "/reports", "📄"],
  ["Library", "/library", "📚"], ["Profile & Privacy", "/profile", "👤"]];
const phoneBar = ["Dashboard", "Ask AI", "My Health", "Gym Coach"];
const short: Record<string, string> = { Dashboard: "Home", "Ask AI": "Ask", "My Health": "Health", "Gym Coach": "Gym" };

/** Sends visitors without a session to the sign-in page. */
export function useGuard() {
  useEffect(() => {
    if (!hasToken()) renewSession().then(ok => { if (!ok) window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`; });
  }, []);
}

export function Emergency({ onClose }: { onClose: () => void }) {
  return <div className="overlay" role="dialog" aria-modal="true" aria-label="Emergency"><article>
    <h2>⚠ Emergency</h2>
    <p>Call for help or go to the nearest hospital now. Do not wait for an answer here.</p>
    <div className="sos-grid"><a href="tel:1122"><b>1122</b>Rescue, Pakistan</a><a href="tel:115"><b>115</b>Edhi, Pakistan</a>
      <a href="tel:112"><b>112</b>India, Europe, mobile</a><a href="/nearby?kind=hospital"><b>📍</b>Nearest hospital</a></div>
    <button className="auth-submit" onClick={onClose}>Close</button></article></div>;
}

export function Header({ children }: { children?: React.ReactNode }) {
  return <header className="auth-header"><a className="brand" href="/"><span className="logo">♡<b>+</b></span><span>CareSphere AI<small>Your AI Health Companion</small></span></a>
    <div className="auth-top">{children}<a className="account-icon" href="/profile" aria-label="Profile">👤</a></div></header>;
}

export default function Sidebar({ current }: { current: string }) {
  const [emergency, setEmergency] = useState(false);
  const [more, setMore] = useState(false);
  useEffect(() => {
    const close = (e: KeyboardEvent) => { if (e.key === "Escape") { setMore(false); setEmergency(false); } };
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, []);
  const link = ([label, href, icon]: [string, string, string], name = label) =>
    <a key={label} href={href} className={current === label ? "active" : ""} aria-current={current === label ? "page" : undefined}><i aria-hidden="true">{icon}</i><span>{name}</span></a>;
  return <>
    <aside className="auth-side app-side"><nav aria-label="Pages">{pages.map(p => link(p))}</nav>
      <button className="emergency-btn" onClick={() => setEmergency(true)}>⚠ Emergency<small>Get Help Now →</small></button></aside>
    <nav className="phone-bar" aria-label="Main pages">
      {pages.filter(p => phoneBar.includes(p[0])).map(p => link(p, short[p[0]]))}
      <button type="button" aria-expanded={more} className={phoneBar.includes(current) ? "" : "active"} onClick={() => setMore(true)}><i aria-hidden="true">☰</i><span>More</span></button>
    </nav>
    {more && <div className="sheet-back" onClick={() => setMore(false)}><div className="sheet" role="dialog" aria-modal="true" aria-label="All pages" onClick={e => e.stopPropagation()}>
      <button className="sheet-x" aria-label="Close" onClick={() => setMore(false)}>✕</button>
      <nav>{pages.map(p => link(p))}</nav>
      <button className="emergency-btn" onClick={() => { setMore(false); setEmergency(true); }}>⚠ Emergency<small>Get Help Now →</small></button>
      <button className="plain-btn" onClick={signOut}>Sign out</button></div></div>}
    {emergency && <Emergency onClose={() => setEmergency(false)} />}
  </>;
}
