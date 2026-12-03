import type { Metadata } from "next";
import { DM_Serif_Display, Manrope } from "next/font/google";
import type { ReactNode } from "react";
import { LanguageProvider } from "@/lib/i18n";
import "./globals.css";

const manrope = Manrope({ subsets: ["latin"], variable: "--font-manrope", display: "swap" });
const dmSerif = DM_Serif_Display({ weight: "400", subsets: ["latin"], variable: "--font-dm-serif", display: "swap" });

export const metadata: Metadata = {
  title: "HealthCore | Healthcare that fits your life",
  description:
    "HealthCore operates 12 outpatient clinics across the US and UK offering same-day appointments, extended hours and bilingual care.",
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en">
      <body className={`${manrope.variable} ${dmSerif.variable}`}>
        <LanguageProvider>{children}</LanguageProvider>
      </body>
    </html>
  );
}
