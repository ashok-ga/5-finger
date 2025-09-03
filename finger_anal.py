#!/usr/bin/env python3
"""
analyze_raw.py
Reads raw values (one per line) from logs/data.csv, rejects out-of-range values,
normalizes with the given CAL_MIN_ADC/CAL_MAX_ADC, applies inverse-sine linearization,
prints stats, and saves plots to ./plots/.

Requires: numpy, matplotlib
"""

import os
import math
import numpy as np
import matplotlib
matplotlib.use("Agg")  # headless
import matplotlib.pyplot as plt
from datetime import datetime

# ---- Calibration (your chosen "most suitable" values) ----
CAL_MIN_ADC = 2255
CAL_MAX_ADC = 3583

IN_PATH = "logs/data.csv"
PLOTS_DIR = "plots"
SUMMARY_PATH = "logs/analysis_summary.txt"

def safe_int(line):
    try:
        return int(line.strip())
    except:
        return math.nan

def main():
    if not os.path.exists(IN_PATH):
        print(f"[ERR] {IN_PATH} not found.")
        return

    with open(IN_PATH, "r") as f:
        raw_vals = [safe_int(ln) for ln in f]

    raw_vals = np.array([v for v in raw_vals if not math.isnan(v)], dtype=float)
    if raw_vals.size == 0:
        print("[ERR] No valid raw values.")
        return

    # Reject samples outside calibrated range (strict)
    in_range_mask = (raw_vals >= CAL_MIN_ADC) & (raw_vals <= CAL_MAX_ADC)
    raw_kept = raw_vals[in_range_mask]

    rejected = int(raw_vals.size - raw_kept.size)
    if raw_kept.size == 0:
        print("[ERR] All samples were out of range "
              f"(<{CAL_MIN_ADC} or >{CAL_MAX_ADC}).")
        return

    # Normalize to [0,1] using the calibration span
    span = CAL_MAX_ADC - CAL_MIN_ADC
    if span <= 0:
        print("[ERR] Invalid calibration span.")
        return

    x = (raw_kept - CAL_MIN_ADC) / float(span)   # in [0,1] since we rejected tails

    # Map to [-1,1] and apply arcsin
    s = 2.0 * x - 1.0                            # [-1,1]
    radians = np.arcsin(s)                       # [-pi/2, +pi/2]
    degrees = np.degrees(radians) + 90.0         # map to [0,180]

    # Basic stats
    def pct(a, p): return float(np.percentile(a, p))
    lines = []
    lines.append(f"Analyzed: {IN_PATH} at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"Total samples: {raw_vals.size}")
    lines.append(f"Rejected out-of-range: {rejected}")
    lines.append(f"Kept: {raw_kept.size}")
    lines.append(f"RAW kept min/max: {float(np.min(raw_kept)):.0f} / {float(np.max(raw_kept)):.0f}")
    lines.append(f"Degrees min/max: {float(np.min(degrees)):.2f} / {float(np.max(degrees)):.2f}")
    lines.append(f"Degrees mean: {float(np.mean(degrees)):.2f}, stdev: {float(np.std(degrees)):.2f}")
    lines.append(f"Degrees P5/P95: {pct(degrees,5):.2f} / {pct(degrees,95):.2f}")
    lines.append("")
    lines.append("Calibration used:")
    lines.append(f"  const int CAL_MIN_ADC = {CAL_MIN_ADC};")
    lines.append(f"  const int CAL_MAX_ADC = {CAL_MAX_ADC};")

    print("\n".join(lines))
    os.makedirs(os.path.dirname(SUMMARY_PATH), exist_ok=True)
    with open(SUMMARY_PATH, "w") as sf:
        sf.write("\n".join(lines) + "\n")
    print(f"\n[INFO] Summary saved -> {SUMMARY_PATH}")

    # Plots
    os.makedirs(PLOTS_DIR, exist_ok=True)

    # 1) Raw series (all) with out-of-range in red
    plt.figure()
    idx = np.arange(raw_vals.size)
    plt.plot(idx, raw_vals, linewidth=1)
    # highlight rejected
    rej_idx = idx[~in_range_mask]
    if rej_idx.size:
        plt.scatter(rej_idx, raw_vals[~in_range_mask], s=8)
    plt.title("RAW ADC (all samples)")
    plt.xlabel("Sample")
    plt.ylabel("RAW")
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "raw_all.png"), dpi=150)

    # 2) RAW kept vs degrees (scatter)
    plt.figure()
    plt.scatter(raw_kept, degrees, s=8)
    plt.title("Degrees vs RAW (kept only)")
    plt.xlabel("RAW (kept)")
    plt.ylabel("Degrees (asin-linearized)")
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "deg_vs_raw.png"), dpi=150)

    # 3) Degrees vs sample
    plt.figure()
    plt.plot(degrees, linewidth=1)
    plt.title("Degrees (asin-linearized) vs Sample (kept only)")
    plt.xlabel("Sample (kept)")
    plt.ylabel("Degrees")
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "degrees_series.png"), dpi=150)

    # 4) Histogram of degrees
    plt.figure()
    bins = min(128, max(16, int(np.sqrt(degrees.size))))
    plt.hist(degrees, bins=bins)
    plt.title("Degrees Histogram")
    plt.xlabel("Degrees")
    plt.ylabel("Count")
    plt.tight_layout()
    plt.savefig(os.path.join(PLOTS_DIR, "degrees_hist.png"), dpi=150)

    print("[INFO] Plots saved in ./plots/: raw_all.png, deg_vs_raw.png, degrees_series.png, degrees_hist.png")

if __name__ == "__main__":
    main()
