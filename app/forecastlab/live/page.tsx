import Link from "next/link";

import ForecastLabApp from "../../components/ForecastLabApp";

import type { Metadata } from "next";

const DESCRIPTION =
  "ForecastLab running entirely in your browser — seven forecasting models, rolling-origin backtesting, and no server. Load a CSV or use a bundled sample.";

export const metadata: Metadata = {
  title: "ForecastLab, running in your browser | Aryan Mudhole",
  description: DESCRIPTION,
  openGraph: {
    title: "ForecastLab, running in your browser | Aryan Mudhole",
    description: DESCRIPTION,
    url: "/forecastlab/live",
    type: "website",
  },
  twitter: {
    title: "ForecastLab, running in your browser | Aryan Mudhole",
    description: DESCRIPTION,
  },
  alternates: { canonical: "/forecastlab/live" },
};

export default function ForecastLabPage() {
  return (
    <section className="max-w-6xl mx-auto px-6 py-16">
      <h1 className="text-3xl md:text-4xl mb-4">ForecastLab</h1>

      <p className="prose-serif max-w-[62ch] mb-4" style={{ color: "var(--ink-2)" }}>
        Seven forecasting models scored against a benchmark, with rolling-origin
        backtesting. There is no server behind this page — Python, pandas,
        statsmodels and scikit-learn are all running in your browser, which is
        why the first load takes a moment and why this link can never be
        asleep when you arrive.
      </p>

      <p className="text-sm mb-10" style={{ color: "var(--ink-3)" }}>
        Start on the Data tab with a bundled sample, or upload a CSV — nothing
        you load leaves your machine. If you only want the results,{" "}
        <Link href="/forecastlab" className="link">
          the precomputed version
        </Link>{" "}
        is instant, and the{" "}
        <Link href="/projects/forecastlab" className="link">
          write-up explains what it found
        </Link>
        .
      </p>

      <ForecastLabApp />
    </section>
  );
}
