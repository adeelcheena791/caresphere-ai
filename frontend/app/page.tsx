import type React from "react";
import Nav from "./components/Nav";
import AboutSphere from "./components/AboutSphere";
import {Flag} from "./components/Flags";
const I:Record<string,React.ReactNode>={
 book:<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V4a2 2 0 0 0-2-2H6.5A2.5 2.5 0 0 0 4 4.5z"/><path d="M4 19.5A2.5 2.5 0 0 0 6.5 22H20v-5"/><path d="M9 7h7M9 11h5"/></svg>,
 mic:<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><rect x="9" y="2" width="6" height="12" rx="3" fill="currentColor" stroke="none"/><path d="M5 10a7 7 0 0 0 14 0M12 19v3"/></svg>,
 wa:<svg viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm5.2 14.2c-.2.6-1.3 1.2-1.8 1.2-.5.1-1 .2-3.4-.7-2.9-1.2-4.7-4.1-4.9-4.3-.1-.2-1.1-1.5-1.1-2.9s.7-2 1-2.3c.2-.3.5-.3.7-.3h.5c.2 0 .4 0 .6.5l.9 2.1c.1.2.1.4 0 .6l-.4.6-.4.5c-.1.1-.3.3-.1.6.2.3.8 1.4 1.8 2.2 1.2 1.1 2.3 1.5 2.6 1.6.3.1.5.1.7-.1l1-1.2c.2-.3.4-.2.7-.1l2.1 1c.3.2.5.3.6.4 0 .1 0 .7-.2 1.2Z"/></svg>,
 pin:<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><path d="M12 21s-7-5.5-7-11a7 7 0 0 1 14 0c0 5.5-7 11-7 11z"/><circle cx="12" cy="10" r="3" fill="currentColor" stroke="none"/></svg>,
 pill:<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><rect x="3" y="8" width="18" height="8" rx="4" transform="rotate(-45 12 12)"/><path d="m8.5 8.5 7 7"/></svg>,
 apple:<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><path d="M12 7c1-2.5 3-4 5.5-4 0 2.8-1.8 4.8-4.5 5M12 8c-4-2.5-8 .5-8 5 0 4.5 3.5 8 5.5 8 1 0 1.5-.5 2.5-.5s1.5.5 2.5.5c2 0 5.5-3.5 5.5-8 0-4.5-4-7.5-8-5z"/></svg>,
 flask:<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><path d="M10 2h4M10 2v6l-5.5 9.5A2 2 0 0 0 6.2 21h11.6a2 2 0 0 0 1.7-3.5L14 8V2"/><path d="M7.5 15h9"/></svg>,
 globe:<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.7 3.8 9S14.5 18.4 12 21c-2.5-2.6-3.8-5.7-3.8-9S9.5 5.6 12 3z"/></svg>,
 cross:<svg viewBox="0 0 24 24" fill="currentColor"><path d="M9 3h6v6h6v6h-6v6H9v-6H3V9h6z"/></svg>,
 doc:<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><path d="M6 2h8l4 4v16H6z"/><path d="M14 2v4h4M9 12h6M9 16h6"/></svg>};
