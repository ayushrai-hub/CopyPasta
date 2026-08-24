import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Authorship Engine",
  description: "Local-first writing transformation",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="container">
          <nav className="top">
            <span className="brand">Authorship Engine</span>
            <Link className="item" href="/">
              Editor
            </Link>
            <Link className="item" href="/history">
              History
            </Link>
            <Link className="item" href="/styles">
              My Style
            </Link>
          </nav>
          {children}
        </div>
      </body>
    </html>
  );
}
