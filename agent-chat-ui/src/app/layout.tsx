import type { Metadata } from "next";
import "./globals.css";
import { Outfit, Inter, JetBrains_Mono } from "next/font/google";
import React from "react";
import { NuqsAdapter } from "nuqs/adapters/next/app";

const outfit = Outfit({
  subsets: ["latin"],
  variable: "--font-outfit",
  display: "swap",
});

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  title: "JobMateAI | Autonomous AI Recruiter & Intelligence Deck",
  description: "Autonomous multi-agent job discovery, real-time ATS ingestion, and intelligent match scoring.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className={`${inter.className} ${outfit.variable} ${jetbrainsMono.variable} bg-[#090D16] text-[#F1F5F9] antialiased selection:bg-cyan-500/30 selection:text-cyan-200`}>
        <NuqsAdapter>{children}</NuqsAdapter>
      </body>
    </html>
  );
}
