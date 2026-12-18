"use client";
// Small pieces used by several My Health sections.
export const KINDS: Record<string, { name: string; icon: string; units: string[]; hint: string }> = {
  blood_pressure: { name: "Blood pressure", icon: "🩸", units: ["mmHg"], hint: "120" }, blood_sugar: { name: "Blood sugar", icon: "🍬", units: ["mg/dL", "mmol/L"], hint: "100" },
  weight: { name: "Weight", icon: "⚖️", units: ["kg", "lb"], hint: "70" }, heart_rate: { name: "Heart rate", icon: "💓", units: ["bpm"], hint: "72" },
  temperature: { name: "Temperature", icon: "🌡️", units: ["C", "F"], hint: "37" }, oxygen: { name: "Oxygen", icon: "🫁", units: ["%"], hint: "98" } };
export const LEVEL: Record<string, [string, "ok" | "warn" | "bad"]> = { typical: ["Usual", "ok"], recorded: ["Saved", "ok"], raised: ["A little high", "warn"], high: ["High", "warn"],
  low: ["Low", "warn"], urgent_high: ["Very high: get medical help now", "bad"], urgent_low: ["Very low: get medical help now", "bad"] };
export const MOODS = [["😣", "Very bad"], ["😕", "Not good"], ["😐", "Okay"], ["🙂", "Good"], ["😄", "Very good"]];
export const show = (r: any) => `${r.value}${r.value2 != null ? "/" + r.value2 : ""} ${r.unit}`;

export function ago(when: string | Date) {
  const mins = Math.round((Date.now() - new Date(when).getTime()) / 60000);
  if (mins < 2) return "just now";
  if (mins < 60) return `${mins} min ago`;
  if (mins < 60 * 24) return `${Math.round(mins / 60)} h ago`;
  const days = Math.round(mins / 1440);
  return days === 1 ? "yesterday" : days < 30 ? `${days} days ago` : new Date(when).toLocaleDateString();
}

export function localDay(d = new Date()) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

/** − 7 + : bigger touch targets than a number field, and no keyboard on phones. */
export function Stepper({ label, value, onChange, step = 1, min = 0, max, unit }: { label: string; value: number | null; onChange: (v: number | null) => void; step?: number; min?: number; max: number; unit: string }) {
  const v = value ?? 0;
  return <div className="stepper" role="group" aria-label={label}><span>{label}</span>
    <div><button type="button" aria-label={`Less ${label.toLowerCase()}`} disabled={value == null || v <= min} onClick={() => onChange(Math.max(min, +(v - step).toFixed(1)))}>−</button>
      <output aria-live="polite">{value == null ? "–" : value}<small>{unit}</small></output>
      <button type="button" aria-label={`More ${label.toLowerCase()}`} disabled={v >= max} onClick={() => onChange(value == null ? (unit === "hours" ? 7 : 1) : Math.min(max, +(v + step).toFixed(1)))}>+</button></div></div>;
}

export const ZONE = typeof Intl !== "undefined" ? Intl.DateTimeFormat().resolvedOptions().timeZone : "Asia/Karachi";

/** How often each word appears, most often first. */
export function tally(words: string[]): [string, number][] {
  const counts = new Map<string, number>();
  for (const w of words) counts.set(w, (counts.get(w) || 0) + 1);
  return [...counts].sort((a, b) => b[1] - a[1]);
}
