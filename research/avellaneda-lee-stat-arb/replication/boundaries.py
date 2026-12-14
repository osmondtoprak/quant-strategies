"""Bare assertions for cases where market data may never land exactly on a cutoff."""

import numpy as np
from signals import B_LIMIT, THRESHOLD, ou
from account import transition, allocate, Case
from data import D, pd


def main():
    cases = []
    for band in [1.0, 1.25, 1.5]:
        values = [
            -band - 1.0e-12,
            -band,
            -0.50,
            -0.50 + 1.0e-12,
            0.75 - 1.0e-12,
            0.75,
            band,
            band + 1.0e-12,
            np.nan,
        ]
        for side in (-1, 0, 1):
            got = transition(np.full(len(values), side), np.array(values), band)
            for val, state in zip(values, got):
                if not np.isfinite(val):
                    expected = 0
                elif side > 0:
                    expected = int(val <= -0.5)
                elif side < 0:
                    expected = -int(val >= 0.75)
                else:
                    expected = int(val < -band) - int(val > band)
                assert state == expected
                cases.append(dict(band=band, side=side, signal=val, expected=expected, result=state))
    pd.DataFrame(cases).to_csv(D / "threshold_checks.csv", index=False)
    assert abs(-252 * np.log(B_LIMIT) - 8.4) < 1.0e-12 and abs(THRESHOLD - 8.4) < 1.0e-12
    assert np.isnan(ou(np.zeros((60, 2)))[0]).all()
    # Covering and buying new stock can be offset exactly by an opposite hedge in the basket.
    mask = np.ones(65, bool)
    zeros = np.zeros(65)
    goal = zeros.copy()
    goal[0] = 1.0
    a, b, st, ht, internal, _, cost, gross = allocate(
        zeros,
        zeros,
        goal,
        zeros,
        mask,
        Case("Basket", style="reset"),
        zeros,
        np.zeros(65, int),
        -np.eye(65),
    )
    assert internal > 0 and gross == st == ht == cost == 0 and (a == -b).all()
    # The same stock with a distinct short SPY hedge has two fee-bearing sides.
    a, b, st, ht, _, _, cost, gross = allocate(
        zeros, np.zeros(1), goal, zeros, mask, Case("PCA"), np.ones(65), np.zeros(65, int), None
    )
    assert abs(st - ht) < 1.0e-14 and abs(gross - 2.0 / 65) < 1.0e-12
    assert abs(cost - (2.0 / 65000) / (1.0 + 2.0 / 65000)) < 1.0e-14
    # No hedge and no transaction can be created by an all-flat book.
    assert (
        allocate(zeros, np.zeros(1), zeros, zeros, mask, Case("PCA"), zeros, np.zeros(65, int), None)[6]
        == 0
    )
    print("Signal boundaries, rejected fits, entry costs, netting and flat-book checks passed.")


if __name__ == "__main__":
    main()
