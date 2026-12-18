"use client";
import { useEffect, useRef, useState } from "react";
import Sidebar, { Header, useGuard } from "../components/Sidebar";
import PlacesMap, { PlaceList, type Place } from "../components/PlacesMap";
import { Flag } from "../components/Flags";
import { api, whereAmI } from "../lib/api";

type Cite = { n: number; title: string; source_name: string; source_url: string; section: string; page_number: number | null };
type Msg = { id?: string; role: string; text: string; citations?: Cite[]; places?: Place[]; doctors?: any[]; center?: { lat: number; lon: number }; images?: string[];
  link?: string; book?: boolean; urgent?: boolean; helpful?: boolean };
const QUICK: Record<string, string[]> = {
  en: ["I have a headache", "Tell me about diabetes", "Make me a gym plan", "Find nearest medical store", "Which doctors are available?"],
  ur: ["میرے سر میں درد ہے", "ذیابیطس کے بارے میں بتائیں", "جم کا پلان بنا دیں", "قریبی میڈیکل سٹور تلاش کریں"],
  hi: ["मेरे सिर में दर्द है", "मधुमेह के बारे में बताओ", "जिम का प्लान बना दो", "नजदीकी मेडिकल स्टोर ढूंढो"] };

const fromServer = (d: any): Msg => ({ id: d.message_id || d.id, role: "assistant", text: String(d.answer ?? d.content ?? ""), citations: d.citations, places: d.places, doctors: d.doctors,
  center: d.center, images: d.images, link: d.link, book: !!d.book_based, urgent: !!(d.emergency || d.urgent) });

function Sources({ items }: { items: Cite[] }) {
  if (!items.length) return null;
  return <details className="sources"><summary>Sources ({items.length})</summary>{items.map(c => <small key={c.n}>[{c.n}] {c.source_url
    ? <a href={c.source_url} target="_blank" rel="noreferrer">{c.title || c.source_name}</a> : c.title} · {c.source_name}{c.section ? ` · ${c.section}` : ""}{c.page_number ? ` · page ${c.page_number}` : ""}</small>)}</details>;
}

