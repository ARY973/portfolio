import Image from "next/image";
import Link from "next/link";

import PipelineFlow from "../../components/PipelineFlow";

import type { Metadata } from "next";

const DESCRIPTION =
  "A forecasting workbench that scores seven models against a chronological holdout and then again across rolling-origin windows — because on US quarterly CPI the two methods disagree about which model is best…";

export const metadata: Metadata = {
  title: "The split that picked the wrong winner | Aryan Mudhole",
  description: DESCRIPTION,
  openGraph: {
    title: "The split that picked the wrong winner | Aryan Mudhole",
    description: DESCRIPTION,
    url: "/projects/forecastlab",
    type: "article",
  },
  twitter: {
    title: "The split that picked the wrong winner | Aryan Mudhole",
    description: DESCRIPTION,
  },
  alternates: { canonical: "/projects/forecastlab" },
};

const STAGES = [
  {
    name: "Series",
    detail:
      "Reads the CSV and resamples the chosen columns onto a regular grid. Resampling rather than reindexing onto a generated date range matters: a file stamped at period ends would not match a period-start grid at all, and every value would come back missing.",
    out: "203 quarters · 1959 to 2009 · 0 gaps filled",
  },
  {
    name: "Split",
    detail:
      "Holds out the last 24 observations, chronologically and never shuffled. A shuffled split leaks future values into training through the lag features, and stops measuring forecasting at all.",
    out: "179 train · 24 test · 2003-Q4 to 2009-Q3",
  },
  {
    name: "Score",
    detail:
      "Runs seven forecasters over the same split and ranks them on RMSE, MAE, MAPE and MASE. MASE is the one that matters: it is the error divided by the naive benchmark's, so below 1.00 means the model beat carrying the last value forward.",
    out: "7 models · best MASE 0.31",
  },
  {
    name: "Backtest",
    detail:
      "Repeats the whole comparison with the split point stepping backwards in time, on non-overlapping test windows, so each one is an independent trial rather than a re-score of the same 24 quarters.",
    out: "3 windows · 21 model runs · ranks change",
  },
];

