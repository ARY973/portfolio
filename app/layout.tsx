import type { Metadata } from "next";
import localFont from "next/font/local";
import "./globals.css";
import SiteNav from "./components/SiteNav";
import ScrollReveal from "./components/ScrollReveal";

/* Fonts are self-hosted rather than fetched from Google at build time.
   next/font/google downloads the files on every cold build, so a hiccup
   reaching Google takes the whole deploy down — which is exactly what
   happened on 5 Dec 2026: the generated CSS built fine and every url()
   inside it resolved to nothing, 26 module-not-found errors deep.
   These are the same typefaces, as variable woff2 in app/fonts, so the
   build no longer depends on a third party being reachable. */

const geistSans = localFont({
  src: "./fonts/geist-sans-var.woff2",
  variable: "--font-geist-sans",
  weight: "100 900",
  display: "swap",
});

const geistMono = localFont({
  src: "./fonts/geist-mono-var.woff2",
  variable: "--font-geist-mono",
  weight: "100 900",
  display: "swap",
});

/* A reference-book serif: sturdy, low contrast, made for reading,
   not a high-contrast display face. */
const sourceSerif = localFont({
  src: "./fonts/source-serif-var.woff2",
  variable: "--font-source-serif",
  weight: "200 900",
  display: "swap",
});

const SITE = "https://portfolio-aryan-mudhole.vercel.app";
const TITLE = "Aryan Mudhole, Data Analyst";
const DESCRIPTION =
  "Data analyst and MMIS candidate at Utah State University's Huntsman School of Business. Justice-system data, meal-delivery reporting, credit-risk modelling.";

export const metadata: Metadata = {
  /* Without metadataBase, Next resolves Open Graph image URLs against
     localhost, so every shared link renders a broken card in production.
     Each route's opengraph-image.tsx is picked up automatically and resolved
     against this. */
  metadataBase: new URL(SITE),
  title: TITLE,
  description: DESCRIPTION,
  openGraph: {
    type: "website",
    siteName: TITLE,
    url: SITE,
    title: TITLE,
    description: DESCRIPTION,
  },
  twitter: {
    card: "summary_large_image",
    title: TITLE,
    description: DESCRIPTION,
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} ${sourceSerif.variable}`}
    >
      <body>
        <SiteNav />
        <ScrollReveal />

        <main id="main">{children}</main>

        <footer className="rule-top mt-32">
          <div className="max-w-5xl mx-auto px-6 py-10 flex flex-wrap gap-x-8 gap-y-2 justify-between text-sm">
            <p style={{ color: "var(--ink-3)" }}>
              Built with Next.js and Tailwind. Logan, Utah.
            </p>
            <p style={{ color: "var(--ink-3)" }}>
              <a className="link" href="mailto:aryan.mudhole11@gmail.com">
                aryan.mudhole11@gmail.com
              </a>
            </p>
          </div>
        </footer>
      </body>
    </html>
  );
}
