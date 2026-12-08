import type { Metadata } from "next";
import { DM_Serif_Display, Manrope } from "next/font/google";
import type { ReactNode } from "react";
import { AuthGate } from "@/components/auth-gate";
import "./globals.css";

const manrope = Manrope({ subsets: ["latin"], variable: "--font-manrope", display: "swap" });
const dmSerif = DM_Serif_Display({ weight: "400", subsets: ["latin"], variable: "--font-dm-serif", display: "swap" });

export const metadata: Metadata = {
  title: "HealthCore Digital | Operations workspace",
  description: "HealthCore Digital internal operations workspace.",
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en">
      <body className={`${manrope.variable} ${dmSerif.variable}`}><AuthGate>{children}</AuthGate></body>
    </html>
  );
}
