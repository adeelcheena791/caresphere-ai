// The photo is drawn on a dense grid (about 128 x 72 points). Every point
// is moved by smooth, overlapping fields centred on real features measured
// in avatar-wide.jpg (1920 x 1088): lips, jaw, chin, cheeks, brows, eyelids,
// irises, chest and forearms. Because neighbouring points move together,
// skin stretches the way skin does instead of smearing like a sticker.
//
// Landmarks (photo pixels): mouth centre (946, 408), corners (889, 396) and
// (1000, 402), upper lip (947, 385), lower lip (947, 430), chin (945, 498),
// irises (893, 266) and (1021, 279), brows (893, 229) and (1033, 241),
// nose tip (964, 349), neck pivot (950, 545), palms (463, 921) and
// (1505, 910), wrists (509, 1027) and (1413, 997). Re-measured 2026-12-18
// on 2x crops of the face, mouth and hands.

export const VERTEX = `
attribute vec2 p;              // 0..1 across the stage
varying vec2 vPhoto;           // photo pixel this point came from
varying vec2 vMoved;           // photo pixel after movement (for shading)
uniform vec4 view;             // left, top, width, height in photo pixels
uniform vec4 mouth;            // open, wide, round, teeth
uniform vec4 face;             // close, smile, brow, concern
uniform vec4 eyes;             // blink, gazeX, gazeY, squint
uniform vec4 head;             // x, y, turn, lean
uniform vec4 body;             // breath, shoulder, gestureL, gestureR
uniform vec4 hands;            // raiseL, raiseR, swayX, swayY

float g(vec2 p, vec2 c, float rx, float ry){
  vec2 d = (p - c) / vec2(rx, ry);
  return exp(-dot(d, d) * 1.6);
}
vec2 rot(vec2 p, vec2 c, float a){
  float s = sin(a), k = cos(a);
  vec2 d = p - c;
  return c + vec2(d.x * k - d.y * s, d.x * s + d.y * k);
}

void main(){
  vec2 q = view.xy + p * view.zw;
  vec2 d = vec2(0.0);
  float open = mouth.x, wide = mouth.y, round_ = mouth.z;
  float close_ = face.x, smile = face.y;

  // --- hands and forearms: turn a little around each wrist, palms open ---
  float mL = g(q, vec2(463., 921.), 215., 185.);
  float mR = g(q, vec2(1505., 910.), 225., 185.);
  d += (rot(q, vec2(509., 1027.), body.z) - q) * mL + vec2(hands.z, -hands.x) * mL;
  d += (rot(q, vec2(1413., 997.), body.w) - q) * mR + vec2(-hands.z, -hands.y) * mR;

  // --- breathing: chest and shoulders rise and settle ---
  float chest = g(q, vec2(950., 760.), 430., 330.);
  d.y -= body.x * chest;
  d.y -= body.y * (g(q, vec2(620., 620.), 260., 150.) + g(q, vec2(1280., 620.), 260., 150.));

  // --- head: turn and lean around the neck, fading into the shoulders ---
  float headMask = g(q, vec2(945., 305.), 315., 310.);
  vec2 turned = rot(q, vec2(950., 545.), head.z) + head.xy;
  turned = vec2(945., 360.) + (turned - vec2(945., 360.)) * (1.0 + head.w);
  d += (turned - q) * headMask;
  // hair follows a fraction later than the face
  d += hands.zw * 0.35 * g(q, vec2(945., 130.), 280., 150.);

  // --- jaw, chin and cheeks move with the mouth ---
  float jaw = (open - 0.22) * 10.0 - close_ * 5.0 - max(0.0, 0.35 - open) * 10.0;
  d.y += jaw * g(q, vec2(945., 462.), 155., 92.);
  d.y += jaw * 0.55 * g(q, vec2(945., 488.), 105., 62.);
  d.y -= smile * 6.0 * (g(q, vec2(860., 368.), 92., 78.) + g(q, vec2(1038., 376.), 92., 78.));
  d.x += (wide - 1.0) * 26.0 * g(q, vec2(860., 368.), 92., 78.);
  d.x -= (wide - 1.0) * 26.0 * g(q, vec2(1038., 376.), 92., 78.);

  // --- lips ---
  float shut = max(close_, smoothstep(0.38, 0.14, open) * 0.85);
  float upper = -max(0.0, open - 0.35) * 4.0 + shut * 8.0 + mouth.w * 2.5;
  float lower = max(0.0, open - 0.22) * 8.0 - shut * 9.0;
  d.y += upper * g(q, vec2(947., 384.), 76., 28.);
  d.y += lower * g(q, vec2(947., 430.), 76., 32.);
  // corners travel out for wide sounds and a smile, in for round sounds,
  // and drop a little when she is concerned
  float cornerX = (wide - 1.0) * 55.0 + smile * 7.0 - round_ * 13.0;
  float cornerY = -smile * 6.5 + face.w * 5.0 + max(0.0, open - 0.6) * 3.0;
  d += vec2(-cornerX, cornerY) * g(q, vec2(889., 396.), 50., 40.);
  d += vec2( cornerX, cornerY) * g(q, vec2(1000., 402.), 50., 40.);
  // pursed lips push gently forward (a touch larger) on o / u / w
  d += (q - vec2(946., 406.)) * round_ * 0.042 * g(q, vec2(946., 406.), 78., 46.);

  // --- brows ---
  float browUp = -face.z * 7.0;
  d.y += browUp * (g(q, vec2(900., 232.), 80., 30.) + g(q, vec2(1028., 243.), 80., 30.));
  d.y += face.w * 6.0 * (g(q, vec2(940., 238.), 40., 28.) + g(q, vec2(982., 246.), 40., 28.));
  d.x += face.w * 4.0 * g(q, vec2(940., 238.), 40., 28.);
  d.x -= face.w * 4.0 * g(q, vec2(982., 246.), 40., 28.);

  // --- eyelids and gaze ---
  float lid = eyes.x * 15.0 + eyes.w * 3.0;
  d.y += lid * (g(q, vec2(893., 261.), 46., 24.) + g(q, vec2(1021., 274.), 44., 24.));
  d.y -= eyes.x * 3.5 * (g(q, vec2(893., 281.), 42., 19.) + g(q, vec2(1021., 294.), 40., 19.));
  d += vec2(eyes.y, eyes.z) * (g(q, vec2(893., 266.), 21., 17.) + g(q, vec2(1021., 279.), 20., 17.));

  vec2 moved = q + d;
  vPhoto = q;
  vMoved = moved;
  vec2 clip = ((moved - view.xy) / view.zw) * 2.0 - 1.0;
  gl_Position = vec4(clip.x, -clip.y, 0.0, 1.0);
}`;

