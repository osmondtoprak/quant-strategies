"""Post-test diagnostic only. Revalue frozen targets at their raw, unshrunk loadings."""

from pathlib import Path
import pandas as pd
import numpy as np

D = Path(__file__).resolve().parent


def main():
    rows = []
    totals = []
    for u in ("repo65", "sp500"):
        t = pd.read_csv(D / f"{u}_targets.csv.gz")
        m = pd.read_csv(D / f"{u}_monthly.csv")
        d = pd.read_csv(D / f"{u}_daily.csv")
        # On the published weights, sum(stock dollars times raw stock beta) directly.
        direct = (t.raw * t.weight).groupby(t.formation).sum()
        m["raw_target"] = m.signal.map(direct)
        m["signed_dollars"] = m.long_gross - m.short_gross
        m["implied_raw"] = (m.target_net - 0.4 * m.signed_dollars) / 0.6
        m["universe"] = u
        err = (m.raw_target - m.implied_raw).abs()
        assert err.max() < 1e-12 and err.notna().all()
        m["interval_outside"] = m.realized_net.abs() - 1.96 * m.net_hc1_se > 0.1
        rows.append(
            m[
                [
                    "universe",
                    "month",
                    "signal",
                    "complete",
                    "target_net",
                    "signed_dollars",
                    "raw_target",
                    "implied_raw",
                    "realized_net",
                    "net_hc1_se",
                    "interval_outside",
                ]
            ]
        )
        a = m[m.complete]
        totals.append(
            dict(
                universe=u,
                complete=len(a),
                mean_long=a.long_gross.mean(),
                mean_short_abs=a.short_gross.mean(),
                mean_raw=a.raw_target.mean(),
                raw_outside=a.raw_target.abs().gt(0.1).sum(),
                mean_monthly_realized=a.realized_net.mean(),
                realized_below_negative_limit=a.realized_net.lt(-0.1).sum(),
                realized_above_positive_limit=a.realized_net.gt(0.1).sum(),
                pooled_daily_slope=d.active.cov(d.spy_excess) / d.spy_excess.var(),
                interval_outside=int(a.interval_outside.sum()),
                max_identity_error=err.max(),
                eligible_at_least_once=t.symbol.nunique(),
                held_at_least_once=t[t.weight != 0].symbol.nunique(),
                days_over_loss_limit=(d.net < -0.02).sum(),
                days_above_gross_one=(d.gross > 1 + 1e-10).sum(),
            )
        )
    pd.concat(rows, ignore_index=True).to_csv(D / "raw_exposures.csv", index=False)
    out = pd.DataFrame(totals)
    out.to_csv(D / "risk_summary.csv", index=False)
    print(out.round(6).to_string(index=False))


if __name__ == "__main__":
    main()
