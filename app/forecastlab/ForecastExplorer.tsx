"use client";

import { useEffect, useMemo, useState } from "react";

import results from "./results.json";

/* The explorer.

   Nothing computes here. Every number on this page was produced by
   scripts/precompute_forecastlab.py running the real forecastlab package, and
   shipped as a 32 KB file. That is the whole design: a visitor should not wait
   for a server to wake or for a Python runtime to boot in order to see what
   the project found.

   On colour. The site reserves its one hue for things that are live, and its
   inks are greys that a palette validator correctly rejects as categorical
   series colours — adjacent greys are indistinguishable even to full colour
   vision. So model identity is never carried by colour. One model is
   highlighted at a time in the signal hue, every other model is a recessive
   hairline, and identity comes from the selector, the direct label and the
   table underneath. */

type Row = Record<string, number | string | null>;

interface Dataset {
  label: string;
  note: string;
  target: string;
  frequency: string;
  seasonalPeriod: number;
  horizon: number;
  rows: number;
  dates: string[];
  values: number[];
  trainCount: number;
  forecasts: Record<string, number[]>;
  singleSplit: Row[];
  backtest: Row[];
  perWindow: Row[];
  stability: Row[];
}

const DATA = results as unknown as {
  generated: string;
  env: Record<string, string>;
  settings: { nLags: number; rollingWindow: number; nWindows: number };
  models: string[];
  datasets: Dataset[];
};

/* Two geometries rather than one scaled down. An SVG viewBox scales its text
   along with everything else, so the desktop chart on a phone renders 11px
   labels at about 5px. The narrow preset uses a smaller coordinate space, which
   makes the same nominal type roughly twice the size on screen, and drops the
   furniture that has nowhere to go at that width. */
const WIDE = {
  w: 760,
  h: 300,
  pad: { top: 16, right: 116, bottom: 30, left: 52 },
  rowH: 44,
  slopeInset: 160,
  endLabel: true,
  slopeValues: true,
};

const NARROW = {
  w: 380,
  h: 250,
  pad: { top: 14, right: 26, bottom: 26, left: 38 },
  rowH: 34,
  slopeInset: 112,
  endLabel: false,
  slopeValues: false,
};

const num = (r: Row | undefined, k: string) =>
  r && typeof r[k] === "number" ? (r[k] as number) : NaN;

const fmt = (v: number, places = 4) =>
  Number.isFinite(v) ? v.toFixed(places) : "—";

const ORDINAL = ["1st", "2nd", "3rd", "4th", "5th", "6th", "7th", "8th"];

function rankOf(rows: Row[]): Map<string, number> {
  const sorted = [...rows].sort((a, b) => num(a, "RMSE") - num(b, "RMSE"));
  return new Map(sorted.map((r, i) => [String(r.model), i + 1]));
}

