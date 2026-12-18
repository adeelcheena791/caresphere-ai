"use client";
import { useEffect, useRef, useState } from "react";
import type { LipSync } from "./lipsync";
import { buildGrid, buildProgram } from "./avatar/mesh";
import { Motion } from "./avatar/motion";

// A living portrait: the photo is moved on a dense grid by the motion
// director (blinks, gaze, head, breathing, gestures) while the mouth
// follows the spoken words. The still photo shows first and stays as the
// fallback if movement is not possible on this device.
const PHOTO = "/avatar-wide.jpg", W = 1920, H = 1088;
// Keep the face centred in the upper part at every stage shape.
const FOCUS_X = 0.492, FOCUS_Y = 0.34;

export default function AvatarStage({ state, lips }: { state: string; lips: React.RefObject<LipSync | null> }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const mood = useRef(state);
  mood.current = state;
  const [moving, setMoving] = useState(false);

  useEffect(() => {
    const el = canvas.current;
    if (!el) return;
    const gl = el.getContext("webgl", { antialias: true, alpha: false, powerPreference: "high-performance" });
    if (!gl) return; // the still photo stays, with no error shown
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    const motion = new Motion(reduced.matches);
    const onReduced = () => motion.setReduced(reduced.matches);
    reduced.addEventListener?.("change", onReduced);

    let frame = 0, gone = false, visible = true, onScreen = true;
    let quality = Math.min(window.devicePixelRatio || 1, 1.75);
    let slowFrames = 0, lastT = performance.now();

    const photo = new Image();
    photo.onload = () => {
      if (gone) return;
      let program: WebGLProgram;
      try { program = buildProgram(gl); } catch { return; }
      gl.useProgram(program);
      const grid = buildGrid();
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
      gl.bufferData(gl.ARRAY_BUFFER, grid.points, gl.STATIC_DRAW);
      const at = gl.getAttribLocation(program, "p");
      gl.enableVertexAttribArray(at);
      gl.vertexAttribPointer(at, 2, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, grid.index, gl.STATIC_DRAW);
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      for (const [k, v] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE],
        [gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR]] as const)
        gl.texParameteri(gl.TEXTURE_2D, k, v);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, photo);
      const u = (n: string) => gl.getUniformLocation(program, n);
      const set = {
        view: u("view"), size: u("size"), mouth: u("mouth"), face: u("face"),
        eyes: u("eyes"), head: u("head"), body: u("body"), hands: u("hands"),
      };
      gl.uniform2f(set.size, W, H);
      const count = grid.index.length;

      const draw = (t: number) => {
        frame = requestAnimationFrame(draw);
        if (!visible || !onScreen) { lastT = t; return; }
        // If a phone cannot keep up, draw a little smaller rather than
        // dropping frames; the picture stays smooth.
        const gap = t - lastT; lastT = t;
        if (gap > 26 && quality > 0.85) { if (++slowFrames > 45) { quality = Math.max(0.85, quality - 0.3); slowFrames = 0; } }
        else slowFrames = Math.max(0, slowFrames - 1);

        const cw = Math.round(el.clientWidth * quality), ch = Math.round(el.clientHeight * quality);
        if (!cw || !ch) return;
        if (el.width !== cw || el.height !== ch) { el.width = cw; el.height = ch; gl.viewport(0, 0, cw, ch); }
        const scale = Math.max(cw / W, ch / H), vw = cw / scale, vh = ch / scale;
        gl.uniform4f(set.view,
          Math.min(W - vw, Math.max(0, FOCUS_X * W - vw / 2)),
          Math.min(H - vh, Math.max(0, FOCUS_Y * H - vh / 2)), vw, vh);

        const mouth = lips.current?.now(t) ?? {
          open: 0.16, wide: 1, round: 0, teeth: 0, close: 0,
          stress: 0, pause: 0, question: 0, energy: 0,
        };
        const pose = motion.frame(t, mood.current, mouth);
        gl.uniform4fv(set.mouth, pose.mouth);
        gl.uniform4fv(set.face, pose.face);
        gl.uniform4fv(set.eyes, pose.eyes);
        gl.uniform4fv(set.head, pose.head);
        gl.uniform4fv(set.body, pose.body);
        gl.uniform4fv(set.hands, pose.hands);
        gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_SHORT, 0);
      };
      frame = requestAnimationFrame(draw);
      setMoving(true);
    };
    photo.src = PHOTO;

    const onVisibility = () => { visible = !document.hidden; };
    document.addEventListener("visibilitychange", onVisibility);
    const watcher = new IntersectionObserver(entries => { onScreen = entries[0]?.isIntersecting ?? true; });
    watcher.observe(el);

    return () => {
      gone = true;
      cancelAnimationFrame(frame);
      reduced.removeEventListener?.("change", onReduced);
      document.removeEventListener("visibilitychange", onVisibility);
      watcher.disconnect();
      // The drawing surface is not shut down here: React may open this
      // view again on the same canvas (it always does once in development).
    };
  }, [lips]);

  return <>
    <img src={PHOTO} alt="CareSphere AI healthcare assistant"
      style={{ objectPosition: `${FOCUS_X * 100}% ${FOCUS_Y * 100}%` }} />
    <canvas ref={canvas} className="va-canvas" aria-hidden="true"
      style={{ opacity: moving ? 1 : 0 }} />
  </>;
}
