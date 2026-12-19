const backend = (process.env.BACKEND_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
const api = process.env.NEXT_PUBLIC_API_URL || "";
// On Vercel the site knows its own address, and vercel.json sends /api to the server.
const liveAddress = process.env.NEXT_PUBLIC_SITE_URL
  || (process.env.VERCEL_PROJECT_PRODUCTION_URL ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}` : "");
const apiElsewhere = process.env.VERCEL && !process.env.BACKEND_URL;
const dev = process.env.NODE_ENV !== "production";

// What the pages may load. Add an address here before using a new outside service.
const policy = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${dev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob: https://tile.openstreetmap.org https://cdn.jsdelivr.net" + (api ? ` ${new URL(api, "http://localhost").origin}` : ""),
  `connect-src 'self'${dev ? " ws:" : ""}${api ? ` ${new URL(api, "http://localhost").origin}` : ""}`,
  "font-src 'self' data:", "object-src 'none'", "base-uri 'self'", "form-action 'self'", "frame-ancestors 'none'",
].join("; ");

/** @type {import('next').NextConfig} */
const nextConfig = {
  poweredByHeader: false,
  // A second copy (for example for testing) can build into its own folder.
  distDir: process.env.NEXT_DIST_DIR || ".next",
  output: process.env.NEXT_STANDALONE ? "standalone" : undefined,
  experimental: { proxyTimeout: 120000 },
  ...(liveAddress ? { env: { NEXT_PUBLIC_SITE_URL: liveAddress } } : {}),
  async rewrites() { return apiElsewhere ? [] : [{ source: "/api/:path*", destination: `${backend}/:path*` }]; },
  async headers() {
    return [{ source: "/:path*", headers: [
      { key: "Content-Security-Policy", value: policy },
      { key: "X-Content-Type-Options", value: "nosniff" },
      { key: "X-Frame-Options", value: "DENY" },
      // The map service needs to see which site asks, never the full address.
      { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
      { key: "Permissions-Policy", value: "camera=(), microphone=(self), geolocation=(self), payment=()" },
      ...(dev ? [] : [{ key: "Strict-Transport-Security", value: "max-age=31536000" }]),
    ] }, {
      // Pictures change rarely: browsers keep them for a week instead of
      // downloading them on every visit. Give a changed picture a new name.
      source: "/:all*(webp|jpg|jpeg|png|svg|ico)",
      headers: [{ key: "Cache-Control", value: "public, max-age=604800, stale-while-revalidate=86400" }],
    }];
  },
};
export default nextConfig;
