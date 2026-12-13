"""Map each original line to the paper bookmarks or implementation convention."""
from pathlib import Path
import csv
D=Path(__file__).parent
original=D/'upstream.py'
assert original.read_bytes()==Path('strategies/aqr-tsmom/strategy.py').read_bytes()
rules=[
(1,5,'A, B, E, I–L','Partial','Original header omits the cash adjustment. Keep ETF substitution explicit.'),
(6,14,'Implementation','Replace','Local imports and shared dependencies give way to independent data, signal and ledger code.'),
(15,15,'A','Proxy','Repo uses 16 US-listed funds. Futures cross rates, foreign government bonds and contract rolls cannot be duplicated.'),
(17,17,'Implementation','Keep','Strategy identifier only.'),
(20,20,'J, K','Change','Parameterize the target and eliminate the arbitrary single-asset leverage clip.'),
(21,21,'C, D','Keep with new inputs','Use daily excess data through formation. Explicit weights decay by 60/61 and sum to one over observed history. Multiply population variance by 261. Minimum of 60 returns is a startup choice.'),
(22,22,'B, E, F, G, I, K','Correct','Compound daily excess between actual trading month ends, avoiding anniversary-date padding. Strict signs with zero flat.'),
(23,23,'J, K','Correct','Remove the 10x cap for the theoretical factor. Apply the desk limit to gross portfolio targets separately.'),
(24,24,'E, K','Keep','Sign multiplies inverse-risk size.'),
(25,26,'L','Keep','Average only across instruments with a complete signal and valid volatility.'),
(29,29,'Implementation','Replace','Runner for independent replay.'),
(30,30,'A, H','Change','Do not drop pre-2009 ETF history. Keep the paper sample period distinct from proxy history.'),
(31,31,'I','Keep','Use 12-month baseline with explicit attack grid.'),
(32,32,'J','Keep','40% is the risk of a single leg before aggregation.'),
(33,33,'J','Remove','The paper formula has no such instrument ceiling.'),
(34,36,'Implementation','Change','Freeze parameters in source and use the complete proxy universe.'),
(37,37,'A, H','Correct','Bound the end date and use frozen inputs rather than a live, open-ended call. Verify the input hashes.'),
(38,38,'B','Correct','Use adjusted total return less prior available Treasury accrual. A bill-yield approximation for ETF excess returns.'),
(39,39,'E, F, G','Correct','Only completed formation months. Entry one session later.'),
(40,40,'E, I–L','Change','Use the rebuilt direction and sizing functions. The matched and cash-funded cases share targets.'),
(41,41,'F, G, K plus desk','Correct','Resolve trades at post-cost NAV and allow holdings to drift. Include initial and terminal trades, absolute reversal and delayed fills.'),
(42,42,'Outside this test','Remove','Repo long-only comparison has pre-listing exposure and uses equal dollars. The article also studies a volatility-scaled long factor.'),
(43,45,'Implementation','Change','Publish full diagnostics with consistent annualization, daily drawdowns including initial capital and monthly mean t, distinct from paper regression alpha.'),
(47,54,'Outside this test','Remove','Latest-day position export would use data outside the permitted development window. Use completed historical formation targets only.'),
(57,58,'Implementation','Keep','Script entry point.')]
with (D/'line_audit.csv').open('w',newline='') as f:
    out=csv.writer(f,lineterminator=chr(10))
    out.writerow(['line','original','paper_bookmark_or_scope','action','basis'])
    for i,line in enumerate(original.read_text().splitlines(),1):
        if not line.strip(): out.writerow([i,'','Formatting','None','Blank line']);continue
        found=[x[2:] for x in rules if x[0]<=i<=x[1]]
        assert len(found)==1,(i,line)
        out.writerow([i,line,*found[0]])
