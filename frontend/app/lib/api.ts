// The only file that talks to the server. Pages call api("/path").
// By default requests go to this same site under /api, and next.config.mjs passes
// them on, so the server's address and the session cookies stay on one domain.
const BASE = (process.env.NEXT_PUBLIC_API_URL || "/api").replace(/\/$/, "");
const TOKEN = "access_token", CSRF = "csrf_token", FORGET = "cs_do_not_remember";

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}
type Options = { method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE"; body?: unknown; form?: FormData; signal?: AbortSignal };

export const hasToken = () => typeof window !== "undefined" && !!sessionStorage.getItem(TOKEN);
export function saveSession(d: { access_token: string; csrf_token: string }, remember = true) {
  sessionStorage.setItem(TOKEN, d.access_token);
  sessionStorage.setItem(CSRF, d.csrf_token);
  if (remember) localStorage.removeItem(FORGET); else localStorage.setItem(FORGET, "1");
}
export function clearSession() {
  for (const k of Object.keys(sessionStorage)) if (k.startsWith("gym-")) sessionStorage.removeItem(k);
  sessionStorage.removeItem(TOKEN); sessionStorage.removeItem(CSRF); }

const cookie = (name: string) => document.cookie.split("; ").find(c => c.startsWith(name + "="))?.slice(name.length + 1) || "";

async function renew(): Promise<boolean> {
  const csrf = decodeURIComponent(cookie(CSRF)) || sessionStorage.getItem(CSRF) || "";
  if (!csrf) return false;
  const r = await fetch(`${BASE}/auth/refresh`, { method: "POST", credentials: "include", headers: { "X-CSRF-Token": csrf } }).catch(() => null);
  if (!r?.ok) return false;
  const d = await r.json();
  sessionStorage.setItem(TOKEN, d.access_token);
  sessionStorage.setItem(CSRF, d.csrf_token);
  return true;
}
let renewing: Promise<boolean> | null = null;
/** Get a new access token. One at a time, across all open tabs. */
export function renewSession(): Promise<boolean> {
  if (!hasToken() && localStorage.getItem(FORGET)) return Promise.resolve(false);
  const locks = (navigator as any).locks;
  renewing ??= (locks ? locks.request("caresphere-session", renew) as Promise<boolean> : renew()).finally(() => { renewing = null; });
  return renewing!;
}

function message(status: number, d: any): string {
  if (typeof d?.detail === "string") return d.detail;
  if (Array.isArray(d?.detail) && d.detail[0]?.msg) return String(d.detail[0].msg).replace(/^Value error, /, "");
  if (status === 429) return "Too many requests. Please wait a moment.";
  if (status >= 500) return "CareSphere is not available right now. Please try again in a moment.";
  return "Something went wrong. Please try again.";
}

export async function api<T = any>(path: string, { method = "GET", body, form, signal }: Options = {}): Promise<T> {
  const send = () => {
    const token = sessionStorage.getItem(TOKEN);
    return fetch(BASE + path, {
      method, signal, credentials: "include", body: form ?? (body === undefined ? undefined : JSON.stringify(body)),
      headers: { ...(body === undefined ? {} : { "Content-Type": "application/json" }), ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    });
  };
  let r: Response;
  try {
    if (!hasToken() && !path.startsWith("/auth/")) await renewSession();
    r = await send();
    if (r.status === 401 && !path.startsWith("/auth/login") && await renewSession()) r = await send();
  } catch (e: any) {
    if (e?.name === "AbortError") throw e;
    throw new ApiError(0, "Please check your internet connection and try again.");
  }
  const d = await r.json().catch(() => ({}));
  if (r.status === 401 && !path.startsWith("/auth/login")) {
    clearSession();
    if (!window.location.pathname.startsWith("/login")) window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
  }
  if (!r.ok) throw new ApiError(r.status, message(r.status, d));
  return d as T;
}

export async function signOut() {
  const csrf = decodeURIComponent(cookie(CSRF)) || sessionStorage.getItem(CSRF) || "";
  await fetch(`${BASE}/auth/logout`, { method: "POST", credentials: "include", headers: { "X-CSRF-Token": csrf } }).catch(() => undefined);
  clearSession();
  window.location.href = "/login";
}

/** Uploaded photos come from the server, all others from this site. */
export const fileUrl = (path: string) => path.startsWith("/doctor-photos/") ? BASE + path : path;

/** Where the person is, or null when they do not allow it. Never stored. */
export function whereAmI(): Promise<{ lat: number; lon: number } | null> {
  return new Promise(resolve => {
    if (!navigator.geolocation) return resolve(null);
    navigator.geolocation.getCurrentPosition(p => resolve({ lat: p.coords.latitude, lon: p.coords.longitude }),
      () => resolve(null), { timeout: 10000, maximumAge: 300000, enableHighAccuracy: true });
  });
}
