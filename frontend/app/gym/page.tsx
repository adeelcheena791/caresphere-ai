"use client";
import { useEffect, useRef, useState } from "react";
import Shell, { Notice } from "../components/Shell";
import LineChart from "../components/LineChart";
import { api } from "../lib/api";
import Interview, { type Question } from "./Interview";
import Workout, { Guide, Motion, type Exercise } from "./Workout";

const TABS = [["plan", "📅 My week"], ["food", "🍽 Food plan"], ["progress", "📈 Progress"], ["machines", "🏋️ Machines"], ["exercises", "🔎 All exercises"]] as const;

function Analysis({ data }: { data: any }) {
  const a = data.plan.analysis;
  const tiles = [["Goal", a.goal_label], ["Body mass index", a.bmi + (a.bmi_category ? ` · ${a.bmi_category}` : "")], a.healthy_weight_kg && ["Healthy weight for you", `${a.healthy_weight_kg[0]} to ${a.healthy_weight_kg[1]} kg`],
    a.energy_target && ["Energy a day", `${a.energy_target} kcal`], a.protein_g && ["Protein a day", `${a.protein_g} g`], a.water_l && ["Water a day", `${a.water_l} litres`],
    a.weeks_to_target && ["To reach your target", `about ${a.weeks_to_target} weeks`], ["This week", `${data.streak.this_week} of ${data.streak.planned} workouts`]].filter(Boolean) as [string, string][];
  return <><div className="tiles">{tiles.map(([k, v]) => <div key={k}><small>{k}</small><b>{v}</b></div>)}</div>{a.notes.map((n: string) => <Notice key={n}>{n}</Notice>)}</>;
}

function Food({ plan }: { plan: any }) {
  const [day, setDay] = useState((new Date().getDay() + 6) % 7);
  const kidney = !plan.food, f = plan.food?.week[day];
  return <>{plan.advice.filter((x: any) => x.food).map((x: any) => <div className="card slim" key={x.title}><b>{x.title}</b><p>{x.food}</p></div>)}
    {kidney ? <div className="empty-box"><span>🍽</span><p>{plan.advice.some((x: any) => x.title === "Kidney disease") ? "Your food plan should come from your doctor or dietitian." : "Eat three good meals and one or two snacks: eggs, milk, lentils, roti or rice, vegetables and fruit."}</p></div> : <>
      <DayTabs plan={plan} day={day} onPick={setDay} plain />
      <div className="day-head"><div><h2>{plan.week[day].name}</h2><p>{f.kcal} kcal · {f.protein} g protein</p></div></div>
      <div className="meal-grid">{f.meals.map((m: any) => <article className="card" key={m.slot}><small>{m.meal}</small><h3>{m.title}</h3><ul>{m.items.map((i: any) => <li key={i.food}><span>{i.food}</span><b>{i.amount}</b></li>)}</ul><p className="small-print">{m.kcal} kcal · {m.protein} g protein</p></article>)}</div>
      <details className="card"><summary><b>🛒 Shopping list for the week</b></summary><ul className="shop">{plan.food.shopping.map((i: any) => <li key={i.food}><span>{i.food}</span><b>{i.amount}</b></li>)}</ul></details>
      <p className="small-print">Amounts are estimates. {plan.food.source} Use little oil and salt, and eat more or less as your weight changes.</p></>}</>;
}

function DayTabs({ plan, day, onPick, plain }: { plan: any; day: number; onPick: (d: number) => void; plain?: boolean }) {
  const today = (new Date().getDay() + 6) % 7, row = useRef<HTMLDivElement>(null);
  useEffect(() => { const r = row.current, b = r?.children[day] as HTMLElement | undefined; if (r && b) r.scrollLeft = b.offsetLeft - r.offsetLeft - (r.clientWidth - b.clientWidth) / 2; }, [day]);
  return <div ref={row} className="day-tabs" role="tablist" aria-label="Days">{plan.week.map((d: any) => <button key={d.day} role="tab" aria-selected={d.day === day} className={`${d.day === day ? "on" : ""}${d.rest && !plain ? " rest" : ""}`} onClick={() => onPick(d.day)}>
    <small>{d.name.slice(0, 3)}{d.day === today ? " •" : ""}</small>{!plain && <b>{d.rest ? "Rest" : d.title}</b>}</button>)}</div>;
}

