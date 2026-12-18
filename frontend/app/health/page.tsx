"use client";
import { useCallback, useEffect, useState } from "react";
import Shell, { Notice } from "../components/Shell";
import { api } from "../lib/api";
import Today from "./Today";
import Readings from "./Readings";
import Medicines from "./Medicines";
import Diary from "./Diary";
import Doctor from "./Doctor";
import { ZONE } from "./shared";


const TABS = [["today", "☀️ Today"], ["readings", "📈 Readings"], ["medicines", "💊 Medicines"], ["diary", "📔 Diary"], ["doctor", "🩺 For my doctor"]] as const;
type Tab = typeof TABS[number][0];

export default function Health() {
  const [tab, setTab] = useState<Tab>("today");
  const [kind, setKind] = useState("blood_pressure");
  const [data, setData] = useState<any>();
  const [note, setNote] = useState<{ text: string; error?: boolean }>({ text: "" });
  const fail = useCallback((e: any) => setNote({ text: e?.message || "Something went wrong. Please try again.", error: true }), []);
  const say = useCallback((text: string) => setNote({ text }), []);
  const reload = useCallback(() => api(`/wellbeing/overview?tz=${encodeURIComponent(ZONE)}`).then(setData).catch(fail), [fail]);

  useEffect(() => {
    const fromLink = window.location.hash.slice(1) as Tab;
    if (TABS.some(t => t[0] === fromLink)) setTab(fromLink);
    reload();
  }, [reload]);
  function go(next: Tab, readingKind?: string) {
    if (readingKind) setKind(readingKind);
    setTab(next); setNote({ text: "" });
    history.replaceState(null, "", `#${next}`);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  const props = { data, reload, fail, say };

  return <Shell current="My Health" title="My Health" text="Your readings, medicines and daily check-in in one place, and a clear page for your doctor.">
    <div className="pills scroll health-tabs" role="tablist" aria-label="My Health sections">
      {TABS.map(([k, label]) => <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? "on" : ""} onClick={() => go(k)}>{label}</button>)}</div>
    <Notice error={note.error}>{note.text}</Notice>
    {tab === "today" && <Today {...props} go={go} />}
    {tab === "readings" && <Readings {...props} kind={kind} setKind={setKind} />}
    {tab === "medicines" && <Medicines {...props} />}
    {tab === "diary" && <Diary fail={fail} go={go} />}
    {tab === "doctor" && <Doctor data={data} fail={fail} />}
    <p className="small-print">General information only. It does not diagnose. In an emergency call 1122 (Pakistan) or 112, or go to the nearest hospital.</p>
  </Shell>;
}
