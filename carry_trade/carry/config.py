"""All strategy and backtest assumptions live here, in one place.

Every number below is an assumption. Change it here and re-run `python main.py`.
"""
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class Config:
    # --- Backtest window -------------------------------------------------
    start: str = "2000-01-01"          # covers 2008 GFC and the Aug-2024 yen carry unwind
    end: str | None = None             # None = latest available data

    # --- Signal: when is the carry trade "on"? ---------------------------
    min_carry: float = 1.0             # % p.a. AUD rate minus JPY rate needed to enter
    trend_window: int = 100            # days; only hold when AUD/JPY is above its moving average
    use_trend_filter: bool = True
    vol_window: int = 20               # days used to measure realised volatility
    vol_baseline: int = 252            # days; what "normal" volatility looks like (about 1 year)
    vol_spike_ratio: float = 1.5       # exit when recent vol > 1.5x its 1-year average (risk-off)
    use_vol_filter: bool = True

    # --- Trading assumptions ---------------------------------------------
    leverage: float = 1.0              # notional / equity. 1.0 = unlevered
    cost_bps: float = 3.0              # cost per unit of notional traded, in basis points
                                       # (~3 pips on AUD/JPY at 100, spread + slippage)
    rate_lag_months: int = 1           # monthly rates are only known after the month ends

    # --- Output ----------------------------------------------------------
    results_dir: str = "results"

    def as_dict(self) -> dict:
        return asdict(self)