const sphereFeatures = [
  ["book", "Trusted Health Answers", "Clear answers from respected medical books, with the source shown under every reply."],
  ["mic", "Speaking Avatar", "Talk face to face in your own language. She listens carefully and replies by voice."],
  ["cross", "Gym Coach", "Weekly training for two muscle groups a day, machine guides and a food plan made for your body."],
  ["wa", "Doctors You Can Reach", "View verified doctor profiles and contact them directly on WhatsApp or by phone."],
  ["pin", "Care Near You", "Find a nearby medical store, clinic or hospital, with distance and directions."],
  ["pill", "Medicine Information", "What a medicine is for and its important warnings, from official public records."],
  ["apple", "Food and Nutrition", "Protein, calories and nutrients in everyday foods, explained in simple words."],
  ["flask", "Published Research", "Real medical studies on your topic, with links so you can read the source."],
  ["globe", "Three Languages", "English, Urdu and Hindi. Type or speak, whichever feels natural."],
  ["cross", "Emergency Guidance", "Serious warning signs are recognised first, so you are guided to help without delay."],
  ["doc", "Medical Reports", "Difficult report words and values explained in plain, easy language."],
];
export default function Home() {
  return <main className="landing">
    <div className="bg-grid" aria-hidden="true"/><div className="orb orb-a"/><div className="orb orb-b"/>
    <header className="topnav">
      <a className="brand" href="#home"><span className="logo" aria-hidden="true">♡<b>+</b></span><span>CareSphere AI<small>Your AI Health Companion</small></span></a>
      <Nav/>
      <div className="nav-actions"><a className="phone-about" href="#about">About</a><span className="lang">🌐 English</span><a href="/login">Login</a><a className="cta-small" href="/register">Get Started →</a></div>
    </header>

    <section className="hero2" id="home"><div className="holo-glow" aria-hidden="true"/><div className="hero-particles" aria-hidden="true"/>
      <div className="hero-copy">
        <p className="pill"><span className="dot"/> Powered by Advanced AI • Multilingual • Evidence-Based</p>
        <h1>CareSphere <span>AI</span></h1>
        <h2>Your Intelligent Healthcare Companion — Anytime, Anywhere</h2>
        <p className="sub">Trusted health guidance in your own language — clear, caring and grounded in respected medical sources.</p>
        <div className="hero-btns"><a className="cta" href="/register">Start Your Health Journey →</a><a className="ghost" href="/login">▶ See How It Works</a></div>
        <div className="langs"><span><Flag code="us"/> English</span><span dir="rtl"><Flag code="pk"/> اردو</span><span><Flag code="in"/> हिन्दी</span></div>
      </div>

      <div className="hero-floats" aria-label="Highlights">
        <article className="hero-float labeled f1"><h3><span aria-hidden="true">＋</span> Health Information &amp;<br/>Guidance</h3></article>
        <article className="hero-float labeled f3"><h3><span aria-hidden="true">💊</span> Medical Report<br/>Understanding</h3></article>
        <article className="hero-float labeled f5"><h3><span aria-hidden="true">🍏</span> Doctor Discovery</h3></article>
      </div>

      <div className="hero-cards" aria-label="Platform features"><div className="hero-track">
        {[...sphereFeatures,...sphereFeatures].map((f,i)=><article key={i} className="hero-card" aria-hidden={i>=sphereFeatures.length}><span className="sphere-icon" aria-hidden="true">{I[f[0]]}</span><div><h3>{f[1]}</h3><p>{f[2]}</p></div></article>)}
      </div></div>
    </section>


    <section className="section"><p className="eyebrow">Platform</p><h2>Everything in one sphere</h2>
      <div className="sphere-grid">{sphereFeatures.map((f,i)=><article key={f[1]} className="sphere-card" style={{animationDelay:`${i*0.07}s`}}><span className="sphere-icon" aria-hidden="true">{I[f[0]]}</span><h3>{f[1]}</h3><p>{f[2]}</p></article>)}</div></section>

    <section className="section" id="about"><p className="eyebrow">About</p><h2>About CareSphere AI</h2>
      <p className="sub">CareSphere AI is a multilingual healthcare information and navigation platform designed to make trusted health information easier to understand and access. It combines evidence-based book resources, AI-assisted conversations, voice interaction and healthcare professional discovery in one place.</p>
      <div className="about-grid"><div className="founder-card"><img className="founder-photo" src="/founder.webp" loading="lazy" decoding="async" alt="Muhammad Adeel Cheena, creator and founder of CareSphere AI"/>
      <div><p className="eyebrow">Founder</p><h3>Muhammad Adeel Cheena</h3><p><b>Creator and Founder of CareSphere AI</b></p>
      <p>Layyah, Pakistan</p><p>BS Software Engineering Student<br/>Zhengzhou University, China</p></div></div><AboutSphere/></div></section>

    <section className="final-cta"><h2>Healthier Tomorrow, Together</h2><a className="cta" href="/register">Start Your Health Journey →</a>
      <p className="disclaimer">AI information does not replace professional medical advice. In an emergency, contact local emergency services.</p></section>
    <footer className="footer"><span>CareSphere AI — Intelligent Healthcare. Human Connection.</span><span>Evidence-grounded • Multilingual • Responsible AI</span><span className="footer-credit">© {new Date().getFullYear()} CareSphere AI · Created by <a href="/#about">Muhammad Adeel Cheena</a></span></footer>
  </main>;
}
