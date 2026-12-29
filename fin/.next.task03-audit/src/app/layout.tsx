import type { Metadata } from "next";
import { Geist, Instrument_Serif, Manrope } from "next/font/google";
import type { ReactNode } from "react";
import { site } from "@/content/site";
import "./globals.css";

const geist = Geist({ variable: "--font-geist-sans", subsets: ["latin"], weight: ["400", "500", "600", "700"] });
const manrope = Manrope({ variable: "--font-manrope", subsets: ["latin"], weight: "500" });
const instrument = Instrument_Serif({
  variable: "--font-instrument-serif",
  subsets: ["latin"],
  weight: "400",
  style: "italic",
});

export const metadata: Metadata = {
  title: { default: site.brand, template: `%s | ${site.brand}` },
  description: site.description,
  metadataBase: site.url ? new URL(site.url) : undefined,
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang={site.language} dir={site.direction} className={`${geist.variable} ${manrope.variable} ${instrument.variable}`}>
      <body>{children}</body>
    </html>
  );
}
