"""Net index and crisis paths computed from the saved, after-cost daily ledgers."""

from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import matplotlib.dates as dates
import pandas as pd
import numpy as np

D = Path(__file__).resolve().parent
COLORS = {"ETF": "#a64a1a", "PCA": "#007274"}
INK = "#142e44"
SLATE = "#53677a"


def main():
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "text.color": INK,
            "xtick.color": SLATE,
            "ytick.color": SLATE,
            "axes.axisbelow": True,
            "axes.spines.left": False,
            "axes.spines.bottom": False,
            "axes.spines.right": False,
            "axes.spines.top": False,
            "axes.grid": True,
            "grid.color": "#dce5ec",
            "grid.linewidth": 0.6,
        }
    )
    fig = plt.figure(figsize=(12, 8.4), dpi=130, facecolor="white")
    fig.text(
        0.072,
        0.95,
        "AVELLANEDA–LEE     /     U.S. EQUITIES     /     DEVELOPMENT SAMPLE",
        color=COLORS["PCA"],
        weight="bold",
        fontsize=10,
    )
    fig.text(
        0.072,
        0.902,
        "PCA lost less overall. Sector ETFs led in March 2020.",
        weight="bold",
        fontsize=18,
    )
    f = {key: pd.read_csv(D / f"{key}_daily.csv", index_col=0, parse_dates=["date"]) for key in COLORS}
    s = pd.read_csv(D / "summary.csv").query("baseline").set_index("model")
    x = f["ETF"].index
    fig.text(0.073, 0.857, "Net wealth above cash", weight="bold", fontsize=12)
    fig.text(
        0.299,
        0.857,
        "Starting value of 1.00  ·  Includes stock and hedge trading costs",
        color=SLATE,
        fontsize=10,
    )
    main_ax = fig.add_axes([0.073, 0.483, 0.81, 0.322])
    main_ax.axhline(1, color="#94a5b6", lw=0.8, ls="--")
    for model, c in COLORS.items():
        path = (1 + f[model].net).cumprod()
        assert abs(path.iloc[-1] - s.at[model, "net"] - 1) < 1e-11
        main_ax.plot(x, path, color=c, lw=1.28)
        main_ax.scatter(x[-1], path.iloc[-1], s=17, color=c, clip_on=False)
        main_ax.annotate(
            f"{model}  {path.iloc[-1]:.3f}",
            (x[-1], path.iloc[-1]),
            xytext=(8, 0),
            textcoords="offset points",
            va="center",
            color=c,
            weight="bold",
        )
    main_ax.set_xlim(pd.Timestamp("2000-01-01"), x[-1])
    main_ax.xaxis.set_major_locator(dates.YearLocator(2))
    main_ax.xaxis.set_major_formatter(dates.DateFormatter("%Y"))
    main_ax.set_ylim(0.535, 1.10)
    main_ax.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:.1f}"))
    main_ax.tick_params(length=0, pad=6, labelsize=9)
    fig.text(0.073, 0.398, "Stress months", weight="bold", fontsize=12)
    fig.text(
        0.23,
        0.398,
        "Cumulative net return from the previous close  ·  Each panel uses its own scale",
        color=SLATE,
    )
    for j, month in enumerate(["2007-08", "2020-03"]):
        left = 0.073 + j * 0.473
        ax = fig.add_axes([left, 0.144, 0.342, 0.18])
        data = f["PCA"].loc[month]
        previous = x[x.get_loc(data.index[0]) - 1]
        values = data.index.insert(0, previous)
        ax.axhline(0, color="#93a8b7", lw=0.9)
        fig.text(left, 0.344, values[1].strftime("%B %Y"), weight="bold", fontsize=11)
        for model, c in COLORS.items():
            y = np.cumprod(np.r_[1.0, 1.0 + f[model].loc[month].net.to_numpy()]) - 1.0
            ax.plot(values, y, lw=1.65, color=c, marker="o", markersize=2.2)
            ax.annotate(
                f"{model}\n{y[-1]:+.2%}",
                (values[-1], y[-1]),
                xytext=(7, (9 if model == "ETF" else -9) if j == 0 else 0),
                textcoords="offset points",
                color=c,
                va="center",
                fontsize=9,
                weight="bold",
                annotation_clip=False,
            )
        ax.set_xlim(values[0], values[-1])
        ax.margins(y=0.16)
        ax.set_xticks(values[1::5])
        ax.xaxis.set_major_formatter(dates.DateFormatter("%b %d"))
        ax.yaxis.set_major_formatter(ticker.PercentFormatter(1, decimals=2 if j == 0 else 1))
        ax.yaxis.set_major_locator(ticker.MaxNLocator(nbins=5))
        ax.tick_params(length=0, pad=5, labelsize=9)
    fig.text(
        0.073,
        0.065,
        "ETF uses the assigned sector funds. PCA uses 15 eigenportfolios for signals and SPY as its traded hedge.",
        color=SLATE,
        fontsize=9,
    )
    fig.text(
        0.073,
        0.039,
        f"{x[0]:%b %d, %Y} – {x[-1]:%b %d, %Y}   ·   Next-close fills   ·   10 bp per side   ·   Daily yfinance prices and lagged FRED cash rates.",
        color=SLATE,
        fontsize=9,
    )
    fig.savefig(D / "comparison.png", dpi=145, metadata={"Software": "Stat arb research"})
    plt.close(fig)


if __name__ == "__main__":
    main()
