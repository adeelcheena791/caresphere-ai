"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import Shell, { Notice } from "../components/Shell";
import { api, whereAmI } from "../lib/api";

type Place = { name: string; area?: string; lat: number; lon: number; mine?: boolean };
const KEY = "weather-place";
const AQI: [number, string, string][] = [[50, "good", "Good"], [100, "fair", "Moderate"], [150, "poor", "Unhealthy for sensitive people"],
  [200, "bad", "Unhealthy"], [300, "worse", "Very unhealthy"], [1e9, "worst", "Hazardous"]];
const UV: [number, string][] = [[2, "Low"], [5, "Moderate"], [7, "High"], [10, "Very high"], [1e9, "Extreme"]];
const band = (aqi: number) => AQI.find(b => aqi <= b[0])!;
const uvWord = (uv: number) => UV.find(b => uv <= b[0])![1];
const sign = (level: string) => level === "bad" ? "⚠" : level === "warn" ? "●" : "✓";
// Rounded to about 1 km before it leaves this device.
const round = (p: { lat: number; lon: number }) => ({ lat: Math.round(p.lat * 100) / 100, lon: Math.round(p.lon * 100) / 100 });

function dayName(day: string, i: number) {
  if (i === 0) return "Today";
  if (i === 1) return "Tomorrow";
  return new Date(day + "T12:00").toLocaleDateString(undefined, { weekday: "short", day: "numeric" });
}

