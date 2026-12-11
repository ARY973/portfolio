"use client";

import { useEffect, useRef, useState } from "react";

/* The forecasting app, running in the browser.

   stlite is a WebAssembly build of Streamlit: Pyodide boots a real CPython in
   a worker, and the same streamlit_app.py that runs on a server runs here with
   no server at all. That is the point — the hosted copy sleeps after twelve
   hours on a free tier and greets a cold visitor with a wake-up button, and a
   portfolio link that needs the reader to press something before it works is
   not a working link.

   The Python is not bundled into this component. It is served as plain files
   from /forecastlab/ and pulled in by URL, so the app's source stays a single
   copy, byte-identical to the repository, and the browser can cache it. The
   paths matter: data.py resolves its samples as ../sample_data relative to
   itself, so mounting the package at forecastlab/ and the CSVs at
   sample_data/ makes that path correct inside the virtual filesystem without
   touching the code. */

const STLITE_VERSION = "1.14.0";
const BASE = `https://cdn.jsdelivr.net/npm/@stlite/browser@${STLITE_VERSION}/build`;

const PY_FILES = [
  "streamlit_app.py",
  "forecastlab/__init__.py",
  "forecastlab/backtest.py",
  "forecastlab/data.py",
  "forecastlab/eda.py",
  "forecastlab/evaluate.py",
  "forecastlab/models.py",
];

const CSV_FILES = [
  "sample_data/US_macro_Quarterly.csv",
  "sample_data/US_macro_monthly.csv",
  "sample_data/airline_passengers.csv",
];

export default function ForecastLabApp() {
  const started = useRef(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    // React runs effects twice in development; mounting Streamlit twice into
    // the same node leaves two half-initialised workers fighting over it.
    if (started.current) return;
    started.current = true;

    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = `${BASE}/stlite.css`;
    document.head.appendChild(link);

    const files: Record<string, { url: string }> = {};
    for (const f of [...PY_FILES, ...CSV_FILES]) {
      files[f] = { url: `/forecastlab/${f}` };
    }

    const options = {
      entrypoint: "streamlit_app.py",
      files,
      requirements: ["statsmodels", "scikit-learn", "matplotlib"],
      streamlitConfig: {
        // No "Deploy" button or hamburger: this is a page, not a dev server.
        "client.toolbarMode": "viewer",
        "client.showErrorDetails": false,
      },
    };

    const script = document.createElement("script");
    script.type = "module";
    script.textContent = `
      import { mount } from "${BASE}/stlite.js";
      try {
        mount(${JSON.stringify(options)}, document.getElementById("stlite-root"));
      } catch (e) {
        console.error("stlite mount failed", e);
        window.dispatchEvent(new CustomEvent("stlite-failed"));
      }
    `;
    script.addEventListener("error", () => setFailed(true));
    document.body.appendChild(script);

    const onFail = () => setFailed(true);
    window.addEventListener("stlite-failed", onFail);
    return () => window.removeEventListener("stlite-failed", onFail);
  }, []);

  return (
    <>
      <div
        id="stlite-root"
        style={{
          height: "min(88vh, 1100px)",
          minHeight: "640px",
          border: "1px solid var(--rule)",
        }}
      />
      {failed && (
        <p className="mt-4 text-sm" style={{ color: "var(--ink-3)" }}>
          The in-browser runtime did not load. The hosted copy of the same app
          is at{" "}
          <a
            href="https://forecastlab-aryan.streamlit.app/"
            className="link"
            target="_blank"
            rel="noreferrer"
          >
            forecastlab-aryan.streamlit.app
          </a>
          .
        </p>
      )}
    </>
  );
}
