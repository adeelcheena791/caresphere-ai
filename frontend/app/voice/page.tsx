"use client";
import { useEffect, useRef, useState } from "react";
import Sidebar, { Header, useGuard } from "../components/Sidebar";
import AvatarStage from "../components/AvatarStage";
import PlacesMap, { type Place } from "../components/PlacesMap";
import type { AvatarState } from "../components/avatarProvider";
import { LipSync } from "../components/lipsync";
import { CODES, Speaker, findVoice } from "../components/speech";
import { api, whereAmI } from "../lib/api";

type Msg = { role: "user" | "assistant"; text: string; time: string; places?: Place[]; center?: { lat: number; lon: number }; link?: string };
const now = () => new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
const LANGS = [["en", "English"], ["ur", "اردو"], ["hi", "हिन्दी"]] as const;
const HELLO: Record<string, string> = {
  en: "Hello! How are you feeling today?", ur: "السلام علیکم! آج آپ کی طبیعت کیسی ہے؟", hi: "नमस्ते! आज आपकी तबीयत कैसी है?" };
const IDEAS: Record<string, string[]> = {
  en: ["I have a headache", "Find the nearest hospital", "What is my workout today?"],
  ur: ["میرے سر میں درد ہے", "قریبی ہسپتال تلاش کریں", "مجھے نیند نہیں آتی"],
  hi: ["मेरे सिर में दर्द है", "नजदीकी अस्पताल ढूंढो", "मुझे नींद नहीं आती"] };

