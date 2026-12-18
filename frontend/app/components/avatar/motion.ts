// The motion director: decides how the whole person moves, frame by frame.
// Blinks, gaze, head turns and nods, breathing and hand gestures are all
// scheduled here with random timing so nothing visibly loops, and every
// change of state blends over a few hundred milliseconds.

import type { MouthNow } from "../lipsync";

export type Pose = {
  mouth: [number, number, number, number]; // open, wide, round, teeth
  face: [number, number, number, number];  // close, smile, brow, concern
  eyes: [number, number, number, number];  // blink, gazeX, gazeY, squint
  head: [number, number, number, number];  // x, y, turn, lean
  body: [number, number, number, number];  // breath, shoulder, gestureL, gestureR
  hands: [number, number, number, number]; // raiseL, raiseR, swayX, swayY
};

type StateName = "idle" | "listening" | "processing" | "speaking" | "interrupted" | "error";
const NAMES: StateName[] = ["idle", "listening", "processing", "speaking", "interrupted", "error"];

// How each state feels. smile/brow/concern 0..1, lean is a gentle scale,
// breathRate in breaths per second, gesture is hand energy 0..1.
const MOOD: Record<StateName, { smile: number; brow: number; concern: number; lean: number; headY: number; breath: number; gesture: number; gaze: number }> = {
  idle:        { smile: 0.55, brow: 0.08, concern: 0,    lean: 0,      headY: 0,  breath: 0.21, gesture: 0.06, gaze: 0.5 },
  listening:   { smile: 0.45, brow: 0.22, concern: 0,    lean: 0.013,  headY: 2,  breath: 0.2,  gesture: 0.04, gaze: 0.15 },
  processing:  { smile: 0.16, brow: 0.55, concern: 0.22, lean: -0.004, headY: -2, breath: 0.23, gesture: 0.02, gaze: 1 },
  speaking:    { smile: 0.34,  brow: 0.3,  concern: 0,    lean: 0.007,  headY: 0,  breath: 0.3,  gesture: 1,    gaze: 0.35 },
  interrupted: { smile: 0.34, brow: 0.3,  concern: 0.1,  lean: 0.002,  headY: 1,  breath: 0.24, gesture: 0.1,  gaze: 0.3 },
  error:       { smile: 0.06, brow: 0.35, concern: 0.85, lean: 0.004,  headY: 4,  breath: 0.26, gesture: 0.03, gaze: 0.4 },
};

const clamp01 = (v: number) => Math.min(1, Math.max(0, v));
const ease = (cur: number, goal: number, dt: number, tau: number) =>
  cur + (goal - cur) * (1 - Math.exp(-dt / tau));

export class Motion {
  private weights: Record<StateName, number> = { idle: 1, listening: 0, processing: 0, speaking: 0, interrupted: 0, error: 0 };
  private last = 0;
  private blinkAt = 1400; private blinkLen = 210; private blinkPhase = -1;
  private gaze = { x: 0, y: 0, tx: 0, ty: 0, next: 0 };
  private wander = { x: 0, y: 0, turn: 0, tx: 0, ty: 0, tturn: 0, next: 0 };
  private nod = { pos: 0, vel: 0, wasStress: 0, listenAt: 2600 };
  private breathPhase = 0;
  private gesture = { next: 0, l: 0, r: 0, tl: 0, tr: 0, rl: 0, rr: 0, trl: 0, trr: 0 };
  private smile = 0.55; private brow = 0.1; private concern = 0; private lean = 0;
  private prevState = "idle";

  constructor(private reduced: boolean) {}

  setReduced(v: boolean) { this.reduced = v; }

  private mood(key: keyof typeof MOOD.idle): number {
    let sum = 0;
    for (const n of NAMES) sum += this.weights[n] * MOOD[n][key];
    return sum;
  }

