/** Facts about the site used by search engines and link previews.
 *  SITE_URL is the public address, set when the live site is built. */
export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000").replace(/\/+$/, "");
export const SITE_NAME = "CareSphere AI";
export const CREATOR = "Muhammad Adeel Cheena";
export const TAGLINE = "Your AI Health Companion";
export const DESCRIPTION =
  "CareSphere AI is a free multilingual AI health companion created by Muhammad Adeel Cheena. Ask health questions answered from trusted medical sources, talk to a speaking avatar, track your health, check weather health tips and find nearby care.";
/** Profiles of the creator (GitHub, LinkedIn...), comma separated, so Google can connect them. */
export const SAME_AS = (process.env.NEXT_PUBLIC_SAME_AS || "").split(",").map(s => s.trim()).filter(Boolean);
