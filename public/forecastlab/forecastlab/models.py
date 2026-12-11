"""Forecasting models: a naive benchmark, two econometric models, three ML models.

Every model exposes the same shape:

    forecast(train, horizon, seasonal_period, **kwargs) -> pd.Series

indexed by the dates it is forecasting, so `evaluate.py` can score any of them
the same way. The ML models build their own lag and rolling features and forecast
recursively, feeding each prediction back in as the next lag.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.svm import SVR

ECONOMETRIC_MODELS = ("Naive (last value)", "Seasonal naive", "SARIMA", "Holt-Winters")
ML_MODELS = ("Random forest", "Gradient boosting", "SVR")
ALL_MODELS = ECONOMETRIC_MODELS + ML_MODELS

# Documentation for every model, surfaced in the app so a reader can check the
# implementation rather than taking the app's word for it.
MODEL_DOCS = {
    "Naive (last value)": "https://otexts.com/fpp3/simple-methods.html",
    "Seasonal naive": "https://otexts.com/fpp3/simple-methods.html",
    "SARIMA": "https://www.statsmodels.org/stable/generated/statsmodels.tsa.statespace.sarimax.SARIMAX.html",
    "Holt-Winters": "https://www.statsmodels.org/stable/generated/statsmodels.tsa.holtwinters.ExponentialSmoothing.html",
    "Random forest": "https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestRegressor.html",
    "Gradient boosting": "https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.GradientBoostingRegressor.html",
    "SVR": "https://scikit-learn.org/stable/modules/generated/sklearn.svm.SVR.html",
}


def _future_index(train: pd.Series, horizon: int) -> pd.DatetimeIndex:
    """The dates the forecast covers, continuing the training index."""
    freq = train.index.freq or pd.infer_freq(train.index)
    if freq is None:
        # Irregular index (e.g. after dropping rows): fall back to the median gap.
        step = pd.Series(train.index).diff().median()
        start = train.index[-1] + step
        return pd.DatetimeIndex([start + i * step for i in range(horizon)])
    return pd.date_range(train.index[-1], periods=horizon + 1, freq=freq)[1:]


# --------------------------------------------------------------------------- #
# Benchmarks
# --------------------------------------------------------------------------- #

def naive_forecast(train: pd.Series, horizon: int, seasonal_period: int = 1) -> pd.Series:
    """Carry the last observed value forward. The benchmark everything must beat."""
    idx = _future_index(train, horizon)
    return pd.Series(np.repeat(train.iloc[-1], horizon), index=idx)


def seasonal_naive_forecast(train: pd.Series, horizon: int, seasonal_period: int = 12) -> pd.Series:
    """Repeat the value from one season ago."""
    idx = _future_index(train, horizon)
    sp = max(int(seasonal_period), 1)
    if sp == 1 or len(train) < sp:
        return naive_forecast(train, horizon)
    last_season = train.iloc[-sp:].to_numpy()
    reps = int(np.ceil(horizon / sp))
    values = np.tile(last_season, reps)[:horizon]
    return pd.Series(values, index=idx)


# --------------------------------------------------------------------------- #
# Econometric
# --------------------------------------------------------------------------- #

def sarima_forecast(
    train: pd.Series,
    horizon: int,
    seasonal_period: int = 12,
    order: tuple[int, int, int] = (1, 1, 1),
    seasonal_order: tuple[int, int, int] | None = None,
    return_intervals: bool = False,
):
    """SARIMA via statsmodels SARIMAX.

    Defaults to ARIMA(1,1,1) with a seasonal (1,1,1) term when a seasonal period
    is given, which is the specification that won on cpi in HW4.
    """
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    sp = max(int(seasonal_period), 1)
    if seasonal_order is None:
        seasonal_order = (1, 1, 1, sp) if sp > 1 else (0, 0, 0, 0)
    elif len(seasonal_order) == 3:
        seasonal_order = (*seasonal_order, sp)

    model = SARIMAX(
        train.astype(float),
        order=order,
        seasonal_order=seasonal_order,
        enforce_stationarity=False,
        enforce_invertibility=False,
    )
    fitted = model.fit(disp=False)
    result = fitted.get_forecast(steps=horizon)
    mean = pd.Series(result.predicted_mean.to_numpy(), index=_future_index(train, horizon))

    if return_intervals:
        bands = {}
        for level in (0.80, 0.95):
            ci = result.conf_int(alpha=1 - level)
            bands[level] = (
                pd.Series(ci.iloc[:, 0].to_numpy(), index=mean.index),
                pd.Series(ci.iloc[:, 1].to_numpy(), index=mean.index),
            )
        return mean, bands, fitted
    return mean


def holt_winters_forecast(
    train: pd.Series, horizon: int, seasonal_period: int = 12
) -> pd.Series:
    """Exponential smoothing with additive trend, and seasonality when there is room."""
    from statsmodels.tsa.holtwinters import ExponentialSmoothing

    sp = max(int(seasonal_period), 1)
    use_seasonal = sp > 1 and len(train) >= 2 * sp
    model = ExponentialSmoothing(
        train.astype(float),
        trend="add",
        seasonal="add" if use_seasonal else None,
        seasonal_periods=sp if use_seasonal else None,
        initialization_method="estimated",
    )
    fitted = model.fit()
    values = fitted.forecast(horizon).to_numpy()
    return pd.Series(values, index=_future_index(train, horizon))


# --------------------------------------------------------------------------- #
# Machine learning
# --------------------------------------------------------------------------- #

def make_supervised(
    series: pd.Series, n_lags: int = 3, rolling_windows: tuple[int, ...] = (3,)
) -> tuple[pd.DataFrame, pd.Series]:
    """Turn a series into a supervised table of lags and rolling means.

    This is the step that makes a tree usable on time-series data: each row is
    one observation described by the values that preceded it. Rolling means are
    computed on shifted values only, so no row can see its own target.
    """
    frame = pd.DataFrame({"y": series.astype(float)})
    for lag in range(1, n_lags + 1):
        frame[f"lag_{lag}"] = frame["y"].shift(lag)
    for window in rolling_windows:
        if window > 1:
            frame[f"rollmean_{window}"] = frame["y"].shift(1).rolling(window).mean()
    frame = frame.dropna()
    return frame.drop(columns="y"), frame["y"]


def _build_estimator(name: str, random_state: int = 42):
    if name == "Random forest":
        return RandomForestRegressor(n_estimators=300, random_state=random_state)
    if name == "Gradient boosting":
        return GradientBoostingRegressor(random_state=random_state)
    if name == "SVR":
        return SVR(C=10.0, epsilon=0.01)
    raise ValueError(f"Unknown machine-learning model: {name}")


def ml_forecast(
    train: pd.Series,
    horizon: int,
    seasonal_period: int = 1,
    model_name: str = "Random forest",
    n_lags: int = 3,
    rolling_windows: tuple[int, ...] = (3,),
    difference: bool = True,
) -> pd.Series:
    """Recursive multi-step forecast from a scikit-learn regressor.

    `difference=True` trains on first differences and rebuilds the levels by
    cumulative sum. That matters because a tree can only ever predict a value it
    saw in training, so on a trending series it flatlines; differencing moves the
    target to a roughly stationary quantity and fixes it.
    """
    work = train.diff().dropna() if difference else train.astype(float)

    min_rows = n_lags + max(rolling_windows or (1,)) + 2
    if len(work) < min_rows:
        raise ValueError(
            f"{model_name} needs at least {min_rows} rows after building "
            f"{n_lags} lags; only {len(work)} are available."
        )

    X, y = make_supervised(work, n_lags=n_lags, rolling_windows=rolling_windows)
    estimator = _build_estimator(model_name)
    estimator.fit(X, y)

    history = list(work.to_numpy())
    preds: list[float] = []
    for _ in range(horizon):
        row = {}
        for lag in range(1, n_lags + 1):
            row[f"lag_{lag}"] = history[-lag]
        for window in rolling_windows:
            if window > 1:
                row[f"rollmean_{window}"] = float(np.mean(history[-window:]))
        step = float(estimator.predict(pd.DataFrame([row], columns=X.columns))[0])
        preds.append(step)
        history.append(step)

    idx = _future_index(train, horizon)
    if difference:
        levels = float(train.iloc[-1]) + np.cumsum(preds)
        return pd.Series(levels, index=idx)
    return pd.Series(preds, index=idx)


# --------------------------------------------------------------------------- #
# Dispatch
# --------------------------------------------------------------------------- #

def differencing_comparison(
    train: pd.Series,
    horizon: int,
    seasonal_period: int = 1,
    model_name: str = "Random forest",
    n_lags: int = 3,
    rolling_windows: tuple[int, ...] = (3,),
) -> dict[str, pd.Series]:
    """Run the same ML model twice: on levels, and on first differences.

    This is the experiment that explains why the app differences by default. On
    levels a tree cannot predict above the highest value it was trained on, so
    on a rising series the forecast flatlines. On differences the target is a
    change, which stays inside the training range, and the levels are rebuilt by
    cumulative sum.
    """
    out = {}
    for label, diff in ((f"{model_name} on levels", False),
                        (f"{model_name} on differences", True)):
        out[label] = ml_forecast(
            train, horizon, seasonal_period, model_name=model_name,
            n_lags=n_lags, rolling_windows=rolling_windows, difference=diff,
        )
    return out


def run_model(name: str, train: pd.Series, horizon: int, seasonal_period: int, **kwargs) -> pd.Series:
    """Run any model by name and get back a forecast indexed by date."""
    if name == "Naive (last value)":
        return naive_forecast(train, horizon, seasonal_period)
    if name == "Seasonal naive":
        return seasonal_naive_forecast(train, horizon, seasonal_period)
    if name == "SARIMA":
        return sarima_forecast(train, horizon, seasonal_period, **kwargs)
    if name == "Holt-Winters":
        return holt_winters_forecast(train, horizon, seasonal_period)
    if name in ML_MODELS:
        return ml_forecast(train, horizon, seasonal_period, model_name=name, **kwargs)
    raise ValueError(f"Unknown model: {name}")