export default function ProjectPage() {
  return (
    <section className="max-w-3xl mx-auto px-6 py-24">
      <h1 className="text-4xl md:text-5xl mb-6">
        The split that picked the wrong winner
      </h1>

      <p className="prose-serif max-w-[62ch] mb-6">
        Seven forecasters, one series, and two defensible ways of deciding
        which forecaster is best. The two ways disagree. Working out which one
        to trust is the whole project; the app is what makes the disagreement
        visible instead of hypothetical.
      </p>

      <p className="prose-serif max-w-[62ch] mb-6">
        A single train/test split is what almost every forecasting tutorial
        does, and what the first version of this app did. It ranked the models
        confidently and it ranked them wrongly, and I only know that because
        the second version scores the same models again over a moving split
        point.
      </p>

      <p className="prose-serif max-w-[62ch] mb-10">
        Every figure below is explorable at{" "}
        <Link href="/forecastlab" className="link">
          /forecastlab
        </Link>
        , which is instant because it was all computed in advance; the app
        itself runs on your own data at{" "}
        <Link href="/forecastlab/live" className="link">
          /forecastlab/live
        </Link>
        , in the browser, with no server behind it. The code is at{" "}
        <a
          href="https://github.com/ARY973/forecastlab"
          className="link"
          target="_blank"
          rel="noreferrer"
        >
          github.com/ARY973/forecastlab
        </a>
        . It began as a course final project and carried on past the deadline,
        which is where the backtesting came from.
      </p>

      <div className="mb-16">
        <PipelineFlow
          stages={STAGES}
          caption="Figures are from the bundled US quarterly macro sample (cpi), re-run on 10 December 2026."
        />
      </div>

      <h2 className="text-2xl md:text-3xl mb-3">
        The two answers, side by side
      </h2>

      <p className="prose-serif max-w-[62ch] mb-4">
        Same series, same models, same metric. The left column holds out the
        last 24 quarters once. The right column averages three
        non-overlapping 24-quarter windows, each with its own training set.
      </p>

      <div className="overflow-x-auto mb-4">
        <table className="w-full text-sm border-collapse">
          <thead>
            <tr
              className="text-left"
              style={{
                borderBottom: "1px solid var(--rule-firm)",
                color: "var(--ink-3)",
              }}
            >
              <th className="py-2 pr-4 font-medium">Model</th>
              <th className="py-2 px-3 font-medium text-right">One split</th>
              <th className="py-2 px-3 font-medium text-right">
                Three windows
              </th>
              <th className="py-2 pl-3 font-medium text-right">Rank</th>
            </tr>
          </thead>
          <tbody style={{ color: "var(--ink)" }}>
            {[
              ["SARIMA", "7.6069", "3.1064", "4th → 1st"],
              ["SVR", "6.5197", "3.2843", "1st → 2nd"],
              ["Holt-Winters", "8.2716", "3.5908", "5th → 3rd"],
              ["Gradient boosting", "6.6077", "3.7349", "2nd → 4th"],
              ["Random forest", "7.3726", "5.1724", "3rd → 5th"],
              ["Naive (last value)", "20.9995", "16.5985", "6th → 6th"],
              ["Seasonal naive", "22.1018", "17.7014", "7th → 7th"],
            ].map(([m, a, b, r]) => (
              <tr key={m} style={{ borderBottom: "1px solid var(--rule)" }}>
                <td className="py-2 pr-4">{m}</td>
                <td className="py-2 px-3 text-right tabular-nums">{a}</td>
                <td className="py-2 px-3 text-right tabular-nums">{b}</td>
                <td className="py-2 pl-3 text-right tabular-nums">{r}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p
        className="text-sm mb-6"
        style={{ color: "var(--ink-3)" }}
      >
        RMSE, lower is better. Both benchmarks are shown so the scale is
        readable.
      </p>

      <p className="prose-serif max-w-[62ch] mb-4">
        <strong>
          All five real models change rank, and the winner changes outright.
        </strong>{" "}
        SVR looks best on the single split and SARIMA looks fourth of seven —
        behind a random forest. Score them over three windows instead and
        SARIMA is first, SVR second, and the random forest has dropped to
        fifth. Had the app stopped where most comparisons stop, it would have
        recommended SVR and buried the model that actually generalised.
      </p>

      <p className="prose-serif max-w-[62ch] mb-10">
        The naive row is the control that makes the rest trustworthy. It is a
        last-value carry-forward, so its error is arithmetic rather than a
        fit, and it came out at <strong>20.9995</strong> here — the same
        figure an independent library produced on the same series and the same
        holdout. That agreement is the evidence that the harness is measuring
        what it says it is, before any of the model numbers mean anything.
      </p>

      <figure className="mb-10">
        <Image
          src="/projects/forecastlab-backtest.png"
          alt="The app's Backtest tab: a leaderboard averaged across three windows with SARIMA first, and a stability table below it"
          width={1760}
          height={1827}
          sizes="(min-width: 768px) 48rem, 100vw"
          className="w-full h-auto"
          style={{ border: "1px solid var(--rule)" }}
        />
        <figcaption className="mt-3 text-sm" style={{ color: "var(--ink-3)" }}>
          The Backtest tab producing the table above. The figures on this page
          are that run, not a transcription of it.
        </figcaption>
      </figure>

      <h2 className="text-2xl md:text-3xl mb-3">
        Best average is not most dependable
      </h2>

      <p className="prose-serif max-w-[62ch] mb-4">
        Averaging three windows answers one question and hides another. The
        per-window spread is the second question, and the app prints it rather
        than making you work it out from the leaderboard.
      </p>

      <div className="overflow-x-auto mb-4">
        <table className="w-full text-sm border-collapse">
          <thead>
            <tr
              className="text-left"
              style={{
                borderBottom: "1px solid var(--rule-firm)",
                color: "var(--ink-3)",
              }}
            >
              <th className="py-2 pr-4 font-medium">Model</th>
              <th className="py-2 px-3 font-medium text-right">Mean</th>
              <th className="py-2 px-3 font-medium text-right">Best</th>
              <th className="py-2 px-3 font-medium text-right">Worst</th>
              <th className="py-2 pl-3 font-medium text-right">Spread</th>
            </tr>
          </thead>
          <tbody style={{ color: "var(--ink)" }}>
            {[
              ["SARIMA", "3.1064", "0.2965", "7.6069", "7.3104"],
              ["SVR", "3.2843", "1.6258", "6.5197", "4.8939"],
              ["Holt-Winters", "3.5908", "0.3226", "8.2716", "7.9490"],
              ["Gradient boosting", "3.7349", "1.1995", "6.6077", "5.4082"],
              ["Random forest", "5.1724", "0.8801", "7.3726", "6.4925"],
            ].map(([m, mean, best, worst, spread]) => (
              <tr key={m} style={{ borderBottom: "1px solid var(--rule)" }}>
                <td className="py-2 pr-4">{m}</td>
                <td className="py-2 px-3 text-right tabular-nums">{mean}</td>
                <td className="py-2 px-3 text-right tabular-nums">{best}</td>
                <td className="py-2 px-3 text-right tabular-nums">{worst}</td>
                <td className="py-2 pl-3 text-right tabular-nums">{spread}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="prose-serif max-w-[62ch] mb-10">
        SARIMA has the best average and the second-widest spread of the five.
        SVR is <strong>0.18 RMSE</strong> behind it on average and a third
        tighter from window to window, which is a reasonable thing to prefer
        and is not visible in a leaderboard at all. The random forest is the
        sharpest illustration: it posts{" "}
        <strong>the single best window of any model</strong> — 0.8801 on the
        window ending mid-2003 — and 7.2646 on the next one back. One of those
        two numbers was going to be its whole story if I had only run one
        split.
      </p>

      <h2 className="text-2xl md:text-3xl mb-3">
        What a tree does to a rising series
      </h2>

      <p className="prose-serif max-w-[62ch] mb-4">
        The app differences the target before fitting any machine-learning
        model, and that default needed justifying rather than asserting. So
        the same random forest runs both ways, on demand, and the failure is
        not subtle:
      </p>

      <div className="overflow-x-auto mb-4">
        <table className="w-full text-sm border-collapse">
          <thead>
            <tr
              className="text-left"
              style={{
                borderBottom: "1px solid var(--rule-firm)",
                color: "var(--ink-3)",
              }}
            >
              <th className="py-2 pr-4 font-medium">Measured</th>
              <th className="py-2 pl-3 font-medium text-right">Value</th>
            </tr>
          </thead>
          <tbody style={{ color: "var(--ink)" }}>
            {[
              ["Random forest on levels", "RMSE 21.5520"],
              ["…against the naive benchmark", "20.9995 — worse than naive"],
              ["Distinct values in its 24-quarter forecast", "1"],
              ["That value", "184.2750, repeated"],
              ["Highest value in training", "184.90"],
              ["Highest value actually reached", "218.61"],
              ["Random forest on first differences", "RMSE 7.3726"],
            ].map(([k, v]) => (
              <tr key={k} style={{ borderBottom: "1px solid var(--rule)" }}>
                <td className="py-2 pr-4">{k}</td>
                <td className="py-2 pl-3 text-right tabular-nums">{v}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="prose-serif max-w-[62ch] mb-10">
        A tree predicts the average of a leaf, and no leaf contains a value
        above the highest one it was trained on. So on a series that keeps
        rising the forecast saturates at the training ceiling and stays there
        — twenty-four identical quarters while the real series climbs another
        34 points past it. A model that cannot beat carrying the last value
        forward is worse than useless, and it still returns a confident
        looking line. Differencing moves the target to a change, which stays
        inside the range the model has seen, and the levels are rebuilt by
        cumulative sum: same model, same features, RMSE from 21.5520 to
        7.3726.
      </p>

      <div
        className="p-5 mb-6"
        style={{
          background: "var(--note-bg)",
          borderLeft: "3px solid var(--note-edge)",
        }}
      >
        <h2 className="text-sm mb-2" style={{ color: "var(--ink)" }}>
          Honest limits
        </h2>
        <p
          className="prose-serif text-[0.95rem] mb-3"
          style={{ color: "var(--ink-2)" }}
        >
          Every figure above is one series — US quarterly CPI, 203
          observations — scored over three windows, which is the app&apos;s
          default rather than a limit of the data. That is enough to show that
          one split can pick the wrong model. It is nowhere near enough to
          rank these model families in general, and the page should not be
          read as doing that.
        </p>
        <p
          className="prose-serif text-[0.95rem] mb-3"
          style={{ color: "var(--ink-2)" }}
        >
          The SARIMA order is fixed at (1,1,1)(1,1,1,4) and typed into a
          sidebar, not searched by AIC. So its row is one specification&apos;s
          score and not the best SARIMA available on this series. Everything
          else runs at library defaults — nothing here is tuned, which keeps
          the comparison fair between families but leaves every individual
          number improvable.
        </p>
        <p
          className="prose-serif text-[0.95rem] mb-3"
          style={{ color: "var(--ink-2)" }}
        >
          Interval coverage is reported for SARIMA only, because it is the
          one model here that returns prediction intervals rather than a bare
          point forecast. The other six are scored on point accuracy alone,
          which says nothing about how well they know what they do not know.
        </p>
        <p
          className="prose-serif text-[0.95rem]"
          style={{ color: "var(--ink-2)" }}
        >
          One more thing you can check yourself, and should: these numbers are
          not identical in every runtime. Run the same code in the browser
          build, which carries scikit-learn 1.8.0 against the 1.9.1 these
          figures came from, and the econometric models and both benchmarks
          reproduce to four decimals while the random forest moves — 5.1724
          becomes 5.0111. Same seed, same data, different build of the library.
          Worth knowing before quoting a tree-based score to four decimals
          anywhere.
        </p>
      </div>

      <div
        className="p-5 mb-10"
        style={{
          background: "var(--note-bg)",
          borderLeft: "3px solid var(--note-edge)",
        }}
      >
        <h2 className="text-sm mb-2" style={{ color: "var(--ink)" }}>
          If you open the live app
        </h2>
        <p
          className="prose-serif text-[0.95rem]"
          style={{ color: "var(--ink-2)" }}
        >
          It is deployed on a free tier and sleeps when nobody has used it, so
          a cold first visit takes a few seconds to wake. The Backtest tab is
          the one worth your time: three windows across seven models is about
          twenty seconds of fitting, and it is where the table above comes
          from. Every run also prints the Python that reproduces it, so the
          numbers are checkable outside the app.
        </p>
      </div>

      <Link href="/#work" className="link text-sm">
        ← Back to work
      </Link>
    </section>
  );
}
