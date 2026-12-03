"""Save results: CSVs, a JSON of metrics, and charts."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

BLUE, ORANGE, GREY, GREEN, RED = "#2a6fdb", "#e8842c", "#8a8f98", "#2e9e5b", "#c8423b"


def _fmt_pct(x: float) -> str:
    return f"{x:+.1%}" if abs(x) < 100 else f"{x:+.0f}"


def save_results(bt: pd.DataFrame, trades: pd.DataFrame, summary: dict, config: dict, out_dir: str) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    cols = ["audjpy", "aud_rate", "jpy_rate", "carry", "trend_ma", "realised_vol", "signal",
            "position", "price_ret", "carry_ret", "cost", "strategy_ret", "equity",
            "cum_price", "cum_carry", "cum_cost", "buyhold_equity"]
    bt[cols].to_csv(out / "daily_backtest.csv", float_format="%.6f")
    trades.to_csv(out / "trades.csv", index=False, float_format="%.6f")
    with open(out / "summary.json", "w") as f:
        json.dump({"config": config, **summary}, f, indent=2, default=float)

    _equity_chart(bt, out / "equity_curve.png")
    _decomposition_chart(bt, out / "return_decomposition.png")
    _signal_chart(bt, out / "signal_overview.png")
    return out


def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    ax.xaxis.set_major_locator(mdates.YearLocator(4))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))


def _equity_chart(bt: pd.DataFrame, path: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
    ax1.plot(bt.index, bt["equity"], color=BLUE, lw=1.6, label="Carry strategy (with filters)")
    ax1.plot(bt.index, bt["buyhold_equity"], color=GREY, lw=1.2, label="Always long AUD/JPY")
    ax1.set_ylabel("Growth of 1")
    ax1.set_title("AUD/JPY carry trade: equity curve", loc="left", fontweight="bold")
    ax1.legend(frameon=False)
    _style(ax1)

    for col, color, label in [("equity", BLUE, "Strategy"), ("buyhold_equity", GREY, "Always long")]:
        dd = bt[col] / bt[col].cummax() - 1
        ax2.plot(bt.index, dd, color=color, lw=1, label=label)
    ax2.fill_between(bt.index, bt["equity"] / bt["equity"].cummax() - 1, 0, color=BLUE, alpha=0.15)
    ax2.set_ylabel("Drawdown")
    ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.0%}"))
    _style(ax2)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _decomposition_chart(bt: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(11, 5))
    total = bt["cum_price"] + bt["cum_carry"] + bt["cum_cost"]
    ax.plot(bt.index, total, color="black", lw=1.6, label="Total")
    ax.plot(bt.index, bt["cum_carry"], color=GREEN, lw=1.3, label="Carry (interest differential)")
    ax.plot(bt.index, bt["cum_price"], color=ORANGE, lw=1.3, label="Price (AUD/JPY moves)")
    ax.plot(bt.index, bt["cum_cost"], color=RED, lw=1, label="Trading costs")
    ax.axhline(0, color=GREY, lw=0.8)
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.0%}"))
    ax.set_ylabel("Cumulative return (simple sum)")
    ax.set_title("Where the returns come from: carry vs price", loc="left", fontweight="bold")
    ax.legend(frameon=False, loc="upper left")
    _style(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _signal_chart(bt: pd.DataFrame, path: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    ax1.plot(bt.index, bt["audjpy"], color="black", lw=1, label="AUD/JPY")
    ax1.plot(bt.index, bt["trend_ma"], color=ORANGE, lw=1, label="Trend moving average")
    in_mkt = bt["position"] > 0
    ax1.fill_between(bt.index, bt["audjpy"].min(), bt["audjpy"].max(), where=in_mkt,
                     color=BLUE, alpha=0.12, step="pre", label="Long carry")
    ax1.set_ylabel("JPY per AUD")
    ax1.set_title("When the strategy holds the trade", loc="left", fontweight="bold")
    ax1.legend(frameon=False, loc="upper left")
    _style(ax1)

    ax2.plot(bt.index, bt["aud_rate"], color=GREEN, lw=1.2, label="AUD cash rate")
    ax2.plot(bt.index, bt["jpy_rate"], color=RED, lw=1.2, label="JPY call rate")
    ax2.plot(bt.index, bt["carry"], color=BLUE, lw=1.2, ls="--", label="Carry (AUD - JPY)")
    ax2.set_ylabel("% p.a.")
    ax2.legend(frameon=False, loc="upper right", ncol=3)
    _style(ax2)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def comparison_chart(backtests: dict[str, pd.DataFrame], path: Path) -> None:
    """Equity curves of every rule plus the always-long benchmark, on a log scale."""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True, gridspec_kw={"height_ratios": [3, 1]})
    first = next(iter(backtests.values()))
    ax1.plot(first.index, first["buyhold_equity"], color=GREY, lw=1.2, label="Always long AUD/JPY")
    for (name, bt), color in zip(backtests.items(), [ORANGE, BLUE, GREEN]):
        ax1.plot(bt.index, bt["equity"], color=color, lw=1.5, label=name)
        ax2.plot(bt.index, bt["equity"] / bt["equity"].cummax() - 1, color=color, lw=1)
    ax2.plot(first.index, first["buyhold_equity"] / first["buyhold_equity"].cummax() - 1, color=GREY, lw=1)
    ax1.set_yscale("log")
    ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:g}"))
    ax1.yaxis.set_minor_formatter(plt.FuncFormatter(lambda y, _: f"{y:g}"))
    ax1.set_ylabel("Growth of 1 (log scale)")
    ax1.set_title("AUD/JPY carry: plain vs filtered rules", loc="left", fontweight="bold")
    ax1.legend(frameon=False, loc="upper left")
    ax2.set_ylabel("Drawdown")
    ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.0%}"))
    for ax in (ax1, ax2):
        _style(ax)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
