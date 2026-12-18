"use client";
import { useEffect, useRef, useState } from "react";
import { Notice } from "../components/Shell";
import { api } from "../lib/api";

export type Exercise = { id: string; name: string; equipment: string | null; muscles: string[]; also_works: string[]; steps: string[]; images: string[]; machine: string | null; video_search: string };
type Item = { id: string; slot: string; sets: number; reps: number[] | null; seconds: number[] | null; rest: number; per_side: boolean; swaps: string[] };
type SetDone = { reps: string; weight: string; done: boolean };
const isoDay = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

/** Two photos, start and end of the movement, shown in turn. */
export function Motion({ images, name }: { images: string[]; name: string }) {
  return <div className="motion">{images.slice(0, 2).map((src, i) => <img key={src} src={src} alt={i ? "" : name} loading="lazy" />)}</div>;
}

export function Guide({ e }: { e: Exercise }) {
  return <div className="guide"><p><b>Works:</b> {e.muscles.join(", ")}{e.also_works.length ? `. Also: ${e.also_works.join(", ")}` : ""}</p>
    <ol>{e.steps.map((s, i) => <li key={i}>{s}</li>)}</ol><a className="ghost-btn" href={e.video_search} target="_blank" rel="noreferrer">▶ Watch videos</a></div>;
}

