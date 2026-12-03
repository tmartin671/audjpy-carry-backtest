"""Load AUD/JPY prices and Australian / Japanese short-term interest rates.

Source: FRED (Federal Reserve Bank of St. Louis), all free, no API key.
    DEXJPUS          JPY per USD, daily noon buying rate (NY)
    DEXUSAL          USD per AUD, daily noon buying rate (NY)
    IRSTCI01AUM156N  Australia overnight interbank (cash) rate, % p.a., monthly
    IRSTCI01JPM156N  Japan overnight call rate, % p.a., monthly

AUD/JPY is built as a cross: DEXUSAL * DEXJPUS.

The loader tries to download fresh data from FRED. If that fails (no internet),
it falls back to the cached CSVs shipped in data/.
"""
from __future__ import annotations

import io
import urllib.request
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"


def _fred(series_id: str) -> pd.Series:
    with urllib.request.urlopen(FRED_URL.format(series_id), timeout=20) as r:
        df = pd.read_csv(io.BytesIO(r.read()), index_col=0, parse_dates=True, na_values=".")
    return df.iloc[:, 0].dropna()


def download_from_fred() -> None:
    """Refresh the cached CSVs in data/ from FRED."""
    jpy_per_usd = _fred("DEXJPUS")
    usd_per_aud = _fred("DEXUSAL")
    audjpy = (usd_per_aud * jpy_per_usd).dropna().round(2).rename("audjpy")
    audjpy[audjpy.index >= "1999-01-01"].to_csv(DATA_DIR / "audjpy_daily.csv", index_label="date")

    rates = pd.concat(
        {"aud_rate": _fred("IRSTCI01AUM156N"), "jpy_rate": _fred("IRSTCI01JPM156N")}, axis=1
    )
    rates[rates.index >= "1998-01-01"].to_csv(DATA_DIR / "policy_rates_monthly.csv", index_label="date")


def load_data(rate_lag_months: int = 1, refresh: bool = True) -> pd.DataFrame:
    """Return a daily DataFrame with columns: audjpy, aud_rate, jpy_rate, carry (all rates in % p.a.).

    Monthly rates are shifted forward by `rate_lag_months` so the backtest never
    uses a rate before it would have been published (no look-ahead bias).
    """
    if refresh:
        try:
            download_from_fred()
            print("Downloaded latest data from FRED.")
        except Exception as exc:  # offline, firewall, FRED down...
            print(f"Could not reach FRED ({exc.__class__.__name__}); using cached data in data/.")

    px = pd.read_csv(DATA_DIR / "audjpy_daily.csv", index_col="date", parse_dates=True)
    rates = pd.read_csv(DATA_DIR / "policy_rates_monthly.csv", index_col="date", parse_dates=True)

    # A monthly average for month M is only known once month M is over.
    rates.index = rates.index + pd.DateOffset(months=rate_lag_months)

    df = px.join(rates.reindex(px.index.union(rates.index)).ffill(), how="left")
    df = df.dropna()
    df["carry"] = df["aud_rate"] - df["jpy_rate"]
    return df
