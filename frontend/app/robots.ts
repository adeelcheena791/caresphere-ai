import type { MetadataRoute } from "next";
import { SITE_URL } from "./lib/site";

// Only the public pages are for search engines; personal pages stay out.
export default function robots(): MetadataRoute.Robots {
  return {
    rules: [{ userAgent: "*", allow: ["/", "/login"],
      disallow: ["/api/", "/dashboard", "/ask", "/voice", "/gym", "/health", "/weather", "/nearby", "/doctors",
        "/reports", "/library", "/profile", "/system", "/evaluation", "/reset-password", "/register"] }],
    sitemap: `${SITE_URL}/sitemap.xml`,
    host: SITE_URL,
  };
}
