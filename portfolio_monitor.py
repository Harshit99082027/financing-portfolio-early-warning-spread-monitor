"""Financing portfolio early-warning and spread monitoring.

Monthly simulated panel of financing facilities (subscription lines,
hybrids, GP financing, leveraged loans; Europe/US). Scores each facility
on leverage, coverage, utilisation, spread widening versus peer median
(peer comparison / pricing analysis) and NAV/commitment erosion, then
produces a watchlist for portfolio lifecycle monitoring. Stdlib only.
"""
import csv, statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def score(r, peer_median_spread):
    """Transparent rule-based early-warning score, 0 (clean) to 100."""
    s, flags = 0, []
    lev, icr = float(r["leverage_x"]), float(r["interest_coverage_x"])
    util, spread = float(r["utilisation_pct"]), float(r["spread_bps"])
    erosion = float(r["collateral_erosion_pct"])   # NAV or uncalled commitment decline, q/q
    if lev > 5.5: s += 25; flags.append(f"leverage {lev:.1f}x")
    elif lev > 4.5: s += 12; flags.append(f"leverage {lev:.1f}x")
    if icr < 2.0: s += 25; flags.append(f"coverage {icr:.1f}x")
    elif icr < 2.5: s += 12; flags.append(f"coverage {icr:.1f}x")
    if util > 90: s += 15; flags.append(f"utilisation {util:.0f}%")
    elif util > 80: s += 7; flags.append(f"utilisation {util:.0f}%")
    widening = spread - peer_median_spread
    if widening > 100: s += 20; flags.append(f"spread +{widening:.0f}bps vs peer median")
    elif widening > 50: s += 10; flags.append(f"spread +{widening:.0f}bps vs peer median")
    if erosion > 10: s += 15; flags.append(f"collateral erosion {erosion:.0f}%")
    elif erosion > 5: s += 7; flags.append(f"collateral erosion {erosion:.0f}%")
    return min(s, 100), "; ".join(flags)

def band(s): return "RED" if s >= 50 else "AMBER" if s >= 25 else "GREEN"

def main():
    rows = list(csv.DictReader(open(ROOT / "data" / "portfolio_panel.csv")))
    months = sorted({r["month"] for r in rows})
    latest, prior = months[-1], months[-4]        # latest vs 3 months earlier
    # Peer median spread by facility type, latest month
    peers = defaultdict(list)
    for r in rows:
        if r["month"] == latest: peers[r["facility_type"]].append(float(r["spread_bps"]))
    peer_med = {k: statistics.median(v) for k, v in peers.items()}

    scored = {}
    for r in rows:
        if r["month"] in (latest, prior):
            s, flags = score(r, peer_med[r["facility_type"]])
            scored.setdefault(r["facility_id"], {})[r["month"]] = (s, flags, r)

    out = []
    for fid, d in scored.items():
        s, flags, r = d[latest]; s0 = d[prior][0]
        out.append({"facility_id": fid, "facility_type": r["facility_type"], "region": r["region"],
                    "sector": r["sector"], "exposure_usd_m": r["exposure_usd_m"],
                    "spread_bps": r["spread_bps"],
                    "peer_median_spread_bps": round(peer_med[r["facility_type"]]),
                    "spread_vs_peer_bps": round(float(r["spread_bps"]) - peer_med[r["facility_type"]]),
                    "leverage_x": r["leverage_x"], "interest_coverage_x": r["interest_coverage_x"],
                    "utilisation_pct": r["utilisation_pct"],
                    "score_3m_ago": s0, "score_latest": s, "score_change": s - s0,
                    "band": band(s), "band_3m_ago": band(s0), "flags": flags})
    out.sort(key=lambda o: -o["score_latest"])
    (ROOT / "outputs").mkdir(exist_ok=True)
    with open(ROOT / "outputs" / "watchlist.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)

    total_exp = sum(float(o["exposure_usd_m"]) for o in out)
    bands = defaultdict(list)
    for o in out: bands[o["band"]].append(o)
    deteriorated = [o for o in out if o["score_change"] >= 15]
    wavg_spread = sum(float(o["spread_bps"]) * float(o["exposure_usd_m"]) for o in out) / total_exp
    lines = ["# Output summary (simulated data)", "",
             f"- Panel: {len(out)} facilities x {len(months)} months ({months[0]} to {months[-1]}); "
             f"latest-month exposure ${total_exp:,.0f}m; exposure-weighted spread {wavg_spread:.0f} bps.",
             "- Peer median spreads (latest month): " +
             ", ".join(f"{k} {v:.0f} bps" for k, v in sorted(peer_med.items())) + ".",
             f"- Watchlist bands: " + ", ".join(
                 f"{b} {len(bands.get(b, []))} facilities (${sum(float(o['exposure_usd_m']) for o in bands.get(b, [])):,.0f}m, "
                 f"{100*sum(float(o['exposure_usd_m']) for o in bands.get(b, []))/total_exp:.0f}% of exposure)"
                 for b in ["RED", "AMBER", "GREEN"]) + ".",
             f"- {len(deteriorated)} facilities deteriorated by 15+ score points in 3 months; "
             f"{sum(1 for o in out if o['band'] != o['band_3m_ago'])} changed band.",
             "", "## Top watchlist (highest early-warning score)", "",
             "| Facility | Type | Region | Exposure $m | Spread vs peer | Score (3m ago to now) | Band | Flags |",
             "|---|---|---|---:|---:|---|---|---|"]
    for o in out[:10]:
        lines.append(f"| {o['facility_id']} | {o['facility_type']} | {o['region']} | {float(o['exposure_usd_m']):,.0f} | "
                     f"{o['spread_vs_peer_bps']:+.0f} bps | {o['score_3m_ago']} to {o['score_latest']} | {o['band']} | {o['flags']} |")
    (ROOT / "outputs" / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

if __name__ == "__main__":
    main()
