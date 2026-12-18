// Turns spoken text into mouth shapes, timed like real speech.
//
// The page has no audio stream, so timing comes from the text itself:
// each letter becomes a short mouth event (a viseme) with its own length,
// vowels held longer than consonants, lips fully closed on m / b / p,
// a soft relax at commas and full stops. When the browser reports which
// word it has reached, the rest of the sentence is re-timed to match the
// real voice; when it never reports, the estimated timing still reads as
// natural talking. The mouth is sampled about 60 ms ahead of the sound,
// the way a real speaker shapes the next sound before it is heard.
//
// Extra fields beyond open/wide let the face react to the words: stress
// (a beat the head can nod on), pause, question and energy.

export type MouthNow = {
  open: number;   // 0 lips together, 1 as open as in the photo, a little more for "a"
  wide: number;   // below 1 round lips (o, u, w), above 1 wide (e, i)
  round: number;  // 0..1 how pursed the lips are
  teeth: number;  // 0..1 teeth showing against the lip (f, v, s, z)
  close: number;  // 0..1 lips pressed together (m, b, p)
  stress: number; // 0..1 beat on a stressed word, for a small nod
  pause: number;  // 0..1 at a comma or full stop
  question: number; // 1 while the sentence is a question
  energy: number; // 0..1 overall talking energy, eases in and out
};

type Shape = { open: number; wide: number; round: number; teeth: number; close: number };
type Event = { at: number; len: number; shape: Shape; stress: boolean; pause: boolean; char: number };

const REST: Shape = { open: 0.16, wide: 1, round: 0, teeth: 0, close: 0 };
const CLOSED: Shape = { open: 0.02, wide: 0.98, round: 0, teeth: 0, close: 1 };
const shape = (open: number, wide = 1, round = 0, teeth = 0): Shape => ({ open, wide, round, teeth, close: 0 });

