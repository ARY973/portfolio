"""ForecastLab - a univariate time series forecasting app.

This file is the user interface only. Every piece of logic lives in the
`forecastlab` package: data.py (loading and splitting), models.py (the
forecasters), evaluate.py (metrics and plots), eda.py (stationarity and
diagnostics). Keeping it that way means each piece can be tested on its own.

DATA 5630 Deep Forecasting - final project, Track 1.
"""

from __future__ import annotations

import json
import io

import pandas as pd
import streamlit as st

from forecastlab import backtest as bt
from forecastlab import data as dl
from forecastlab import eda
from forecastlab import evaluate as ev
from forecastlab import models as md

st.set_page_config(page_title="ForecastLab", page_icon="📈", layout="wide")


# --------------------------------------------------------------------------- #
# Session state
# --------------------------------------------------------------------------- #
for key, default in [
    ("series", None), ("report", None), ("results", None), ("config", {}),
    ("raw", None), ("source", None), ("suggested", {}),
]:
    if key not in st.session_state:
        st.session_state[key] = default


def sidebar_settings() -> dict:
    """Everything the user can set, plus save/reload of the whole configuration."""
    st.sidebar.title("📈 ForecastLab")
    st.sidebar.caption("Univariate forecasting, benchmark first.")

    saved = st.session_state["config"]

    st.sidebar.subheader("1. Frequency")
    freq_label = st.sidebar.selectbox(
        "How often is the data observed?",
        list(dl.FREQUENCIES),
        index=list(dl.FREQUENCIES).index(saved.get("freq_label", "Monthly")),
        help="This puts the series on a regular grid, which the econometric models need.",
    )
    freq, default_sp = dl.FREQUENCIES[freq_label]

    seasonal_period = st.sidebar.number_input(
        "Seasonal period",
        min_value=1, max_value=366,
        value=int(saved.get("seasonal_period", default_sp)),
        help="12 for monthly data, 4 for quarterly, 1 for none.",
    )

    st.sidebar.subheader("2. Missing values")
    missing = st.sidebar.radio(
        "Strategy",
        dl.MISSING_STRATEGIES,
        index=dl.MISSING_STRATEGIES.index(saved.get("missing", "forward fill")),
        help="Stated explicitly rather than applied silently - the app reports what it changed.",
    )

    st.sidebar.subheader("3. Horizon and history")
    horizon = st.sidebar.number_input(
        "Forecast horizon (steps held out as the test set)",
        min_value=1, max_value=365, value=int(saved.get("horizon", 24)),
    )
    last_n = st.sidebar.number_input(
        "Use only the last N observations (0 = all)",
        min_value=0, max_value=100000, value=int(saved.get("last_n", 0)),
    )

    st.sidebar.subheader("4. Models")
    st.sidebar.caption("Econometric")
    chosen: list[str] = []
    saved_models = saved.get("models", ["Naive (last value)", "SARIMA", "Random forest"])
    for name in md.ECONOMETRIC_MODELS:
        if st.sidebar.checkbox(name, value=name in saved_models, key=f"m_{name}"):
            chosen.append(name)
    st.sidebar.caption("Machine learning (on lag and rolling features)")
    for name in md.ML_MODELS:
        if st.sidebar.checkbox(name, value=name in saved_models, key=f"m_{name}"):
            chosen.append(name)

    st.sidebar.subheader("5. ML features")
    n_lags = st.sidebar.slider("Number of lags", 1, 24, int(saved.get("n_lags", 3)))
    roll = st.sidebar.slider("Rolling-mean window (1 = off)", 1, 24, int(saved.get("roll", 3)))
    difference = st.sidebar.checkbox(
        "Train ML models on first differences",
        value=bool(saved.get("difference", True)),
        help="A tree cannot predict outside the range it was trained on, so on a "
             "trending series it flatlines. Differencing fixes that.",
    )

    # Custom ARIMA terms, sitting next to the automatic default so the two can be
    # compared directly rather than taken on trust.
    arima_order = saved.get("arima_order", (1, 1, 1))
    arima_seasonal = saved.get("arima_seasonal_order", (1, 1, 1))
    if "SARIMA" in chosen:
        with st.sidebar.expander("6. SARIMA terms (p, d, q)"):
            st.caption("Defaults are ARIMA(1,1,1) with a seasonal (1,1,1).")
            c1, c2, c3 = st.columns(3)
            p = c1.number_input("p", 0, 5, int(arima_order[0]))
            d = c2.number_input("d", 0, 2, int(arima_order[1]))
            q = c3.number_input("q", 0, 5, int(arima_order[2]))
            st.caption("Seasonal")
            c4, c5, c6 = st.columns(3)
            P = c4.number_input("P", 0, 3, int(arima_seasonal[0]))
            D = c5.number_input("D", 0, 2, int(arima_seasonal[1]))
            Q = c6.number_input("Q", 0, 3, int(arima_seasonal[2]))
            arima_order = (int(p), int(d), int(q))
            arima_seasonal = (int(P), int(D), int(Q))

    cfg = {
        "freq_label": freq_label, "freq": freq, "seasonal_period": int(seasonal_period),
        "missing": missing, "horizon": int(horizon), "last_n": int(last_n),
        "models": chosen, "n_lags": int(n_lags), "roll": int(roll),
        "difference": bool(difference),
        "arima_order": tuple(arima_order), "arima_seasonal_order": tuple(arima_seasonal),
    }

    st.sidebar.divider()
    st.sidebar.download_button(
        "💾 Save configuration",
        data=json.dumps(cfg, indent=2),
        file_name="forecastlab_config.json",
        mime="application/json",
    )
    loaded = st.sidebar.file_uploader("Reload a configuration", type="json", key="cfgfile")
    if loaded is not None:
        try:
            st.session_state["config"] = json.load(loaded)
            st.sidebar.success("Configuration loaded - rerun to apply.")
        except Exception as exc:
            st.sidebar.error(f"That is not a valid configuration file: {exc}")

    return cfg


