import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Sign In or Create a Free Account",
  description: "Sign in to CareSphere AI or create a free account to ask health questions, track your health and find nearby care.",
  alternates: { canonical: "/login" },
};

export default function Layout({ children }: { children: React.ReactNode }) {
  return children;
}
