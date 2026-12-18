"use client";
import { useEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import { ZONE } from "./shared";

type Props = { data: any; reload: () => void; fail: (e: any) => void; say: (t: string) => void };
const PRESETS = [["Morning", "08:00"], ["Afternoon", "14:00"], ["Evening", "20:00"], ["Night", "22:00"]];

export default function Medicines({ data, reload, fail, say }: Props) {
  const [meds, setMeds] = useState<any[]>([]);
  const [today, setToday] = useState<any>();
  const [name, setName] = useState("");
  const [how, setHow] = useState("");
  const [times, setTimes] = useState<string[]>(["08:00"]);
  const [found, setFound] = useState<any>();
  const [pair, setPair] = useState<any>();
  const [checking, setChecking] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const load = () => Promise.all([api("/wellbeing/medications").then(d => setMeds(d.medications)),
    api(`/wellbeing/medications/today?tz=${encodeURIComponent(ZONE)}`).then(setToday)]).catch(fail);
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  function typed(v: string) {
    setName(v); clearTimeout(timer.current);
    if (v.trim().length < 3) return setFound(undefined);
    timer.current = setTimeout(() => api(`/wellbeing/medicines/lookup?q=${encodeURIComponent(v.trim())}`).then(setFound).catch(() => setFound(undefined)), 450);
  }
  async function add(e: React.FormEvent) {
    e.preventDefault();
    try {
      const m = await api("/wellbeing/medications", { method: "POST", body: { name, instructions: how, times: [...new Set(times)].filter(Boolean) } });
      setName(""); setHow(""); setTimes(["08:00"]); setFound(undefined);
      say(`${m.name} added.${m.ingredients.length ? ` It contains ${m.ingredients.join(", ")}.` : ""}`); load(); reload();
    } catch (e) { fail(e); }
  }
  const dose = (d: any, status: string) => api(`/wellbeing/medications/${d.medication_id}/log`, { method: "POST", body: { day: today.day, time: d.time, status } }).then(() => { load(); reload(); }).catch(fail);
  async function check(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); const v = Object.fromEntries(new FormData(e.currentTarget)) as any;
    setChecking(true); setPair(undefined);
    try { setPair(await api("/wellbeing/interactions", { method: "POST", body: { medicines: [v.one, v.two] } })); } catch (e) { fail(e); }
    setChecking(false);
  }
  const doubles = (data?.alerts || []).filter((a: any) => a.text.includes("both contain"));

  return <div className="two-col">
    <div>
      <section className="card"><div className="card-top"><h2>Today</h2>{today?.total ? <span className="tag ok">{today.taken} of {today.total} taken</span> : null}</div>
        {today?.doses.map((d: any) => <div className="row-item" key={d.medication_id + d.time}><span><b>{d.time} · {d.name}</b><small>{d.status === "missed_or_due" ? "Due now or missed. Do not take two doses together." : d.instructions}</small></span>
          {d.status === "taken" ? <button className="tag ok" title="Tap to undo" onClick={() => dose(d, "skipped")}>✓ Taken</button> : <button className="small-btn" onClick={() => dose(d, "taken")}>Take</button>}</div>)}
        {!today?.total && <p className="small-print">Nothing planned for today.</p>}</section>
      <section className="card"><h2>My medicines</h2>
        {doubles.map((a: any, i: number) => <p key={i} className="alert-line bad"><b aria-hidden="true">⚠</b>{a.text}</p>)}
        {meds.length ? meds.map(m => <div className="row-item" key={m.id}><span><b>{m.name}</b><small>{m.times.length ? m.times.join(", ") : "When needed"}{m.instructions ? ` · ${m.instructions}` : ""}</small>
          {!!m.ingredients.length && <small className="contains">Contains: {m.ingredients.join(", ")}</small>}</span>
          <button type="button" className="x-btn" aria-label={`Remove ${m.name}`} onClick={() => confirm(`Remove ${m.name} from your list?`) && api(`/wellbeing/medications/${m.id}`, { method: "DELETE" }).then(() => { load(); reload(); }).catch(fail)}>✕</button></div>)
          : <div className="empty-box small"><p>No medicines saved yet.</p></div>}</section>
    </div>
    <div>
      <form className="card" onSubmit={add}><h2>Add a medicine</h2><p className="small-print">Write exactly what your doctor prescribed. CareSphere never suggests a medicine or a dose.</p>
        <label className="stack">Name<input className="field" list="medicine-names" value={name} onChange={e => typed(e.target.value)} required maxLength={160} placeholder="For example Panadol" autoComplete="off" /></label>
        <datalist id="medicine-names">{found?.names.map((n: string) => <option key={n} value={n} />)}</datalist>
        {found?.contains.length > 0 && <p className="contains-line">Contains: <b>{found.contains.join(", ")}</b> <small>({found.source})</small></p>}
        <label className="stack">How to take it<input className="field" value={how} onChange={e => setHow(e.target.value)} maxLength={300} placeholder="One tablet after food" /></label>
        <p className="label-line">When?</p>
        <div className="chips">{PRESETS.map(([label, t]) => <button type="button" key={t} aria-pressed={times.includes(t)} className={times.includes(t) ? "on" : ""} onClick={() => setTimes(times.includes(t) ? times.filter(x => x !== t) : [...times, t].sort())}>{label} {t}</button>)}
          <button type="button" aria-pressed={!times.length} className={!times.length ? "on" : ""} onClick={() => setTimes([])}>Only when needed</button></div>
        <div className="bar-row">{times.filter(t => !PRESETS.some(p => p[1] === t)).map(t => <input key={t} className="field" type="time" value={t} aria-label="Other time" onChange={e => setTimes(times.map(x => x === t ? e.target.value : x))} />)}
          {times.length < 6 && <button type="button" className="link-btn" onClick={() => setTimes([...times, "12:00"])}>＋ Other time</button>}</div>
        <button className="auth-submit">Add medicine</button></form>
      <form className="card" onSubmit={check}><h2>Two medicines together</h2><p className="small-print">What the official medicine labels say about each other.</p>
        <datalist id="my-medicines">{meds.map(m => <option key={m.id} value={m.name} />)}</datalist>
        <div className="bar-row"><input className="field grow" name="one" list="my-medicines" placeholder="Aspirin" aria-label="First medicine" required /><input className="field grow" name="two" list="my-medicines" placeholder="Warfarin" aria-label="Second medicine" required /></div>
        <button className="ghost-btn" disabled={checking}>{checking ? "Checking…" : "Check"}</button>
        {pair?.pairs.map((p: any, i: number) => <div key={i}>{p.findings.length ? p.findings.map((f: any, n: number) => <p key={n}>⚠ {f.text} <a href={f.url} target="_blank" rel="noreferrer">Label of {f.label}</a></p>)
          : <p>{p.labels_found.every(Boolean) ? "These two labels do not mention each other." : "A label was not found for one of these names. Please check the spelling or use the generic name."}</p>}</div>)}
        {pair && <p className="small-print">{pair.info}</p>}</form>
    </div>
  </div>;
}