# --------------------------------------------------------------------------- #
# Tabs
# --------------------------------------------------------------------------- #

def tab_data(cfg: dict) -> None:
    st.header("1. Data")

    source_choice = st.radio(
        "Where is your data?",
        ["Try a sample dataset", "Upload my own CSV"],
        horizontal=True,
    )

    raw = None
    if source_choice == "Try a sample dataset":
        name = st.selectbox("Sample dataset", list(dl.SAMPLE_DATASETS))
        meta = dl.SAMPLE_DATASETS[name]
        st.caption(meta["note"])
        st.info(
            f"Suggested settings for this one: frequency **{meta['freq_label']}**, "
            f"horizon **{meta['horizon']}**"
            + (f", target **{meta['target']}**." if meta["target"] else ".")
            + "  Set them in the sidebar."
        )
        try:
            raw = dl.load_sample(name)
            st.session_state["source"] = f"sample_data/{meta['file']}"
        except Exception as exc:
            st.error(f"Could not load that sample: {exc}")
            return
    else:
        uploaded = st.file_uploader("Upload a CSV", type="csv")
        if uploaded is None:
            st.info(
                "Upload a CSV with one date column and at least one numeric column — "
                "or switch to a sample dataset above to see the app work straight away."
            )
            return
        try:
            raw = dl.read_csv(uploaded)
            st.session_state["source"] = uploaded.name
        except Exception as exc:
            st.error(f"Could not read that file: {exc}")
            return

    st.dataframe(raw.head(10), width="stretch")

    date_options = dl.candidate_date_columns(raw)
    if not date_options:
        st.error(
            "None of the columns parse as dates. The app needs a date column - "
            "check the format (for example 2024-01-31) and try again."
        )
        return

    col_a, col_b = st.columns(2)
    date_col = col_a.selectbox("Date column", date_options,
                               help="Columns that parse as dates, most reliable first.")
    targets = dl.numeric_columns(raw, exclude=date_col)
    if not targets:
        st.error("No numeric column to forecast. Every column except the dates is text.")
        return
    suggested = dl.SAMPLE_DATASETS.get(
        locals().get("name", ""), {}
    ).get("target") if source_choice == "Try a sample dataset" else None
    default_idx = targets.index(suggested) if suggested in targets else 0
    target_col = col_b.selectbox(
        "Target column (what to forecast)", targets, index=default_idx
    )
    st.session_state["date_col"] = date_col
    st.session_state["target_col"] = target_col

    try:
        series, report = dl.build_series(raw, date_col, target_col, cfg["freq"], cfg["missing"])
        series = dl.filter_last_n(series, cfg["last_n"] or None)
    except Exception as exc:
        st.error(f"Could not build a time series from those columns: {exc}")
        return

    if len(series) < 10:
        st.error(f"Only {len(series)} usable rows. That is too few to forecast.")
        return

    st.session_state["series"] = series
    st.session_state["report"] = report

    st.subheader("What the app did to your data")
    st.caption("Stated explicitly, so nothing is silently changed.")
    # Values are a mix of ints, strings and None, so cast to text: Arrow cannot
    # type a mixed column and Streamlit logs a conversion warning otherwise.
    report_table = pd.DataFrame(
        {"value": {k: ("—" if v is None else str(v)) for k, v in report.items()}}
    )
    st.dataframe(report_table, width="stretch")

    st.subheader(f"{target_col} over time")
    st.line_chart(series)
    st.success(f"Ready: {len(series)} observations from {report['start']} to {report['end']}.")