function Progress({ data, onChange }: { data: any; onChange: (d: any) => void }) {
  const [kg, setKg] = useState(""), [error, setError] = useState("");
  async function weigh(e: React.FormEvent) {
    e.preventDefault(); setError("");
    try { await api("/wellbeing/readings", { method: "POST", body: { kind: "weight", value: Number(kg), unit: "kg" } }); setKg(""); onChange(await api("/fitness/plan")); } catch (e: any) { setError(e.message); }
  }
  return <div className="two-col"><div className="card"><h2>Body weight</h2><form className="bar-row" onSubmit={weigh}><input className="field num" type="number" step="0.1" min={30} max={250} required value={kg} onChange={e => setKg(e.target.value)} placeholder="kg" aria-label="Weight today in kg" /><button className="small-btn">Save today&apos;s weight</button></form><Notice error>{error}</Notice>
      {data.weight && <LineChart points={data.weight.points.map((p: any) => ({ day: p.day, value: p.kg }))} unit="kg" label="Body weight" target={data.plan.analysis.target_kg} />}<p>{data.weight?.text || "Weigh yourself once a week, in the morning. After two weeks I will tell you if food or training should change."}</p></div>
    <div className="card"><h2>Workout diary</h2><p>{data.streak.total} workouts saved · {data.streak.weeks} full {data.streak.weeks === 1 ? "week" : "weeks"} in a row</p>
      {data.workouts.slice(0, 12).map((w: any) => <div className="row-item" key={w.id}><span><b>{w.title || "Workout"}</b><small>{new Date(w.day + "T12:00").toLocaleDateString()} · {w.minutes} min · {w.feeling}</small></span>
        <button className="x-btn" aria-label="Delete this workout" onClick={async () => { if (confirm("Delete this workout?")) { await api(`/fitness/workouts/${w.id}`, { method: "DELETE" }).catch(() => undefined); onChange(await api("/fitness/plan")); } }}>✕</button></div>)}
      {!data.workouts.length && <p className="small-print">Your finished workouts appear here.</p>}
      <h3>The next four weeks</h3><ol className="month">{data.plan.month.map((m: any) => <li key={m.week}>{m.text}</li>)}</ol></div></div>;
}

function Machines() {
  const [list, setList] = useState<any[]>([]), [q, setQ] = useState(""), [error, setError] = useState("");
  useEffect(() => { api("/fitness/machines").then(d => setList(d.machines)).catch(e => setError(e.message)); }, []);
  const words = q.toLowerCase().split(/\s+/).filter(Boolean), shown = list.filter(m => words.every(w => `${m.name} ${m.trains} ${m.also.join(" ")}`.toLowerCase().includes(w)));
  return <><input className="field wide" type="search" value={q} onChange={e => setQ(e.target.value)} placeholder="🔍 Machine or muscle, e.g. chest" aria-label="Search machines" /><Notice error>{error}</Notice>
    <div className="machine-grid">{shown.map(m => <article className="card" key={m.key}><Motion images={m.images} name={m.name} /><h3>{m.name}</h3><div className="labels"><span>{m.trains}</span></div><p>{m.why}</p>
      <details><summary>How to use it</summary><p><b>Set up:</b> {m.setup}</p><p><b>Move:</b> {m.use}</p><p className="tip">⚠ <b>Common mistake:</b> {m.mistake}</p></details></article>)}</div></>;
}

function Exercises() {
  const [q, setQ] = useState(""), [muscle, setMuscle] = useState(""), [tool, setTool] = useState(""), [data, setData] = useState<any>(), [open, setOpen] = useState<Exercise | null>(null), [error, setError] = useState("");
  const request = useRef(0);
  async function load(more = false) {
    const id = ++request.current;
    try { const d = await api(`/fitness/exercises?q=${encodeURIComponent(q)}&muscle=${encodeURIComponent(muscle)}&equipment=${encodeURIComponent(tool)}&offset=${more ? data.exercises.length : 0}`);
      if (id === request.current) { setError(""); setData(more ? { ...d, exercises: [...data.exercises, ...d.exercises] } : d); } } catch (e: any) { if (id === request.current) setError(e.message); }
  }
  useEffect(() => { const t = setTimeout(load, 250); return () => clearTimeout(t); }, [q, muscle, tool]);
  const pick = (value: string, set: (v: string) => void, label: string, options: string[] = []) => <select className="field" value={value} onChange={e => set(e.target.value)} aria-label={label}><option value="">{label}</option>{options.map(o => <option key={o}>{o}</option>)}</select>;
  return <><div className="bar-row"><input className="field grow" type="search" value={q} onChange={e => setQ(e.target.value)} placeholder="🔍 Exercise name" aria-label="Search exercises" />{pick(muscle, setMuscle, "All muscles", data?.muscles)}{pick(tool, setTool, "All equipment", data?.equipment)}</div>
    <Notice error>{error}</Notice>{data && <p className="small-print">{data.total} exercises. If you have a health condition, use the ones in your own plan.</p>}
    <div className="ex-grid">{data?.exercises.map((e: Exercise) => <button key={e.id} onClick={() => setOpen(e)}><Motion images={e.images} name={e.name} /><b>{e.name}</b><small>{e.muscles.join(", ")}</small></button>)}</div>
    {data && data.exercises.length < data.total && <button className="ghost-btn center" onClick={() => load(true)}>Show more</button>}
    {open && <div className="va-modal-backdrop" role="dialog" aria-modal="true" aria-label={open.name} onClick={() => setOpen(null)}><div className="va-modal reader" onClick={e => e.stopPropagation()}><button className="va-modal-close" aria-label="Close" onClick={() => setOpen(null)}>✕</button><h2>{open.name}</h2><Motion images={open.images} name={open.name} /><Guide e={open} /></div></div>}</>;
}

