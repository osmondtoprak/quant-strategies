"""Draw the net factor paths and the signed beta checks from published monthly and daily ledgers."""

from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as date
import matplotlib.ticker as tick
from matplotlib.lines import Line2D
import pandas as pd
import numpy as np

D = Path(__file__).resolve().parent
ink = "#142C41"
gray = "#486176"
grid = "#DEE6EB"
teal = "#006E6E"
orange = "#AD4420"
pal = {"repo65": teal, "sp500": orange}
labels = {"repo65": "Repo 65", "sp500": "Current S&P 500"}


def figure():
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "text.color": ink,
            "axes.labelcolor": ink,
            "xtick.color": gray,
            "ytick.color": gray,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.spines.bottom": False,
            "axes.grid": False,
            "axes.axisbelow": True,
        }
    )
    fig = plt.figure(figsize=(12, 8.45), dpi=150, facecolor="white")
    fig.text(
        0.075,
        0.953,
        "BETTING AGAINST BETA     /     U.S. STOCKS",
        color=teal,
        weight="bold",
        fontsize=10,
    )
    fig.text(
        0.075,
        0.911,
        "Both books lost money and drifted outside the beta limit",
        fontsize=19,
        weight="bold",
    )
    ax = fig.add_axes([0.075, 0.565, 0.82, 0.258])
    fig.text(0.075, 0.851, "Net factor wealth", fontsize=13, weight="bold")
    fig.text(
        0.244,
        0.851,
        "Starting value of 1.00  ·  Trading costs and cash financing included",
        fontsize=10,
        color=gray,
    )
    risks = [fig.add_axes([0.075, y, 0.82, 0.123]) for y in (0.306, 0.124)]
    months = pd.read_csv(D / "monthly_legs.csv")
    summary = pd.read_csv(D / "summary.csv").query("case=='base'").set_index("universe")
    for j, (u, c) in enumerate(pal.items()):
        f = pd.read_csv(D / f"{u}_daily.csv", index_col=0, parse_dates=True)
        wealth = (1 + f.net).cumprod()
        if j == 0:
            ax.axhline(1, color="#95A5B5", lw=1, linestyle="--")
        ax.plot(f.index, wealth, color=c, lw=1.35, label=labels[u])
        ax.plot(f.index[-1], wealth.iloc[-1], marker="o", ms=4, color=c, clip_on=False)
        ax.annotate(
            f"{wealth.iloc[-1]:.3f}",
            (f.index[-1], wealth.iloc[-1]),
            xytext=(8, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            color=c,
            weight="bold",
            fontsize=11,
        )
        assert abs(wealth.iloc[-1] - 1 - summary.at[u, "net"]) < 1.0e-12
        nonpartial = months[(months.universe == u) & months.complete]
        x = pd.to_datetime(nonpartial.month + "-01") + pd.offsets.MonthEnd()
        risk = risks[j]
        risk.axhspan(-0.1, 0.1, color="#c5e8df", zorder=1)
        risk.axhline(0, color="#77a39c", lw=0.6)
        y = nonpartial.realized_net
        risk.vlines(x, 0, y, color=c, lw=0.92, alpha=0.79)
        risk.scatter(x, y, c=c, s=8, linewidths=0, zorder=4)
        num = int(y.abs().gt(0.1).sum())
        risk.text(0, 1.04, labels[u], transform=risk.transAxes, color=c, weight="bold")
        risk.text(
            1,
            1.04,
            f"{num} of {len(y)} complete months outside ±0.1",
            ha="right",
            transform=risk.transAxes,
            color=gray,
        )
        risk.set_ylim(-1.83, 1.83)
        risk.set_yticks([-1.5, -0.75, 0, 0.75, 1.5], ["−1.5", "", "0", "", "+1.5"])
    fig.text(0.075, 0.493, "Realized net beta", fontsize=13, weight="bold")
    fig.text(
        0.252,
        0.493,
        "Monthly slopes against SPY excess returns  ·  Shading marks the allowed range",
        fontsize=10,
        color=gray,
    )
    ax.set_ylabel("Factor index", fontsize=9, color=gray)
    ax.yaxis.set_major_formatter(tick.StrMethodFormatter("{x:.1f}"))
    ax.yaxis.set_major_locator(tick.MultipleLocator(0.2))
    ax.legend(
        handles=[Line2D([0], [0], lw=2.5, color=pal[k], label=labels[k]) for k in labels],
        loc="upper left",
        frameon=False,
        ncol=2,
        borderaxespad=0,
    )
    for panel in [ax] + risks:
        panel.set_xlim(f.index[0] - pd.Timedelta(days=31), f.index[-1])
        panel.xaxis.set_major_locator(date.YearLocator())
        panel.xaxis.set_major_formatter(date.DateFormatter("%Y"))
        panel.tick_params(axis="both", length=0, pad=6, labelsize=9)
        panel.grid(axis="y", color=grid, lw=0.7, zorder=-1)
        panel.grid(axis="x", color=grid, lw=0.55, alpha=0.65)
    risks[0].tick_params(labelbottom=False)
    fig.text(
        0.075,
        0.055,
        f"{f.index[0]:%b %d, %Y} – {f.index[-1]:%b %d, %Y}   ·   10 bp per side   ·   Partial final month included in wealth only.",
        color=gray,
        fontsize=9,
    )
    fig.text(
        0.075,
        0.032,
        "Source   Daily and monthly research ledgers from yfinance adjusted closes and lagged FRED cash rates. No holdout observations.",
        color=gray,
        fontsize=9,
    )
    fig.savefig(D / "factor.png", dpi=155, metadata={"Software": "BAB research ledger"})
    plt.close(fig)


if __name__ == "__main__":
    figure()