def tab_eda(cfg: dict) -> None:
    st.header("2. Exploration")
    series = st.session_state["series"]
    if series is None:
        st.info("Upload data on the Data tab first.")
        return

    st.subheader("Is it stationary?")
    st.caption(
        "A plot can show an obvious trend, but it cannot establish stationarity - "
        "a flat-looking series can still have changing variance. These two tests can."
    )
    try:
        table, verdict = eda.stationarity_verdict(series)
        st.dataframe(table, width="stretch", hide_index=True)
        st.markdown(f"**Verdict:** {verdict}")
    except Exception as exc:
        st.warning(f"Stationarity tests could not run: {exc}")

    st.divider()
    st.subheader("Transformations")
    c1, c2 = st.columns(2)
    use_log = c1.checkbox("Log transform")
    n_diff = c2.slider("Differences", 0, 2, 0)

    if use_log or n_diff:
        try:
            transformed, applied = eda.transform(series, log=use_log, differences=n_diff)
            st.pyplot(eda.plot_series_pair(series, transformed, " + ".join(applied)))
            table2, verdict2 = eda.stationarity_verdict(transformed)
            st.dataframe(table2, width="stretch", hide_index=True)
            st.markdown(f"**After transforming:** {verdict2}")
        except Exception as exc:
            st.error(f"Transformation failed: {exc}")
    else:
        st.caption("Turn on a transformation to see the series before and after.")

    st.divider()
    st.subheader("ACF and PACF")
    try:
        st.pyplot(eda.plot_acf_pacf(series))
    except Exception as exc:
        st.warning(f"Could not plot ACF/PACF: {exc}")

    st.subheader("Seasonal decomposition")
    try:
        st.pyplot(eda.plot_decomposition(series, cfg["seasonal_period"]))
    except Exception as exc:
        st.info(f"Decomposition unavailable: {exc}")


