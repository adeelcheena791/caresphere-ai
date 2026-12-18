"use client";
import {useRef, useState} from "react";
const chips = ["💬 Book Answers", "🎙 Speaking Avatar", "👩‍⚕️ Doctors", "📍 Nearby Care", "🌐 4 Languages", "💊 Medicine Info"];
export default function AboutSphere() {
  const ref = useRef<HTMLDivElement>(null);
  const [tilt, setTilt] = useState({x: 0, y: 0});
  const move = (e: React.MouseEvent) => {
    const r = ref.current?.getBoundingClientRect();
    if (!r) return;
    setTilt({x: -((e.clientY - r.top) / r.height - .5) * 16, y: ((e.clientX - r.left) / r.width - .5) * 20});
  };
  return <div className="about-sphere" ref={ref} onMouseMove={move} onMouseLeave={() => setTilt({x: 0, y: 0})}
    role="img" aria-label="Rotating holographic sphere with CareSphere features orbiting around it">
    <div className="sphere-scene" style={{transform: `rotateX(${tilt.x}deg) rotateY(${tilt.y}deg)`}}>
      <div className="sphere-core"><span>♡<b>+</b></span></div>
      <div className="orbit orbit-a"/><div className="orbit orbit-b"/><div className="orbit orbit-c"/>
      {chips.map((c, i) => <span key={c} className={`orbit-chip chip-${i + 1}`}>{c}</span>)}
    </div>
    <p className="sphere-caption">One sphere. Trusted health information, voice, doctors and nearby care — together.</p>
  </div>;
}
