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
  title: "PhishLens — Multimodal Phishing & Brand-Spoof Detector",
  description:
    "Real-time multimodal phishing detection combining URL lexical/entropy analysis, HTML/DOM structural inspection, TLS verification, and visual screenshot verification.",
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
