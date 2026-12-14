"""Explain annualized net daily mean and actual fees/slippage by sleeve. No price access."""

from pathlib import Path
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent


def main():
    summary = pd.read_csv(D / "summary.csv").query("baseline").set_index("model")
    results = []
    for model, rec in summary.iterrows():
        d = pd.read_csv(D / f"{model}_daily.csv", index_col="date")
        hedges = pd.read_csv(D / f"{model}_hedge_trades.csv.gz")
        fills = hedges.groupby("date").cost_over_opening_nav.sum().reindex(d.index, fill_value=0)
        value = d.pretrade_nav / d.opening_nav
        stock = d.stock_turn * value * rec.bps / 10000
        hedge = d.hedge_turn * value * rec.bps / 10000
        for x, y in [
            (stock + hedge, d.fees + d.slippage),
            (hedge, fills),
            (d.stock_net + d.hedge_net, d.net),
            (252 * (stock + hedge).mean(), rec.annual_charge),
        ]:
            np.testing.assert_allclose(x, y, rtol=0, atol=2e-12)
        results.append(
            dict(
                model=model,
                stock_turn=rec.stock_turn,
                hedge_turn=rec.hedge_turn,
                turnover=rec.turnover,
                stock_cost_bp=stock.mean() * 252 * 1e4,
                hedge_cost_bp=hedge.mean() * 252 * 1e4,
                cost_bp=rec.annual_charge * 1e4,
                stock_net_bp=d.stock_net.mean() * 252 * 1e4,
                hedge_net_bp=d.hedge_net.mean() * 252 * 1e4,
                net_bp=d.net.mean() * 252 * 1e4,
            )
        )
    a = pd.DataFrame(results).set_index("model")
    a.loc["PCA minus ETF"] = a.loc["PCA"] - a.loc["ETF"]
    for x, y, z in [
        ("stock_net_bp", "hedge_net_bp", "net_bp"),
        ("stock_cost_bp", "hedge_cost_bp", "cost_bp"),
        ("stock_turn", "hedge_turn", "turnover"),
    ]:
        np.testing.assert_allclose(a[x] + a[y], a[z], rtol=0, atol=1e-8)
    a.to_csv(D / "costs.csv")
    print(a.round(3).to_string())


if __name__ == "__main__":
    main()
