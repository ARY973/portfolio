import Link from "next/link";

import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Housing signals across 335 US cities | Aryan Mudhole",
  description: "Merged socio-economic datasets for 335 cities into one regression model, then read it for pricing patterns and growth signals, written as a narrative a non-technical reader can act on rather than\u2026",
  openGraph: {
    title: "Housing signals across 335 US cities | Aryan Mudhole",
    description: "Merged socio-economic datasets for 335 cities into one regression model, then read it for pricing patterns and growth signals, written as a narrative a non-technical reader can act on rather than\u2026",
    url: "/projects/housing-price",
    type: "article",
  },
  twitter: {
    title: "Housing signals across 335 US cities | Aryan Mudhole",
    description: "Merged socio-economic datasets for 335 cities into one regression model, then read it for pricing patterns and growth signals, written as a narrative a non-technical reader can act on rather than\u2026",
  },
  alternates: { canonical: "/projects/housing-price" },
};

export default function HousingProject() {
  return (
    <section className="max-w-3xl mx-auto px-6 py-24">

      <h1 className="text-4xl md:text-5xl mb-6">
        Housing Price Prediction
      </h1>

      <p className="prose-serif max-w-[62ch] mb-10">
        Built regression-based machine learning models to estimate housing prices
        using structured datasets. The project focused on feature engineering,
        model comparison, and interpretability of predictive signals.
      </p>

      <div className="py-6" style={{ borderTop: "1px solid var(--rule)" }}>
        <h2 className="text-xl font-semibold mb-4">Key Insights</h2>

        <ul className="prose-serif space-y-2" style={{ color: "var(--ink-2)" }}>
          <li>• Feature engineering for housing attributes</li>
          <li>• Regression modeling for price prediction</li>
          <li>• Model evaluation using RMSE and R²</li>
          <li>• Interpreting key drivers of housing value</li>
        </ul>
      </div>

      <a
        href="/projects/project-1-presentation.pdf"
        target="_blank"
        className="inline-block mt-8 link"
      >
        Read the full analysis →
      </a>


      <Link href="/#work" className="link text-sm">
        ← Back to work
      </Link>
    </section>
  );
}