"""Step 1: IDENTIFY the trade.

The carry trade is: borrow the low-yielding currency (JPY), buy the high-yielding
one (AUD), and earn the interest rate difference while you hold it. The risk is
that AUD/JPY falls sharply, which tends to happen in risk-off episodes when
everyone exits the same trade at once (2008, 2020, August 2024).

So the rule is: be long AUD/JPY only when
    1. the carry is worth having:   AUD rate - JPY rate >= min_carry
    2. the trend is not against us: AUD/JPY above its moving average      (optional)
    3. markets are calm:            recent volatility not spiking above its 1-year norm (optional)
and go flat as soon as any of these fails.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import Config


def compute_signals(df: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Add indicator columns and a `signal` column (1 = want to be long, 0 = flat).

    `signal` on day t uses only information available at the close of day t.
    """
    out = df.copy()
    daily_ret = out["audjpy"].pct_change()

    out["trend_ma"] = out["audjpy"].rolling(cfg.trend_window).mean()
    out["realised_vol"] = daily_ret.rolling(cfg.vol_window).std() * np.sqrt(252)
    out["normal_vol"] = out["realised_vol"].rolling(cfg.vol_baseline).mean()

    out["carry_ok"] = out["carry"] >= cfg.min_carry
    out["trend_ok"] = (out["audjpy"] > out["trend_ma"]) if cfg.use_trend_filter else True
    out["vol_ok"] = (out["realised_vol"] < cfg.vol_spike_ratio * out["normal_vol"]) if cfg.use_vol_filter else True

    out["signal"] = (out["carry_ok"] & out["trend_ok"] & out["vol_ok"]).astype(int)
    # No signal until the indicators have enough history.
    warmup = max(cfg.trend_window, cfg.vol_window + cfg.vol_baseline)
    out.iloc[:warmup, out.columns.get_loc("signal")] = 0
    return out
