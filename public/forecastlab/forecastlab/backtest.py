"""Rolling-origin backtesting.

A single train/test split answers one question: how did this model do on that
particular stretch of history? That answer can be luck. A rolling-origin
backtest slides the split backwards through the series, scores every window,
and averages — so a model that wins only because the last two years happened to
suit it gets found out.

This is the evaluation Track 2 of the assignment asks for via Nixtla's
`cross_validation`. Here it is written out by hand so the mechanics are visible.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import evaluate as ev
from . import models as md


def rolling_origin_splits(
    series: pd.Series, horizon: int, n_windows: int, min_train: int = 24
):
    """Yield (train, test) pairs with the split point moving backwards in time.

    Window 1 is the most recent: train on everything except the last `horizon`
    observations, test on those. Window 2 steps back another `horizon`, and so
    on. Test windows do not overlap, so each one is an independent trial.
    """
    n = len(series)
    for w in range(n_windows):
        end = n - w * horizon
        start_test = end - horizon
        if start_test < min_train:
            break
        yield series.iloc[:start_test], series.iloc[start_test:end]


def run_backtest(
    series: pd.Series,
    model_names: list[str],
    horizon: int,
    seasonal_period: int,
    n_windows: int = 4,
    ml_kwargs: dict | None = None,
    arima_kwargs: dict | None = None,
    progress=None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Score every model on every window.

    Returns (leaderboard, per_window). The leaderboard averages each metric
    across the windows a model actually completed, and reports how many that
    was — a model that failed on some windows is not silently flattered.
    """
    ml_kwargs = ml_kwargs or {}
    arima_kwargs = arima_kwargs or {}

    splits = list(rolling_origin_splits(series, horizon, n_windows))
    if not splits:
        raise ValueError(
            f"Not enough history for a {horizon}-step backtest. Shorten the "
            f"horizon or reduce the number of windows."
        )

    rows = []
    total = len(splits) * len(model_names)
    done = 0

    for w, (train, test) in enumerate(splits, start=1):
        label = f"W{w} (ends {test.index[-1].date()})"
        for name in model_names:
            done += 1
            if progress is not None:
                progress(done / total, f"Window {w}/{len(splits)}: {name}")
            try:
                if name in md.ML_MODELS:
                    pred = md.ml_forecast(
                        train, horizon, seasonal_period, model_name=name, **ml_kwargs
                    )
                elif name == "SARIMA":
                    pred = md.sarima_forecast(
                        train, horizon, seasonal_period, **arima_kwargs
                    )
                else:
                    pred = md.run_model(name, train, horizon, seasonal_period)
                scores = ev.score(test, pred)
                rows.append({"window": label, "model": name, **scores, "ok": True})
            except Exception as exc:  # a model failing one window must not stop the rest
                rows.append({
                    "window": label, "model": name,
                    "RMSE": np.nan, "MAE": np.nan, "MAPE %": np.nan,
                    "ok": False, "error": str(exc)[:120],
                })

    per_window = pd.DataFrame(rows)

    good = per_window[per_window["ok"]]
    leaderboard = (
        good.groupby("model")[["RMSE", "MAE", "MAPE %"]]
        .mean()
        .join(good.groupby("model").size().rename("windows"))
    )

    # MASE against whichever naive benchmark was included, averaged the same way.
    baseline = next(
        (b for b in ("Naive (last value)", "Seasonal naive") if b in leaderboard.index),
        None,
    )
    if baseline is not None and leaderboard.loc[baseline, "MAE"] > 0:
        leaderboard["MASE vs naive"] = leaderboard["MAE"] / leaderboard.loc[baseline, "MAE"]

    leaderboard = leaderboard.sort_values("RMSE").round(4)
    leaderboard.index.name = "Model"
    return leaderboard, per_window


def stability_table(per_window: pd.DataFrame) -> pd.DataFrame:
    """How much each model's error moves from window to window.

    A low average error with a high spread is a model that got lucky somewhere.
    Worth seeing next to the leaderboard rather than buried in it.
    """
    good = per_window[per_window["ok"]]
    out = good.groupby("model")["RMSE"].agg(["mean", "std", "min", "max"]).round(4)
    out["spread (max-min)"] = (out["max"] - out["min"]).round(4)
    out = out.rename(columns={"mean": "mean RMSE", "std": "std dev"})
    out.index.name = "Model"
    return out.sort_values("mean RMSE")
