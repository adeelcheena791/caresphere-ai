"use client";
import { api } from "../lib/api";
import { KINDS, LEVEL, ago } from "./shared";
import CheckIn from "./CheckIn";
import Air from "./Air";

type Props = { data: any; reload: () => void; fail: (e: any) => void; say: (t: string) => void; go: (tab: any, kind?: string) => void };

export default function Today({ data, reload, fail, say, go }: Props) {
  if (!data) return <div className="card"><p>Loading your day…</p></div>;
  const meds = data.medicines, missing = Object.keys(KINDS).filter(k => !data.readings.some((r: any) => r.kind === k));
  const dose = (d: any, status: string) => api(`/wellbeing/medications/${d.medication_id}/log`, { method: "POST", body: { day: meds.day, time: d.time, status } }).then(reload).catch(fail);
  const next = meds.doses.find((d: any) => d.status !== "taken");

  return <div className="health-today">
    {!!data.alerts.length && <section aria-label="Things to look at" className="alerts">
      {data.alerts.map((a: any, i: number) => <p key={i} className={`alert-line ${a.level}`}><b aria-hidden="true">{a.level === "bad" ? "⚠" : a.level === "warn" ? "●" : "💡"}</b>{a.text}</p>)}</section>}

    <div className="today-grid">
      <CheckIn data={data} reload={reload} fail={fail} say={say} />
      <div>
        <section className="card"><div className="card-top"><h2>Medicines today</h2>{meds.total > 0 && <span className="tag ok">{meds.taken} of {meds.total} taken</span>}</div>
          {meds.total ? <>
            <div className="progress" aria-hidden="true"><i style={{ width: `${(100 * meds.taken) / meds.total}%` }} /></div>
            {meds.doses.slice(0, 5).map((d: any) => <div className="row-item" key={d.medication_id + d.time}><span><b>{d.time} · {d.name}</b><small>{d.status === "missed_or_due" ? "Due now or missed" : d.instructions}</small></span>
              {d.status === "taken" ? <button className="tag ok" title="Tap to undo" onClick={() => dose(d, "skipped")}>✓ Taken</button> : <button className="small-btn" onClick={() => dose(d, "taken")}>Take</button>}</div>)}
            {meds.doses.length > 5 && <button className="link-btn" onClick={() => go("medicines")}>See all {meds.doses.length} doses →</button>}
            {!next && <p className="good-line">All done for today. Well done!</p>}
            <Week days={data.adherence.days} percent={data.adherence.percent} />
          </> : <div className="empty-box small"><p>No medicines planned for today.</p><button className="ghost-btn" onClick={() => go("medicines")}>＋ Add a medicine</button></div>}
        </section>
        <Air fail={fail} />
      </div>
    </div>

    <section className="card"><div className="card-top"><h2>Latest readings</h2><button className="ghost-btn" onClick={() => go("readings")}>＋ Add a reading</button></div>
      <div className="reading-tiles">
        {data.readings.map((r: any) => { const [word, tone] = LEVEL[r.level] || ["Saved", "ok"]; return <button key={r.kind} className={`reading-tile ${tone}`} onClick={() => go("readings", r.kind)}>
          <span className="rt-name">{KINDS[r.kind].icon} {KINDS[r.kind].name}</span><b>{r.show}</b>
          <span className="rt-foot"><i className={`chip ${tone}`}>{word}</i>{r.change ? <i className="change">{r.change > 0 ? "▲" : "▼"} {Math.abs(r.change)}</i> : null}</span><small>{ago(r.measured_at)}</small></button>; })}
        {missing.map(k => <button key={k} className="reading-tile add" onClick={() => go("readings", k)}><span className="rt-name">{KINDS[k].icon} {KINDS[k].name}</span><b>＋</b><small>Not measured yet</small></button>)}
      </div></section>
  </div>;
}

function Week({ days, percent }: { days: any[]; percent: number | null }) {
  if (percent == null) return null;
  return <div className="week-dots"><span>Last 7 days: <b>{percent}%</b> of doses taken</span>
    <div>{days.map(d => { const part = d.planned ? d.taken / d.planned : null; return <i key={d.day} title={`${new Date(d.day + "T12:00").toLocaleDateString([], { weekday: "short" })}: ${d.taken} of ${d.planned}`}
      className={part == null ? "none" : part >= 1 ? "full" : part > 0 ? "part" : "zero"}>{new Date(d.day + "T12:00").toLocaleDateString([], { weekday: "narrow" })}</i>; })}</div></div>;
}