def tab_run(cfg: dict) -> None:
    st.header("3. Run the models")
    series = st.session_state["series"]
    if series is None:
        st.info("Upload data on the Data tab first.")
        return
    if not cfg["models"]:
        st.warning("Tick at least one model in the sidebar.")
        return

    st.write(
        f"**{len(cfg['models'])} model(s)** on {len(series)} observations, "
        f"holding out the last **{cfg['horizon']}** as the test set."
    )
    if not any(m.startswith("Naive") or m.startswith("Seasonal naive") for m in cfg["models"]):
        st.warning(
            "No naive benchmark selected. Without one there is nothing to judge the "
            "other models against - a small MAPE can still be worse than doing nothing."
        )

    if not st.button("Run forecast", type="primary"):
        return

    try:
        train, test = dl.train_test_split(series, cfg["horizon"])
    except Exception as exc:
        st.error(str(exc))
        return

    forecasts: dict[str, pd.Series] = {}
    intervals = None
    failures: dict[str, str] = {}
    progress = st.progress(0.0, text="Starting...")

    for i, name in enumerate(cfg["models"], start=1):
        progress.progress(i / len(cfg["models"]), text=f"Running {name}...")
        try:
            if name == "SARIMA":
                mean, bands, _ = md.sarima_forecast(
                    train, cfg["horizon"], cfg["seasonal_period"],
                    order=cfg["arima_order"],
                    seasonal_order=cfg["arima_seasonal_order"],
                    return_intervals=True,
                )
                forecasts[name] = mean
                intervals = bands
            elif name in md.ML_MODELS:
                forecasts[name] = md.ml_forecast(
                    train, cfg["horizon"], cfg["seasonal_period"], model_name=name,
                    n_lags=cfg["n_lags"],
                    rolling_windows=(cfg["roll"],) if cfg["roll"] > 1 else (),
                    difference=cfg["difference"],
                )
            else:
                forecasts[name] = md.run_model(name, train, cfg["horizon"], cfg["seasonal_period"])
        except Exception as exc:
            failures[name] = str(exc)

    progress.empty()

    if not forecasts:
        st.error("Every model failed. First error: " + next(iter(failures.values()), "unknown"))
        return

    for name, msg in failures.items():
        st.warning(f"{name} could not run: {msg}")

    st.session_state["results"] = {
        "train": train, "test": test, "forecasts": forecasts, "intervals": intervals,
    }
    st.success(f"Done - {len(forecasts)} model(s) ran. See the Results tab.")


def tab_results(cfg: dict) -> None:
    st.header("4. Results")
    res = st.session_state["results"]
    if res is None:
        st.info("Run the models on the previous tab first.")
        return

    train, test, forecasts = res["train"], res["test"], res["forecasts"]

    st.subheader("In plain English")
    st.markdown(
        ev.plain_summary(
            ev.comparison_table(test, forecasts), cfg["horizon"],
            st.session_state.get("target_col", "the series"), cfg["freq_label"],
        )
    )

    st.divider()
    st.subheader("Comparison table")
    table = ev.comparison_table(test, forecasts)
    st.dataframe(table, width="stretch")
    st.caption(
        "RMSE and MAE are in the units of your series; MAPE is a percentage. "
        "MASE below 1 means the model beat the naive benchmark - above 1 means it did not."
    )

    best = table.index[0]
    if "MASE vs naive" in table.columns:
        best_mase = table.loc[best, "MASE vs naive"]
        if best_mase >= 1:
            st.warning(
                f"**{best}** has the lowest RMSE, but its MASE is {best_mase:.2f}. "
                "Nothing here beat simply carrying the last value forward."
            )
        else:
            st.success(f"**{best}** wins, and it beats the naive benchmark (MASE {best_mase:.2f}).")
    else:
        st.info(f"**{best}** has the lowest RMSE. Add a naive benchmark to put that in context.")

    st.divider()
    st.subheader("All models together")
    st.pyplot(ev.plot_all_forecasts(train, test, forecasts))

    st.divider()
    st.subheader("Where each model breaks down")
    st.caption(
        "Average error is one number for the whole horizon. This shows how the "
        "error grows the further ahead you forecast — recursive methods feed "
        "their own predictions back in, so their errors compound."
    )
    st.pyplot(ev.plot_error_by_horizon(test, forecasts))

    st.divider()
    st.subheader("Model by model")
    for name in table.index:
        with st.expander(f"{name} - RMSE {table.loc[name, 'RMSE']:.4f}"):
            doc = md.MODEL_DOCS.get(name)
            if doc:
                st.caption(f"[Documentation for this model]({doc})")
            bands = res["intervals"] if name == "SARIMA" else None
            st.pyplot(ev.plot_forecast(train, test, forecasts[name], f"{name}: actual vs forecast", bands))
            if bands:
                st.markdown("**Were the prediction intervals honest?**")
                st.dataframe(ev.interval_coverage(test, bands), width="stretch", hide_index=True)
                st.caption("An 80% interval should contain about 80% of the actuals.")
            try:
                fig, lb = eda.residual_diagnostics(test, forecasts[name])
                st.markdown("**Residual diagnostics**")
                st.pyplot(fig)
                st.dataframe(lb, width="stretch")
            except Exception as exc:
                st.caption(f"Residual diagnostics unavailable: {exc}")

    st.divider()
    with st.expander("🐍 Show me the code for this run"):
        st.caption(
            "The app is a thin interface over the `forecastlab` package. "
            "This is the Python the buttons just ran — paste it into a script "
            "and you get the same table."
        )
        st.code(
            ev.reproduction_code(
                cfg,
                st.session_state.get("date_col", "date"),
                st.session_state.get("target_col", "value"),
                st.session_state.get("source", "your_data.csv"),
            ),
            language="python",
        )

    csv = pd.DataFrame({n: f.reindex(test.index) for n, f in forecasts.items()})
    csv.insert(0, "actual", test)
    st.download_button(
        "⬇️ Download forecasts as CSV",
        data=csv.to_csv().encode(),
        file_name="forecasts.csv",
        mime="text/csv",
    )


