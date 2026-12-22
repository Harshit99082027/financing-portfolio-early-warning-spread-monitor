# Financing Portfolio Early-Warning and Spread Monitor

A front-to-back monitoring tool for a financing portfolio: it scores
every facility each month, benchmarks its spread against the peer
median for its product (pricing analysis / peer comparison), and
produces a RED/AMBER/GREEN watchlist with the flags behind each name.
Covers subscription lines, hybrids, GP financing and leveraged loans
in Europe and the US, the mix a funds financing / leveraged finance
portfolio team monitors day to day.

**Data: simulated.** `data/portfolio_panel.csv` is a fictional monthly
panel of 60 facilities over 24 months (Jan 2025 to Dec 2026) with
exposure, spread, leverage, interest coverage, utilisation and
collateral erosion (NAV or uncalled-commitment decline). No real
transaction, pricing or bank data is used.

## Method

Transparent rule-based early-warning score (0 clean to 100), so every
flag can be explained to a stakeholder:

- Leverage above 5.5x (+25) or 4.5x (+12); interest coverage below
  2.0x (+25) or 2.5x (+12): credit ratio deterioration.
- Utilisation above 90% (+15) or 80% (+7): liquidity pressure.
- Spread more than 100 bps (+20) or 50 bps (+10) wide of the
  facility-type peer median: market pricing signal.
- Collateral erosion above 10% (+15) or 5% (+7) quarter on quarter.

Bands: RED at 50+, AMBER at 25+, GREEN below. The monitor compares
the latest month with three months earlier to surface migration and
fast deteriorators, not just the current level.

## Findings (simulated portfolio)

- Latest-month exposure is $19,784m at a 322 bps exposure-weighted
  spread. Peer median spreads separate cleanly by product:
  subscription lines 197 bps, hybrids 298 bps, GP financing 350 bps,
  leveraged loans 462 bps, so spread-versus-peer is a usable
  relative-value and stress signal within each product.
- The watchlist is concentrated: 4 RED facilities hold $1,532m (8% of
  exposure) and 9 AMBER hold $2,243m (11%), while 47 GREEN facilities
  hold 81% of exposure. Monitoring effort can focus on 13 names.
- Momentum matters as much as level: 5 facilities deteriorated by
  15+ score points in three months and 9 changed band, including
  names whose spread widened over 100 bps versus peers before their
  ratios breached.

Full watchlist in `outputs/watchlist.csv`, summary in
`outputs/summary.md`. The CSV is dashboard-ready (Power BI / Excel)
for reporting automation.

## How to run

```bash
python3 portfolio_monitor.py
```

Python 3 standard library only. Reads `data/portfolio_panel.csv`,
writes `outputs/watchlist.csv` and `outputs/summary.md`, and prints
the summary.

## Limitations

- Simulated panel with rule-based thresholds, not a trained default
  model; weights are judgement-based and would need back-testing
  against realised downgrades, covenant breaches and losses.
- Spread is a single facility-level print; no secondary loan prices,
  CDS, rating migration or investor order-book data.
- Collateral erosion is one blended field; production monitoring
  would split NAV, uncalled commitments and borrowing-base headroom.
