"use client";
import { useMemo, useRef, useState } from "react";
import { Notice } from "../components/Shell";

type Option = { value: any; label: string };
export type Question = { key: string; type: "one" | "many" | "number" | "days" | "yesno"; title: string; help?: string; options?: Option[]; unit?: string; min?: number; max?: number; optional?: boolean; only_if_medical?: boolean; medical?: string[] };
type Answers = Record<string, any>;

// Questions shown together. A new question from the server gets its own step.
const STEPS = [["goal"], ["sex", "age"], ["height_cm", "weight_kg", "target_kg"], ["conditions"], ["screening", "doctor_agreed"], ["level", "place"], ["days", "minutes"], ["activity"], ["diet", "allergies", "ramadan"]];
const ICONS: Record<string, string> = { muscle: "💪", gain: "📈", lose: "🔥", strength: "🏋️", fit: "🏃", health: "❤️", male: "👨", female: "👩", gym: "🏢", dumbbells: "🏠", bodyweight: "🤸", low: "🪑", light: "🚶", active: "👷" };
const START: Answers = { conditions: [], screening: [], allergies: [], days: [0, 1, 3, 4], minutes: 45, doctor_agreed: false, ramadan: false };

export default function Interview({ questions, known, onDone, onCancel }: { questions: Question[]; known: Answers; onDone: (a: Answers) => Promise<void>; onCancel?: () => void }) {
  const [a, setA] = useState<Answers>({ ...START, ...known });
  const [step, setStep] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [feet, setFeet] = useState(false);
  const top = useRef<HTMLDivElement>(null);
  const steps = useMemo(() => {
    const by = Object.fromEntries(questions.map(q => [q.key, q])), grouped = new Set(STEPS.flat());
    return [...STEPS.map(keys => keys.map(k => by[k]).filter(Boolean)), ...questions.filter(q => !grouped.has(q.key)).map(q => [q])].filter(s => s.length);
  }, [questions]);
  const set = (key: string, value: any) => { setA(x => ({ ...x, [key]: value })); setError(""); };
  const medical = (q: Question) => a.screening.length > 0 || a.conditions.some((c: string) => q.medical?.includes(c));
  const visible = steps[step].filter(q => !q.only_if_medical || medical(q));
  const bmi = a.height_cm >= 120 && a.weight_kg >= 30 ? a.weight_kg / (a.height_cm / 100) ** 2 : 0;

  function problem(): string {
    for (const q of visible) {
      const v = a[q.key];
      if (q.type === "number") {
        if (v == null || v === "") { if (!q.optional) return `${q.title} Please fill this in.`; }
        else if (v < q.min! || v > q.max!) return `${q.title} Please enter a number from ${q.min} to ${q.max}${q.unit ? ` ${q.unit}` : ""}.`;
      }
      if (q.type === "one" && v == null) return "Please choose one answer.";
      if (q.type === "days" && (v.length < q.min! || v.length > q.max!)) return `Please choose ${q.min} to ${q.max} days.`;
    }
    return "";
  }
  async function next() {
    const p = problem();
    if (p) return setError(p);
    if (step < steps.length - 1) { setStep(step + 1); top.current?.scrollIntoView({ block: "start", behavior: "smooth" }); return; }
    setBusy(true);
    try { await onDone({ ...a, target_kg: a.target_kg || null }); } catch (e: any) { setError(e.message); setBusy(false); }
  }
  const toggle = (key: string, v: any) => set(key, a[key].includes(v) ? a[key].filter((x: any) => x !== v) : [...a[key], v]);

  function field(q: Question) {
    if (q.type === "number") return <div className="num-field">
      {q.key === "height_cm" && feet ? <><input className="field num" type="number" inputMode="numeric" aria-label="Feet" placeholder="ft" min={3} max={7} value={a.height_cm ? Math.floor(Math.round(a.height_cm / 2.54) / 12) : ""} onChange={e => set("height_cm", Math.round((Number(e.target.value) * 12 + (a.height_cm ? Math.round(a.height_cm / 2.54) % 12 : 0)) * 25.4) / 10)} /> ft
        <input className="field num" type="number" inputMode="numeric" aria-label="Inches" placeholder="in" min={0} max={11} value={a.height_cm ? Math.round(a.height_cm / 2.54) % 12 : ""} onChange={e => set("height_cm", Math.round((Math.floor(Math.round((a.height_cm || 0) / 2.54) / 12) * 12 + Math.min(11, Number(e.target.value))) * 25.4) / 10)} /> in</>
        : <><input id={q.key} className="field num" type="number" inputMode="decimal" step="any" min={q.min} max={q.max} value={a[q.key] ?? ""} onChange={e => set(q.key, e.target.value === "" ? null : Number(e.target.value))} /> {q.unit}</>}
      {q.key === "height_cm" && <button type="button" className="plain-btn" onClick={() => setFeet(!feet)}>{feet ? "Use cm" : "Use feet"}</button>}</div>;
    if (q.type === "yesno") return <div className="choices small">{[[true, "Yes"], [false, "No"]].map(([v, l]) => <button type="button" key={String(v)} className={a[q.key] === v ? "on" : ""} aria-pressed={a[q.key] === v} onClick={() => set(q.key, v)}>{l}</button>)}</div>;
    const many = q.type !== "one";
    return <div className={q.type === "days" ? "choices days" : many ? "choices small" : "choices"}>
      {q.type === "many" && <button type="button" className={a[q.key].length ? "" : "on"} aria-pressed={!a[q.key].length} onClick={() => set(q.key, [])}>None</button>}
      {q.options!.map(o => { const on = many ? a[q.key].includes(o.value) : a[q.key] === o.value;
        return <button type="button" key={o.value} className={on ? "on" : ""} aria-pressed={on} onClick={() => many ? toggle(q.key, o.value) : set(q.key, o.value)}>{!many && ICONS[o.value] && <span>{ICONS[o.value]}</span>}{o.label}</button>; })}</div>;
  }

  return <div className="interview card" ref={top}>
    <div className="steps"><i style={{ width: `${((step + 1) / steps.length) * 100}%` }} /></div><small>Step {step + 1} of {steps.length}</small>
    {visible.map(q => <fieldset key={q.key}><legend>{q.title}{q.optional && <small> (optional)</small>}</legend>{q.help && <p className="small-print">{q.help}</p>}{field(q)}</fieldset>)}
    {visible.some(q => q.key === "weight_kg") && bmi > 0 && <p className="bmi-line">Body mass index: <b>{bmi.toFixed(1)}</b></p>}
    <Notice error>{error}</Notice>
    <div className="bar-row">{step > 0 ? <button className="ghost-btn" onClick={() => { setStep(step - 1); setError(""); }}>← Back</button> : onCancel && <button className="ghost-btn" onClick={onCancel}>Cancel</button>}
      <button className="auth-submit" onClick={next} disabled={busy}>{busy ? "Making your plan…" : step < steps.length - 1 ? "Next →" : "Make my plan →"}</button></div>
  </div>;
}