export default function ForecastExplorer() {
  const [dsIndex, setDsIndex] = useState(0);
  const ds = DATA.datasets[dsIndex];

  const splitRank = useMemo(() => rankOf(ds.singleSplit), [ds]);
  const btRank = useMemo(() => rankOf(ds.backtest), [ds]);
  const splitWinner = useMemo(
    () => [...splitRank.entries()].find(([, r]) => r === 1)?.[0] ?? "",
    [splitRank],
  );
  const btWinner = useMemo(
    () => [...btRank.entries()].find(([, r]) => r === 1)?.[0] ?? "",
    [btRank],
  );

  const [picked, setPicked] = useState<string | null>(null);
  const model = picked && ds.forecasts[picked] ? picked : btWinner;

  const [hover, setHover] = useState<number | null>(null);
  const [view, setView] = useState<"tail" | "all">("tail");

  const [narrow, setNarrow] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia("(max-width: 640px)");
    const sync = () => setNarrow(mq.matches);
    sync();
    mq.addEventListener("change", sync);
    return () => mq.removeEventListener("change", sync);
  }, []);

  const G = narrow ? NARROW : WIDE;
  const { w: W, h: H, pad: PAD } = G;

  // ---- series chart geometry -------------------------------------------
  /* The series runs for decades and the held-out tail is 24 points of it, so
     plotting the whole history makes the thing the page is about a sliver at
     the right edge. The default view is the last stretch before the split plus
     the forecast; full history is one click away. */
  const testStart = ds.trainCount;

  const chart = useMemo(() => {
    const n = ds.values.length;
    const from =
      view === "all" ? 0 : Math.max(0, testStart - ds.horizon * 2);
    const visible = ds.values.slice(from);

    const everything = [
      ...visible,
      ...Object.values(ds.forecasts).flat(),
    ].filter(Number.isFinite);
    const lo = Math.min(...everything);
    const hi = Math.max(...everything);
    const span = hi - lo || 1;
    const yLo = lo - span * 0.1;
    const yHi = hi + span * 0.1;

    const count = n - from;
    const x = (i: number) =>
      PAD.left + ((i - from) / Math.max(count - 1, 1)) * (W - PAD.left - PAD.right);
    const y = (v: number) =>
      PAD.top + (1 - (v - yLo) / (yHi - yLo)) * (H - PAD.top - PAD.bottom);

    const line = (vals: number[], offset = 0) =>
      vals
        .map((v, k) =>
          Number.isFinite(v)
            ? `${k === 0 ? "M" : "L"}${x(k + offset).toFixed(1)},${y(v).toFixed(1)}`
            : "",
        )
        .join(" ");

    // Round tick values rather than fractions of the data range.
    const rough = (yHi - yLo) / 3;
    const mag = Math.pow(10, Math.floor(Math.log10(rough)));
    const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((c) => c >= rough) ?? mag * 10;
    const ticks: number[] = [];
    for (let t = Math.ceil(yLo / step) * step; t <= yHi; t += step) ticks.push(t);

    return { x, y, line, yLo, yHi, ticks, n, from, step };
  }, [ds, view, testStart, W, H, PAD]);

  const year = (iso: string) => iso.slice(0, 4);

  // ---- rank slope geometry ---------------------------------------------
  const SLOPE_H = G.rowH * DATA.models.length + 48;
  const slopeY = (rank: number) => 30 + (rank - 1) * G.rowH;

  return (
    <div>
      {/* One filter row, above everything it scopes. */}
      <div
        className="flex flex-wrap items-center gap-2 mb-3 pb-4"
        style={{ borderBottom: "1px solid var(--rule)" }}
      >
        <span className="text-sm mr-1" style={{ color: "var(--ink-3)" }}>
          Dataset
        </span>
        {DATA.datasets.map((d, i) => (
          <button
            key={d.label}
            onClick={() => {
              setDsIndex(i);
              setPicked(null);
              setHover(null);
            }}
            className="text-sm px-3 py-1.5"
            style={{
              border: `1px solid ${i === dsIndex ? "var(--signal)" : "var(--rule-firm)"}`,
              background: i === dsIndex ? "var(--signal-sub)" : "transparent",
              color: i === dsIndex ? "var(--signal)" : "var(--ink-2)",
            }}
          >
            {d.label.replace(/ —.*/, "")} · {d.frequency.toLowerCase()}
          </button>
        ))}
      </div>

      <div className="flex flex-wrap items-center gap-2 mb-6">
        <span className="text-sm mr-1" style={{ color: "var(--ink-3)" }}>
          Highlight
        </span>
        {DATA.models.map((m) => (
          <button
            key={m}
            onClick={() => setPicked(m)}
            className="text-sm px-2.5 py-1"
            style={{
              border: `1px solid ${m === model ? "var(--signal)" : "var(--rule)"}`,
              background: m === model ? "var(--signal-sub)" : "transparent",
              color: m === model ? "var(--signal)" : "var(--ink-3)",
            }}
          >
            {m}
          </button>
        ))}
      </div>

      <p className="prose-serif mb-6" style={{ color: "var(--ink-2)" }}>
        {ds.rows} {ds.frequency.toLowerCase()} observations of{" "}
        <strong>{ds.target}</strong>, with the last {ds.horizon} held out.{" "}
        {splitWinner === btWinner ? (
          <>
            Here the two methods <strong>agree</strong>: one split and{" "}
            {DATA.settings.nWindows} rolling windows both put {btWinner} first.
            Which is the point — you cannot tell in advance which kind of series
            you have.
          </>
        ) : (
          <>
            Here the two methods <strong>disagree</strong>: a single split ranks{" "}
            {splitWinner} first and puts {btWinner}{" "}
            {ORDINAL[(splitRank.get(btWinner) ?? 1) - 1]} of{" "}
            {DATA.models.length}. Across {DATA.settings.nWindows} windows{" "}
            {btWinner} wins and {splitWinner} drops to{" "}
            {ORDINAL[(btRank.get(splitWinner) ?? 2) - 1]}.
          </>
        )}
      </p>

      {/* ---------------- series chart ---------------- */}
      <figure className="mb-10">
        <figcaption
          className="text-sm mb-2 flex flex-wrap items-baseline gap-x-3"
          style={{ color: "var(--ink-3)" }}
        >
          <span>
            {ds.target} over time, with every model&apos;s forecast of the
            held-out tail. {model} is highlighted.
          </span>
          <button
            onClick={() => setView(view === "all" ? "tail" : "all")}
            className="link text-sm"
          >
            {view === "all" ? "Zoom to the forecast" : "Show full history"}
          </button>
        </figcaption>
        <svg
          viewBox={`0 0 ${W} ${H}`}
          className="w-full h-auto"
          role="img"
          aria-label={`${ds.target} over time with forecasts; ${model} highlighted`}
          onMouseLeave={() => setHover(null)}
          onMouseMove={(e) => {
            const r = e.currentTarget.getBoundingClientRect();
            const px = ((e.clientX - r.left) / r.width) * W;
            const frac = (px - PAD.left) / (W - PAD.left - PAD.right);
            const i = chart.from + Math.round(frac * (chart.n - 1 - chart.from));
            setHover(i >= chart.from && i < chart.n ? i : null);
          }}
        >
          {/* hairline grid, solid, one shade off the surface */}
          {chart.ticks.map((t) => (
            <g key={t}>
              <line
                x1={PAD.left}
                x2={W - PAD.right}
                y1={chart.y(t)}
                y2={chart.y(t)}
                stroke="var(--rule)"
                strokeWidth={1}
              />
              <text
                x={PAD.left - 8}
                y={chart.y(t) + 4}
                textAnchor="end"
                className="tabular"
                fontSize={11}
                fill="var(--ink-3)"
              >
                {chart.step >= 1 ? Math.round(t) : t.toFixed(1)}
              </text>
            </g>
          ))}

          {/* the held-out region */}
          <rect
            x={chart.x(testStart)}
            y={PAD.top}
            width={chart.x(chart.n - 1) - chart.x(testStart)}
            height={H - PAD.top - PAD.bottom}
            fill="var(--note-bg)"
            opacity={0.7}
          />
          <text
            x={chart.x(testStart) + 4}
            y={PAD.top + 12}
            fontSize={10}
            fill="var(--ink-3)"
          >
            held out
          </text>

          {/* every other model, recessive */}
          {DATA.models
            .filter((m) => m !== model)
            .map((m) => (
              <path
                key={m}
                d={chart.line(ds.forecasts[m], testStart)}
                fill="none"
                stroke="var(--rule-firm)"
                strokeWidth={1}
              />
            ))}

          {/* actual series */}
          <path
            d={chart.line(ds.values.slice(chart.from), chart.from)}
            fill="none"
            stroke="var(--ink)"
            strokeWidth={1.5}
          />

          {/* the highlighted model */}
          <path
            d={chart.line(ds.forecasts[model], testStart)}
            fill="none"
            stroke="var(--signal)"
            strokeWidth={2}
          />
          {G.endLabel && (
            <text
              x={W - PAD.right + 8}
              y={
                chart.y(
                  ds.forecasts[model][ds.forecasts[model].length - 1],
                ) + 4
              }
              fontSize={11}
              fill="var(--signal)"
            >
              {model}
            </text>
          )}

          {/* x labels: first, split point, last */}
          {[chart.from, testStart, chart.n - 1].map((i) => (
            <text
              key={i}
              x={chart.x(i)}
              y={H - 10}
              textAnchor={
                i === chart.from ? "start" : i === chart.n - 1 ? "end" : "middle"
              }
              className="tabular"
              fontSize={11}
              fill="var(--ink-3)"
            >
              {year(ds.dates[i])}
            </text>
          ))}

          {/* crosshair */}
          {hover !== null && (
            <g pointerEvents="none">
              <line
                x1={chart.x(hover)}
                x2={chart.x(hover)}
                y1={PAD.top}
                y2={H - PAD.bottom}
                stroke="var(--ink-3)"
                strokeWidth={1}
              />
              <circle
                cx={chart.x(hover)}
                cy={chart.y(ds.values[hover])}
                r={4}
                fill="var(--ink)"
                stroke="var(--paper)"
                strokeWidth={2}
              />
              {hover >= testStart &&
                Number.isFinite(ds.forecasts[model][hover - testStart]) && (
                  <circle
                    cx={chart.x(hover)}
                    cy={chart.y(ds.forecasts[model][hover - testStart])}
                    r={4}
                    fill="var(--signal)"
                    stroke="var(--paper)"
                    strokeWidth={2}
                  />
                )}
            </g>
          )}
        </svg>

        {/* tooltip as text, so the value is never gated behind hover */}
        <p className="text-sm mt-1 tabular" style={{ color: "var(--ink-3)" }}>
          {hover === null ? (
            <>
              {narrow ? "Tap" : "Hover"} the chart to read a point. Grey lines
              are the other {DATA.models.length - 1} models.
            </>
          ) : (
            <>
              {ds.dates[hover]} · actual {fmt(ds.values[hover], 2)}
              {hover >= testStart &&
              Number.isFinite(ds.forecasts[model][hover - testStart])
                ? ` · ${model} ${fmt(ds.forecasts[model][hover - testStart], 2)}`
                : ""}
            </>
          )}
        </p>
      </figure>

      {/* ---------------- rank slope ---------------- */}
      <figure className="mb-10">
        <figcaption className="text-sm mb-2" style={{ color: "var(--ink-3)" }}>
          Where each model ranks under one split, and under{" "}
          {DATA.settings.nWindows} rolling windows.
        </figcaption>
        <svg
          viewBox={`0 0 ${W} ${SLOPE_H}`}
          className="w-full h-auto"
          role="img"
          aria-label="Rank under a single split compared with rank across three windows"
        >
          <text x={G.slopeInset - 10} y={14} textAnchor="end" fontSize={11} fill="var(--ink-3)">
            One split
          </text>
          <text x={W - G.slopeInset + 10} y={14} textAnchor="start" fontSize={11} fill="var(--ink-3)">
            {DATA.settings.nWindows} windows
          </text>

          {DATA.models.map((m) => {
            const a = splitRank.get(m) ?? 1;
            const b = btRank.get(m) ?? 1;
            const on = m === model;
            return (
              <g key={m} onClick={() => setPicked(m)} style={{ cursor: "pointer" }}>
                <line
                  x1={G.slopeInset}
                  y1={slopeY(a)}
                  x2={W - G.slopeInset}
                  y2={slopeY(b)}
                  stroke={on ? "var(--signal)" : "var(--rule-firm)"}
                  strokeWidth={on ? 2 : 1}
                />
                <circle cx={G.slopeInset} cy={slopeY(a)} r={on ? 4.5 : 3} fill={on ? "var(--signal)" : "var(--rule-firm)"} />
                <circle cx={W - G.slopeInset} cy={slopeY(b)} r={on ? 4.5 : 3} fill={on ? "var(--signal)" : "var(--rule-firm)"} />
                <text
                  x={G.slopeInset - 8}
                  y={slopeY(a) + 4}
                  textAnchor="end"
                  fontSize={11}
                  fill={on ? "var(--signal)" : "var(--ink-3)"}
                >
                  {m}
                </text>
                {G.slopeValues && (
                  <text
                    x={W - G.slopeInset + 8}
                    y={slopeY(b) + 4}
                    fontSize={11}
                    fill={on ? "var(--signal)" : "var(--ink-3)"}
                    className="tabular"
                  >
                    {fmt(num(ds.backtest.find((r) => r.model === m), "RMSE"), 4)}
                  </text>
                )}
              </g>
            );
          })}
        </svg>
      </figure>

      {/* ---------------- the table ---------------- */}
      <div className="overflow-x-auto mb-3">
        <table className="w-full text-sm border-collapse">
          <caption className="sr-only">
            RMSE under a single split and averaged across{" "}
            {DATA.settings.nWindows} rolling windows, for {ds.target}
          </caption>
          <thead>
            <tr
              className="text-left"
              style={{ borderBottom: "1px solid var(--rule-firm)", color: "var(--ink-3)" }}
            >
              <th className="py-2 pr-4 font-medium">Model</th>
              <th className="py-2 px-3 font-medium text-right">One split</th>
              <th className="py-2 px-3 font-medium text-right">
                {DATA.settings.nWindows} windows
              </th>
              <th className="py-2 px-3 font-medium text-right">MASE</th>
              <th className="py-2 pl-3 font-medium text-right">Rank</th>
            </tr>
          </thead>
          <tbody style={{ color: "var(--ink)" }}>
            {[...DATA.models]
              .sort((a, b) => (btRank.get(a) ?? 9) - (btRank.get(b) ?? 9))
              .map((m) => {
                const on = m === model;
                const a = splitRank.get(m) ?? 0;
                const b = btRank.get(m) ?? 0;
                return (
                  <tr
                    key={m}
                    style={{
                      borderBottom: "1px solid var(--rule)",
                      background: on ? "var(--signal-sub)" : undefined,
                    }}
                  >
                    <td className="py-2 pr-4">{m}</td>
                    <td className="py-2 px-3 text-right tabular">
                      {fmt(num(ds.singleSplit.find((r) => r.model === m), "RMSE"))}
                    </td>
                    <td className="py-2 px-3 text-right tabular">
                      {fmt(num(ds.backtest.find((r) => r.model === m), "RMSE"))}
                    </td>
                    <td className="py-2 px-3 text-right tabular">
                      {fmt(num(ds.backtest.find((r) => r.model === m), "MASE vs naive"), 2)}
                    </td>
                    <td className="py-2 pl-3 text-right tabular">
                      {ORDINAL[a - 1]} → {ORDINAL[b - 1]}
                    </td>
                  </tr>
                );
              })}
          </tbody>
        </table>
      </div>

      <p className="text-sm" style={{ color: "var(--ink-3)" }}>
        RMSE, lower is better. MASE is measured against the naive benchmark, so
        below 1.00 beats carrying the last value forward. Computed{" "}
        {DATA.generated} with scikit-learn {DATA.env["scikit-learn"]} and
        statsmodels {DATA.env.statsmodels}.
      </p>
    </div>
  );
}