export const FRAGMENT = `
precision highp float;
varying vec2 vPhoto;
varying vec2 vMoved;
uniform sampler2D photo;
uniform vec2 size;
uniform vec4 mouth;   // open, wide, round, teeth
uniform vec4 face;    // close, smile, brow, concern
uniform vec4 eyes;    // blink, gazeX, gazeY, squint

vec3 sampleAt(vec2 p){ return texture2D(photo, clamp(p / size, 0.001, 0.999)).rgb; }
float ellipse(vec2 p, vec2 c, float rx, float ry){
  vec2 d = (p - c) / vec2(rx, ry);
  return smoothstep(1.0, 0.55, dot(d, d));
}

void main(){
  vec3 c = sampleAt(vPhoto);

  // Inside of the mouth. When the lips press together the teeth must
  // disappear behind them; when the mouth opens wide the inside darkens
  // and the tongue shows at the bottom, as in the photo itself.
  float inner = ellipse(vPhoto, vec2(946., 407.), 54., 18.);
  if (inner > 0.003) {
    vec3 lipTone = sampleAt(vec2(947., 440.)) * 0.92 + vec3(0.05, 0.0, 0.01);
    float seam = exp(-pow((vPhoto.y - 405.) / 2.6, 2.0));
    vec3 closedMouth = lipTone * (1.0 - seam * 0.38);
    float shutF = max(clamp(face.x, 0.0, 1.0), smoothstep(0.38, 0.14, mouth.x) * 0.85);
    c = mix(c, closedMouth, inner * shutF * 0.94);
    float deep = smoothstep(0.55, 0.95, mouth.x);
    vec3 inside = mix(vec3(0.16, 0.035, 0.045), vec3(0.42, 0.13, 0.15),
                      smoothstep(402., 426., vPhoto.y));
    c = mix(c, inside, inner * deep * 0.55 * (1.0 - shutF));
    // teeth catch the light on f / v / s sounds
    float tooth = ellipse(vPhoto, vec2(947., 399.), 46., 10.);
    c += tooth * mouth.w * 0.05;
  }

  // Eyelids: skin from just above each eye closes over it, so a blink
  // looks like a lid coming down rather than the eye being squashed.
  float blink = clamp(eyes.x, 0.0, 1.0);
  if (blink > 0.003) {
    float eL = ellipse(vPhoto, vec2(893., 267.), 38., 16.);
    float eR = ellipse(vPhoto, vec2(1021., 280.), 36., 16.);
    vec3 skinL = sampleAt(vec2(893., 244.));
    vec3 skinR = sampleAt(vec2(1021., 257.));
    float lashL = exp(-pow((vPhoto.y - 275.) / 2.2, 2.0)) * eL;
    float lashR = exp(-pow((vPhoto.y - 288.) / 2.2, 2.0)) * eR;
    c = mix(c, skinL * vec3(0.96, 0.93, 0.90), eL * blink * 0.96);
    c = mix(c, skinR * vec3(0.96, 0.93, 0.90), eR * blink * 0.96);
    c *= 1.0 - (lashL + lashR) * blink * 0.6;
  }

  gl_FragColor = vec4(c, 1.0);
}`;

/** Grid of points covering the stage, with triangle indices. */
export function buildGrid(cols = 128, rows = 72): { points: Float32Array; index: Uint16Array } {
  const points = new Float32Array(cols * rows * 2);
  let k = 0;
  for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
    points[k++] = x / (cols - 1); points[k++] = y / (rows - 1);
  }
  const index = new Uint16Array((cols - 1) * (rows - 1) * 6);
  k = 0;
  for (let y = 0; y < rows - 1; y++) for (let x = 0; x < cols - 1; x++) {
    const a = y * cols + x, b = a + 1, c = a + cols, d = c + 1;
    index[k++] = a; index[k++] = b; index[k++] = c;
    index[k++] = b; index[k++] = d; index[k++] = c;
  }
  return { points, index };
}

export function buildProgram(gl: WebGLRenderingContext): WebGLProgram {
  const program = gl.createProgram();
  if (!program) throw new Error("program");
  for (const [type, code] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]] as const) {
    const shader = gl.createShader(type);
    if (!shader) throw new Error("shader");
    gl.shaderSource(shader, code);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader) || "shader");
    gl.attachShader(program, shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error("link");
  return program;
}
