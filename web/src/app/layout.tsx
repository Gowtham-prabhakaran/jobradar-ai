import type { Metadata, Viewport } from "next";
import { Instrument_Sans } from "next/font/google";

import { Providers } from "@/components/features/Providers";

import "./globals.css";

const instrument = Instrument_Sans({
  variable: "--font-instrument",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: { default: "JobRadar", template: "%s · JobRadar" },
  description: "Daily job matches ranked against your resume.",
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#f6f7f9" },
    { media: "(prefers-color-scheme: dark)", color: "#101316" },
  ],
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={instrument.variable} suppressHydrationWarning>
      {/* The font variable sits on <html> because html { font-family } reads it there. */}
      <body className="antialiased">
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