// One row per mouth family. English, Roman Urdu, Urdu script and Hindi
// letters that make the same mouth shape share a row.
const FAMILIES: [string, Shape, number][] = [
  // letters, shape, relative length (1 = an ordinary consonant)
  ["aáàâäãāآاअआाऍऎ", shape(0.95, 1.0), 1.65],          // open jaw: a, aa
  ["eéèêëēےیيएेई", shape(0.52, 1.08), 1.3],               // e, ay
  ["iíìîïīyइिीई", shape(0.38, 1.11), 1.1],                // i, ee
  ["oóòôöõōوओऔोौ", shape(0.72, 0.8, 0.8), 1.55],          // o, au
  ["uúùûüūwउऊुू", shape(0.36, 0.72, 0.95), 1.2],               // u, oo, w
  ["mbpبپمमबपभ", CLOSED, 0.72],                            // lips together
  ["fvفफ़", shape(0.14, 1.04, 0, 1), 0.95],                 // teeth on lip
  ["szcjxسصثشچجزضظशषसचजछझज़", shape(0.26, 1.08, 0, 0.65), 1.0],
  ["lrnldtزلرنتدٹڈڑنलरनतदटडणथधठढड़", shape(0.46, 1.03), 0.85],
  ["kgqhکگقغخحہھكهकगखघहङख़ग़", shape(0.55, 0.98), 0.9],
  ["ع", shape(0.6, 0.98), 1.0],
  ["ؤئء", shape(0.3, 0.95), 0.6],
  ["ًٌٍَُِّْٰ", shape(0.5, 1), 0.5],                        // Urdu vowel marks
  ["ँंः", shape(0.35, 1), 0.5],                             // Hindi nasal / breath marks
  ["्", shape(0.3, 1), 0.35],                               // halant: vowel cut short
  ["0123456789۰۱٢٣٤٥٦٧٨٩०१२३४५६७८९", shape(0.7, 1.02), 1.5],
];
// Two-letter sounds, checked before single letters (Roman Urdu included).
const PAIRS: Record<string, [Shape, number]> = {
  "بھ": [CLOSED, 0.8], "پھ": [shape(0.16, 1.04, 0, 0.9), 0.9], "تھ": [shape(0.34, 1.05, 0, 0.7), 0.9],
  "ٹھ": [shape(0.4, 1.02), 0.9], "ڈھ": [shape(0.42, 1.02), 0.9], "چھ": [shape(0.34, 0.9, 0.35, 0.5), 1.0],
  "جھ": [shape(0.38, 1.04), 0.9], "کھ": [shape(0.5, 0.98), 0.95], "گھ": [shape(0.5, 0.98), 0.95],
  "ڑھ": [shape(0.42, 1.02), 0.9],
  sh: [shape(0.34, 0.86, 0.55, 0.5), 1.1], ch: [shape(0.34, 0.9, 0.35, 0.5), 1.0],
  th: [shape(0.3, 1.06, 0, 0.8), 1.0], ph: [shape(0.16, 1.04, 0, 0.9), 1.0],
  kh: [shape(0.52, 0.98), 1.0], gh: [shape(0.52, 0.98), 1.0], jh: [shape(0.4, 1.05), 1.0],
  bh: [CLOSED, 0.9], dh: [shape(0.46, 1.03), 0.9], zh: [shape(0.34, 0.9, 0.4, 0.5), 1.0],
  oo: [shape(0.38, 0.72, 0.95), 1.65], ee: [shape(0.4, 1.11), 1.55], aa: [shape(0.95, 1), 1.85],
  ai: [shape(0.85, 1.08), 1.6], au: [shape(0.85, 0.85, 0.6), 1.6], ou: [shape(0.75, 0.78, 0.85), 1.6],
  ow: [shape(0.75, 0.78, 0.85), 1.6], ea: [shape(0.58, 1.1), 1.4], ie: [shape(0.46, 1.12), 1.3],
  qu: [shape(0.45, 0.75, 0.9), 1.0], ng: [shape(0.35, 1), 0.9],
};
const TABLE = new Map<string, [Shape, number]>();
for (const [letters, s, len] of FAMILIES) for (const l of letters) if (!TABLE.has(l)) TABLE.set(l, [s, len]);

// "102" is spoken "one hundred two": expand digits so the mouth makes
// those sounds, not one long digit shape.
const ONES = ["zero","one","two","three","four","five","six","seven","eight","nine","ten",
  "eleven","twelve","thirteen","fourteen","fifteen","sixteen","seventeen","eighteen","nineteen"];
const TENS = ["","","twenty","thirty","forty","fifty","sixty","seventy","eighty","ninety"];
function expandNumbers(text: string): string {
  return text.replace(/\d[\d,]*/g, (m) => {
    const n = parseInt(m.replace(/,/g, ""), 10);
    if (!isFinite(n) || n > 9999) return m.split("").map(d => ONES[+d]).join(" ");
    const parts: string[] = [];
    if (n >= 1000) parts.push(ONES[Math.floor(n / 1000)], "thousand");
    if (n % 1000 >= 100) parts.push(ONES[Math.floor((n % 1000) / 100)], "hundred");
    const r = n % 100;
    if (r >= 20) { parts.push(TENS[Math.floor(r / 10)]); if (r % 10) parts.push(ONES[r % 10]); }
    else if (r > 0 || n === 0) parts.push(ONES[r]);
    return parts.join(" ");
  });
}
const PAUSE = /[,.!?;:،۔।؟…—–\n]/;
const STRONG = /[.!?۔।؟]/;

export class LipSync {
  private events: Event[] = [];
  private total = 0;          // estimated sentence length, ms
  private began = 0;          // performance.now() when the sentence started
  private anchorAt = 0;       // character index the voice last reported
  private anchorTime = 0;     // when it reported it
  private rate = 1;           // timeline speed correction from word events
  private offset = 0;         // ms the timeline is shifted to match the voice
  private offsetGoal = 0;     // where word events say the shift should be
  private on = false;
  private question = 0;
  private stoppedAt = -1e9;
  private cur: Shape = { ...REST };
  private energy = 0;
  private last = 0;

