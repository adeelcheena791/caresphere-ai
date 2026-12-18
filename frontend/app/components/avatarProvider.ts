// What the avatar can be doing. The movement itself is in AvatarStage.tsx (the
// photo is moved in real time) and lipsync.ts (mouth shapes from the spoken text).
export type AvatarState = "idle" | "listening" | "processing" | "speaking" | "interrupted" | "error";
