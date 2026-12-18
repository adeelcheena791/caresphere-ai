import { ImageResponse } from "next/og";

// The picture shown when someone shares a link to the site (WhatsApp, Facebook, X, LinkedIn).
export const alt = "CareSphere AI, your AI health companion, created by Muhammad Adeel Cheena";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function Image() {
  return new ImageResponse(
    <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "center", padding: "70px 80px",
      background: "radial-gradient(circle at 85% 15%, #1d4ed8 0%, #0b1236 45%, #050a1e 100%)", color: "#fff", fontFamily: "sans-serif" }}>
      <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
        <div style={{ width: 92, height: 92, borderRadius: 24, display: "flex", alignItems: "center", justifyContent: "center", 
          background: "linear-gradient(135deg,#22d3ee,#7c5cff)" }}>
          <svg width="58" height="58" viewBox="0 0 64 64"><path d="M32 53C14 40 10 31 10 23.5a11.5 11.5 0 0 1 22-5 11.5 11.5 0 0 1 22 5C54 31 50 40 32 53Z" fill="#fff" /></svg>
        </div>
        <div style={{ fontSize: 78, fontWeight: 800, display: "flex" }}>CareSphere <span style={{ color: "#67e8f9", marginLeft: 18 }}>AI</span></div>
      </div>
      <div style={{ fontSize: 40, marginTop: 34, color: "#dbe4ff", display: "flex" }}>Your AI Health Companion</div>
      <div style={{ fontSize: 28, marginTop: 18, color: "#a5b4fc", display: "flex" }}>Trusted health answers · Speaking avatar · Nearby care · Multilingual</div>
      <div style={{ fontSize: 26, marginTop: 60, color: "#93c5fd", display: "flex" }}>Created by Muhammad Adeel Cheena</div>
    </div>, size);
}