  start(text: string) {
    const clean = text.trim();
    this.question = /[?؟]\s*$/.test(clean) ? 1 : 0;
    this.events = [];
    // About 13.5 characters a second is a calm speaking pace; the word
    // events correct this to the real voice within the first words.
    const unit = 1000 / 13.5;
    let at = 0, wordStart = true, wordLen = 0;
    const lower = expandNumbers(clean.toLowerCase());
    for (let i = 0; i < lower.length; i++) {
      const pair = PAIRS[lower.slice(i, i + 2)];
      const ch = lower[i];
      if (pair) {
        this.events.push({ at, len: pair[1] * unit, shape: pair[0], stress: wordStart, pause: false, char: i });
        at += pair[1] * unit; i++; wordStart = false; wordLen += 2; continue;
      }
      if (ch === " " || ch === "\u00a0") {
        this.events.push({ at, len: unit * 0.55, shape: { open: 0.3, wide: 1, round: 0, teeth: 0, close: 0 }, stress: false, pause: false, char: i });
        at += unit * 0.55; wordStart = true; wordLen = 0; continue;
      }
      if (PAUSE.test(ch)) {
        const len = unit * (STRONG.test(ch) ? 4.2 : 2.4);
        this.events.push({ at, len, shape: { open: 0.1, wide: 1, round: 0, teeth: 0, close: 0.25 }, stress: false, pause: true, char: i });
        at += len; wordStart = true; wordLen = 0; continue;
      }
      // Silent final "e" (please, fever is not, but "please"/"above" are):
      // no mouth event, the previous sound simply carries on.
      if (ch === "e" && wordLen >= 3 && !/[aeiou]/.test(lower[i - 1]) &&
          (i + 1 >= lower.length || /[\s,.!?;:]/.test(lower[i + 1]))) { wordLen++; continue; }
      const hit = TABLE.get(ch);
      let s = hit ? hit[0] : shape(0.45, 1.01);
      // Unstressed vowels shrink toward a schwa instead of full shapes.
      if (!wordStart && wordLen >= 2 && /[aeiou]/.test(ch))
        s = { ...s, open: s.open * 0.78 + 0.08, wide: 1 + (s.wide - 1) * 0.7, round: s.round * 0.8 };
      const len = (hit ? hit[1] : 0.9) * unit;
      // A beat lands on the first sound of a longer word, not on "a" or "to".
      const stress = wordStart && !/^(a|an|the|to|of|in|is|it|or|and|aur|ka|ki|ke|hai|se|mein)\b/.test(lower.slice(i));
      this.events.push({ at, len, shape: s, stress, pause: false, char: i });
      at += len; wordStart = false; wordLen++;
    }
    this.total = Math.max(at, 300);
    this.began = performance.now();
    this.anchorAt = 0; this.anchorTime = this.began; this.rate = 1;
    this.offset = 0; this.offsetGoal = 0;
    this.on = true;
  }

  /** The voice has reached this character of the sentence. */
  word(index: number) {
    if (!this.on || index <= 0) return;
    const now = performance.now();
    const atMs = this.msOf(index);            // timeline time of this word
    const freePos = (now - this.began) * this.rate;
    // Shift the whole timeline so this word lands now (drift correction),
    // eased in now() so the mouth never jumps.
    this.offsetGoal = Math.max(-900, Math.min(900, atMs - freePos));
    // Pace from the slope between the last two reported words.
    if (this.anchorAt > 0 && index > this.anchorAt && now > this.anchorTime + 120) {
      const want = Math.min(1.7, Math.max(0.6,
        (atMs - this.msOf(this.anchorAt)) / (now - this.anchorTime)));
      this.rate = this.rate * 0.5 + want * 0.5;
    }
    this.anchorAt = index; this.anchorTime = now;
  }

