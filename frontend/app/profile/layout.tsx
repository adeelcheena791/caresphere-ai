import type { Metadata } from "next";

// A page for signed-in people: it gets a clear tab title, but stays out of search results.
export const metadata: Metadata = { title: "Profile & Privacy", robots: { index: false, follow: false } };

export default function Layout({ children }: { children: React.ReactNode }) {
  return children;
}
