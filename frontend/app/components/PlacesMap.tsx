"use client";
import { useEffect, useRef, useState } from "react";
import type * as Leaflet from "leaflet";

export type Place = { name: string; kind: string; lat: number; lon: number; address: string; distance_km: number; phone: string; opening_hours: string; directions_url: string };
type Props = { center: { lat: number; lon: number }; places: Place[]; here?: boolean; selected?: number; onSelect?: (i: number) => void; height?: number | string };
const ICON: Record<string, string> = { hospital: "🏥", pharmacy: "💊", clinic: "🩺" };

/** A real, movable map with a marker for every place. */
export default function PlacesMap({ center, places, here, selected, onSelect, height = 300 }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const map = useRef<Leaflet.Map | null>(null);
  const layer = useRef<Leaflet.LayerGroup | null>(null);
  const markers = useRef<Leaflet.Marker[]>([]);
  const lib = useRef<typeof Leaflet | null>(null);
  const select = useRef(onSelect);
  select.current = onSelect;
  const [ready, setReady] = useState(false);
  const [hint, setHint] = useState(false);

  useEffect(() => {
    let gone = false, watch: ResizeObserver | undefined;
    import("leaflet").then(mod => {
      const L = ((mod as any).default ?? mod) as typeof Leaflet;
      if (gone || !box.current) return;
      lib.current = L;
      // A finger or mouse wheel over the map scrolls the page, so nobody gets
      // stuck on it. On a touch screen two fingers move and zoom the map; with
      // a mouse, a click on the map turns on wheel zoom.
      const touch = window.matchMedia("(pointer: coarse)").matches;
      const m = map.current = L.map(box.current, { scrollWheelZoom: false, zoomControl: true, dragging: !touch });
      m.on("click focus", () => m.scrollWheelZoom.enable());
      if (touch) {
        let shown = 0;
        box.current.addEventListener("touchmove", e => {
          if (e.touches.length === 1 && Date.now() - shown > 4000) { shown = Date.now(); setHint(true); setTimeout(() => setHint(false), 1600); }
        }, { passive: true });
      }
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' }).addTo(m);
      layer.current = L.layerGroup().addTo(m);
      watch = new ResizeObserver(() => m.invalidateSize());
      watch.observe(box.current);
      setReady(true);
    });
    return () => { gone = true; watch?.disconnect(); map.current?.remove(); map.current = null; };
  }, []);

  useEffect(() => {
    const L = lib.current, m = map.current, group = layer.current;
    if (!ready || !L || !m || !group) return;
    group.clearLayers();
    const me = L.divIcon({ className: "", html: '<span class="pin-me"></span>', iconSize: [22, 22], iconAnchor: [11, 11] });
    L.marker([center.lat, center.lon], { icon: me, title: here ? "You are here" : "Search centre", keyboard: false }).addTo(group);
    markers.current = places.map((p, i) => {
      const icon = L.divIcon({ className: "", html: `<span class="pin"><b>${ICON[p.kind] || "📍"}</b></span>`, iconSize: [36, 44], iconAnchor: [18, 42], popupAnchor: [0, -38] });
      // Names come from a public map, so they are added as text and never as HTML.
      const card = document.createElement("div");
      const name = card.appendChild(document.createElement("b")); name.textContent = p.name;
      const info = card.appendChild(document.createElement("p")); info.textContent = `${p.distance_km} km${p.opening_hours ? " · " + p.opening_hours : ""}`;
      const go = card.appendChild(document.createElement("a")); go.textContent = "Directions"; go.href = p.directions_url; go.target = "_blank"; go.rel = "noreferrer";
      if (p.phone) { const call = card.appendChild(document.createElement("a")); call.textContent = "Call"; call.href = "tel:" + p.phone.replace(/[^\d+]/g, ""); }
      return L.marker([p.lat, p.lon], { icon, title: p.name }).bindPopup(card).on("click", () => select.current?.(i)).addTo(group);
    });
    const points: [number, number][] = [[center.lat, center.lon], ...places.slice(0, 12).map(p => [p.lat, p.lon] as [number, number])];
    if (points.length > 1) m.fitBounds(points, { padding: [34, 34], maxZoom: 16 }); else m.setView(points[0], 14);
  }, [ready, center.lat, center.lon, places, here]);

  useEffect(() => {
    const p = selected == null ? null : places[selected];
    if (ready && p && map.current) { map.current.setView([p.lat, p.lon], Math.max(map.current.getZoom(), 15)); markers.current[selected!]?.openPopup(); }
  }, [ready, selected, places]);

  return <div className="map-wrap"><div ref={box} className="places-map" style={{ height }} role="region" aria-label="Map of places near you" />
    {hint && <p className="map-hint" aria-hidden="true">Use two fingers to move the map</p>}</div>;
}

export function PlaceList({ places, selected, onSelect }: { places: Place[]; selected?: number; onSelect?: (i: number) => void }) {
  return <ul className="places">{places.map((p, i) => <li key={i} className={selected === i ? "active" : ""}>
    <button type="button" onClick={() => onSelect?.(i)}><span aria-hidden="true">{ICON[p.kind] || "📍"}</span>
      <span><b>{p.name}</b><small>{p.distance_km} km{p.opening_hours ? ` · ${p.opening_hours}` : ""}</small>{p.address && <small className="addr">{p.address}</small>}</span></button>
    <span className="place-go">{p.phone && <a href={"tel:" + p.phone.replace(/[^\d+]/g, "")}>Call</a>}<a href={p.directions_url} target="_blank" rel="noreferrer">Directions</a></span></li>)}</ul>;
}
