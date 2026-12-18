"use client";
import { useEffect, useState } from "react";
import { api } from "../lib/api";

const BANDS: [number, string][] = [[50, "good"], [100, "fair"], [150, "poor"], [200, "bad"], [300, "worse"], [1e9, "worst"]];
const KEY = "health-air-on";

/** Today's air, heat and sun near the user. Asks for the location only after a tap. */
export default function Air({ fail }: { fail: (e: any) => void }) {
  const [env, setEnv] = useState<any>();
  const [state, setState] = useState<"off" | "busy" | "denied" | "error">("off");
  function check() {
    if (!navigator.geolocation) return setState("error");
    setState("busy");
    navigator.geolocation.getCurrentPosition(p => {
      localStorage.setItem(KEY, "1");
      // Only a rounded place (about 1 km) leaves this device.
      api(`/wellbeing/environment?lat=${p.coords.latitude.toFixed(2)}&lon=${p.coords.longitude.toFixed(2)}`)
        .then(d => { setEnv(d); setState("off"); }).catch(e => { setState("error"); fail(e); });
    }, () => { localStorage.removeItem(KEY); setState("denied"); }, { maximumAge: 30 * 60 * 1000, timeout: 15000 });
  }
  useEffect(() => { if (localStorage.getItem(KEY)) check(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const aqi = env?.aqi_max ?? env?.aqi, band = aqi == null ? "" : BANDS.find(b => aqi <= b[0])![1];
  return <section className="card air"><div className="card-top"><h2>Air and weather today</h2>{env && <button className="link-btn" onClick={check}>↻</button>}</div>
    {!env ? <>
      <p>See how clean the air is, how hot it will feel and how strong the sun is where you are, with what to do about it.</p>
      <button className="ghost-btn" disabled={state === "busy"} onClick={check}>{state === "busy" ? "Checking…" : "📍 Check the air near me"}</button>
      {state === "denied" && <p className="small-print">Location is off. Allow it for this site in your browser settings, then try again.</p>}
      {state === "error" && <p className="small-print">This could not be checked right now. Please try again later.</p>}
    </> : <>
      <div className="air-row">
        {aqi != null && <div className={`aqi ${band}`}><b>{Math.round(aqi)}</b><small>Air quality<br />(highest today)</small></div>}
        <dl><div><dt>Now</dt><dd>{env.temperature != null ? `${Math.round(env.temperature)} °C` : "–"}</dd></div>
          <div><dt>Feels like</dt><dd>{env.feels_min != null ? `${Math.round(env.feels_min)} to ${Math.round(env.feels_max)} °C` : "–"}</dd></div>
          <div><dt>Sun (UV)</dt><dd>{env.uv_max != null ? Math.round(env.uv_max) : "–"}</dd></div></dl></div>
      {env.cards.length ? env.cards.map((c: any) => <div key={c.kind} className={`alert-line ${c.level}`}><b aria-hidden="true">{c.level === "bad" ? "⚠" : c.level === "warn" ? "●" : "✓"}</b><span><strong>{c.title}</strong> {c.text}</span></div>)
        : <p className="good-line">A good day: clean air and comfortable weather.</p>}
      <p className="small-print">From <a href={env.url} target="_blank" rel="noreferrer">{env.source}</a>. Your exact place is not sent or saved. <a href="/weather">See the week and the best time to go out →</a></p>
    </>}
  </section>;
}
