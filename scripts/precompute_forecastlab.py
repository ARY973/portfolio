#!/usr/bin/env python3
"""Run every forecasting model over the bundled datasets and write results.json.

The /forecastlab page on this site is instant because nothing runs when a
visitor arrives. This script is where the running happens: it imports the same
forecastlab package that the app uses (vendored under public/forecastlab/,
which is also what the in-browser build at /forecastlab/live mounts), scores
every model on every sample dataset, and writes the answers out as a single
small JSON file the page imports at build time.

So the page and the app cannot disagree about method — there is one
implementation, called from two places.

Usage:
    python3 scripts/precompute_forecastlab.py

Writes app/forecastlab/results.json. Re-run it whenever the vendored app
changes, and commit the result.

A caveat worth keeping in mind when reading the output: tree-based models are
not bit-identical across scikit-learn builds. The random forest figures here
come from whichever version produced this file — recorded below in "env" — and
a run under a different build can differ in the third decimal. The econometric
models and the benchmarks reproduce exactly.
"""

from __future__ import annotations

import json
import platform
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "public" / "forecastlab"))

import sklearn  # noqa: E402
import statsmodels  # noqa: E402
import pandas as pd  # noqa: E402

from forecastlab import backtest as bt  # noqa: E402
from forecastlab import data as dl  # noqa: E402
from forecastlab import evaluate as ev  # noqa: E402
from forecastlab import models as md  # noqa: E402

N_LAGS = 3
ROLLING = (3,)
N_WINDOWS = 3
OUT = REPO / "app" / "forecastlab" / "results.json"


def records(frame: pd.DataFrame) -> list[dict]:
    """A dataframe as a list of row dicts.

    Most of these frames are indexed by model name, which needs to become a
    column called "model". The per-window frame already has one and a
    meaningless integer index, so renaming blindly would collide.
    """
    if frame.index.name:
        reset = frame.reset_index()
        reset = reset.rename(columns={reset.columns[0]: "model"})
    else:
        reset = frame.reset_index(drop=True)
    return json.loads(reset.to_json(orient="records"))


def round_floats(obj, places: int = 4):
    """Trim float noise so the shipped file stays small and readable."""
    if isinstance(obj, float):
        return round(obj, places)
    if isinstance(obj, dict):
        return {k: round_floats(v, places) for k, v in obj.items()}
    if isinstance(obj, list):
        return [round_floats(v, places) for v in obj]
    return obj


def build() -> dict:
    datasets = []

    for label, spec in dl.SAMPLE_DATASETS.items():
        freq, seasonal_period = dl.FREQUENCIES[spec["freq_label"]]
        horizon = spec["horizon"]

        frame = dl.load_sample(label)
        date_col = dl.candidate_date_columns(frame)[0]
        target = spec["target"] or dl.numeric_columns(frame)[0]
        series, report = dl.build_series(frame, date_col, target, freq)
        train, test = dl.train_test_split(series, horizon)

        forecasts = {}
        for name in md.ALL_MODELS:
            if name in md.ML_MODELS:
                forecasts[name] = md.ml_forecast(
                    train, horizon, seasonal_period, model_name=name,
                    n_lags=N_LAGS, rolling_windows=ROLLING,
                )
            else:
                forecasts[name] = md.run_model(name, train, horizon, seasonal_period)

        leaderboard, per_window = bt.run_backtest(
            series, list(md.ALL_MODELS), horizon, seasonal_period,
            n_windows=N_WINDOWS,
            ml_kwargs={"n_lags": N_LAGS, "rolling_windows": ROLLING},
        )

        datasets.append({
            "label": label,
            "note": spec["note"],
            "target": target,
            "frequency": spec["freq_label"],
            "seasonalPeriod": seasonal_period,
            "horizon": horizon,
            "rows": int(report["rows_used"]),
            "dates": [d.strftime("%Y-%m-%d") for d in series.index],
            "values": [float(v) for v in series.values],
            "trainCount": int(len(train)),
            "forecasts": {k: [float(v) for v in f.values] for k, f in forecasts.items()},
            "singleSplit": records(ev.comparison_table(test, forecasts)),
            "backtest": records(leaderboard),
            "perWindow": records(per_window),
            "stability": records(bt.stability_table(per_window)),
        })
        print(f"  {label[:38]:38s} {len(series):>4} rows  ok")

    return {
        "generated": date.today().isoformat(),
        "env": {
            "python": platform.python_version(),
            "pandas": pd.__version__,
            "scikit-learn": sklearn.__version__,
            "statsmodels": statsmodels.__version__,
        },
        "settings": {"nLags": N_LAGS, "rollingWindow": ROLLING[0], "nWindows": N_WINDOWS},
        "models": list(md.ALL_MODELS),
        "mlModels": list(md.ML_MODELS),
        "datasets": datasets,
    }


if __name__ == "__main__":
    payload = round_floats(build())
    OUT.write_text(json.dumps(payload, separators=(",", ":")))
    print(f"\nwrote {OUT.relative_to(REPO)}  ({OUT.stat().st_size / 1024:.0f} KB)")