def tab_backtest(cfg: dict) -> None:
    st.header("5. Rolling backtest")
    series = st.session_state["series"]
    if series is None:
        st.info("Upload data or pick a sample on the Data tab first.")
        return
    if not cfg["models"]:
        st.warning("Tick at least one model in the sidebar.")
        return

    st.markdown(
        "A single train/test split can flatter a model that happened to suit "
        "the last stretch of history. This slides the split backwards through "
        "the series, scores every window separately, and averages — so winning "
        "once is not enough."
    )

    n_windows = st.slider("Number of windows", 2, 6, 3)
    max_possible = (len(series) - 24) // max(cfg["horizon"], 1)
    if max_possible < 2:
        st.error(
            f"The series has {len(series)} observations, which is not enough for "
            f"a {cfg['horizon']}-step backtest. Shorten the horizon."
        )
        return
    st.caption(
        f"Each window holds out {cfg['horizon']} periods; windows do not overlap, "
        f"so this is {n_windows} independent trials per model."
    )

    if not st.button("Run backtest", type="primary"):
        return

    bar = st.progress(0.0, text="Starting...")

    def report(frac: float, msg: str) -> None:
        bar.progress(min(frac, 1.0), text=msg)

    try:
        leaderboard, per_window = bt.run_backtest(
            series, cfg["models"], cfg["horizon"], cfg["seasonal_period"],
            n_windows=n_windows,
            ml_kwargs={
                "n_lags": cfg["n_lags"],
                "rolling_windows": (cfg["roll"],) if cfg["roll"] > 1 else (),
                "difference": cfg["difference"],
            },
            arima_kwargs={
                "order": cfg["arima_order"],
                "seasonal_order": cfg["arima_seasonal_order"],
            },
            progress=report,
        )
    except Exception as exc:
        bar.empty()
        st.error(str(exc))
        return
    bar.empty()

    st.subheader("Leaderboard, averaged across windows")
    st.dataframe(leaderboard, width="stretch")

    winner = leaderboard.index[0]
    st.success(f"**{winner}** has the lowest average RMSE across {n_windows} windows.")

    st.subheader("Is the winner consistent, or did it get lucky?")
    st.caption(
        "A low average with a wide spread means the model is unreliable, not good."
    )
    st.dataframe(bt.stability_table(per_window), width="stretch")

    with st.expander("Every window, model by model"):
        st.dataframe(per_window, width="stretch", hide_index=True)

    failed = per_window[~per_window["ok"]]
    if len(failed):
        st.warning(
            f"{len(failed)} model-window combination(s) failed and were excluded "
            "from the averages. See the table above for the reasons."
        )