export default function Gym() {
  const [data, setData] = useState<any>(null);
  const [form, setForm] = useState<{ questions: Question[]; answers: any } | null>(null);
  const [tab, setTab] = useState("plan");
  const [day, setDay] = useState((new Date().getDay() + 6) % 7);
  const [error, setError] = useState("");
  useEffect(() => {
    const t = new URLSearchParams(window.location.search).get("tab"); if (t && TABS.some(x => x[0] === t)) setTab(t);
    api("/fitness/plan").then(setData).catch(e => setError(e.message));
  }, []);
  const ask = () => api("/fitness/interview").then(setForm).catch(e => setError(e.message));
  const plan = data?.plan, guide = tab === "machines" || tab === "exercises";
  return <Shell current="Gym Coach" title="Gym Coach" text="Your weekly training and food plan, made from your own answers.">
    <Notice error>{error}</Notice>
    {form ? <Interview questions={form.questions} known={form.answers} onCancel={() => setForm(null)} onDone={async a => { setData(await api("/fitness/plan", { method: "POST", body: a })); setForm(null); setTab("plan"); window.scrollTo(0, 0); }} /> : data && <>
      {!plan && <div className="card gym-start"><div><h2>Let&apos;s make your plan</h2><p>I ask a few questions about your body, health, goal and free days. Then you get:</p>
        <ul><li>Two muscle groups for each training day</li><li>The machines to use, with moving photos and steps</li><li>Sets, repetitions, rest times and weights that grow with you</li><li>A 7-day food plan with everyday foods</li><li>Exercises left out when they could hurt you</li></ul>
        <button className="auth-submit" onClick={ask}>Start the interview →</button></div></div>}
      <div className="pills scroll" role="group" aria-label="Sections">{TABS.filter(t => plan || t[0] === "machines" || t[0] === "exercises").map(([k, l]) => <button key={k} className={tab === k ? "on" : ""} aria-pressed={tab === k} onClick={() => setTab(k)}>{l}</button>)}</div>
      {plan && tab === "plan" && <>
        {plan.status === "doctor_first" && <div className="alert-box"><b>Please see a doctor before hard training.</b><p>Because of: {plan.doctor_reasons.join(", ")}. Until then your plan has gentle movement only. When your doctor agrees, change your answers to get the full plan.</p></div>}
        <Analysis data={data} /><DayTabs plan={plan} day={day} onPick={setDay} />
        <Workout key={day} day={plan.week[day]} data={data} onChange={setData} />
        {!plan.week[day].rest && <p className="small-print">{plan.effort} {plan.stop_signs} {plan.training_time}</p>}
        {plan.advice.map((x: any) => <div className="card slim" key={x.title}><b>{x.title}</b><p>{x.training}</p></div>)}
        {!!plan.left_out.length && <details className="card"><summary><b>Left out to keep you safe ({plan.left_out.length})</b></summary><ul>{plan.left_out.map((x: any) => <li key={x.name}>{x.name}: {x.reason}</li>)}</ul></details>}
        <div className="bar-row"><button className="ghost-btn" onClick={ask}>✎ Change my answers</button><button className="ghost-btn" onClick={() => window.print()}>🖨 Print</button>
          <button className="ghost-btn" onClick={async () => { if (confirm("Delete your gym plan? Your workout diary stays.")) { await api("/fitness/plan", { method: "DELETE" }); setData({ plan: null }); } }}>Delete plan</button></div></>}
      {plan && tab === "food" && <Food plan={plan} />}{plan && tab === "progress" && <Progress data={data} onChange={setData} />}
      {tab === "machines" && <Machines />}{tab === "exercises" && <Exercises />}
      <p className="small-print">{data.info || "General fitness guidance, not medical advice."} {(guide || plan) && <>Exercise photos: <a href="https://github.com/yuhonas/free-exercise-db" target="_blank" rel="noreferrer">Free Exercise DB</a>.</>}</p></>}
  </Shell>;
}
