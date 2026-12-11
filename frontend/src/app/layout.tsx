import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "PhishLens × ReviewShield — Unified Phishing & Review Trust Platform",
  description:
    "Unified AI trust platform combining PhishLens multimodal phishing/brand-spoof detection with ReviewShield fake-review, AI-authorship, collusion-graph, and storefront intelligence.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      suppressHydrationWarning
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <head>
        <meta name="darkreader-lock" />
      </head>
      <body
        suppressHydrationWarning
        className="min-h-full bg-slate-950 text-slate-100 flex flex-col"
      >
        {children}
      </body>
    </html>
  );
}