export default function Weather() {
  const [place, setPlace] = useState<Place | null>(null);
  const [wx, setWx] = useState<any>();
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState<{ text: string; error?: boolean }>({ text: "" });
  const [q, setQ] = useState("");
  const [found, setFound] = useState<Place[]>([]);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  const load = useCallback((p: Place) => {
    setBusy(true);
    api(`/wellbeing/weather?lat=${p.lat}&lon=${p.lon}`)
      .then(d => { setWx(d); setNote({ text: "" }); })
      .catch(e => setNote({ text: e?.message || "The weather could not be loaded. Please try again.", error: true }))
      .finally(() => setBusy(false));
  }, []);

  function choose(p: Place) {
    const safe = { ...p, ...round(p) };
    localStorage.setItem(KEY, JSON.stringify(safe));
    setPlace(safe); setFound([]); setQ(""); load(safe);
  }

  async function mine() {
    setBusy(true);
    const here = await whereAmI();
    if (!here) { setBusy(false); return setNote({ text: "Location is off. Allow it for this site in your browser settings, or search for your town below.", error: true }); }
    choose({ name: "My location", ...here, mine: true });
  }

  useEffect(() => {
    try { const saved = JSON.parse(localStorage.getItem(KEY) || "null"); if (saved?.lat != null) { setPlace(saved); load(saved); } } catch { /* ignore */ }
  }, [load]);

  // Fresh numbers every 15 minutes while the page is open and visible.
  useEffect(() => {
    if (!place) return;
    const tick = setInterval(() => { if (!document.hidden) load(place); }, 15 * 60 * 1000);
    return () => clearInterval(tick);
  }, [place, load]);

  function search(text: string) {
    setQ(text);
    clearTimeout(timer.current);
    if (text.trim().length < 2) return setFound([]);
    timer.current = setTimeout(() => api(`/wellbeing/places?q=${encodeURIComponent(text.trim())}`)
      .then(d => setFound(d.places)).catch(() => setFound([])), 350);
  }

  const now = wx?.now, aqi = now?.aqi;
  return <Shell current="Weather" title="Weather & Health" text="Today's weather, air and sun where you are, and what they mean for your health.">
    <section className="card wx-place">
      <div className="wx-where"><b>📍 {place ? place.name + (place.area ? `, ${place.area}` : "") : "Choose a place"}</b>
        {place && <button className="link-btn" disabled={busy} onClick={() => place.mine ? mine() : load(place)}>{busy ? "Updating…" : "↻ Update"}</button>}</div>
      <div className="wx-find">
        <button className="ghost-btn" disabled={busy} onClick={mine}>📍 Use my location</button>
        <div className="wx-search"><input value={q} onChange={e => search(e.target.value)} placeholder="Or type a town or city…" aria-label="Search for a town or city" />
          {!!found.length && <ul className="wx-results">{found.map(p => <li key={`${p.lat},${p.lon}`}><button onClick={() => choose(p)}><b>{p.name}</b> <small>{p.area}</small></button></li>)}</ul>}</div>
      </div>
    </section>
    <Notice error={note.error}>{note.text}</Notice>

    {!wx && !busy && !note.text && <section className="card"><p>Use your location or search for your town to see the weather and today's health advice. Only a rounded place (about 1 km) is sent, and it is not saved on our side.</p></section>}
    {!wx && busy && <section className="card wx-loading" aria-busy="true"><p>Loading the weather…</p></section>}

    {wx && <>
      <section className="card wx-now">
        <div className="wx-big"><span className="wx-icon" aria-hidden="true">{now.icon}</span>
          <div><b>{now.temp ?? "–"}°</b><p>{now.words}{now.feels != null && ` · feels like ${now.feels}°`}</p></div></div>
        <dl className="wx-facts">
          {aqi != null && <div className={`wx-aqi ${band(aqi)[1]}`}><dt>Air quality</dt><dd>{Math.round(aqi)} <small>{band(aqi)[2]}</small></dd></div>}
          <div><dt>Sun (UV)</dt><dd>{now.uv ?? "–"} <small>{now.uv != null ? uvWord(now.uv) : ""}</small></dd></div>
          <div><dt>Humidity</dt><dd>{now.humidity ?? "–"}%</dd></div>
          <div><dt>Wind</dt><dd>{now.wind ?? "–"} <small>km/h{now.gusts ? `, gusts ${now.gusts}` : ""}</small></dd></div>
          {now.pm2_5 != null && <div><dt>Fine dust (PM2.5)</dt><dd>{now.pm2_5} <small>µg/m³</small></dd></div>}
          {wx.days[0] && <div><dt>Sunrise · Sunset</dt><dd className="wx-sun">{wx.days[0].sunrise} · {wx.days[0].sunset}</dd></div>}
        </dl>
      </section>

      <div className="wx-two">
        {wx.best && <section className={`card wx-best ${wx.best.indoors ? "indoors" : ""}`}>
          <h2>{wx.best.indoors ? "🏠 Stay active indoors" : "🚶 Best time to go outside"}</h2>
          <p className="wx-time">{wx.best.when === "today" ? "Today" : "Tomorrow"} {wx.best.start}–{wx.best.end}</p>
          <p>{wx.best.note}</p>
          <p className="small-print">Feels like {wx.best.feels}°{wx.best.aqi != null ? ` · air ${wx.best.aqi}` : ""} · UV {wx.best.uv} · rain {wx.best.rain}%</p>
        </section>}
        <section className="card wx-water">
          <h2>💧 Water today</h2>
          <p className="wx-time">{wx.water.glasses} glasses <small>({wx.water.litres} litres)</small></p>
          {wx.water.logged != null && <div className="progress" aria-label={`${wx.water.logged} of ${wx.water.glasses} glasses`}><i style={{ width: `${Math.min(100, wx.water.logged / wx.water.glasses * 100)}%` }} /></div>}
          <p>{wx.water.logged != null ? `You noted ${wx.water.logged} so far.` : <a href="/health#today">Note your glasses in today's check-in →</a>}</p>
          <p className="small-print">{wx.water.note}</p>
        </section>
      </div>

      <section className="card">
        <h2>What it means for your health</h2>
        <div className="wx-cards">{wx.cards.map((c: any) => <div key={c.kind} className={`alert-line ${c.level}`}><b aria-hidden="true">{sign(c.level)}</b><span><strong>{c.title}</strong> {c.text}</span></div>)}</div>
        <p className="small-print">Advice for your health conditions comes from your Gym Coach answers. <a href="/gym">Update them</a>.</p>
      </section>

      <section className="card">
        <h2>Next 24 hours</h2>
        <ol className="wx-hours" aria-label="Weather hour by hour">{wx.hours.map((h: any, i: number) =>
          <li key={h.date + h.time}><small>{i === 0 ? "Now" : h.time}</small><span aria-hidden="true">{h.icon}</span><b>{h.temp}°</b>
            <small className="wx-rain" title="Chance of rain">{h.rain ? `💧${h.rain}%` : " "}</small>
            {h.aqi != null && <i className={`wx-dot ${band(h.aqi)[1]}`} title={`Air quality ${h.aqi}`} />}
            <span className="sr-only">{h.words}, feels like {h.feels}°, chance of rain {h.rain ?? 0}%{h.aqi != null ? `, air quality ${h.aqi}` : ""}</span></li>)}</ol>
      </section>

      <section className="card">
        <h2>Next 7 days</h2>
        <ul className="wx-days">{wx.days.map((d: any, i: number) => <li key={d.day}>
          <b className="wx-dayname">{dayName(d.day, i)}</b><span className="wx-dayicon" aria-hidden="true">{d.icon}</span>
          <span className="wx-range"><b>{d.max}°</b> <small>{d.min}°</small></span>
          <span className="wx-daymeta"><small>{d.words}</small><small>💧 {d.rain_chance ?? 0}% · UV {d.uv ?? "–"}{d.aqi_max != null ? ` · air ${d.aqi_max}` : ""}</small></span>
          <span className="wx-flags">{d.flags.map((f: any) => <i key={f.text} className={`chip ${f.level}`}>{f.text}</i>)}</span>
        </li>)}</ul>
      </section>

      {wx.stale && <p className="small-print">⚠ The weather service is slow right now, so this is the last forecast we received. Tap Update to try again.</p>}
      <p className="small-print">Weather and air from <a href={wx.url} target="_blank" rel="noreferrer">{wx.source}</a>. Updated {wx.updated?.replace("T", " ")} local time. Forecasts can change: check again before you plan. {wx.info}</p>
    </>}
  </Shell>;
}
