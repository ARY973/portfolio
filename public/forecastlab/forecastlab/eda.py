"""Exploratory analysis: stationarity tests with a plain-language verdict,
ACF/PACF, seasonal decomposition, and the transformation toggles.

The stationarity panel is the part worth explaining out loud: ADF and KPSS test
opposite null hypotheses, so reading them together tells you more than either
alone, and a plot on its own tells you neither.
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def adf_test(series: pd.Series) -> dict:
    """Augmented Dickey-Fuller. Null hypothesis: the series has a unit root."""
    from statsmodels.tsa.stattools import adfuller

    stat, pvalue, lags, nobs, crit, _ = adfuller(series.dropna().to_numpy())
    return {
        "test": "ADF",
        "null": "has a unit root (non-stationary)",
        "statistic": float(stat),
        "p_value": float(pvalue),
        "lags_used": int(lags),
        "critical_1pct": float(crit["1%"]),
        "reject_null_at_5pct": bool(pvalue < 0.05),
    }


def kpss_test(series: pd.Series) -> dict:
    """KPSS. Null hypothesis: the series IS stationary — the opposite of ADF."""
    from statsmodels.tsa.stattools import kpss

    stat, pvalue, lags, crit = kpss(series.dropna().to_numpy(), regression="c", nlags="auto")
    return {
        "test": "KPSS",
        "null": "is stationary",
        "statistic": float(stat),
        "p_value": float(pvalue),
        "lags_used": int(lags),
        "critical_5pct": float(crit["5%"]),
        "reject_null_at_5pct": bool(pvalue < 0.05),
    }


def stationarity_verdict(series: pd.Series) -> tuple[pd.DataFrame, str]:
    """Run both tests and translate the pair into one sentence.

    Reading them together is the point: ADF rejecting and KPSS not rejecting is
    the only combination that clearly says "stationary", and the disagreement
    cases are genuinely informative rather than a failure.
    """
    adf = adf_test(series)
    kpss_res = kpss_test(series)

    table = pd.DataFrame([
        {
            "Test": "ADF",
            "Null hypothesis": "non-stationary (unit root)",
            "Statistic": round(adf["statistic"], 4),
            "p-value": round(adf["p_value"], 4),
            "Reject null at 5%?": "yes" if adf["reject_null_at_5pct"] else "no",
        },
        {
            "Test": "KPSS",
            "Null hypothesis": "stationary",
            "Statistic": round(kpss_res["statistic"], 4),
            "p-value": round(kpss_res["p_value"], 4),
            "Reject null at 5%?": "yes" if kpss_res["reject_null_at_5pct"] else "no",
        },
    ])

    adf_stationary = adf["reject_null_at_5pct"]
    kpss_stationary = not kpss_res["reject_null_at_5pct"]

    if adf_stationary and kpss_stationary:
        verdict = (
            "Both tests point to **stationary**: ADF rejects the unit root and KPSS "
            "does not reject stationarity. Differencing is probably unnecessary."
        )
    elif not adf_stationary and not kpss_stationary:
        verdict = (
            "Both tests point to **non-stationary**: ADF cannot reject a unit root and "
            "KPSS rejects stationarity. Difference the series once, or model the change "
            "rather than the level."
        )
    elif adf_stationary and not kpss_stationary:
        verdict = (
            "The tests **disagree**: ADF says stationary, KPSS says not. That pattern "
            "usually means a deterministic trend rather than a unit root — try "
            "detrending instead of differencing."
        )
    else:
        verdict = (
            "The tests **disagree**: KPSS says stationary, ADF cannot rule out a unit "
            "root. The series is probably close to the boundary; differencing is the "
            "safer choice before fitting an ARIMA."
        )
    return table, verdict


def transform(series: pd.Series, log: bool = False, differences: int = 0) -> tuple[pd.Series, list[str]]:
    """Apply log and/or differencing, returning the series and what was done."""
    out = series.astype(float)
    applied: list[str] = []

    if log:
        if (out <= 0).any():
            raise ValueError(
                "A log transform needs every value to be positive, and this series "
                "contains zero or negative values."
            )
        out = np.log(out)
        applied.append("log")

    for _ in range(int(differences)):
        out = out.diff()
        applied.append("difference")

    return out.dropna(), applied


def plot_series_pair(original: pd.Series, transformed: pd.Series, label: str) -> plt.Figure:
    """Before and after, stacked, so a transformation's effect is visible."""
    fig, axes = plt.subplots(2, 1, figsize=(11, 6), sharex=False)
    axes[0].plot(original.index, original.values, color="#2c5282", lw=1.2)
    axes[0].set_title("Original series")
    axes[0].grid(alpha=0.3)
    axes[1].plot(transformed.index, transformed.values, color="#c05621", lw=1.0)
    axes[1].axhline(0, color="black", lw=0.6)
    axes[1].set_title(f"After {label}")
    axes[1].grid(alpha=0.3)
    fig.tight_layout()
    return fig


def plot_acf_pacf(series: pd.Series, lags: int = 40) -> plt.Figure:
    """ACF and PACF side by side, the pair you read to guess p and q."""
    from statsmodels.graphics.tsaplots import plot_acf, plot_pacf

    usable = min(int(lags), max(len(series) // 2 - 1, 5))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    plot_acf(series.dropna(), lags=usable, ax=axes[0])
    axes[0].set_title("ACF")
    plot_pacf(series.dropna(), lags=usable, ax=axes[1], method="ywm")
    axes[1].set_title("PACF")
    fig.tight_layout()
    return fig


def plot_decomposition(series: pd.Series, seasonal_period: int) -> plt.Figure:
    """Trend / seasonal / residual split."""
    from statsmodels.tsa.seasonal import seasonal_decompose

    sp = max(int(seasonal_period), 2)
    if len(series) < 2 * sp:
        raise ValueError(
            f"Decomposition needs at least two full seasons ({2 * sp} rows) and "
            f"only {len(series)} are available."
        )
    result = seasonal_decompose(series.dropna(), model="additive", period=sp)
    fig = result.plot()
    fig.set_size_inches(11, 7)
    fig.tight_layout()
    return fig


def residual_diagnostics(actual: pd.Series, pred: pd.Series, lags: int = 10) -> tuple[plt.Figure, pd.DataFrame]:
    """Residual plot, residual ACF, and a Ljung-Box test for leftover structure.

    If the Ljung-Box p-value is small, the residuals are still autocorrelated,
    which means the model left predictable structure on the table.
    """
    from statsmodels.graphics.tsaplots import plot_acf
    from statsmodels.stats.diagnostic import acorr_ljungbox

    resid = (actual - pred.reindex(actual.index)).dropna()

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].plot(resid.index, resid.values, marker="o", ms=3, lw=1, color="#2f855a")
    axes[0].axhline(0, color="black", lw=0.8)
    axes[0].set_title("Residuals over time")
    axes[0].grid(alpha=0.3)

    usable = min(int(lags), max(len(resid) // 2 - 1, 3))
    plot_acf(resid, lags=usable, ax=axes[1])
    axes[1].set_title("ACF of residuals")
    fig.tight_layout()

    lb = acorr_ljungbox(resid, lags=[min(usable, len(resid) - 1)], return_df=True)
    lb = lb.rename(columns={"lb_stat": "Ljung-Box statistic", "lb_pvalue": "p-value"}).round(4)
    lb["Verdict"] = np.where(
        lb["p-value"] < 0.05,
        "residuals still autocorrelated - structure left unmodelled",
        "no significant autocorrelation left - the model captured the structure",
    )
    return fig, lb
