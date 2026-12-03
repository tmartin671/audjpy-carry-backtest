"""Steps 2 and 3: TAKE and HOLD the trade, and track the P&L.

Timing: the signal is decided at the close of day t and the position is held
from the close of day t to the close of day t+1. So today's return only ever
uses yesterday's decision (no look-ahead).

Daily return of the strategy, per unit of equity:
    price return  = position * (AUD/JPY_t / AUD/JPY_{t-1} - 1)
    carry return  = position * (AUD rate - JPY rate) / 100 * calendar days / 365
    cost          = |change in position| * cost_bps / 10,000
Carry accrues over weekends and holidays (calendar days), like an FX swap.
"""
from __future__ import annotations

import pandas as pd

from .config import Config


def run_backtest(sig: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    df = sig.loc[cfg.start: cfg.end].copy()

    # Position held over (t-1, t] is the signal from t-1, scaled by leverage.
    df["position"] = df["signal"].shift(1).fillna(0) * cfg.leverage

    days = df.index.to_series().diff().dt.days.fillna(0)
    carry_prev = df["carry"].shift(1)  # rate in force over the holding period

    df["price_ret"] = df["position"] * df["audjpy"].pct_change().fillna(0)
    df["carry_ret"] = (df["position"] * carry_prev / 100 * days / 365).fillna(0)
    df["cost"] = df["position"].diff().abs().fillna(df["position"].abs()) * cfg.cost_bps / 1e4
    df["strategy_ret"] = df["price_ret"] + df["carry_ret"] - df["cost"]

    df["equity"] = (1 + df["strategy_ret"]).cumprod()
    # Additive split of the cumulative P&L, so the components visibly sum to the total.
    df["cum_price"] = df["price_ret"].cumsum()
    df["cum_carry"] = df["carry_ret"].cumsum()
    df["cum_cost"] = -df["cost"].cumsum()

    # Benchmark: always long AUD/JPY (same leverage, collecting carry, no trading costs).
    bh_price = df["audjpy"].pct_change().fillna(0) * cfg.leverage
    bh_carry = (carry_prev / 100 * days / 365).fillna(0) * cfg.leverage
    df["buyhold_ret"] = bh_price + bh_carry
    df["buyhold_equity"] = (1 + df["buyhold_ret"]).cumprod()
    return df


def extract_trades(bt: pd.DataFrame) -> pd.DataFrame:
    """One row per round trip: entry/exit dates and prices, holding days, P&L split."""
    pos = bt["position"]
    entries = bt.index[(pos > 0) & (pos.shift(1, fill_value=0) == 0)]
    exits = bt.index[(pos == 0) & (pos.shift(1, fill_value=0) > 0)]

    rows = []
    for entry in entries:
        later_exits = exits[exits > entry]
        exit_ = later_exits[0] if len(later_exits) else bt.index[-1]
        window = bt.loc[entry:exit_]
        # `entry` is the first day the position earns a return; it was opened at the prior close.
        opened = bt.index[bt.index.get_loc(entry) - 1]
        rows.append(
            {
                "entry_date": opened.date(),
                "exit_date": exit_.date(),
                "entry_price": bt.at[opened, "audjpy"],
                "exit_price": bt.at[exit_, "audjpy"],
                "days_held": (exit_ - opened).days,
                "carry_at_entry_pct": round(bt.at[opened, "carry"], 2),
                "price_pnl": window["price_ret"].sum(),
                "carry_pnl": window["carry_ret"].sum(),
                "total_return": (1 + window["strategy_ret"]).prod() - 1,
                "still_open": exit_ == bt.index[-1] and pos.iloc[-1] > 0,
            }
        )
    return pd.DataFrame(rows)
