"use client";
import { useState } from "react";
import Shell, { Notice } from "../components/Shell";
import { api } from "../lib/api";

type Value = Record<string, any>;
const WORDS: Record<string, [string, string]> = {
  typical: ["In the usual range", "ok"], low: ["Below the usual range", "warn"], high: ["Above the usual range", "warn"],
  urgent_low: ["Very low: contact a doctor today", "bad"], urgent_high: ["Very high: contact a doctor today", "bad"] };
const SAMPLE = "Hemoglobin 10.2 g/dL\nWBC 7.1 x10^3/uL\nPlatelets 250 x10^3/uL\nFasting glucose 118 mg/dL\nCreatinine 0.9 mg/dL";

export default function Reports() {
  const [text, setText] = useState("");
  const [result, setResult] = useState<{ values: Value[]; urgent: string[]; outside_range: string[] }>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function explain(t = text) {
    setBusy(true); setError(""); setResult(undefined);
    try { setResult(await api("/wellbeing/labs/explain", { method: "POST", body: { text: t } })); } catch (e: any) { setError(e.message); }
    setBusy(false);
  }
  return <Shell current="Reports" title="Understand Your Report" text="Type or paste the values from your blood or urine test. Each one is explained in plain words.">
    <div className="two-col">
      <form className="card" onSubmit={e => { e.preventDefault(); explain(); }}>
        <label className="stack"><b>Values from your report</b><textarea className="field" rows={9} maxLength={10000} value={text} onChange={e => setText(e.target.value)} placeholder={SAMPLE} required minLength={3} /></label>
        <div className="bar-row"><button className="auth-submit" disabled={busy}>{busy ? "Reading…" : "Explain my values →"}</button>
          <button type="button" className="ghost-btn" onClick={() => { setText(SAMPLE); explain(SAMPLE); }}>Try an example</button></div>
        <label className="ghost-btn file-btn">📎 Open a text file<input type="file" accept=".txt,.csv,text/plain" hidden onChange={async e => { const f = e.target.files?.[0]; e.target.value = ""; if (f) setText((await f.text()).slice(0, 10000)); }} /></label>
        <p className="small-print">Your text is read once and is not saved. Photos and PDFs cannot be read yet, so please type the values.</p>
      </form>
      <div>
        <Notice error>{error}</Notice>
        {result && !result.values.length && <Notice>No test value was recognised. Write one test on each line, for example “Hemoglobin 12.5”.</Notice>}
        {!!result?.urgent.length && <div className="alert-box">⚠ Please contact a doctor today about: {result.urgent.join(", ")}.</div>}
        {result?.values.map((v, i) => { const [label, tone] = WORDS[v.status] || [v.status, "warn"];
          return <article key={i} className={`lab ${tone}`}><div><h3>{v.test}</h3><b>{v.value} {v.unit}</b></div><span className="tag">{label}</span>
            <small>{v.range_source === "range printed on your report" ? "Range on your report" : "Usual adult range"}: {v.low == null ? `up to ${v.high}` : v.high == null ? `${v.low} or more` : `${v.low} to ${v.high}`} {v.unit}</small>
            {v.about && <p>{v.about}</p>}</article>; })}
        {!!result?.values.length && <><p className="small-print">Laboratories use slightly different ranges, so always compare with the range printed on your report and show it to your doctor.</p>
          <a className="ghost-btn" href={`/ask?q=${encodeURIComponent("What does it mean when " + (result.outside_range[0] || result.values[0].test) + " is not normal?")}`}>Ask CareSphere about it →</a></>}
        {!result && !error && <div className="empty-box"><span>🧪</span><p>Your explanation appears here.</p></div>}
      </div>
    </div>
  </Shell>;
}
