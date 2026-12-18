"use client";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { LEVEL, MOODS, tally } from "./shared";

/** One clean page to show or print for a doctor. */
export default function Doctor({ data, fail }: { data: any; fail: (e: any) => void }) {
  const [sum, setSum] = useState<any>();
  const [days, setDays] = useState<any[]>([]);
  const [me, setMe] = useState<any>();
  useEffect(() => {
    Promise.all([api("/wellbeing/summary").then(setSum), api("/wellbeing/checkins?days=30").then(d => setDays(d.checkins)), api("/auth/me").then(setMe)]).catch(fail);
  }, [fail]);
  if (!sum) return <div className="card"><p>Preparing your page…</p></div>;
  const symptoms = tally(days.flatMap((r: any) => r.symptoms as string[]));
  const avg = (k: string) => { const xs = days.map(d => d[k]).filter((x: any) => x != null); return xs.length ? (xs.reduce((a: number, b: number) => a + b, 0) / xs.length).toFixed(1) : null; };
  function download() {
    const el = document.createElement("a");
    el.href = URL.createObjectURL(new Blob([sum.text], { type: "text/plain" })); el.download = "health-summary-for-my-doctor.txt"; el.click(); URL.revokeObjectURL(el.href);
  }

  return <>
    <div className="bar-row no-print"><button className="small-btn" onClick={() => window.print()}>🖨 Print or save as PDF</button><button className="ghost-btn" onClick={download}>⬇ Download as text</button></div>
    <article className="card doctor-page">
      <header><h2>Health summary</h2><p>{me?.display_name || "Patient"} · {new Date().toLocaleDateString([], { dateStyle: "long" })}</p></header>
      <h3>Home readings</h3>
      {sum.readings.length ? <table><thead><tr><th>Reading</th><th>Latest</th><th>Average</th><th>Range</th><th>Count</th></tr></thead><tbody>
        {sum.readings.map((r: any) => <tr key={r.kind}><td>{r.name[0].toUpperCase() + r.name.slice(1)}</td><td><b>{r.latest}</b> <small>{LEVEL[r.level]?.[0]}</small><br /><small>{new Date(r.measured_at).toLocaleDateString()}</small></td><td>{r.average}</td><td>{r.lowest} to {r.highest}</td><td>{r.count}</td></tr>)}</tbody></table>
        : <p>No readings saved.</p>}
      <h3>Medicines</h3>
      {sum.medications.length ? <ul>{sum.medications.map((m: any) => <li key={m.id}><b>{m.name}</b>{m.instructions ? ` · ${m.instructions}` : ""} · {m.times.length ? m.times.join(", ") : "when needed"}{m.ingredients?.length ? <small> (contains {m.ingredients.join(", ")})</small> : null}</li>)}</ul> : <p>No medicines saved.</p>}
      {data?.adherence.percent != null && <p>Doses marked as taken in the last 7 days: <b>{data.adherence.percent}%</b></p>}
      <h3>The last 30 days</h3>
      {days.length ? <ul>
        <li>Days checked in: {days.length}</li>
        {avg("mood") && <li>Average mood: {MOODS[Math.round(Number(avg("mood"))) - 1][1].toLowerCase()} ({avg("mood")} of 5)</li>}
        {avg("sleep_hours") && <li>Average sleep: {avg("sleep_hours")} hours</li>}
        {avg("pain") && <li>Average pain: {avg("pain")} of 10</li>}
        {!!symptoms.length && <li>Symptoms: {symptoms.map(([s, n]) => `${s} (${n} day${n > 1 ? "s" : ""})`).join(", ")}</li>}
      </ul> : <p>No daily check-ins saved.</p>}
      <h3>Questions for my doctor</h3><div className="write-lines" aria-hidden="true"><i /><i /><i /></div>
      <p className="small-print">Entered by the patient at home with CareSphere AI. Not checked by a clinician.</p>
    </article></>;
}
