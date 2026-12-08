#!/usr/bin/env python3
"""BTC Tomorrow: Sharpest Price Call Wins $2.

A small pure-stdlib Python forecaster. It reads an embedded snapshot of the
BTC/USD tape as of Monday 2026-12-08 ~01:00 UTC, checks that the tape still
shows a waterfall followed by a stalling relief bounce (three straight
waterfall closes, then two relief closes that never reclaimed $50,000), and
derives one price call for tomorrow's close plus the thesis and the
invalidation level from those levels -- nothing is fetched, nothing is
random, the same run always writes the same text.

The call: BTC $44,000 by tomorrow's close. The mechanism: the marginal flow
is still negative. Monday's +10% bounce was relief, not reversal: the
quantum scare was clarified on 5 Dec (OpenAI + Anthropic: the weaknesses
pose no immediate threat), but spot BTC ETFs still bled $1.8B last week
($1.25B on 3-4 Dec alone, after a record ~$6.2B November), and tomorrow the
Fed is expected to hike 25bp to 4.00-4.25% with a fresh dot plot and a Warsh
press conference -- a hike into a weakening labour market (November payrolls
-6,000) with core CPI expected at 2.9% on Thursday. The bounce already
stalled under $50,000 and faded to $46,900 by Monday night, so one more leg
down takes BTC to $44,000, just above the $43,000 weekend base (the 5 Dec
close). Wrong if BTC closes an hour above $50,000: a reclaim means dip
buyers absorbed the selling and the bounce became a reversal.

Output: the entry text, written to $MAKEFUN_OUTPUT_DIR/entry.txt
(default /output), mode 0644.

Usage:
    python3 main.py            # write entry.txt
    python3 main.py --check    # validate the entry and print its length
"""

import os
import sys

# Kraken XBTUSD daily closes (completed candles only, USD).
CLOSES = [
    ("2026-12-02", 58865.8),
    ("2026-12-03", 52760.7),
    ("2026-12-04", 45432.7),
    ("2026-12-05", 43027.7),
    ("2026-12-06", 46385.8),
    ("2026-12-07", 47400.0),
]

# Snapshot of the still-open 8 Dec candle, ~01:00 UTC (Kraken XBTUSD
# $46,900.3, cross-checked against CoinGecko $46,917).
SNAPSHOT_PRICE = 46900.0
SNAPSHOT_TIME = "2026-12-08T01:00Z"
BOUNCE_HIGH = 48736.6   # intraday high of the 7 Dec relief candle
WEEKEND_LOW = 40702.6   # intraday low of the 5 Dec waterfall candle
WEEKEND_BASE = 43000.0  # the 5 Dec close, rounded to the nearest $1,000

# Flow facts behind the thesis (public reports, 7-8 Dec 2026).
ETF_OUTFLOW_LAST_WEEK_BN = 1.8    # net spot BTC ETF outflows last week
ETF_OUTFLOW_DEC3_4_BN = 1.25      # net outflows on 3-4 Dec alone
ETF_OUTFLOW_NOVEMBER_BN = 6.2     # record monthly withdrawals in November
FED_HIKE_BPS = 25                 # expected hike, decision Wed 9 Dec
FED_TARGET = "4.00-4.25%"
PAYROLLS_NOV = -6000              # US nonfarm payrolls, November
CPI_CORE_EXPECTED = 2.9           # November core CPI, expected, due 10 Dec

# Derivation rules. The target is one more ~6% leg from the snapshot,
# landing just above the $43,000 weekend base. The invalidation is the
# $50,000 psychological level, the first round number above the bounce
# high -- a reclaim of it means the bounce became a reversal.
TARGET_FACTOR = 0.94
TARGET_STEP = 1000.0
INVALIDATION_STEP = 5000.0

MAX_CHARS = 400


def round_to_step(value, step):
    """Round value to the nearest multiple of step."""
    return round(value / step) * step