  /** Timeline time (ms) of a character, from the events' own indices. */
  private msOf(index: number): number {
    let prev = this.events[0];
    for (const e of this.events) {
      if (e.char >= index) {
        if (!prev || e === prev) return e.at;
        const span = Math.max(1, e.char - prev.char);
        return prev.at + (e.at - prev.at) * Math.min(1, (index - prev.char) / span);
      }
      prev = e;
    }
    return this.total;
  }

  stop() {
    if (this.on) this.stoppedAt = performance.now();
    this.on = false;
  }

  /** The mouth now. Called for every picture frame. */
  now(t: number): MouthNow {
    const dt = Math.min(80, Math.max(0, t - this.last));
    this.last = t;
    let goal: Shape = REST, stress = 0, pause = 0;

    if (this.on && this.events.length) {
      // Sample 60 ms ahead so the lips shape the sound before it is heard.
      this.offset += (this.offsetGoal - this.offset) * (1 - Math.exp(-dt / 180));
      const elapsed = (t + 60 - this.began) * this.rate + this.offset;
      const pos = Math.min(elapsed, this.total + 400);
      // Coarticulation: nearby sounds blend, the current one weighs most.
      let wSum = 0, open = 0, wide = 0, round = 0, teeth = 0, close = 0;
      for (const e of this.events) {
        const mid = e.at + e.len / 2;
        // Coarticulation is asymmetric: the mouth prepares the NEXT sound
        // early (wide reach ahead) but leaves the last one quickly.
        const ahead = pos < mid;
        const sigma = Math.max(ahead ? 62 : 44, e.len * (ahead ? 0.95 : 0.68));
        const d = (pos - mid) / sigma;
        if (d < -3 || d > 3) continue;
        const w = Math.exp(-d * d * 1.35);
        wSum += w; open += e.shape.open * w; wide += e.shape.wide * w;
        round += e.shape.round * w; teeth += e.shape.teeth * w;
        // Pressed lips are not averaged away by neighbours: the strongest
        // closure nearby wins, so m/b/p really shut for their moment.
        if (e.shape.close > 0) close = Math.max(close, e.shape.close * Math.exp(-d * d * 1.8));
        if (e.stress) stress = Math.max(stress, Math.exp(-Math.pow((pos - e.at) / 150, 2)));
        if (e.pause) pause = Math.max(pause, Math.exp(-Math.pow((pos - mid) / (e.len * 0.7), 2)));
      }
      if (wSum > 0.001) {
        goal = { open: open / wSum, wide: wide / wSum, round: round / wSum, teeth: teeth / wSum, close };
        if (goal.close > 0.4) goal.open = Math.min(goal.open, 0.15 - goal.close * 0.14);
      }
      if (pos > this.total + 250) goal = REST;
    }

    // Fast attack while talking, soft settle when stopped: the mouth is
    // closed and calm well within 0.3 s of an interruption.
    const tau = this.on ? 36 : 85;
    const k = 1 - Math.exp(-dt / tau);
    this.cur.open += (goal.open - this.cur.open) * k;
    this.cur.wide += (goal.wide - this.cur.wide) * k;
    this.cur.round += (goal.round - this.cur.round) * k;
    this.cur.teeth += (goal.teeth - this.cur.teeth) * k;
    this.cur.close += (goal.close - this.cur.close) * k;
    this.energy += ((this.on ? 1 : 0) - this.energy) * (1 - Math.exp(-dt / (this.on ? 260 : 420)));

    return {
      open: this.cur.open, wide: this.cur.wide, round: this.cur.round,
      teeth: this.cur.teeth, close: this.cur.close,
      stress: this.on ? stress : 0, pause: this.on ? pause : 0,
      question: this.on ? this.question : 0, energy: this.energy,
    };
  }
}
