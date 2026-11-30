/**
 * app/layout.tsx
 * --------------
 * The "frame" around every page. Next.js wraps each page inside this,
 * so anything here (like the Navbar) shows up on every screen.
 */

import type { Metadata } from "next";
import type { ReactNode } from "react";
import Navbar from "@/components/Navbar";
import "./globals.css";

export const metadata: Metadata = {
  title: "BluePrint Stocks",
  description: "Analyze stock performance and risk with Yahoo Finance data.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Navbar />
        <main className="container">{children}</main>
      </body>
    </html>
  );
}