def round_up_to_step(value, step):
    """Round value up to the next multiple of step."""
    return int(-(-value // step)) * step


def fmt(price):
    """Format a price with thousands separators and no decimals."""
    return f"{price:,.0f}"

def check_tape():
    """Raise unless the embedded tape still shows waterfall + stalling bounce.

    The waterfall closes (3-5 Dec) must fall strictly day after day with a
    cumulative drop of at least 20%, the relief closes (6-7 Dec) must rise
    strictly with a cumulative bounce of at least 5% off the waterfall low,
    the bounce high must sit below $50,000 (the bounce stalled), and the
    snapshot must sit below the last pre-waterfall close -- the four facts
    the thesis is built on.
    """
    closes = [price for _, price in CLOSES]
    waterfall = closes[1:4]  # 3, 4, 5 Dec
    if not all(a > b for a, b in zip(waterfall, waterfall[1:])):
        raise ValueError("waterfall closes are not strictly falling")
    drop = waterfall[-1] / closes[0] - 1
    if drop > -0.20:
        raise ValueError(f"waterfall drop too shallow: {drop:.1%}")
    bounce = closes[4:6]  # 6, 7 Dec
    if not (bounce[0] > waterfall[-1] and bounce[1] > bounce[0]):
        raise ValueError("relief closes are not strictly rising")
    gain = bounce[1] / waterfall[-1] - 1
    if gain < 0.05:
        raise ValueError(f"relief bounce too small: {gain:.1%}")
    if BOUNCE_HIGH >= 50000.0:
        raise ValueError("bounce already reclaimed $50,000")
    if SNAPSHOT_PRICE >= closes[0]:
        raise ValueError("snapshot is not below the pre-waterfall close")


def build_entry():
    """Derive the call from the embedded tape and return the entry text."""
    check_tape()
    target = round_to_step(SNAPSHOT_PRICE * TARGET_FACTOR, TARGET_STEP)
    invalidation = round_up_to_step(BOUNCE_HIGH, INVALIDATION_STEP)
    if target >= SNAPSHOT_PRICE:
        raise ValueError("target is not below the snapshot")
    if invalidation <= BOUNCE_HIGH:
        raise ValueError("invalidation is not above the bounce high")
    if target <= WEEKEND_BASE:
        raise ValueError("target is not above the weekend base")
    first = (
        f"BTC ${fmt(target)} by tomorrow's close: Monday's +10% bounce was "
        f"relief, not reversal \u2014 the quantum scare was clarified, but ETF "
        f"outflows (${ETF_OUTFLOW_LAST_WEEK_BN}B last week) keep the marginal "
        f"flow negative, and the bounce already stalled under "
        f"${fmt(invalidation)} ahead of tomorrow's Fed hike, where the dot "
        f"plot is the live risk."
    )
    second = (
        f"Wrong if BTC closes an hour above ${fmt(invalidation)}: a reclaim "
        f"means dip buyers absorbed the selling."
    )
    return first + " " + second


def validate(text):
    """Check the entry against the competition's gate, item by item."""
    if not text or not text.strip():
        raise ValueError("entry is empty")
    if len(text) > MAX_CHARS:
        raise ValueError(f"entry is {len(text)} chars, over the 400 cap")
    if text.strip() != text:
        raise ValueError("entry has leading or trailing whitespace")
    if text.count("\n") > 0:
        raise ValueError("entry must be a single line")
    for needed in ("BTC", "tomorrow", "Fed", "$44,000", "$50,000",
                   "Wrong if", "ETF"):
        if needed not in text:
            raise ValueError(f"entry is missing {needed!r}")
    sentences = [s for s in text.split(". ") if s.strip()]
    if len(sentences) != 2:
        raise ValueError(f"entry has {len(sentences)} sentences, want 2")
    return len(text)


def main(argv):
    check = "--check" in argv
    text = build_entry()
    nchars = validate(text)
    if check:
        print(f"CHECK OK: {nchars} characters")
        print(text)
        return 0
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "entry.txt")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text + "\n")
    os.chmod(path, 0o644)
    print(f"wrote {path} ({nchars} characters)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
