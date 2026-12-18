"use client";
import { useId, useState } from "react";
type Point = { day: string; value: number; value2?: number | null };

/** One simple line over time, with a second line for the lower blood pressure number. */
export default function LineChart({ points, unit, label, target }: { points: Point[]; unit: string; label: string; target?: number | null }) {
  const [at, setAt] = useState<number | null>(null);
  const id = useId();
  if (!points.length) return null;
  const W = 600, H = 190, L = 40, R = 14, T = 14, B = 26;
  const values = points.flatMap(p => [p.value, ...(p.value2 != null ? [p.value2] : [])]).concat(target ? [target] : []);
  const low = Math.min(...values), high = Math.max(...values), pad = Math.max((high - low) * 0.15, high * 0.02, 1), min = low - pad, max = high + pad;
  const x = (i: number) => points.length === 1 ? (L + W - R) / 2 : L + (i / (points.length - 1)) * (W - L - R);
  const y = (v: number) => T + (1 - (v - min) / (max - min)) * (H - T - B);
  const path = (get: (p: Point) => number) => points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(get(p)).toFixed(1)}`).join("");
  const day = (d: string) => new Date(d).toLocaleDateString([], { day: "numeric", month: "short" });
  const chosen = at ?? points.length - 1, p = points[chosen];
  function move(e: React.PointerEvent<SVGSVGElement>) {
    const box = e.currentTarget.getBoundingClientRect(), px = ((e.clientX - box.left) / box.width) * W;
    setAt(Math.max(0, Math.min(points.length - 1, Math.round(((px - L) / (W - L - R)) * (points.length - 1)))));
  }
  return <figure className="chart"><figcaption><b>{p.value}{p.value2 != null ? `/${p.value2}` : ""} {unit}</b><span>{day(p.day)}</span></figcaption>
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-labelledby={id} onPointerMove={move} onPointerLeave={() => setAt(null)}>
      <title id={id}>{`${label}: ${points.length} readings, latest ${points[points.length - 1].value} ${unit}`}</title>
      {[min + pad, (min + max) / 2, max - pad].map((v, i) => <g key={i}><line x1={L} x2={W - R} y1={y(v)} y2={y(v)} className="grid" /><text x={L - 6} y={y(v) + 4} textAnchor="end">{Math.round(v * 10) / 10}</text></g>)}
      {target && <><line x1={L} x2={W - R} y1={y(target)} y2={y(target)} className="goal" /><text x={W - R} y={y(target) - 5} textAnchor="end">goal {target}</text></>}
      <path d={path(q => q.value)} className="line" />{points[0].value2 != null && <path d={path(q => q.value2 ?? q.value)} className="line two" />}
      <line x1={x(chosen)} x2={x(chosen)} y1={T} y2={H - B} className="grid" /><circle cx={x(chosen)} cy={y(p.value)} r="5" className="dot" />{p.value2 != null && <circle cx={x(chosen)} cy={y(p.value2)} r="5" className="dot two" />}
      <text x={L} y={H - 6}>{day(points[0].day)}</text>{points.length > 1 && <text x={W - R} y={H - 6} textAnchor="end">{day(points[points.length - 1].day)}</text>}
    </svg></figure>;
}
