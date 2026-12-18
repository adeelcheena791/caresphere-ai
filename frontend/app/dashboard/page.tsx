"use client";
import { useEffect, useState } from "react";
import Sidebar, { Header, useGuard } from "../components/Sidebar";
import { Flag } from "../components/Flags";
import { api, signOut } from "../lib/api";

const QUICK = [["/gym", "🏋️", "Gym Coach", "Weekly training and food plan made for you"], ["/nearby", "📍", "Care Near You", "Hospitals, clinics and medical stores on a map"],
  ["/health", "❤️", "My Health", "Readings, medicines and a page for your doctor"], ["/reports", "📄", "Medical Report Understanding", "Understand report terminology"],
  ["/doctors", "👩‍⚕️", "Find a Doctor", "Discover healthcare professionals"], ["/library", "📚", "Health Library", "Trusted topics in simple words"]];

export default function Dashboard() {
  useGuard();
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [now, setNow] = useState("");
  const [chats, setChats] = useState<any[]>([]);
  const [gym, setGym] = useState<any>(null);
  const [doses, setDoses] = useState<any>(null);
  const [health, setHealth] = useState<any>(null);
  const [wx, setWx] = useState<any>(null);
  useEffect(() => {
    setNow(new Date().toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" }));
    api("/auth/me").then(me => setName(/^demo/i.test(me.display_name || "") ? "" : me.display_name)).catch(e => setError(e.message));
    api("/conversations?limit=4").then(setChats).catch(() => undefined);
    api("/fitness/plan").then(d => setGym(d.plan ? d : null)).catch(() => undefined);
    api(`/wellbeing/overview?tz=${encodeURIComponent(Intl.DateTimeFormat().resolvedOptions().timeZone)}`).then(d => { setHealth(d); setDoses(d.medicines.total ? d.medicines : null); }).catch(() => undefined);
    // Weather for the place chosen on the Weather page, if any.
    try {
      const place = JSON.parse(localStorage.getItem("weather-place") || "null");
      if (place?.lat != null) api(`/wellbeing/weather?lat=${place.lat}&lon=${place.lon}`).then(d => setWx({ ...d, place: place.name })).catch(() => undefined);
    } catch { /* ignore */ }
  }, []);
  const today = gym?.plan.week[(new Date().getDay() + 6) % 7];
  return <main className="auth-shell">
    <Header><button className="plain-btn" onClick={signOut}>Sign out</button></Header>
    <div className="dash-body">
      <Sidebar current="Dashboard" />
      <section className="dash-main">
        {error && <p className="error">{error}</p>}
        <div className="dash-welcome"><img className="welcome-art" src="/welcome-art.webp" decoding="async" alt="" /><div><h1>{name ? `Welcome back, ${name}` : "Welcome to CareSphere"}</h1><p>Your health, understood clearly. Ask a question, speak with your companion, or connect with a verified doctor — all in one place.</p></div><span className="date-pill">📅 {now}</span></div>
        {health?.alerts.find((a: any) => a.level === "bad") && <a className="alert-line bad dash-alert" href="/health#today"><b aria-hidden="true">⚠</b><span>{health.alerts.find((a: any) => a.level === "bad").text}</span></a>}
        {(today || doses || health) && <div className="today-row">
          {health && <a href="/health#today"><span>{health.checkin?.mood ? ["😣", "😕", "😐", "🙂", "😄"][health.checkin.mood - 1] : "📝"}</span><div><small>Daily check-in</small><b>{health.checkin ? "Done for today" : "How are you today?"}</b><small>{health.streak ? `🔥 ${health.streak} day${health.streak > 1 ? "s" : ""} in a row` : "Takes 20 seconds"}</small></div></a>}
          {health && <a href="/weather"><span>{wx?.now.icon ?? "🌤️"}</span><div><small>{wx ? `Weather · ${wx.place}` : "Weather & Health"}</small>
            <b>{wx ? `${wx.now.temp}° · ${wx.now.words}` : "See today's weather and air"}</b>
            <small>{wx ? (wx.cards.find((c: any) => c.level !== "ok")?.title ?? "No weather warnings today") : "Best time to go outside, water goal"}</small></div></a>}
          {today && <a href="/gym"><span>🏋️</span><div><small>Today&apos;s training</small><b>{today.title}</b><small>{today.rest ? "Walk, drink water and sleep well" : `${today.exercises.length} exercises · ${today.minutes} minutes`}</small></div></a>}
          {doses && <a href="/health"><span>💊</span><div><small>Today&apos;s medicines</small><b>{doses.taken} of {doses.total} taken</b><small>{doses.doses.find((d: any) => d.status !== "taken")?.name ?? "All done"}</small></div></a>}</div>}
        <div className="primary-cards">
          <article className="primary-card chat-card"><span className="big-icon">◉</span><img className="card-art" src="/chat-art.webp" loading="lazy" decoding="async" alt="" /><h2>Chat with CareSphere</h2><p>Ask health-related questions and explore trusted medical information in your preferred language.</p>
            <div className="labels"><span>English</span><span>اردو</span><span>हिन्दी</span><span>Book-based answers</span><span>Small source citations</span></div>
            <a className="auth-submit" href="/ask">START CHAT →</a></article>
          <article className="primary-card voice-card"><span className="big-icon">◎</span><h2>Talk with CareSphere</h2><p>Speak naturally and listen to responses through your selected voice.</p>
            <img className="card-art" src="/voice-art.webp" loading="lazy" decoding="async" alt="" /><div className="wave" aria-hidden="true">{Array.from({ length: 18 }, (_, i) => <i key={i} />)}</div>
            <div className="labels"><span>Voice input</span><span>Voice output</span><span>Selectable voice</span><span>Multilingual</span></div>
            <a className="auth-submit" href="/voice">START TALKING →</a></article>
        </div>
        <h2>Quick Access</h2>
        <div className="quick-cards six">{QUICK.map(([href, icon, title, text]) => <a key={href} href={href}><span>{icon}</span><b>{title}</b><small>{text}</small></a>)}</div>
        <div className="dash-grid">
          <article><h3>Recent Conversations</h3>{chats.length ? <div className="recent">{chats.map(c => <a key={c.id} dir="auto" href={`/ask?c=${c.id}`}>💬 {c.title}</a>)}</div> : <p>No recent conversations yet.</p>}</article>
          <article><h3>Supported Languages</h3><p className="lang-line"><Flag code="us" /> English · <Flag code="pk" /> اردو · <Flag code="in" /> हिन्दी</p>
            <h3>CareSphere Medical Library</h3><p>Explore trusted medical knowledge from the available book collection.</p><a className="link-btn" href="/library">Open the library →</a></article>
        </div>
      </section>
    </div>
  </main>;
}
