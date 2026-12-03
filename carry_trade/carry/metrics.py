"""Performance statistics."""
from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def max_drawdown(equity: pd.Series) -> float:
    return float((equity / equity.cummax() - 1).min())


def performance(returns: pd.Series, equity: pd.Series) -> dict:
    years = (equity.index[-1] - equity.index[0]).days / 365.25
    total = equity.iloc[-1] / equity.iloc[0] - 1
    ann_ret = (1 + total) ** (1 / years) - 1
    ann_vol = returns.std() * np.sqrt(TRADING_DAYS)
    # Sharpe with a zero risk-free rate: the carry already *is* the interest earned.
    sharpe = returns.mean() / returns.std() * np.sqrt(TRADING_DAYS) if returns.std() > 0 else np.nan
    mdd = max_drawdown(equity)
    return {
        "total_return": total,
        "annualised_return": ann_ret,
        "annualised_volatility": ann_vol,
        "sharpe_ratio": sharpe,
        "max_drawdown": mdd,
        "calmar_ratio": ann_ret / abs(mdd) if mdd < 0 else np.nan,
    }


def summarise(bt: pd.DataFrame, trades: pd.DataFrame) -> dict:
    strat = performance(bt["strategy_ret"], bt["equity"])
    strat.update(
        {
            "price_return_contribution": bt["price_ret"].sum(),
            "carry_return_contribution": bt["carry_ret"].sum(),
            "cost_contribution": -bt["cost"].sum(),
            "time_in_market": (bt["position"] > 0).mean(),
            "number_of_trades": len(trades),
            "win_rate": (trades["total_return"] > 0).mean() if len(trades) else np.nan,
            "avg_days_held": trades["days_held"].mean() if len(trades) else np.nan,
        }
    )
    bench = performance(bt["buyhold_ret"], bt["buyhold_equity"])
    return {
        "period": f"{bt.index[0].date()} to {bt.index[-1].date()}",
        "strategy": strat,
        "buy_and_hold": bench,
    }
