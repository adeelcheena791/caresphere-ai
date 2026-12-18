"use client";
import { useEffect, useState } from "react";
import LineChart from "../components/LineChart";
import { api } from "../lib/api";
import { MOODS, tally } from "./shared";

const avg = (xs: number[]) => xs.length ? Math.round((xs.reduce((a, b) => a + b, 0) / xs.length) * 10) / 10 : null;

/** The last 30 check-ins: how mood, sleep and water changed, and what came back often. */
export default function Diary({ fail, go }: { fail: (e: any) => void; go: (tab: any) => void }) {
  const [rows, setRows] = useState<any[]>();
  useEffect(() => { api("/wellbeing/checkins?days=30").then(d => setRows(d.checkins)).catch(fail); }, [fail]);
  if (!rows) return <div className="card"><p>Loading your diary…</p></div>;
  if (!rows.length) return <div className="card empty-box"><span>📔</span><p>Your diary fills up as you check in each day: mood, sleep, water and how you feel.</p><button className="auth-submit" onClick={() => go("today")}>Check in today</button></div>;
  const series = (key: string) => rows.filter(r => r[key] != null).map(r => ({ day: r.day + "T12:00", value: r[key] }));
  const counts = tally(rows.flatMap((r: any) => r.symptoms as string[]));
  const mood = avg(rows.filter(r => r.mood).map(r => r.mood)), sleep = avg(rows.filter(r => r.sleep_hours != null).map(r => r.sleep_hours)), water = avg(rows.filter(r => r.water_glasses != null).map(r => r.water_glasses));

  return <>
    <div className="stat-row big">
      <div><small>Days checked in</small><b>{rows.length}</b><small>last 30 days</small></div>
      <div><small>Average mood</small><b>{mood != null ? MOODS[Math.round(mood) - 1][0] : "–"}</b><small>{mood != null ? MOODS[Math.round(mood) - 1][1] : ""}</small></div>
      <div><small>Average sleep</small><b>{sleep ?? "–"}</b><small>hours</small></div>
      <div><small>Average water</small><b>{water ?? "–"}</b><small>glasses</small></div></div>
    <div className="two-col">
      {series("mood").length > 1 && <section className="card"><h2>Mood</h2><LineChart points={series("mood")} unit="of 5" label="Mood" /></section>}
      {series("sleep_hours").length > 1 && <section className="card"><h2>Sleep</h2><LineChart points={series("sleep_hours")} unit="hours" label="Sleep" target={7} /></section>}
      {series("water_glasses").length > 1 && <section className="card"><h2>Water</h2><LineChart points={series("water_glasses")} unit="glasses" label="Water" target={8} /></section>}
      {series("pain").length > 1 && <section className="card"><h2>Pain</h2><LineChart points={series("pain")} unit="of 10" label="Pain" /></section>}
      {!!counts.length && <section className="card"><h2>What came back most</h2>{counts.slice(0, 6).map(([s, n]) => <div className="bar-line" key={s}><span>{s}</span><i style={{ width: `${(100 * n) / rows.length}%` }} /><b>{n} day{n > 1 ? "s" : ""}</b></div>)}
        {counts.some(([, n]) => n >= 5) && <p className="small-print">Something that keeps coming back for a week or more is worth showing to a doctor.</p>}</section>}
    </div>
    <section className="card"><h2>Every day</h2>{rows.slice().reverse().map(r => <div className="row-item" key={r.day}><span><b>{new Date(r.day + "T12:00").toLocaleDateString([], { weekday: "short", day: "numeric", month: "short" })} {r.mood ? MOODS[r.mood - 1][0] : ""}</b>
      <small>{[r.sleep_hours != null && `${r.sleep_hours} h sleep`, r.water_glasses != null && `${r.water_glasses} glasses`, r.pain != null && `pain ${r.pain}/10`, r.symptoms.join(", "), r.note].filter(Boolean).join(" · ") || "Mood only"}</small></span></div>)}</section>
  </>;
}
