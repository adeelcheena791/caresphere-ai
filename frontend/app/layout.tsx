import type { Metadata, Viewport } from "next";
import "leaflet/dist/leaflet.css";
import "./globals.css";
import "./app.css";
import { CREATOR, DESCRIPTION, SAME_AS, SITE_NAME, SITE_URL, TAGLINE } from "./lib/site";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: { default: `${SITE_NAME} – ${TAGLINE}`, template: `%s | ${SITE_NAME}` },
  description: DESCRIPTION,
  applicationName: SITE_NAME,
  keywords: ["CareSphere AI", "CareSphere", "Care Sphere AI", "AI health companion", "AI health assistant", "health questions",
    "speaking health avatar", "Urdu health information", "nearby hospitals", "find doctors", "Muhammad Adeel Cheena"],
  authors: [{ name: CREATOR, url: SITE_URL }],
  creator: CREATOR,
  publisher: CREATOR,
  category: "health",
  alternates: { canonical: "/" },
  openGraph: { type: "website", siteName: SITE_NAME, title: `${SITE_NAME} – ${TAGLINE}`, description: DESCRIPTION, url: "/", locale: "en_US" },
  twitter: { card: "summary_large_image", title: `${SITE_NAME} – ${TAGLINE}`, description: DESCRIPTION },
  robots: { index: true, follow: true, googleBot: { index: true, follow: true, "max-image-preview": "large", "max-snippet": -1 } },
};
export const viewport: Viewport = { width: "device-width", initialScale: 1, viewportFit: "cover", themeColor: "#050a1e" };

// Tells Google, in its own format, what the site is and who created it.
const person = { "@type": "Person", "@id": `${SITE_URL}/#creator`, name: CREATOR, jobTitle: `Founder of ${SITE_NAME}`,
  affiliation: { "@type": "CollegeOrUniversity", name: "Zhengzhou University" }, ...(SAME_AS.length ? { sameAs: SAME_AS } : {}) };
const structured = {
  "@context": "https://schema.org",
  "@graph": [
    { "@type": "WebSite", "@id": `${SITE_URL}/#website`, url: `${SITE_URL}/`, name: SITE_NAME, alternateName: ["CareSphere", "Care Sphere AI"],
      description: DESCRIPTION, inLanguage: "en", creator: { "@id": `${SITE_URL}/#creator` }, publisher: { "@id": `${SITE_URL}/#creator` } },
    { "@type": "WebApplication", "@id": `${SITE_URL}/#app`, name: SITE_NAME, url: `${SITE_URL}/`, description: DESCRIPTION,
      applicationCategory: "HealthApplication", operatingSystem: "Any web browser", inLanguage: ["en", "ur", "hi"],
      offers: { "@type": "Offer", price: "0", priceCurrency: "USD" }, image: `${SITE_URL}/opengraph-image`,
      creator: { "@id": `${SITE_URL}/#creator` }, author: { "@id": `${SITE_URL}/#creator` } },
    person,
  ],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(structured).replace(/</g, "\\u003c") }} />
        {children}
      </body>
    </html>
  );
}
