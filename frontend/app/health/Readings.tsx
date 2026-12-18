"use client";
import { useEffect, useState } from "react";
import LineChart from "../components/LineChart";
import { api } from "../lib/api";
import { KINDS, LEVEL, show } from "./shared";

type Props = { data: any; reload: () => void; fail: (e: any) => void; say: (t: string) => void; kind: string; setKind: (k: string) => void };
const GUIDE: Record<string, string> = {
  blood_pressure: "Sit quietly for 5 minutes, feet flat, arm resting at heart level. No tea, coffee or smoking for 30 minutes before.",
  blood_sugar: "Write down whether it was before food (fasting) or after a meal in the note.",
  weight: "Weigh at the same time each day, best in the morning after the toilet and before breakfast.",
  heart_rate: "Measure after sitting still for 5 minutes.",
  temperature: "Wait 15 minutes after a hot or cold drink before measuring in the mouth.",
  oxygen: "Keep your hand warm and still, and remove nail polish from that finger.",
};

export default function Readings({ reload, fail, say, kind, setKind }: Props) {
  const [unit, setUnit] = useState(KINDS[kind].units[0]);
  const [a, setA] = useState(""); const [b, setB] = useState("");
  const [when, setWhen] = useState(""); const [noteText, setNoteText] = useState("");
  const [more, setMore] = useState(false);
  const [trend, setTrend] = useState<any>();
  const load = (k: string) => api(`/wellbeing/readings/${k}/trend?limit=90`).then(setTrend).catch(fail);
  useEffect(() => { setUnit(KINDS[kind].units[0]); setA(""); setB(""); setTrend(undefined); load(kind); }, [kind]); // eslint-disable-line react-hooks/exhaustive-deps

  async function save(e: React.FormEvent) {
    e.preventDefault();
    try {
      const r = await api("/wellbeing/readings", { method: "POST", body: { kind, value: Number(a), value2: kind === "blood_pressure" ? Number(b) : null,
        unit: ["mmHg", "bpm", "%"].includes(unit) ? "" : unit, note: noteText, measured_at: when ? new Date(when).toISOString() : null } });
      const [word, tone] = LEVEL[r.level] || ["Saved", "ok"];
      say(`Saved: ${show(r)}. ${word}.${tone === "warn" ? " Measure again after resting, and talk to a doctor if it stays this way." : ""}${tone === "bad" ? " If you feel unwell, call 1122 or go to a hospital now." : ""}`);
      setA(""); setB(""); setWhen(""); setNoteText(""); load(kind); reload();
    } catch (e) { fail(e); }
  }

  return <div className="two-col">
    <div>
      <form className="card" onSubmit={save}><h2>Add a reading</h2>
        <div className="kind-grid" role="radiogroup" aria-label="Type of reading">{Object.entries(KINDS).map(([k, v]) => <button type="button" key={k} role="radio" aria-checked={k === kind} className={k === kind ? "on" : ""} onClick={() => setKind(k)}><span>{v.icon}</span>{v.name}</button>)}</div>
        <div className="big-entry">
          <input className="field num" type="number" step="any" inputMode="decimal" required value={a} onChange={e => setA(e.target.value)} placeholder={KINDS[kind].hint} aria-label={kind === "blood_pressure" ? "Upper number" : KINDS[kind].name} />
          {kind === "blood_pressure" && <><b>/</b><input className="field num" type="number" inputMode="numeric" required value={b} onChange={e => setB(e.target.value)} placeholder="80" aria-label="Lower number" /></>}
          {KINDS[kind].units.length > 1 ? <select className="field" value={unit} onChange={e => setUnit(e.target.value)} aria-label="Unit">{KINDS[kind].units.map(u => <option key={u}>{u}</option>)}</select> : <span className="unit">{unit}</span>}
        </div>
        <p className="small-print">💡 {GUIDE[kind]}</p>
        {more ? <div className="bar-row"><label className="stack grow">When<input className="field" type="datetime-local" value={when} max={new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16)} onChange={e => setWhen(e.target.value)} /></label>
          <label className="stack grow">Note<input className="field" value={noteText} maxLength={300} onChange={e => setNoteText(e.target.value)} placeholder={kind === "blood_sugar" ? "Before breakfast" : "Optional"} /></label></div>
          : <button type="button" className="link-btn" onClick={() => setMore(true)}>＋ Add a time or note</button>}
        <button className="auth-submit">Save {KINDS[kind].name.toLowerCase()}</button>
      </form>
    </div>
    <section className="card"><h2>{KINDS[kind].icon} {KINDS[kind].name}</h2>
      {trend?.points.length ? <><LineChart points={trend.points.map((p: any) => ({ day: p.measured_at, value: p.value, value2: p.value2 }))} unit={trend.unit} label={KINDS[kind].name} />
        <div className="stat-row"><div><small>Average</small><b>{trend.summary.average}</b></div><div><small>Lowest</small><b>{trend.summary.lowest}</b></div><div><small>Highest</small><b>{trend.summary.highest}</b></div><div><small>Readings</small><b>{trend.summary.count}</b></div></div>
        <div className="mini-list">{trend.points.slice(-8).reverse().map((p: any) => { const [word, tone] = LEVEL[p.level] || ["Saved", "ok"]; return <div className="row-item" key={p.id}>
          <span><b>{show(p)}</b> <i className={`chip ${tone}`}>{word}</i><small>{new Date(p.measured_at).toLocaleString([], { dateStyle: "medium", timeStyle: "short" })}{p.note ? ` · ${p.note}` : ""}</small></span>
          <button className="x-btn" aria-label="Delete this reading" onClick={() => confirm("Delete this reading?") && api(`/wellbeing/readings/${p.id}`, { method: "DELETE" }).then(() => { load(kind); reload(); }).catch(fail)}>✕</button></div>; })}</div></>
        : <div className="empty-box"><span>📈</span><p>No {KINDS[kind].name.toLowerCase()} readings yet. Save your first one, and your chart appears here.</p></div>}
    </section>
  </div>;
}
