import type { Metadata } from "next";
import { IBM_Plex_Sans, IBM_Plex_Mono } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const ibmPlexSans = IBM_Plex_Sans({
  variable: "--font-ibm-plex-sans",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  display: "swap",
});

const ibmPlexMono = IBM_Plex_Mono({
  variable: "--font-ibm-plex-mono",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  display: "swap",
});

export const metadata: Metadata = {
  title: "Elite AI · Dispatch",
  description:
    "AI-powered outbound sales dispatch — start calls, watch them happen, manage leads.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body
        className={`${ibmPlexSans.variable} ${ibmPlexMono.variable} min-h-screen`}
      >
        {/* Top navigation bar */}
        <header className="border-b border-line">
          <div className="max-w-4xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between">
            <h1 className="eyebrow text-ink font-bold tracking-wider">
              ELITE AI · DISPATCH
            </h1>
            <nav className="flex items-center gap-6" aria-label="Main navigation">
              <Link href="/" className="nav-link">
                Dispatch
              </Link>
              <Link href="/leads" className="nav-link">
                Leads
              </Link>
              <Link href="/calls" className="nav-link">
                Calls
              </Link>
            </nav>
          </div>
        </header>

        {/* Main content */}
        <main className="max-w-4xl mx-auto px-4 sm:px-6 py-8">
          {children}
        </main>
      </body>
    </html>
  );
}
