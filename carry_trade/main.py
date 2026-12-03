"""Run the AUD/JPY carry trade backtest end to end.

Runs two rule sets side by side and saves everything to results/:
    Rule A  plain carry:    long AUD/JPY whenever AUD rate - JPY rate >= 1%
    Rule B  filtered carry: Rule A, but only while the trend is up and volatility is not spiking

    python main.py                 # default assumptions (see carry/config.py)
    python main.py --leverage 3    # 3x notional
    python main.py --offline       # skip the FRED download, use cached data/
"""
from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path

import pandas as pd

from carry.backtest import extract_trades, run_backtest
from carry.config import Config
from carry.data import load_data
from carry.metrics import summarise
from carry.report import comparison_chart, save_results
from carry.strategy import compute_signals


def parse_args():
    p = argparse.ArgumentParser(description="AUD/JPY carry trade backtest")
    p.add_argument("--start", default=Config.start)
    p.add_argument("--end", default=None)
    p.add_argument("--min-carry", type=float, default=Config.min_carry)
    p.add_argument("--leverage", type=float, default=Config.leverage)
    p.add_argument("--cost-bps", type=float, default=Config.cost_bps)
    p.add_argument("--results-dir", default=Config.results_dir)
    p.add_argument("--offline", action="store_true")
    a = p.parse_args()
    cfg = replace(Config(), start=a.start, end=a.end, min_carry=a.min_carry, leverage=a.leverage,
                  cost_bps=a.cost_bps, results_dir=a.results_dir)
    return cfg, a.offline


def run_rule(name: str, data: pd.DataFrame, cfg: Config) -> tuple[pd.DataFrame, dict]:
    signals = compute_signals(data, cfg)        # step 1: identify the trade
    bt = run_backtest(signals, cfg)             # steps 2-3: take it, hold it, track P&L
    trades = extract_trades(bt)
    summary = summarise(bt, trades)
    save_results(bt, trades, summary, cfg.as_dict(), str(Path(cfg.results_dir) / name))
    return bt, summary


def summary_table(summaries: dict[str, dict]) -> pd.DataFrame:
    first = next(iter(summaries.values()))
    cols = {"Always long AUD/JPY": first["buy_and_hold"]}
    cols.update({name: s["strategy"] for name, s in summaries.items()})
    rows = ["total_return", "annualised_return", "annualised_volatility", "sharpe_ratio",
            "max_drawdown", "calmar_ratio", "price_return_contribution", "carry_return_contribution",
            "cost_contribution", "time_in_market", "number_of_trades", "win_rate", "avg_days_held"]
    return pd.DataFrame(cols).reindex(rows)


def print_table(table: pd.DataFrame, period: str) -> None:
    pct = {"total_return", "annualised_return", "annualised_volatility", "max_drawdown",
           "price_return_contribution", "carry_return_contribution", "cost_contribution",
           "time_in_market", "win_rate"}
    print(f"\nAUD/JPY carry trade backtest, {period}\n")
    print(f"{'':28}" + "".join(f"{c:>25}" for c in table.columns))
    for row, vals in table.iterrows():
        cells = []
        for v in vals:
            if pd.isna(v):
                cells.append(f"{'-':>25}")
            elif row in pct:
                cells.append(f"{v:>25.1%}")
            elif row in {"number_of_trades", "avg_days_held"}:
                cells.append(f"{v:>25.0f}")
            else:
                cells.append(f"{v:>25.2f}")
        print(f"{row.replace('_', ' ').capitalize():28}" + "".join(cells))


def main() -> None:
    cfg, offline = parse_args()
    data = load_data(rate_lag_months=cfg.rate_lag_months, refresh=not offline)

    rules = {
        "Rule A - plain carry": replace(cfg, use_trend_filter=False, use_vol_filter=False),
        "Rule B - filtered carry": cfg,
    }
    backtests, summaries = {}, {}
    for name, rule_cfg in rules.items():
        folder = name.split(" - ")[0].replace(" ", "_").lower()  # rule_a, rule_b
        backtests[name], summaries[name] = run_rule(folder, data, rule_cfg)

    out = Path(cfg.results_dir)
    table = summary_table(summaries)
    table.to_csv(out / "comparison.csv", float_format="%.4f")
    comparison_chart(backtests, out / "comparison.png")

    print_table(table, next(iter(summaries.values()))["period"])
    print(f"\nResults saved to {out.resolve()}")


if __name__ == "__main__":
    main()