export default function Voice() {
  useGuard();
  const [state, setState] = useState<AvatarState>("idle");
  const [subtitle, setSubtitle] = useState(HELLO.en);
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [voiceName, setVoiceName] = useState("");
  const [lang, setLang] = useState("en");
  const [muted, setMuted] = useState(false);
  const [handsFree, setHandsFree] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const lips = useRef<LipSync | null>(null);
  const speaker = useRef<Speaker | null>(null);
  const rec = useRef<any>(null);
  const busy = useRef(false);
  const scroll = useRef<HTMLDivElement>(null);
  const conversation = useRef<string | undefined>(undefined);
  const again = useRef(false); // listen again after the answer
  const alive = useRef(true);
  lips.current ??= new LipSync();

  useEffect(() => {
    alive.current = true;
    speaker.current = new Speaker(lips.current!);
    const saved = localStorage.getItem("cs_lang");
    if (saved && HELLO[saved]) { setLang(saved); setSubtitle(HELLO[saved]); }
    const synth = window.speechSynthesis;
    const load = () => setVoices(synth.getVoices());
    if (synth) { load(); synth.addEventListener?.("voiceschanged", load); }
    return () => { alive.current = false; synth?.removeEventListener?.("voiceschanged", load); speaker.current?.stop(); try { rec.current?.abort(); } catch {} };
  }, []);
  useEffect(() => { scroll.current?.scrollTo({ top: scroll.current.scrollHeight, behavior: "smooth" }); }, [msgs, state]);

  const add = (m: Omit<Msg, "time">) => setMsgs(list => [...list, { ...m, time: now() }]);

  function changeLang(l: string) {
    setLang(l); setVoiceName(""); localStorage.setItem("cs_lang", l);
    setSubtitle(voices.length && !findVoice(voices, l) ? "Your device has no voice for this language. You can still talk or type, and I will answer in text." : HELLO[l]);
  }

  function speak(text: string, language: string) {
    const voice = findVoice(voices, language, voiceName) || (language === "roman_ur" ? findVoice(voices, "hi") : undefined);
    const finish = () => { if (!alive.current) return; setState("idle"); if (again.current) setTimeout(() => alive.current && again.current && listen(), 350); };
    if (muted || !window.speechSynthesis || (voices.length && !voice && language !== "en")) { setSubtitle(text); finish(); return; }
    setState("speaking");
    speaker.current!.say(text, language, voice, { piece: setSubtitle, end: finish });
  }
  function stopSpeaking() { again.current = false; speaker.current?.stop(); setState("interrupted"); }

  async function ask(text: string, place: object = {}) {
    const q = text.trim();
    if (!q || busy.current) return;
    busy.current = true;
    speaker.current?.stop(); setState("processing"); setSubtitle(q);
    if (!Object.keys(place).length) add({ role: "user", text: q });
    try {
      const d = await api("/rag/ask", { method: "POST", body: { question: q, conversation_id: conversation.current, ...place } });
      if (!alive.current) return;
      if (d.conversation_id) conversation.current = d.conversation_id;
      busy.current = false;
      if (d.needs_location) {
        const here = await whereAmI();
        if (here) return ask(q, here);
      }
      const answer = String(d.answer || "");
      add({ role: "assistant", text: answer, places: d.places, center: d.center, link: d.link });
      speak(answer, d.language || lang);
    } catch (e: any) {
      busy.current = false; again.current = false; setState("error"); setSubtitle(e.message); add({ role: "assistant", text: e.message });
    }
  }

  function listen() {
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) { setState("error"); setSubtitle("This browser cannot listen. Please use Chrome or Edge, or type your question."); return; }
    speaker.current?.stop(); try { rec.current?.abort(); } catch {}
    again.current = handsFree;
    const r = rec.current = new SR();
    r.lang = CODES[lang]; r.interimResults = true; r.maxAlternatives = 1;
    let heard = "", failed = false;
    setState("listening"); setSubtitle("I'm listening… speak now.");
    r.onresult = (e: any) => { heard = Array.from(e.results as any[]).map(x => x[0].transcript).join(" "); setSubtitle(heard); };
    r.onerror = (e: any) => {
      if (e.error === "aborted") return;
      failed = true; again.current = false; setState("error");
      setSubtitle(e.error === "not-allowed" ? "The microphone is blocked. Please allow it in your browser and try again." :
        e.error === "no-speech" ? "I did not hear anything. Tap the microphone and speak again." :
        e.error === "network" ? "Listening needs the internet. Please check your connection." : "Listening stopped. Please tap the microphone again.");
    };
    r.onend = () => { if (rec.current !== r || failed) return; if (heard.trim()) ask(heard); else { setState("idle"); setSubtitle(HELLO[lang]); } };
    try { r.start(); } catch { setState("error"); setSubtitle("Listening could not start. Please try again."); }
  }
  function micTap() {
    if (state === "speaking") return stopSpeaking();
    if (state === "listening") { try { rec.current?.stop(); } catch {} return; }
    if (state !== "processing") listen();
  }
  function end() {
    again.current = false; speaker.current?.stop(); const r = rec.current; rec.current = null; try { r?.abort(); } catch {}
    busy.current = false; conversation.current = undefined; setMsgs([]); setState("idle"); setSubtitle("Conversation ended. Tap the microphone whenever you are ready.");
  }

  const pill = { speaking: "Speaking…", listening: "Listening…", processing: "Thinking…", error: "Please try again" }[state as string] || "Online";
  const fitting = voices.filter(v => v.lang.toLowerCase().startsWith(lang));
  const waves = <span className="va-wave" aria-hidden="true">{[1, 2, 3, 4, 5].map(i => <i key={i} />)}</span>;
  const langSelect = <select aria-label="Language" value={lang} onChange={e => changeLang(e.target.value)}>{LANGS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>;
  const voiceSelect = <select aria-label="Voice" value={voiceName} onChange={e => setVoiceName(e.target.value)}><option value="">{fitting.length ? "Best voice" : "No voice installed"}</option>
    {fitting.map(v => <option key={v.name} value={v.name}>{v.name}</option>)}</select>;

  return <main className="auth-shell">
    <Header>{langSelect}</Header>
    <div className="dash-body">
      <Sidebar current="Speaking Avatar" />
      <section className="voice-main">
        <div className="va-grid">
          <div className={`va-stage ${state}`}>
            <AvatarStage state={state} lips={lips} />
            <span className="va-live"><i /> LIVE</span>
            <span className="va-pill">{waves}{pill}</span>
            <p className="va-subtitle" dir="auto" aria-live="polite">{waves}<span>{subtitle}</span></p>
          </div>
          <aside className="va-side">
            <div className="va-head"><span className="va-head-wave" aria-hidden="true">{[1, 2, 3, 4, 5, 6, 7].map(i => <i key={i} />)}</span>
              <div><b>CareSphere AI</b><small>Your AI Health Assistant</small></div></div>
            <div className="va-msgs" ref={scroll}>
              {!msgs.length && <div className="va-msg assistant" dir="auto"><p>{HELLO[lang]}</p></div>}
              {msgs.map((m, i) => <div key={i} className={`va-msg ${m.role}`} dir="auto"><p>{m.text}</p>
                {!!m.places?.length && m.center && <PlacesMap center={m.center} places={m.places} height={200} />}
                {m.link && <a className="chip-link" href={m.link}>Open Gym Coach →</a>}<small>{m.time}</small></div>)}
              {state === "processing" && <div className="va-msg assistant"><p>● ● ●</p></div>}
            </div>
            <div className="idea-row">{IDEAS[lang].map(q => <button key={q} type="button" dir="auto" onClick={() => ask(q)}>{q}</button>)}</div>
            <form className="va-input" onSubmit={e => { e.preventDefault(); const t = input; setInput(""); ask(t); }}>
              <input value={input} onChange={e => setInput(e.target.value)} placeholder="Type your question..." aria-label="Type your question" dir="auto" />
              <button type="submit" aria-label="Send">➤</button></form>
          </aside>
        </div>
        <div className="va-controls">
          <div className="va-left"><label className="va-select">🌐{langSelect}</label><label className="va-select">🔊{voiceSelect}</label></div>
          <div className="va-mic-wrap">
            <button type="button" className={`va-mic ${state}`} aria-label={state === "speaking" ? "Stop speaking" : "Tap to speak"} onClick={micTap}>
              <svg viewBox="0 0 24 24" width="40" height="40" fill="none" stroke="#fff" strokeWidth="1.8" strokeLinecap="round"><rect x="9" y="2.5" width="6" height="11" rx="3" fill="#fff" stroke="none" /><path d="M5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21M8.5 21h7" /></svg></button>
            <small>{state === "speaking" ? "Tap to Stop" : state === "listening" ? "Tap when done" : "Tap to Speak"}</small></div>
          <div className="va-btns">
            <button type="button" aria-pressed={muted} onClick={() => { if (!muted) { speaker.current?.stop(); setState("idle"); } setMuted(!muted); }}><span>{muted ? "🔇" : "🔊"}</span><small>{muted ? "Unmute" : "Mute"}</small></button>
            <button type="button" className="va-end" onClick={end}><span>📞</span><small>End</small></button>
            <button type="button" onClick={() => setShowSettings(true)}><span>⚙</span><small>Settings</small></button>
          </div>
        </div>
      </section>
    </div>
    {showSettings && <div className="va-modal-backdrop" role="dialog" aria-modal="true" aria-label="Voice and language settings" onClick={() => setShowSettings(false)}>
      <div className="va-modal" onClick={e => e.stopPropagation()}>
        <button type="button" className="va-modal-close" aria-label="Close settings" onClick={() => setShowSettings(false)}>✕</button>
        <h2>Voice &amp; Language</h2>
        <label>Language{langSelect}</label><label>Voice{voiceSelect}</label>
        <label className="check-row"><input type="checkbox" checked={handsFree} onChange={e => setHandsFree(e.target.checked)} /> Keep the conversation going: listen again after every answer</label>
        <button type="button" className="auth-submit" onClick={() => { setShowSettings(false); speak(HELLO[lang], lang); }}>▶ Test Voice</button>
        <h3>Quick Tips</h3>
        <ul className="va-tips"><li>Speak clearly and naturally.</li><li>Ask one question at a time.</li><li>Tap the microphone to interrupt me.</li>
          <li>Urdu and Hindi voices depend on your device. Microsoft Edge has natural voices for both.</li></ul>
      </div></div>}
  </main>;
}