def tab_experiment(cfg: dict) -> None:
    st.header("6. Experiment: does differencing matter?")
    series = st.session_state["series"]
    if series is None:
        st.info("Upload data or pick a sample on the Data tab first.")
        return

    st.markdown(
        "A tree predicts by averaging the training values that land in a leaf, so "
        "it can never output a number above the highest it was trained on. On a "
        "series that only climbs, every future value is out of reach and the "
        "forecast flatlines. Training on the *change* instead keeps the target "
        "inside the trained range. This runs the same model both ways."
    )

    model_name = st.selectbox("Model", list(md.ML_MODELS))
    if not st.button("Run the comparison"):
        return

    try:
        train, test = dl.train_test_split(series, cfg["horizon"])
        pair = md.differencing_comparison(
            train, cfg["horizon"], cfg["seasonal_period"], model_name=model_name,
            n_lags=cfg["n_lags"],
            rolling_windows=(cfg["roll"],) if cfg["roll"] > 1 else (),
        )
        pair["Naive (last value)"] = md.naive_forecast(train, cfg["horizon"])
    except Exception as exc:
        st.error(str(exc))
        return

    st.pyplot(ev.plot_all_forecasts(train, test, pair))
    table = ev.comparison_table(test, pair)
    st.dataframe(table, width="stretch")

    levels = f"{model_name} on levels"
    diffs = f"{model_name} on differences"
    if levels in table.index and diffs in table.index:
        a, b = table.loc[levels, "RMSE"], table.loc[diffs, "RMSE"]
        if b < a:
            st.success(
                f"Differencing improved RMSE from **{a:.4f}** to **{b:.4f}** — "
                f"a {((a - b) / a * 100):.0f}% reduction in error, from one "
                f"preprocessing decision rather than a better model."
            )
        else:
            st.info(
                f"On this series differencing did not help ({a:.4f} on levels "
                f"versus {b:.4f} differenced) — which usually means the series "
                f"was already close to stationary."
            )


def tab_about() -> None:
    st.header("About this app")
    st.markdown(
        """
**ForecastLab** compares univariate forecasting models on any CSV you upload,
and always lets you put a naive benchmark alongside them.

### How it works
1. **Data** - upload a CSV, choose the date and target columns. The app puts the
   series on a regular grid for the chosen frequency and reports exactly what it
   changed: unparsable dates, duplicate dates averaged, gaps filled, missing
   values handled by your chosen strategy.
2. **Exploration** - ADF and KPSS stationarity tests with a plain-language
   verdict, log and differencing toggles shown before and after, ACF/PACF, and a
   seasonal decomposition.
3. **Run** - tick any combination of models. The test set is the last *horizon*
   observations, split chronologically.
4. **Results** - RMSE, MAE and MAPE for every model in one table, plus MASE
   against the naive benchmark, a combined plot, per-model plots, prediction
   intervals with a coverage check, and residual diagnostics with Ljung-Box.

### The models
| Family | Models |
|---|---|
| Benchmark | Naive (last value), Seasonal naive |
| Econometric | SARIMA (statsmodels SARIMAX), Holt-Winters exponential smoothing |
| Machine learning | Random forest, gradient boosting, SVR - on lag and rolling-mean features built in `models.make_supervised` |

### Two choices worth explaining
**The ML models forecast recursively.** Each prediction is fed back in as the
next lag, because a genuine multi-step forecast cannot use actual values it would
not have at prediction time. Using the true lags at every step would be a
repeated one-step forecast dressed up as a horizon.

**The ML models train on first differences by default.** A tree predicts by
averaging training targets, so its output can never leave the range it was
trained on - on a trending series it flatlines at the last training value.
Differencing moves the target to a roughly stationary quantity, and the levels
are rebuilt by cumulative sum from the last known value.

### Reading the metrics
Low error is not the same as a useful model. MASE divides a model's MAE by the
naive benchmark's: below 1 the model beat doing nothing, above 1 it did not. The
app says so explicitly when the winner fails that test.
        """
    )


def main() -> None:
    cfg = sidebar_settings()
    st.title("ForecastLab")
    st.caption("Upload a CSV, explore it, forecast it, and compare models against a benchmark.")

    tabs = st.tabs([
        "📂 Data", "🔍 Exploration", "▶️ Run", "📊 Results",
        "🔁 Backtest", "🧪 Experiment", "ℹ️ About",
    ])
    with tabs[0]:
        tab_data(cfg)
    with tabs[1]:
        tab_eda(cfg)
    with tabs[2]:
        tab_run(cfg)
    with tabs[3]:
        tab_results(cfg)
    with tabs[4]:
        tab_backtest(cfg)
    with tabs[5]:
        tab_experiment(cfg)
    with tabs[6]:
        tab_about()


if __name__ == "__main__":
    main()