  frame(t: number, state: string, m: MouthNow): Pose {
    const dt = Math.min(80, Math.max(1, t - this.last));
    this.last = t;
    const calm = this.reduced ? 0 : 1;
    const name = (NAMES.includes(state as StateName) ? state : "idle") as StateName;

    // State blending over roughly 400 ms.
    for (const n of NAMES) this.weights[n] = ease(this.weights[n], n === name ? 1 : 0, dt, 150);
    if (name !== this.prevState) {
      // A blink on a change of thought reads as very human.
      if (name === "processing" || name === "speaking") this.blinkAt = Math.min(this.blinkAt, t + 120);
      this.prevState = name;
    }
    const speaking = this.weights.speaking, listening = this.weights.listening,
      thinking = this.weights.processing;

    // ---- blinking: every 2-6 s, 150-250 ms, sometimes double ----
    if (this.blinkPhase < 0 && t >= this.blinkAt) { this.blinkPhase = 0; this.blinkLen = 180 + Math.random() * 80; }
    let blink = 0;
    if (this.blinkPhase >= 0) {
      this.blinkPhase += dt;
      const u = this.blinkPhase / this.blinkLen;
      if (u >= 1) {
        this.blinkPhase = -1;
        const base = thinking > 0.5 ? 1400 + Math.random() * 1800 : 2100 + Math.random() * 3800;
        this.blinkAt = t + (Math.random() < 0.14 ? 240 + Math.random() * 160 : base);
      } else blink = u < 0.38 ? Math.sin(u / 0.38 * Math.PI / 2) : Math.cos((u - 0.38) / 0.62 * Math.PI / 2) ** 1.3;
    }

    // ---- gaze: mostly at the viewer, tiny saccades, away while thinking ----
    if (t >= this.gaze.next) {
      this.gaze.next = t + 700 + Math.random() * 1900;
      const away = this.mood("gaze");
      if (thinking > 0.45 && Math.random() < 0.75) {
        this.gaze.tx = (Math.random() < 0.5 ? -1 : 1) * (5 + Math.random() * 3.5);
        this.gaze.ty = -(3 + Math.random() * 3);
      } else {
        this.gaze.tx = (Math.random() - 0.5) * 5 * away;
        this.gaze.ty = (Math.random() - 0.5) * 3.2 * away + thinking * -1.6;
      }
    }
    this.gaze.x = ease(this.gaze.x, this.gaze.tx * calm, dt, 55);
    this.gaze.y = ease(this.gaze.y, this.gaze.ty * calm, dt, 55);

    // ---- head wander: fresh targets, never a visible loop ----
    if (t >= this.wander.next) {
      this.wander.next = t + 1300 + Math.random() * 2400;
      const amp = 0.55 + speaking * 0.75;
      this.wander.tx = (Math.random() - 0.5) * 13 * amp;
      this.wander.ty = (Math.random() - 0.5) * 7 * amp;
      this.wander.tturn = (Math.random() - 0.5) * 0.045 * amp + thinking * 0.035;
    }
    this.wander.x = ease(this.wander.x, this.wander.tx, dt, 620);
    this.wander.y = ease(this.wander.y, this.wander.ty, dt, 620);
    this.wander.turn = ease(this.wander.turn, this.wander.tturn, dt, 680);

    // ---- nods: a spring kicked by stressed words and by listening ----
    if (m.stress > 0.72 && this.nod.wasStress <= 0.72 && speaking > 0.3) this.nod.vel += 20 + m.energy * 16;
    this.nod.wasStress = m.stress;
    if (listening > 0.6 && t >= this.nod.listenAt) {
      this.nod.listenAt = t + 2400 + Math.random() * 2600;
      this.nod.vel += 30;
    }
    const spring = -this.nod.pos * 0.011 - this.nod.vel * 0.0022;
    this.nod.vel += spring * dt;
    this.nod.pos = Math.max(-2.5, Math.min(6.5, this.nod.pos + this.nod.vel * dt / 60));

    // ---- breathing, quicker and deeper while speaking ----
    this.breathPhase += dt / 1000 * this.mood("breath") * Math.PI * 2;
    const breathAmp = this.reduced ? 1.6 : 2.4 + speaking * 1.7;
    const breath = Math.sin(this.breathPhase) * breathAmp;
    const shoulder = Math.max(0, Math.sin(this.breathPhase - 0.5)) * (1.1 + speaking * 0.9) * calm;

    // ---- hand gestures: a new explaining shape every few seconds ----
    const gEnergy = this.mood("gesture") * m.energy * calm;
    if (t >= this.gesture.next) {
      this.gesture.next = t + 2100 + Math.random() * 2600;
      const lead = Math.random();
      this.gesture.tl = lead < 0.62 ? 12 + Math.random() * 22 : Math.random() * 8;
      this.gesture.tr = lead > 0.38 ? 12 + Math.random() * 22 : Math.random() * 8;
      this.gesture.trl = (Math.random() - 0.5) * 0.08;
      this.gesture.trr = (Math.random() - 0.5) * 0.08;
    }
    const beat = 1 + m.stress * 0.35;
    this.gesture.l = ease(this.gesture.l, this.gesture.tl * gEnergy * beat, dt, 430);
    this.gesture.r = ease(this.gesture.r, this.gesture.tr * gEnergy * beat, dt, 430);
    this.gesture.rl = ease(this.gesture.rl, this.gesture.trl * gEnergy, dt, 480);
    this.gesture.rr = ease(this.gesture.rr, this.gesture.trr * gEnergy, dt, 480);
    // a gentle living sway so resting hands are not frozen
    const sway = calm * (0.35 + speaking * 0.65);
    const swayX = sway * 2.2 * Math.sin(t / 1000 * 0.83 + 1.2);
    const swayY = sway * 1.8 * Math.sin(t / 1000 * 1.07);

    // ---- expression ----
    const questionTilt = m.question * speaking * 0.028;
    this.smile = ease(this.smile, clamp01(this.mood("smile") + speaking * m.energy * 0.12 - m.pause * 0.05), dt, 300);
    this.brow = ease(this.brow, clamp01(this.mood("brow") + speaking * (m.stress * 0.35 + m.question * 0.4)), dt, 190);
    this.concern = ease(this.concern, this.mood("concern"), dt, 320);
    this.lean = ease(this.lean, this.mood("lean") * calm, dt, 420);

    const headX = calm * (this.wander.x + swayX * 0.4);
    const headY = calm * (this.wander.y + this.mood("headY") + this.nod.pos) + breath * 0.22;
    const turn = calm * (this.wander.turn + questionTilt);

    return {
      mouth: [0.16 + (m.open - 0.16) * 0.74, 1 + (m.wide - 1) * 0.85, m.round, m.teeth],
      face: [m.close, this.smile * (this.reduced ? 0.6 : 1), this.brow, this.concern],
      eyes: [blink, this.gaze.x, this.gaze.y, listening * 0.35 + this.concern * 0.3],
      head: [headX, headY, turn, this.lean],
      body: [breath, shoulder, this.gesture.rl, this.gesture.rr],
      hands: [this.gesture.l, this.gesture.r, swayX, swayY],
    };
  }
}