export default function Ask() {
  useGuard();
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [city, setCity] = useState("");
  const [pendingQ, setPendingQ] = useState("");
  const [find, setFind] = useState("");
  const [convId, setConvId] = useState<string>();
  const [convs, setConvs] = useState<any[]>([]);
  const [lang, setLang] = useState("en");
  const panel = useRef<HTMLDivElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const box = useRef<HTMLTextAreaElement>(null);

  const loadConvs = (q = "") => api(q ? `/conversations/search?q=${encodeURIComponent(q)}` : "/conversations").then(d => setConvs(q ? d.conversations : d)).catch(() => undefined);
  useEffect(() => {
    const saved = localStorage.getItem("cs_lang"); if (saved && QUICK[saved]) setLang(saved);
    const p = new URLSearchParams(window.location.search), q = p.get("q"), c = p.get("c");
    if (c) openConv(c); else if (q) send(q);
    if (q || c) window.history.replaceState(null, "", "/ask");
    loadConvs();
  }, []);
  useEffect(() => { list.current?.scrollTo({ top: list.current.scrollHeight, behavior: "smooth" }); }, [msgs, busy, pendingQ]);

  function newChat() { setMsgs([]); setConvId(undefined); setPendingQ(""); setInput(""); box.current?.focus(); }
  async function openConv(id: string) {
    const d = await api(`/conversations/${id}`).catch(() => null);
    if (!d) return;
    setConvId(id); setPendingQ("");
    setMsgs(d.messages.map((m: any) => m.role === "user" ? { role: "user", text: m.content } : fromServer(m)));
    panel.current?.scrollIntoView({ block: "nearest" });
  }
  async function deleteConv(id: string) {
    if (!confirm("Delete this conversation? It cannot be brought back.")) return;
    await api(`/conversations/${id}`, { method: "DELETE" }).catch(() => undefined);
    if (id === convId) newChat();
    loadConvs(find);
  }
  async function send(q?: string, place: object = {}) {
    const text = (q ?? input).trim();
    if (!text || busy) return;
    setInput(""); setPendingQ("");
    if (!Object.keys(place).length) setMsgs(m => [...m, { role: "user", text }]);
    setBusy(true);
    try {
      const post = (extra: object, id = convId) => api("/rag/ask", { method: "POST", body: { question: text, conversation_id: id, ...extra } });
      let d = await post(place);
      if (d.needs_location) {
        const here = await whereAmI();
        if (here) d = await post(here, d.conversation_id);
        else setPendingQ(text);
      }
      if (d.conversation_id) setConvId(d.conversation_id);
      setMsgs(m => [...m, fromServer(d)]);
      loadConvs();
    } catch (e: any) { setMsgs(m => [...m, { role: "assistant", text: e.message }]); }
    setBusy(false);
  }
  async function rate(i: number, helpful: boolean) {
    const id = msgs[i].id;
    if (!id) return;
    setMsgs(m => m.map((x, n) => n === i ? { ...x, helpful } : x));
    await api("/rag/feedback", { method: "POST", body: { message_id: id, helpful } }).catch(() => undefined);
  }
  function download() {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([msgs.map(m => `${m.role === "user" ? "You" : "CareSphere"}: ${m.text}`).join("\n\n")], { type: "text/plain" }));
    a.download = "caresphere-chat.txt"; a.click(); URL.revokeObjectURL(a.href);
  }

  return <main className="auth-shell">
    <Header><select aria-label="Language" value={lang} onChange={e => { setLang(e.target.value); localStorage.setItem("cs_lang", e.target.value); }}>
      <option value="en">English</option><option value="ur">اردو</option><option value="hi">हिन्दी</option></select></Header>
    <div className="dash-body">
      <Sidebar current="Ask AI" />
      <section className="chat-main">
        <div className="chat-hero"><img className="chat-hero-bg" src="/chat-hero.webp" decoding="async" alt="" />
          <div className="chat-hero-text"><h1>Chat with CareSphere</h1><p>Ask health-related questions and get trusted medical information.</p></div>
          <div className="lang-panel"><b>Available Languages</b><span><Flag code="us" /> English</span><span><Flag code="pk" /> اردو</span><span><Flag code="in" /> हिन्दी</span></div></div>
        <div className="chat-layout">
          <div className="chat-panel" ref={panel}>
            <div className="chat-head"><span className="logo">♡<b>+</b></span><div><b>CareSphere AI</b><small className="online">● Online</small></div>
              <span className="chat-tools"><button title="New chat" aria-label="New chat" onClick={newChat}>＋</button><button title="Download" aria-label="Download chat" onClick={download} disabled={!msgs.length}>⬇</button>
                <button title="Fullscreen" aria-label="Fullscreen" onClick={() => document.fullscreenElement ? document.exitFullscreen() : panel.current?.requestFullscreen?.()}>⛶</button></span></div>
            <div className="chat-messages" ref={list} aria-live="polite">
              {!msgs.length && <div className="chat-empty"><span className="chat-bubble-icon">💬</span><h2>Hello! I&apos;m CareSphere AI</h2><p>How can I help you with your health today?</p>
                <div className="quick-q">{QUICK[lang].map(q => <button key={q} dir="auto" onClick={() => send(q)}>{q}</button>)}</div></div>}
              {msgs.map((m, i) => <div key={i} className={`msg ${m.role}${m.urgent ? " urgent" : ""}`}><p className="msg-text" dir="auto">{m.text}</p>
                {m.urgent && <div className="urgent-row"><a href="tel:1122">Call 1122</a><a href="/nearby?kind=hospital">Nearest hospital</a></div>}
                {!!m.images?.length && <div className="msg-images">{m.images.map(src => <img key={src} src={src} alt="" loading="lazy" />)}</div>}
                {m.link && <a className="chip-link" href={m.link}>Open Gym Coach →</a>}
                {m.doctors?.map((d: any) => <p key={d.id} className="place-row"><b>{d.full_name}</b> · {d.specialty}
                  {d.whatsapp && <a href={`https://wa.me/${String(d.whatsapp).replace(/\D/g, "")}`} target="_blank" rel="noreferrer"> WhatsApp</a>}{d.mobile && <a href={`tel:${d.mobile}`}> Call</a>}</p>)}
                {!!m.places?.length && m.center && <><PlacesMap center={m.center} places={m.places} height={260} /><PlaceList places={m.places} /></>}
                {m.role !== "user" && <div className="msg-foot">{m.book && <small className="book-note">📖 Book-based answer</small>}<Sources items={m.citations || []} />
                  {m.id && <span className="rate"><button aria-label="Helpful" aria-pressed={m.helpful === true} onClick={() => rate(i, true)}>👍</button><button aria-label="Not helpful" aria-pressed={m.helpful === false} onClick={() => rate(i, false)}>👎</button></span>}</div>}
              </div>)}
              {pendingQ && <form className="city-form" onSubmit={e => { e.preventDefault(); send(pendingQ, { city }); }}>
                <input value={city} onChange={e => setCity(e.target.value)} placeholder="Type your city, e.g. Lahore" aria-label="City" required /><button type="submit">Search</button></form>}
              {busy && <div className="msg assistant typing" aria-label="Thinking"><i /><i /><i /></div>}
            </div>
            <form className="chat-input" onSubmit={e => { e.preventDefault(); send(); }}>
              <a className="attach" href="/reports" title="Explain a medical report" aria-label="Explain a medical report">📄</a>
              <textarea ref={box} rows={1} value={input} dir="auto" maxLength={2000} onChange={e => setInput(e.target.value)} placeholder="Type your health question here..." aria-label="Your question"
                onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send(); } }} />
              <a className="attach" href="/voice" title="Talk instead" aria-label="Talk instead of typing">🎤</a>
              <button type="submit" aria-label="Send" disabled={busy}>➤</button></form>
          </div>
          <aside className="chat-side">
            <article><h3>Saved Chats</h3>
              <button className="new-chat-btn" onClick={newChat}>＋ New Chat</button>
              <form className="city-form" onSubmit={e => { e.preventDefault(); loadConvs(find); }}>
                <input value={find} onChange={e => { setFind(e.target.value); if (!e.target.value) loadConvs(); }} placeholder="Search chats" aria-label="Search chats" /><button type="submit">Search</button></form>
              <div className="conv-list">{!convs.length && <p className="place-row">{find ? "No chat found." : "No saved chats yet. Your chats save automatically."}</p>}
                {convs.map(c => <div key={c.id} className={`conv-row ${c.id === convId ? "active" : ""}`}><button className="conv-title" dir="auto" onClick={() => openConv(c.id)} title={c.title}>{c.title}</button>
                  <button className="conv-del" aria-label="Delete conversation" onClick={() => deleteConv(c.id)}>Delete</button></div>)}</div></article>
            <article><h3>Chat Features</h3><p>✓ Book-based answers</p><p>✓ Source citations</p><p>✓ Multilingual support</p></article>
            <article><h3>💡 Quick Tips</h3><p>Say how long it has lasted and how strong it is. I will ask about warning signs, like a doctor does.</p></article>
          </aside>
        </div>
      </section>
    </div>
  </main>;
}