export default function Workout({ day, data, onChange }: { day: any; data: any; onChange: (d: any) => void }) {
  const info: Record<string, Exercise> = data.exercises;
  const key = `gym-${isoDay(new Date())}-${day.day}`; // a swap keeps the sets already ticked
  const [log, setLog] = useState<Record<string, SetDone[]>>({});
  const [open, setOpen] = useState("");
  const [swap, setSwap] = useState("");
  const [rest, setRest] = useState<{ end: number; total: number } | null>(null);
  const [left, setLeft] = useState(0);
  const [finish, setFinish] = useState(false);
  const [feeling, setFeeling] = useState("good");
  const [note, setNote] = useState<{ text: string; error?: boolean }>({ text: "" });
  const started = useRef(0);
  const sound = useRef<AudioContext | null>(null);

  useEffect(() => { setOpen(""); setSwap(""); setFinish(false); setNote({ text: "" }); started.current = 0; try { setLog(JSON.parse(sessionStorage.getItem(key) || "{}")); } catch { setLog({}); } }, [key]);
  useEffect(() => {
    if (!rest) return;
    const tick = () => {
      const s = Math.ceil((rest.end - Date.now()) / 1000);
      setLeft(Math.max(0, s));
      if (s <= 0) {
        setRest(null); navigator.vibrate?.([200, 100, 200]);
        const ctx = sound.current;
        if (ctx) { const o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.value = 880; g.gain.setValueAtTime(0.2, ctx.currentTime); g.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.5); o.connect(g).connect(ctx.destination); o.start(); o.stop(ctx.currentTime + 0.5); }
      }
    };
    tick(); const t = setInterval(tick, 250);
    return () => clearInterval(t);
  }, [rest]);

  const rows = (e: Item): SetDone[] => log[e.id] ?? Array.from({ length: e.sets }, () => ({ reps: String((e.reps ?? e.seconds)![1]), weight: data.next[e.id]?.weight ? String(data.next[e.id].weight) : "", done: false }));
  function change(e: Item, i: number, part: Partial<SetDone>) {
    const list = rows(e).map((r, n) => n === i ? { ...r, ...part } : n > i && part.weight != null && !r.done ? { ...r, weight: part.weight } : r), all = { ...log, [e.id]: list };
    setLog(all); sessionStorage.setItem(key, JSON.stringify(all));
    if (part.done) { started.current ||= Date.now(); sound.current ??= typeof AudioContext === "undefined" ? null : new AudioContext(); setRest({ end: Date.now() + e.rest * 1000, total: e.rest }); }
  }
  const done = Object.values(log).flat().filter(s => s.done).length, total = day.rest ? 0 : day.exercises.reduce((n: number, e: Item) => n + e.sets, 0);
  async function save() {
    try {
      const exercises = day.exercises.map((e: Item) => ({ id: e.id, sets: (log[e.id] || []).filter(s => s.done).map(s => ({ reps: Math.max(0, Math.round(Number(s.reps) || 0)), weight: Math.max(0, Number(s.weight) || 0) })) })).filter((e: any) => e.sets.length);
      const r = await api("/fitness/workouts", { method: "POST", body: { day: isoDay(new Date()), title: day.title, minutes: started.current ? Math.min(300, Math.max(1, Math.round((Date.now() - started.current) / 60000))) : day.minutes, feeling, exercises } });
      sessionStorage.removeItem(key); setLog({}); setFinish(false); setRest(null);
      setNote(r.warning ? { text: r.warning, error: true } : { text: "Well done! Your workout is saved." });
      onChange(await api("/fitness/plan"));
    } catch (e: any) { setNote({ text: e.message, error: true }); }
  }
  async function change_to(old: string, to: string) {
    try { onChange(await api("/fitness/plan/swap", { method: "PUT", body: { day: day.day, old, new: to } })); setSwap(""); } catch (e: any) { setNote({ text: e.message, error: true }); }
  }
  const swaps = (e: { id: string; swaps: string[] }) => swap === e.id && <div className="swap-row">{e.swaps.map(s => <button key={s} onClick={() => change_to(e.id, s)}><img src={info[s].images[0]} alt="" loading="lazy" />{info[s].name}</button>)}</div>;

  if (day.rest) return <div className="card rest-day"><span>😴</span><h2>Rest day</h2><p>{day.tip}</p></div>;
  return <>
    <div className="day-head"><div><h2>{day.title}</h2><p>{day.exercises.length} exercises · about {day.minutes} minutes</p></div>{total > 0 && <span className="tag ok">{done} / {total} sets</span>}</div>
    <Notice error={note.error}>{note.text}</Notice>
    {!!day.warmup.length && <div className="card slim"><b>1. Warm up, 5 minutes</b><p>Walk or cycle slowly, then 10 of each: {day.warmup.map((w: string) => info[w].name.toLowerCase()).join(", ")}. Do one light set before your first exercise.</p></div>}
    {day.exercises.map((e: Item, n: number) => { const x = info[e.id], [low, high] = (e.reps ?? e.seconds)!, next = data.next[e.id];
      return <article className="card exercise" key={e.id}>
        <Motion images={x.images} name={x.name} />
        <div className="ex-main"><h3>{n + 1}. {x.name}</h3>
          <p className="ex-goal"><b>{e.sets} sets × {low} to {high}{e.seconds ? " seconds" : ""}</b>{e.per_side ? " each side" : ""} · rest {e.rest} s</p>
          <div className="labels">{x.muscles.map(m => <span key={m}>{m}</span>)}{x.equipment && x.equipment !== "body only" && <span>{x.equipment}</span>}</div>
          {next && <p className="tip">💡 {next.tip}{next.weight ? ` Try ${next.weight} kg.` : ""}</p>}
          <div className="set-list">{rows(e).map((s, i) => <div key={i} className={s.done ? "set done" : "set"}><span>Set {i + 1}</span>
            <label><input type="number" inputMode="numeric" min={0} value={s.reps} onChange={v => change(e, i, { reps: v.target.value })} aria-label={e.seconds ? "Seconds" : "Repetitions"} />{e.seconds ? "s" : "reps"}</label>
            {!e.seconds && <label><input type="number" inputMode="decimal" min={0} step="0.5" value={s.weight} placeholder="0" onChange={v => change(e, i, { weight: v.target.value })} aria-label="Weight in kilograms" />kg</label>}
            <button aria-pressed={s.done} aria-label={s.done ? "Set done" : "Mark set as done"} onClick={() => change(e, i, { done: !s.done })}>✓</button></div>)}</div>
          <div className="bar-row"><button className="ghost-btn" aria-expanded={open === e.id} onClick={() => setOpen(open === e.id ? "" : e.id)}>{open === e.id ? "Hide steps" : "How to do it"}</button>
            {!!e.swaps.length && <button className="ghost-btn" aria-expanded={swap === e.id} onClick={() => setSwap(swap === e.id ? "" : e.id)}>⇄ Swap</button>}</div>
          {swaps(e)}{open === e.id && <Guide e={x} />}</div></article>; })}
    <article className="card exercise"><Motion images={info[day.cardio.id].images} name={info[day.cardio.id].name} /><div className="ex-main"><h3>Heart and lungs: {info[day.cardio.id].name}</h3>
      <p className="ex-goal"><b>{day.cardio.minutes} minutes</b> · you should still be able to talk</p>
      {!!day.cardio.swaps.length && <button className="ghost-btn" onClick={() => setSwap(swap === day.cardio.id ? "" : day.cardio.id)}>⇄ Swap</button>}{swaps(day.cardio)}</div></article>
    <div className="card slim"><b>Cool down, 5 minutes</b><p>{info[day.stretch].name}: hold 20 to 30 seconds, 3 times, without pain.</p></div>
    {finish ? <div className="card"><h3>How did it feel?</h3><div className="choices small">{[["easy", "😀 Easy"], ["good", "🙂 Good"], ["hard", "😓 Too hard"], ["pain", "🤕 Pain"]].map(([v, l]) => <button key={v} className={feeling === v ? "on" : ""} aria-pressed={feeling === v} onClick={() => setFeeling(v)}>{l}</button>)}</div>
      <div className="bar-row"><button className="ghost-btn" onClick={() => setFinish(false)}>Back</button><button className="auth-submit" onClick={save}>Save workout</button></div></div>
      : <button className="auth-submit" disabled={!done} onClick={() => setFinish(true)}>{done ? "Finish workout →" : "Tick your sets as you do them"}</button>}
    {rest && <div className="rest-bar" role="timer"><i style={{ width: `${(left / rest.total) * 100}%` }} /><span>Rest <b>{Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}</b></span>
      <button onClick={() => setRest({ end: rest.end + 15000, total: rest.total + 15 })}>+15 s</button><button onClick={() => setRest(null)}>Skip</button></div>}
  </>;
}
