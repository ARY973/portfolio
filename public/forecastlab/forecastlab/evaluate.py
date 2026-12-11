"""Metrics, the comparison table, and the plots.

MAPE is reported as a percentage. RMSE and MAE are in the units of the series.
Every table also carries MASE, which divides a model's error by the naive
benchmark's: below 1 means the model beat the benchmark, above 1 means it did not.
That single column is the honest headline, because a small MAPE on a slow-moving
series can still be worse than doing nothing.
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def rmse(actual: pd.Series, pred: pd.Series) -> float:
    return float(np.sqrt(np.mean((actual.to_numpy() - pred.to_numpy()) ** 2)))


def mae(actual: pd.Series, pred: pd.Series) -> float:
    return float(np.mean(np.abs(actual.to_numpy() - pred.to_numpy())))


def mape(actual: pd.Series, pred: pd.Series) -> float:
    a = actual.to_numpy(dtype=float)
    p = pred.to_numpy(dtype=float)
    mask = a != 0
    if not mask.any():
        return float("nan")
    return float(np.mean(np.abs((a[mask] - p[mask]) / a[mask])) * 100)


def score(actual: pd.Series, pred: pd.Series) -> dict:
    """The three required metrics for one model."""
    aligned = pred.reindex(actual.index)
    return {"RMSE": rmse(actual, aligned), "MAE": mae(actual, aligned), "MAPE %": mape(actual, aligned)}


def comparison_table(actual: pd.Series, forecasts: dict[str, pd.Series]) -> pd.DataFrame:
    """One row per model, sorted best-first on RMSE, with MASE against the naive run."""
    rows = {name: score(actual, pred) for name, pred in forecasts.items()}
    table = pd.DataFrame(rows).T

    baseline_key = next(
        (k for k in ("Naive (last value)", "Seasonal naive") if k in rows), None
    )
    if baseline_key is not None:
        baseline_mae = rows[baseline_key]["MAE"]
        if baseline_mae > 0:
            table["MASE vs naive"] = table["MAE"] / baseline_mae

    table = table.sort_values("RMSE")
    table.index.name = "Model"
    return table.round(4)


def plot_forecast(
    train: pd.Series,
    test: pd.Series,
    pred: pd.Series,
    title: str,
    intervals: dict | None = None,
    context: int = 100,
) -> plt.Figure:
    """Actual vs forecast for one model, with optional prediction bands."""
    fig, ax = plt.subplots(figsize=(11, 4.5))
    recent = train.iloc[-context:] if context else train
    ax.plot(recent.index, recent.values, label="Train", color="#4a5568", lw=1.2)
    ax.plot(test.index, test.values, label="Actual (test)", color="black", lw=1.8)
    ax.plot(pred.index, pred.values, label="Forecast", color="#c0392b", ls="--", lw=1.8)

    if intervals:
        shades = {0.95: 0.12, 0.80: 0.22}
        for level, (lo, hi) in sorted(intervals.items(), reverse=True):
            ax.fill_between(
                lo.index, lo.values, hi.values,
                color="#c0392b", alpha=shades.get(level, 0.15),
                label=f"{int(level * 100)}% interval",
            )

    ax.axvline(test.index[0], color="grey", ls=":", lw=1)
    ax.set_title(title)
    ax.set_xlabel("Date")
    ax.set_ylabel(train.name or "Value")
    ax.legend(loc="upper left", fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    return fig


def plot_all_forecasts(
    train: pd.Series, test: pd.Series, forecasts: dict[str, pd.Series], context: int = 60
) -> plt.Figure:
    """Every model on one pair of axes, over the test window only."""
    fig, ax = plt.subplots(figsize=(11, 5))
    recent = train.iloc[-context:] if context else train
    ax.plot(recent.index, recent.values, color="#4a5568", lw=1.0, label="Train")
    ax.plot(test.index, test.values, color="black", lw=2.2, label="Actual")
    for name, pred in forecasts.items():
        ax.plot(pred.index, pred.reindex(test.index).values, ls="--", lw=1.5, label=name)
    ax.axvline(test.index[0], color="grey", ls=":", lw=1)
    ax.set_title("All models over the test window")
    ax.set_xlabel("Date")
    ax.set_ylabel(train.name or "Value")
    ax.legend(loc="upper left", fontsize=8, ncol=2)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    return fig


def error_by_horizon(actual: pd.Series, forecasts: dict[str, pd.Series]) -> pd.DataFrame:
    """Absolute error at each step ahead, one column per model.

    The table behind the degradation curve: it answers "how far ahead can I
    trust this?", which a single average error cannot.
    """
    out = {}
    for name, pred in forecasts.items():
        err = np.abs(actual.to_numpy() - pred.reindex(actual.index).to_numpy())
        out[name] = err
    frame = pd.DataFrame(out)
    frame.index = range(1, len(actual) + 1)
    frame.index.name = "steps ahead"
    return frame


def plot_error_by_horizon(actual: pd.Series, forecasts: dict[str, pd.Series]) -> plt.Figure:
    """How each model's error grows with the forecast horizon.

    Recursive forecasts feed their own output back in, so their errors compound
    and the line climbs. A model anchored on real data each step stays flatter.
    The shape of these lines is the difference between the methods.
    """
    frame = error_by_horizon(actual, forecasts)
    fig, ax = plt.subplots(figsize=(11, 4.5))
    for name in frame.columns:
        ax.plot(frame.index, frame[name].rolling(3, min_periods=1).mean(),
                marker="o", ms=3, lw=1.5, label=name)
    ax.set_xlabel("Steps ahead")
    ax.set_ylabel("Absolute error (3-step moving average)")
    ax.set_title("Where each model breaks down")
    ax.legend(fontsize=8, ncol=2)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    return fig


def plain_summary(table: pd.DataFrame, horizon: int, target: str, freq_label: str) -> str:
    """One paragraph of plain English describing what the table means.

    Written for someone who will not read a MASE column: the point of a
    forecast comparison is a decision, and a decision needs a sentence.
    """
    best = table.index[0]
    best_mape = table.loc[best, "MAPE %"]
    lines = [
        f"Over the last **{horizon} {freq_label.lower()} periods**, the most accurate "
        f"model for **{target}** was **{best}**, off by **{best_mape:.1f}%** on average."
    ]

    naive = next((n for n in ("Naive (last value)", "Seasonal naive") if n in table.index), None)
    if naive is not None:
        naive_mape = table.loc[naive, "MAPE %"]
        if best == naive:
            lines.append(
                f"No model beat simply carrying the last value forward — a warning that "
                f"this series may not be forecastable from its own history."
            )
        else:
            improvement = (1 - table.loc[best, "MAE"] / table.loc[naive, "MAE"]) * 100
            lines.append(
                f"Repeating the last observed value would have been off by "
                f"**{naive_mape:.1f}%**, so the model cuts the average error by about "
                f"**{improvement:.0f}%** against doing nothing."
            )

    worst = table.index[-1]
    if worst != best:
        lines.append(
            f"The weakest of the models tried was {worst} at {table.loc[worst, 'MAPE %']:.1f}%."
        )
    return " ".join(lines)


def reproduction_code(cfg: dict, date_col: str, target_col: str, source: str) -> str:
    """Emit the Python that reproduces the current run outside the app.

    Nothing here is magic: the app is a thin interface over `forecastlab`, and
    this proves it by printing the handful of calls the buttons just made.
    """
    rolling = f"({cfg['roll']},)" if cfg["roll"] > 1 else "()"
    models = ", ".join(repr(m) for m in cfg["models"])
    order = cfg.get("arima_order", (1, 1, 1))
    seasonal = cfg.get("arima_seasonal_order", (1, 1, 1))

    return f'''# Reproduces exactly what the app just ran.
import pandas as pd
from forecastlab import data as dl, models as md, evaluate as ev

raw = pd.read_csv({source!r})

series, report = dl.build_series(
    raw,
    date_col={date_col!r},
    target_col={target_col!r},
    freq={cfg["freq"]!r},              # {cfg["freq_label"]}
    missing={cfg["missing"]!r},
)
series = dl.filter_last_n(series, {cfg["last_n"] or None})
train, test = dl.train_test_split(series, horizon={cfg["horizon"]})

forecasts = {{}}
for name in [{models}]:
    if name in md.ML_MODELS:
        forecasts[name] = md.ml_forecast(
            train, horizon={cfg["horizon"]}, seasonal_period={cfg["seasonal_period"]},
            model_name=name, n_lags={cfg["n_lags"]},
            rolling_windows={rolling}, difference={cfg["difference"]},
        )
    elif name == "SARIMA":
        forecasts[name] = md.sarima_forecast(
            train, horizon={cfg["horizon"]}, seasonal_period={cfg["seasonal_period"]},
            order={tuple(order)}, seasonal_order={tuple(seasonal)},
        )
    else:
        forecasts[name] = md.run_model(
            name, train, horizon={cfg["horizon"]},
            seasonal_period={cfg["seasonal_period"]},
        )

print(ev.comparison_table(test, forecasts))
'''


def interval_coverage(actual: pd.Series, intervals: dict) -> pd.DataFrame:
    """How often the actuals actually fell inside each band.

    A well-calibrated 80% interval should contain about 80% of the actuals. This
    is the check that tells you whether the uncertainty estimate means anything.
    """
    rows = []
    for level, (lo, hi) in sorted(intervals.items()):
        lo_a = lo.reindex(actual.index).to_numpy()
        hi_a = hi.reindex(actual.index).to_numpy()
        inside = ((actual.to_numpy() >= lo_a) & (actual.to_numpy() <= hi_a)).mean() * 100
        rows.append({
            "Interval": f"{int(level * 100)}%",
            "Nominal %": level * 100,
            "Actual coverage %": round(float(inside), 1),
            "Verdict": "about right" if abs(inside - level * 100) <= 10
            else ("too narrow" if inside < level * 100 else "too wide"),
        })
    return pd.DataFrame(rows)
