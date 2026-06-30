import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";

// next/font self-hosts Inter at build time (no runtime request to Google) and
// exposes it as the `--font-inter` CSS variable that tailwind.config.ts maps to
// `font-sans`. Zero layout shift, zero extra network hop.
const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  title: "know-b4-you-sign — understand what you're signing",
  description:
    "Paste a lease, job offer, loan, insurance policy, or terms of service and get a plain-English summary with the clauses worth a closer look. Not legal advice.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={inter.variable}>
      <body className="font-sans">{children}</body>
    </html>
  );
}
