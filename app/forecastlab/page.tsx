import Link from "next/link";

import ForecastExplorer from "./ForecastExplorer";

import type { Metadata } from "next";

const DESCRIPTION =
  "Seven forecasting models scored two ways — one chronological split, then three rolling windows — on three datasets. Sometimes the two methods disagree about which model is best.";

export const metadata: Metadata = {
  title: "ForecastLab | Aryan Mudhole",
  description: DESCRIPTION,
  openGraph: {
    title: "ForecastLab | Aryan Mudhole",
    description: DESCRIPTION,
    url: "/forecastlab",
    type: "website",
  },
  twitter: { title: "ForecastLab | Aryan Mudhole", description: DESCRIPTION },
  alternates: { canonical: "/forecastlab" },
};

export default function ForecastLabPage() {
  return (
    <section className="max-w-4xl mx-auto px-6 py-20">
      <h1 className="text-3xl md:text-4xl mb-5">ForecastLab</h1>

      <p className="prose-serif max-w-[62ch] mb-5">
        Seven forecasting models, scored two ways. The usual way holds out the
        end of the series once. The other way slides the split backwards and
        scores three independent windows. On one of the datasets below those
        two methods pick different winners, and the usual way picks the wrong
        one.
      </p>

      <p className="text-sm mb-10" style={{ color: "var(--ink-3)" }}>
        Everything here was computed ahead of time and ships as a 32 KB file,
        so there is nothing to wait for.{" "}
        <Link href="/forecastlab/live" className="link">
          Run the full app on your own CSV
        </Link>{" "}
        if you want to drive it yourself, or{" "}
        <Link href="/projects/forecastlab" className="link">
          read the write-up
        </Link>
        .
      </p>

      <ForecastExplorer />
    </section>
  );
}
