"""Post-test diagnostics. No strategy selection or additional market data."""

from pathlib import Path
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
SEED = 20261213
N_BOOT = 10000
BLOCK = 12
STRESS = ("2007-08", "2020-03")


def period(g, events, model, tag):
    money = (1 + g.net).cumprod()
    multiplier = money.shift(fill_value=1.0)
    stock = multiplier @ g.stock_net
    hedge = multiplier @ g.hedge_net
    assert abs(stock + hedge - (money.iloc[-1] - 1)) < 1e-10
    dd = money / money.cummax().clip(lower=1) - 1.0
    exits = events[events.close.between(g.index[0], g.index[-1])]
    peak = dd.idxmin()
    return dict(
        model=model,
        period=tag,
        start=g.index[0].date(),
        end=g.index[-1].date(),
        sessions=len(g),
        net=money.iloc[-1] - 1.0,
        drawdown=dd.min(),
        trough=peak.date(),
        net_stock=stock,
        net_hedge=hedge,
        exits=len(exits),
        mean_days=exits.days.mean(),
        stock_turn=g.stock_turn.sum(),
        hedge_turn=g.hedge_turn.sum(),
        turnover=g.stock_turn.sum() + g.hedge_turn.sum(),
        fees=g.fees.sum(),
        slippage=g.slippage.sum(),
        min_day=g.net.min(),
        worst_date=g.net.idxmin().date(),
        max_day=g.net.max(),
        best_date=g.net.idxmax().date(),
        sharpe=g.net.mean() * np.sqrt(252.0) / g.net.std(),
        annual_turnover=(g.stock_turn + g.hedge_turn).mean() * 252,
        annual_charges=(g.fees + g.slippage).mean() * 252,
    )


def paired(etf, pca):
    assert pca.index.equals(etf.index)
    eligible = pd.read_csv(D / "PCA_monthly.csv").query("complete").month
    keys = pca.index.strftime("%Y-%m")
    n = len(eligible)
    # Sufficient daily statistics by month avoid resampling prices or refitting the models.
    rng = np.random.default_rng(SEED)
    starts = rng.integers(n, size=(N_BOOT, (n + BLOCK - 1) // BLOCK))
    pick = ((starts[:, :, None] + np.arange(BLOCK)) % n).reshape(N_BOOT, -1)[:, :n]

    def sharpe(d):
        r = d.net.to_numpy()
        ex = (
            pd.DataFrame(dict(count=np.ones(len(d)), total=r, squares=r * r))
            .groupby(keys)
            .sum()
            .loc[eligible]
        )

        def answer(x):
            obs, ret, ss = x.T
            return ret / obs * np.sqrt(252 * (obs - 1) / (ss - ret * ret / obs))

        data = ex.to_numpy()
        return answer(data.sum(0)), answer(data[pick].sum(1))

    a, ad = sharpe(etf)
    b, bd = sharpe(pca)
    delta = bd - ad
    return dict(
        difference="PCA minus ETF",
        complete=n,
        seed=SEED,
        draws=N_BOOT,
        months_per_block=BLOCK,
        ETF=a,
        PCA=b,
        point=b - a,
        low=np.quantile(delta, 0.025),
        high=np.quantile(delta, 0.975),
        fraction_above_zero=(delta > 0).mean(),
    )


def main():
    panels = {
        u: pd.read_csv(D / f"{u}_daily.csv", index_col="date", parse_dates=["date"])
        for u in ["ETF", "PCA"]
    }
    events = {u: pd.read_csv(D / f"{u}_trades.csv", parse_dates=["open", "close"]) for u in panels}
    annual = []
    stress = []
    slices = []
    for u, d in panels.items():
        for y, g in d.groupby(d.index.year):
            annual.append(period(g, events[u], u, str(y)))
        for month in STRESS:
            stress.append(period(d.loc[month], events[u], u, month))
        for key, g in [
            ("through publication year", d.loc[:"2010"]),
            ("from 2011", d.loc["2011":]),
            ("all development", d),
        ]:
            slices.append(period(g, events[u], u, key))
    annual = pd.DataFrame(annual)
    annual.to_csv(D / "years.csv", index=False)
    pd.DataFrame(slices).to_csv(D / "eras.csv", index=False)
    crisis = pd.DataFrame(stress).sort_values(["period", "model"])
    match = pd.read_csv(D / "crisis.csv").query("baseline").sort_values(["month", "model"])
    for k in ("net", "turnover", "hedge_turn", "stock_turn"):
        np.testing.assert_allclose(crisis[k], match[k], atol=1e-12, rtol=0)
    np.testing.assert_allclose(crisis.mean_days, match.hold_exits, atol=1e-12, rtol=0)
    np.testing.assert_allclose(crisis.drawdown, match.dd, atol=1e-12, rtol=0)
    crisis.to_csv(D / "stress_months.csv", index=False)
    intervals = pd.DataFrame([paired(panels["ETF"], panels["PCA"])])
    intervals.to_csv(D / "ranking_interval.csv", index=False)
    table = pd.read_csv(D / "summary.csv")
    result = []
    for u in panels:
        both = table.query("model==@u and grid and window==60 and entry==1.25").set_index("bps")
        base = both.loc[10]
        double = both.loc[20]
        rec = annual[(annual.model == u) & (annual.period != "2024")]
        result.append(
            dict(
                model=u,
                complete_years=len(rec),
                positive_years=(rec.net > 0).sum(),
                monthly_cost_equivalent=base.annual_charge / 12,
                hedge_fraction=base.hedge_turn / base.turnover,
                change_cagr_pp=100 * (double.cagr - base.cagr),
                change_sharpe=double.sharpe - base.sharpe,
                net_dd_months_above_limit=(pd.read_csv(D / f"{u}_monthly.csv").dd < -0.02).sum(),
            )
        )
    pd.DataFrame(result).to_csv(D / "comparison.csv", index=False)
    print(intervals.round(5).to_string(index=False))
    print(
        crisis[
            [
                "period",
                "model",
                "net",
                "net_stock",
                "net_hedge",
                "fees",
                "slippage",
                "drawdown",
                "turnover",
                "mean_days",
            ]
        ]
        .round(5)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
