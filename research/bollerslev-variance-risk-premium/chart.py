"""Draw relative after-cost wealth with separate, explicit comparators."""

import os
from pathlib import Path

D = Path(__file__).resolve().parent
cache = D / 'local' / 'mpl'
cache.mkdir(parents=True, exist_ok=True)
os.environ['MPLCONFIGDIR'] = str(cache)
import matplotlib

matplotlib.use('Agg')
import matplotlib.dates as dates
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import pandas as pd

ink = '#162c42'
sub = '#42586d'
green = '#007368'
rust = '#b64a20'
net = pd.read_csv(D / 'daily_net.csv.gz', index_col=0, parse_dates=True)
fig = plt.figure(figsize=(13, 7.25), facecolor='white')
ax = fig.add_axes([0.084, 0.19, 0.786, 0.555])
fig.text(
    0.04,
    0.926,
    'RUN 05     /     SPY OR CASH                                    DEVELOPMENT ONLY      •      63-DAY FORECAST      /      21-DAY VARIANCE',
    color=sub,
    fontsize=10,
    weight='bold',
)
fig.text(
    0.04,
    0.846,
    'The spring 2020 rebound erased the premium’s lead',
    color=ink,
    fontsize=23,
    weight='bold',
)
fig.text(
    0.04,
    0.789,
    'Relative wealth after costs. Each line starts at zero when its own test begins.',
    color=sub,
    fontsize=13,
)
ax.set_axisbelow(True)
ax.yaxis.grid(color='#dfe7eb', linewidth=0.7)
ax.axhline(0, color='#8899a5', linewidth=1.1)
for spine in ax.spines.values():
    spine.set_visible(False)
ax.set_xlim(pd.Timestamp('2008-01-01'), pd.Timestamp('2025-01-01'))
ax.set_ylim(-0.305, 0.53)
ax.set_yticks([i / 10 for i in range(-3, 6)])
ax.yaxis.set_major_formatter(mtick.PercentFormatter(1, 0))
ax.xaxis.set_major_locator(dates.YearLocator(2))
ax.xaxis.set_major_formatter(dates.DateFormatter('%Y'))
ax.tick_params(axis='both', length=0, pad=8, labelcolor=sub, labelsize=10)
ratios = []
for strategy, ref, color, label in [
    ('long_premium', 'long_buy_hold', green, 'Premium'),
    ('matched_curve', 'matched_premium', rust, 'With curve'),
]:
    col = lambda m: (net[m + '_63_21_10'].dropna() + 1).cumprod()
    y = col(strategy) / col(ref) - 1
    ratios.append(y)
    ax.plot(y.index, y, color=color, lw=2.1)
    ax.scatter(
        [y.index[0], y.index[-1]],
        [0, y.iloc[-1]],
        color=color,
        s=28,
        zorder=4,
        edgecolor='white',
        linewidth=0.7,
    )
    ax.annotate(
        f'{label}\n{y.iloc[-1]:+.2%}',
        xy=(y.index[-1], y.iloc[-1]),
        xytext=(10, 0),
        textcoords='offset points',
        va='center',
        fontsize=11,
        color=color,
        weight='bold',
        annotation_clip=False,
    )


def note(ser, x, tx, ty, words):
    ax.annotate(
        words,
        xy=(pd.Timestamp(x), ser.loc[x]),
        xytext=(pd.Timestamp(tx), ty),
        ha='left',
        va='center',
        fontsize=10.5,
        color=ink,
        linespacing=1.38,
        arrowprops=dict(arrowstyle='-', color='#697e90', lw=1, shrinkA=5, shrinkB=4),
    )


note(
    ratios[0],
    '2008-12-31',
    '2009-12-15',
    0.355,
    'Cash protected the rule during\nthe late 2008 selloff.',
)
note(ratios[0], '2020-04-06', '2016-04-01', 0.366, 'The premium rule sat out\nthe April–May rebound.')
note(
    ratios[1],
    '2020-03-20',
    '2014-11-03',
    -0.212,
    'Adding the curve kept the matched\nrule in SPY during the March crash.',
)
fig.text(0.04, 0.088, 'Premium', color=green, weight='bold', fontsize=11)
fig.text(0.114, 0.088, 'vs. buying and holding SPY since January 2008', color=ink, fontsize=10.5)
fig.text(0.496, 0.088, 'With curve', color=rust, weight='bold', fontsize=11)
fig.text(0.581, 0.088, 'vs. matched premium only since January 2018', color=ink, fontsize=10.5)
fig.text(
    0.04,
    0.034,
    'Wealth ratio minus one through December 13, 2024. Flat sections mean both accounts held the same asset. Costs are 10 bp per side.',
    fontsize=9.8,
    color=sub,
)
fig.savefig(D / 'timing.png', dpi=160)
plt.close(fig)
