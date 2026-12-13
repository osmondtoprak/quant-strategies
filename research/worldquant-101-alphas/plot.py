"""Figures from the committed diagnostic and end-of-run tables. No price access."""
from pathlib import Path
import os,json
D=Path(__file__).resolve().parent
os.environ.setdefault('MPLCONFIGDIR',str(D/'local'/'mpl'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as date
from matplotlib.ticker import PercentFormatter, MultipleLocator
from matplotlib.patches import FancyBboxPatch
import pandas as pd
import numpy as np

INK='#11273D'
MUTED='#495E70'
TEAL='#007569'
RUST='#B64B2E'
WHITE='#FFFFFF'
BLUE='#215989'
PALE='#E7EDF2'
def build():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'text.color':INK,
            'axes.labelcolor':MUTED,'xtick.color':MUTED,'ytick.color':MUTED,'axes.edgecolor':PALE})
    q=json.loads((D/'frozen.json').read_text())
    fig=plt.figure(figsize=(12,7.4),dpi=150,facecolor=WHITE)
    fig.text(.044,.94,'WorldQuant 101    /    Locked results',fontsize=19,weight='bold')
    fig.text(.044,.898,'Cumulative return from the last development close. Each book pays 5 bp in fees and 5 bp in slippage per side.',fontsize=11,color=MUTED)
    ax=fig.add_axes([.099,.48,.75,.36])
    for u,name,color,offset in [('sp500','S&P 500',TEAL,0),('repo65','Repo 65',RUST,0)]:
        d=pd.read_csv(D/f'{u}_continuous_10.csv',index_col=0,parse_dates=True)
        idx=d.index.searchsorted(q['locked_from'])
        ret=(1+d.net.iloc[idx:]).cumprod()-1
        ret=pd.concat([pd.Series([0.],index=d.index[idx-1:idx]),ret])
        ax.plot(ret.index,ret,color=color,linewidth=1.8)
        ax.scatter(ret.index[-1],ret.iloc[-1],s=22,color=color,zorder=5,clip_on=False)
        ax.annotate(name+'\n'+f'{ret.iloc[-1]:.2%}',(ret.index[-1],ret.iloc[-1]),
                    xytext=(12,offset),textcoords='offset points',va='center',color=color,fontsize=11,weight='bold')
    ax.set_xlim(ret.index[0],ret.index[-1])
    ax.yaxis.set_major_locator(MultipleLocator(.15))
    ax.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
    ax.xaxis.set_major_locator(date.MonthLocator(bymonth=[1,4,7,10]))
    ax.xaxis.set_major_formatter(date.DateFormatter('%b %Y'))
    ax.tick_params(length=0,pad=7)
    ax.grid(which='major',axis='y',color=PALE,linewidth=.95)
    ax.set_axisbelow(True)
    for s in ax.spines.values():s.set_visible(False)
    fig.text(.044,.365,'Which formulas passed each development year?',fontsize=14,weight='bold')
    fig.text(.044,.327,'Annual mean of daily next-day rank IC. Teal marks a pass above 0.01 before rounding. The last column ends at the cutoff.',fontsize=10.2,color=MUTED)
    ax2=fig.add_axes([.18,.073,.77,.19])
    ax2.set_axis_off()
    annual=pd.concat([pd.read_csv(D/f'{u}_annual.csv') for u in q['weights']])
    surv=pd.read_csv(D/'survivors.csv').sort_values(['universe','weight'],ascending=False)
    years=sorted(annual.year.unique())
    ax2.set_xlim(0,len(years))
    ax2.set_ylim(0,len(surv))
    for j,yr in enumerate(years):
        ax2.text(j+.5,len(surv)+.29,str(yr),fontsize=9.5,color=MUTED,ha='center',va='center')
    for i,s in enumerate(surv.itertuples()):
        row=annual[(annual.id==s.id)&(annual.universe==s.universe)&(annual.source=='direct')].set_index('year')
        pos=len(surv)-1-i
        label=('S&P 500' if s.universe=='sp500' else 'Repo 65')+f'   #{s.id}'
        ax2.text(-.19,pos+.5,label,ha='right',va='center',fontsize=10,weight='bold')
        for j,yr in enumerate(years):
            hit=row.at[yr,'win']
            x=row.at[yr,'ic1']
            bg=TEAL if hit else '#FAE4D9' if x<0 else '#E9EFF3'
            fg=WHITE if hit else '#8D351E' if x<0 else INK
            ax2.add_patch(FancyBboxPatch((j+.03,pos+.055),.94,.89,boxstyle='round,pad=0,rounding_size=.055',lw=0,facecolor=bg))
            ax2.text(j+.5,pos+.5,f'{x:.4f}',ha='center',va='center',fontsize=9,color=fg)
    fig.text(.044,.027,'Static membership   /   Pre-lock coefficients   /   No VWAP inputs in either final portfolio',fontsize=9.3,color=MUTED)
    fig.savefig(D/'results.png',facecolor=WHITE,metadata={'Title':'WorldQuant locked portfolios and development IC'})
    plt.close(fig)
if __name__=='__main__':build()
