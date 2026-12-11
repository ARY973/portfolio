"""Data loading, cleaning and splitting for the forecasting app.

Everything in this module is plain pandas and returns plain pandas, so it can be
tested and reused without Streamlit.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

# Bundled datasets, so the app is usable the moment someone opens it instead of
# presenting an empty upload box. Each entry carries the settings that suit it.
SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_data"

SAMPLE_DATASETS = {
    "US macro — quarterly (cpi, GDP, unemployment…)": {
        "file": "US_macro_Quarterly.csv",
        "freq_label": "Quarterly",
        "target": "cpi",
        "horizon": 24,
        "note": "203 quarters, 1959–2009. Strong upward trend — good for seeing "
                "why a tree needs differencing.",
    },
    "Airline passengers — monthly": {
        "file": "airline_passengers.csv",
        "freq_label": "Monthly",
        "target": "Passengers",
        "horizon": 24,
        "note": "144 months, 1949–1960. Textbook trend plus seasonality — "
                "Holt-Winters shines here.",
    },
    "US macro — monthly": {
        "file": "US_macro_monthly.csv",
        "freq_label": "Monthly",
        "target": None,
        "horizon": 24,
        "note": "Monthly US macro indicators.",
    },
}


def load_sample(name: str) -> pd.DataFrame:
    """Read one of the bundled sample CSVs by its display name."""
    if name not in SAMPLE_DATASETS:
        raise ValueError(f"Unknown sample dataset: {name}")
    path = SAMPLE_DIR / SAMPLE_DATASETS[name]["file"]
    if not path.exists():
        raise FileNotFoundError(
            f"Sample file {path.name} is missing from sample_data/."
        )
    return pd.read_csv(path)

# Frequencies the app offers, with the seasonal period that goes with each.
FREQUENCIES = {
    "Daily (business)": ("B", 5),
    "Daily": ("D", 7),
    "Weekly": ("W", 52),
    "Monthly": ("MS", 12),
    "Quarterly": ("QS", 4),
    "Yearly": ("YS", 1),
}

MISSING_STRATEGIES = ("drop", "forward fill", "linear interpolate")


def read_csv(file) -> pd.DataFrame:
    """Read an uploaded CSV into a DataFrame, with a clear error if it is unusable."""
    df = pd.read_csv(file)
    if df.empty:
        raise ValueError("That CSV has no rows in it.")
    if df.shape[1] < 2:
        raise ValueError(
            "That CSV has only one column. The app needs a date column and at "
            "least one numeric column to forecast."
        )
    return df


def candidate_date_columns(df: pd.DataFrame) -> list[str]:
    """Columns that can be parsed as dates for at least 80% of their rows.

    Returned best-first, so the app can preselect the most likely one instead of
    assuming the date lives in column 0.

    Numeric columns are considered only as a last resort. `pd.to_datetime`
    happily reads any integer as a nanosecond epoch, so without this a column of
    passenger counts scores as a perfect date column and outranks the real one.
    """
    text_candidates: list[tuple[float, str]] = []
    numeric_candidates: list[tuple[float, str]] = []

    for col in df.columns:
        values = df[col]
        is_numeric = pd.api.types.is_numeric_dtype(values)

        if is_numeric:
            # Only plausible as dates if they look like years or YYYYMMDD stamps.
            nums = pd.to_numeric(values, errors="coerce").dropna()
            if nums.empty:
                continue
            looks_like_year = nums.between(1800, 2200).mean() >= 0.8
            looks_like_stamp = nums.between(18000101, 22001231).mean() >= 0.8
            if looks_like_year or looks_like_stamp:
                numeric_candidates.append((1.0, col))
            continue

        parsed = pd.to_datetime(values.astype(str), errors="coerce")
        share = float(parsed.notna().mean())
        if share >= 0.8:
            text_candidates.append((share, col))

    text_candidates.sort(reverse=True)
    ordered = [col for _, col in text_candidates]
    if not ordered:
        ordered = [col for _, col in numeric_candidates]
    return ordered


def numeric_columns(df: pd.DataFrame, exclude: str | None = None) -> list[str]:
    """Numeric columns available as forecast targets."""
    cols = df.select_dtypes(include=[np.number]).columns.tolist()
    return [c for c in cols if c != exclude]


def build_series(
    df: pd.DataFrame,
    date_col: str,
    target_col: str,
    freq: str,
    missing: str = "forward fill",
) -> tuple[pd.Series, dict]:
    """Turn two chosen columns into a clean, regularly spaced time series.

    Returns the series and a report describing what had to be done to the data,
    so the app can show the user rather than silently fixing things.
    """
    if missing not in MISSING_STRATEGIES:
        raise ValueError(f"Unknown missing-value strategy: {missing}")

    work = df[[date_col, target_col]].copy()
    work[date_col] = pd.to_datetime(work[date_col], errors="coerce")

    unparsed = int(work[date_col].isna().sum())
    work = work.dropna(subset=[date_col])

    work[target_col] = pd.to_numeric(work[target_col], errors="coerce")

    work = work.sort_values(date_col)
    duplicates = int(work[date_col].duplicated().sum())
    if duplicates:
        work = work.groupby(date_col, as_index=False)[target_col].mean()

    series = pd.Series(
        work[target_col].to_numpy(),
        index=pd.DatetimeIndex(work[date_col]),
        name=target_col,
    )

    # Put the series on a regular grid so the econometric models have a frequency.
    # Resampling rather than reindexing onto a generated date_range matters: a CSV
    # dated at period ends (1959-03-31) would not match a period-start grid
    # (1959-04-01) at all, and every value would come back missing. Resampling
    # buckets each observation into its period regardless of how it is stamped.
    reindexed = series.resample(freq).mean()
    inserted = int(reindexed.isna().sum() - series.isna().sum())

    missing_before = int(reindexed.isna().sum())
    if missing == "drop":
        cleaned = reindexed.dropna()
    elif missing == "forward fill":
        cleaned = reindexed.ffill().bfill()
    else:
        cleaned = reindexed.interpolate(method="linear").ffill().bfill()

    cleaned.index.freq = None if missing == "drop" else freq

    # Normalise the names before anything plots them. A CSV whose first column
    # has no header arrives as "Unnamed: 0", and Altair (behind st.line_chart)
    # reads a colon as field:type syntax, so it tries to parse "0" as an
    # encoding type and raises. Any user column containing a colon would do the
    # same, so strip the character rather than special-casing pandas' label.
    cleaned.index.name = "date"
    cleaned.name = str(target_col).replace(":", " -")

    report = {
        "rows_in_csv": int(len(df)),
        "unparsable_dates": unparsed,
        "duplicate_dates_averaged": duplicates,
        "gaps_filled_on_regular_grid": max(inserted, 0),
        "missing_values_before": missing_before,
        "missing_values_after": int(cleaned.isna().sum()),
        "strategy": missing,
        "rows_used": int(len(cleaned)),
        "start": str(cleaned.index.min().date()) if len(cleaned) else None,
        "end": str(cleaned.index.max().date()) if len(cleaned) else None,
    }
    return cleaned, report


def filter_last_n(series: pd.Series, n: int | None) -> pd.Series:
    """Keep only the most recent n observations (the date-range filter)."""
    if n is None or n >= len(series):
        return series
    return series.iloc[-int(n):]


def train_test_split(series: pd.Series, horizon: int) -> tuple[pd.Series, pd.Series]:
    """Hold out the last `horizon` observations as the test set.

    Chronological, never shuffled: a shuffled split would leak future values into
    the training set through the lag features and would stop measuring forecasting.
    """
    if horizon < 1:
        raise ValueError("The forecast horizon has to be at least 1.")
    if len(series) <= horizon + 2:
        raise ValueError(
            f"Only {len(series)} rows after cleaning, which is not enough to hold out "
            f"{horizon} of them. Shorten the horizon or use a longer series."
        )
    return series.iloc[:-horizon], series.iloc[-horizon:]
