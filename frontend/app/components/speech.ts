// Speaking aloud in small pieces. Long texts are cut by some browsers after
// about 15 seconds, so every sentence is spoken on its own, one after another.
import type { LipSync } from "./lipsync";

export const CODES: Record<string, string> = { en: "en-US", ur: "ur-PK", hi: "hi-IN", roman_ur: "ur-PK" };

export function sentences(text: string, most = 170): string[] {
  const parts = text.replace(/\[\d+\]/g, "").replace(/https?:\/\/\S+/g, "").replace(/[*_#`>|•]/g, " ").split(/(?<=[.!?۔।؟])\s+|\n+/).map(s => s.trim()).filter(Boolean);
  const out: string[] = [];
  for (let p of parts) {
    while (p.length > most) {
      const cut = Math.max(p.lastIndexOf("، ", most), p.lastIndexOf(", ", most), p.lastIndexOf(" ", most));
      const at = cut > 40 ? cut + 1 : most;
      out.push(p.slice(0, at).trim()); p = p.slice(at).trim();
    }
    if (p) out.push(p);
  }
  return out;
}

/** The best installed voice: the chosen one if it speaks this language, else a natural one. */
export function findVoice(voices: SpeechSynthesisVoice[], language: string, chosen = ""): SpeechSynthesisVoice | undefined {
  const code = CODES[language] || "en-US", short = code.slice(0, 2);
  const fits = (v: SpeechSynthesisVoice, c: string) => v.lang.toLowerCase().replace("_", "-").startsWith(c.toLowerCase());
  const mine = voices.find(v => v.name === chosen);
  if (mine && fits(mine, short)) return mine;
  const same = voices.filter(v => fits(v, short));
  return same.find(v => /natural|online|neural/i.test(v.name) && fits(v, code)) || same.find(v => /google|female|zira|aria|jenny|uzma|swara/i.test(v.name)) || same[0];
}

export class Speaker {
  private run = 0; private timer: ReturnType<typeof setTimeout> | undefined;
  constructor(private lips: LipSync) {}

  stop() { this.run++; clearTimeout(this.timer); this.lips.stop(); window.speechSynthesis?.cancel(); }

  say(text: string, language: string, voice: SpeechSynthesisVoice | undefined, on: { piece: (s: string) => void; end: () => void }) {
    this.stop();
    const id = this.run, queue = sentences(text);
    const next = () => {
      if (id !== this.run) return;
      clearTimeout(this.timer);
      const piece = queue.shift();
      if (!piece) { this.lips.stop(); on.end(); return; }
      const u = new SpeechSynthesisUtterance(piece);
      if (voice) u.voice = voice;
      u.lang = voice?.lang || CODES[language] || "en-US"; u.rate = 0.98;
      let done = false, began = false;
      const asked = Date.now();
      const finish = () => { if (!done) { done = true; next(); } };
      u.onstart = () => { began = true; if (id === this.run) this.lips.start(piece); };
      u.onboundary = e => { if (id === this.run && e.name !== "sentence") this.lips.word(e.charIndex); };
      u.onend = () => {
        // Some devices have no working voice and "finish" at once: go on with captions at talking speed.
        if (id === this.run && !began && Date.now() - asked < 250 && piece.length > 3) {
          clearTimeout(this.timer); this.lips.start(piece); this.timer = setTimeout(finish, 500 + piece.length * 68);
        } else finish();
      };
      // Without a tap first, browsers refuse to speak: then show the whole text at once.
      u.onerror = e => { if (e.error === "not-allowed") { queue.length = 0; on.piece(text); } finish(); };
      on.piece(piece);
      window.speechSynthesis.speak(u);
      // Some browsers never report the start or the end.
      this.timer = setTimeout(() => { window.speechSynthesis.cancel(); finish(); }, Math.max(6000, piece.length * 160 + 4000));
    };
    next();
  }
}
