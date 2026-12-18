"use client";
import { useEffect, useState } from "react";
import Shell, { Notice } from "../components/Shell";
import { api, clearSession, signOut } from "../lib/api";

type Session = { id: string; last_active: string; current: boolean };
export default function Profile() {
  const [me, setMe] = useState<any>(null);
  const [sessions, setSessions] = useState<Session[]>([]);
  const [note, setNote] = useState<{ text: string; error?: boolean }>({ text: "" });
  const load = () => { api("/auth/me").then(setMe).catch(e => setNote({ text: e.message, error: true })); api("/auth/sessions").then(setSessions).catch(() => undefined); };
  useEffect(load, []);
  async function run(work: () => Promise<unknown>, done: string) {
    setNote({ text: "" });
    try { await work(); setNote({ text: done }); return true; } catch (e: any) { setNote({ text: e.message, error: true }); return false; }
  }
  const values = (e: React.FormEvent<HTMLFormElement>) => { e.preventDefault(); return Object.fromEntries(new FormData(e.currentTarget)) as Record<string, string>; };

  function save(e: React.FormEvent<HTMLFormElement>) {
    const v = values(e);
    run(async () => { setMe(await api("/auth/me", { method: "PATCH", body: v })); localStorage.setItem("cs_lang", v.preferred_language === "roman_ur" ? "ur" : v.preferred_language); }, "Your profile was saved.");
  }
  async function password(e: React.FormEvent<HTMLFormElement>) {
    const form = e.currentTarget, v = values(e);
    if (v.new_password !== v.again) return setNote({ text: "The two new passwords are not the same.", error: true });
    if (await run(() => api("/auth/password/change", { method: "POST", body: { current_password: v.current_password, new_password: v.new_password } }), "Your password was changed. Other devices were signed out.")) { form.reset(); load(); }
  }
  function exportData() {
    run(async () => {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([JSON.stringify(await api("/account/export"), null, 2)], { type: "application/json" }));
      a.download = "my-caresphere-data.json"; a.click(); URL.revokeObjectURL(a.href);
    }, "Your data was downloaded. Keep this file private.");
  }
  async function remove(e: React.FormEvent<HTMLFormElement>) {
    const v = values(e);
    if (!confirm("Delete your account, chats, readings and gym plan forever? This cannot be undone.")) return;
    if (await run(() => api("/account", { method: "DELETE", body: { password: v.password } }), "Deleted.")) { clearSession(); window.location.href = "/"; }
  }
  return <Shell current="Profile & Privacy" title="Profile & Privacy" text="Your details, your devices and your data.">
    <Notice error={note.error}>{note.text}</Notice>
    <div className="two-col">
      <div>
        {me && <form className="card" onSubmit={save} key={me.id}><h2>My details</h2><p className="small-print">{me.email}</p>
          <label className="stack">Name<input className="field" name="display_name" defaultValue={me.display_name} maxLength={120} autoComplete="name" /></label>
          <label className="stack">Language<select className="field" name="preferred_language" defaultValue={me.preferred_language}><option value="en">English</option><option value="ur">اردو</option><option value="roman_ur">Roman Urdu</option><option value="hi">हिन्दी</option></select></label>
          <div className="bar-row"><button className="auth-submit">Save</button><button type="button" className="ghost-btn" onClick={signOut}>Sign out</button></div></form>}
        <form className="card" onSubmit={password}><h2>Password</h2>
          <label className="stack">Current password<input className="field" type="password" name="current_password" required autoComplete="current-password" /></label>
          <label className="stack">New password<input className="field" type="password" name="new_password" required minLength={8} autoComplete="new-password" /></label>
          <label className="stack">New password again<input className="field" type="password" name="again" required minLength={8} autoComplete="new-password" /></label>
          <button className="auth-submit">Change password</button></form>
      </div>
      <div>
        <div className="card"><h2>My devices</h2>{sessions.map(s => <div className="row-item" key={s.id}><span><b>{s.current ? "This device" : "Another device"}</b><small>Last used {new Date(s.last_active).toLocaleString()}</small></span>
          {!s.current && <button className="ghost-btn" onClick={() => run(() => api(`/auth/sessions/${s.id}`, { method: "DELETE" }), "That device was signed out.").then(load)}>Sign out</button>}</div>)}
          {sessions.length > 1 && <button className="ghost-btn" onClick={() => run(() => api("/auth/sessions/others", { method: "DELETE" }), "All other devices were signed out.").then(load)}>Sign out all other devices</button>}</div>
        <div className="card"><h2>My data</h2><p>Download everything saved about you: chats, readings, medicines and your gym plan.</p><button className="ghost-btn" onClick={exportData}>⬇ Download my data</button></div>
        <form className="card danger" onSubmit={remove}><h2>Delete my account</h2><p>This removes your account and all of your data forever.</p>
          <label className="stack">Password<input className="field" type="password" name="password" required autoComplete="current-password" /></label><button className="danger-btn">Delete my account</button></form>
      </div>
    </div>
  </Shell>;
}
