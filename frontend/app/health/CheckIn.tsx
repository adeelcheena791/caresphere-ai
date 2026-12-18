"use client";
import { useEffect, useState } from "react";
import { api } from "../lib/api";
import { MOODS, Stepper } from "./shared";

/** How is today going? A few taps, saved for the doctor page and the diary. */
export default function CheckIn({ data, reload, fail, say }: { data: any; reload: () => void; fail: (e: any) => void; say: (t: string) => void }) {
  const saved = data.checkin;
  const [mood, setMood] = useState<number | null>(null);
  const [sleep, setSleep] = useState<number | null>(null);
  const [water, setWater] = useState<number | null>(null);
  const [pain, setPain] = useState<number | null>(null);
  const [symptoms, setSymptoms] = useState<string[]>([]);
  const [noteText, setNoteText] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    setMood(saved?.mood ?? null); setSleep(saved?.sleep_hours ?? null); setWater(saved?.water_glasses ?? null);
    setPain(saved?.pain ?? null); setSymptoms(saved?.symptoms ?? []); setNoteText(saved?.note ?? "");
  }, [saved]);
  const toggle = (s: string) => setSymptoms(symptoms.includes(s) ? symptoms.filter(x => x !== s) : [...symptoms, s]);

  async function save() {
    setBusy(true);
    try {
      await api(`/wellbeing/checkins/${data.day}`, { method: "PUT", body: { mood, sleep_hours: sleep, water_glasses: water, pain, symptoms, note: noteText } });
      say(symptoms.includes("shortness of breath") || (pain ?? 0) >= 8
        ? "Saved. Strong pain or trouble breathing needs a doctor today. If it is sudden or severe, call 1122 or go to a hospital."
        : "Saved. Thank you for checking in today."); reload();
    } catch (e) { fail(e); }
    setBusy(false);
  }

  return <section className="card checkin"><div className="card-top"><h2>How are you today?</h2>{data.streak > 0 && <span className="tag streak" title="Days in a row with a check-in">🔥 {data.streak} day{data.streak > 1 ? "s" : ""}</span>}</div>
    <div className="moods" role="radiogroup" aria-label="Mood">{MOODS.map(([face, word], i) => <button key={word} type="button" role="radio" aria-label={word} aria-checked={mood === i + 1} className={mood === i + 1 ? "on" : ""} onClick={() => setMood(i + 1)}><span>{face}</span><small>{word}</small></button>)}</div>
    <div className="steppers"><Stepper label="Sleep" unit="hours" value={sleep} onChange={setSleep} step={0.5} max={16} />
      <Stepper label="Water" unit="glasses" value={water} onChange={setWater} max={30} /></div>
    <label className="pain"><span>Pain {pain == null ? <small>(none)</small> : <b>{pain} / 10</b>}</span>
      <input type="range" min={0} max={10} value={pain ?? 0} onChange={e => setPain(Number(e.target.value))} aria-valuetext={pain == null ? "No pain recorded" : `${pain} out of 10`} /></label>
    <p className="label-line">Anything bothering you?</p>
    <div className="chips">{data.symptoms.map((s: string) => <button key={s} type="button" aria-pressed={symptoms.includes(s)} className={symptoms.includes(s) ? "on" : ""} onClick={() => toggle(s)}>{s}</button>)}</div>
    <input className="field" value={noteText} maxLength={300} onChange={e => setNoteText(e.target.value)} placeholder="A short note (optional)" aria-label="Note" />
    <button className="auth-submit" disabled={busy} onClick={save}>{busy ? "Saving…" : saved ? "Update today" : "Save today"}</button>
  </section>;
}
