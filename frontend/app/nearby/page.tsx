"use client";
import { useEffect, useRef, useState } from "react";
import Shell, { Notice } from "../components/Shell";
import PlacesMap, { PlaceList, type Place } from "../components/PlacesMap";
import { api, whereAmI } from "../lib/api";

const KINDS = [["hospital", "🏥 Hospitals"], ["pharmacy", "💊 Medical stores"], ["clinic", "🩺 Clinics"]] as const;
type Spot = { lat: number; lon: number } | { city: string };

export default function Nearby() {
  const [kind, setKind] = useState("hospital");
  const [spot, setSpot] = useState<Spot | null>(null);
  const [city, setCity] = useState("");
  const [found, setFound] = useState<{ places: Place[]; center: { lat: number; lon: number } | null } | null>(null);
  const [selected, setSelected] = useState<number>();
  const [busy, setBusy] = useState("");
  const [note, setNote] = useState("");
  const request = useRef(0);

  async function search(k: string, where: Spot) {
    const id = ++request.current;
    setBusy("Looking for places…"); setNote(""); setSelected(undefined); setSpot(where);
    const q = "city" in where ? `city=${encodeURIComponent(where.city)}` : `lat=${where.lat}&lon=${where.lon}`;
    try {
      const d = await api(`/nearby?kind=${k}&${q}`);
      if (id !== request.current) return;
      setFound(d);
      if (d.city_not_found) setNote("This city was not found. Please check the spelling, or add the country.");
      else if (!d.center) setNote("The map search is busy. Please try again in a minute, or use the Google Maps button.");
      else if (!d.places.length) setNote("No place of this type is on the free map here. Please try the Google Maps button.");
      else if (d.places[0].distance_km > 15) setNote("The free map has nothing very close to you, so these places are further away. Google Maps may know more.");
    } catch (e: any) { if (id === request.current) setNote(e.message); }
    if (id === request.current) setBusy("");
  }
  async function locate(k = kind) {
    setBusy("Finding your location…"); setNote("");
    const here = await whereAmI();
    if (here) return search(k, here);
    setBusy(""); setNote("Your location is off or blocked. Type your city, or allow location in your browser and try again.");
  }
  useEffect(() => {
    const k = new URLSearchParams(window.location.search).get("kind") || "hospital";
    const start = KINDS.some(x => x[0] === k) ? k : "hospital";
    setKind(start); locate(start);
  }, []);
  function choose(k: string) { setKind(k); if (spot) search(k, spot); }

  const center = found?.center;
  const google = `https://www.google.com/maps/search/${kind === "pharmacy" ? "medical+store" : kind}${center ? `/@${center.lat},${center.lon},14z` : city ? `+${encodeURIComponent(city)}` : ""}`;
  return <Shell current="Nearby Care" title="Care Near You" text="Hospitals, medical stores and clinics around you, with directions.">
    <div className="pills" role="group" aria-label="Type of place">{KINDS.map(([k, label]) => <button key={k} aria-pressed={kind === k} className={kind === k ? "on" : ""} onClick={() => choose(k)}>{label}</button>)}</div>
    <div className="bar-row">
      <button className="ghost-btn" onClick={() => locate()}>📍 Use my location</button>
      <form className="city-form" onSubmit={e => { e.preventDefault(); if (city.trim()) search(kind, { city: city.trim() }); }}>
        <input value={city} onChange={e => setCity(e.target.value)} placeholder="Or type a city, e.g. Multan" aria-label="City" /><button type="submit">Search</button></form>
      <a className="ghost-btn" href={google} target="_blank" rel="noreferrer">Open in Google Maps ↗</a>
    </div>
    {busy && <Notice>{busy}</Notice>}<Notice error>{note}</Notice>
    {center ? <div className={`near-grid${busy ? " dim" : ""}`}>
      <PlacesMap center={center} places={found!.places} here={!!spot && !("city" in spot)} selected={selected} onSelect={setSelected} height="100%" />
      <PlaceList places={found!.places} selected={selected} onSelect={setSelected} />
    </div> : !busy && <div className="empty-box"><span>🗺️</span><p>Allow your location or type a city to see the map.</p></div>}
    <p className="small-print">Places come from OpenStreetMap, which volunteers keep up to date. Please call before you travel. Your location is only used for this search and is not saved.</p>
  </Shell>;
}
