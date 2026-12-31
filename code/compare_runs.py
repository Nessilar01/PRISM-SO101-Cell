#!/usr/bin/env python3
"""
compare_runs.py -- compare two riff-real.py runs (e.g. baseline vs. "after enabling feature A/B/C/D")
side by side, using the files riff-real.py already writes to --log-dir:

  real_cycles_<stamp>.csv   per-cycle timings/result (+ the feature-D J6 monitoring columns this task added)
  real_raw_<stamp>.csv      every sample; used here only to pull J6's max temperature for the run

This does not touch or recompute anything in those files -- it only reads and summarizes them, so it is
safe to run against logs from a run that is still in progress.

Usage (bare timestamp, same --log-dir as riff-real.py used):
    python compare_runs.py 20261023_133735 20261023_144453

Usage (explicit paths, e.g. comparing across two different --log-dir folders):
    python compare_runs.py riff_logs/real_cycles_20261023_133735.csv riff_logs/real_cycles_20261023_144453.csv

Per the task's own verification rule: if the AFTER run's OK rate is lower than BASELINE's, or DRIFT/fault
counts are higher, STOP there and report it -- do not move on to the next feature step.
"""
import argparse
import csv
import os
import statistics
import sys
from collections import Counter


def resolve(path_or_stamp, log_dir):
    """A bare timestamp (no path separator, no .csv) resolves to real_cycles_<stamp>.csv in log_dir;
    anything else (an actual path) is used exactly as given."""
    if os.path.sep not in path_or_stamp and not path_or_stamp.endswith(".csv"):
        return os.path.join(log_dir, f"real_cycles_{path_or_stamp}.csv")
    return path_or_stamp


def raw_path_for(cycles_path):
    """real_cycles_<stamp>.csv and real_raw_<stamp>.csv are always written together by the same run,
    in the same folder, with the same <stamp> -- so the raw file name is a straight substitution."""
    d, name = os.path.split(cycles_path)
    return os.path.join(d, name.replace("real_cycles_", "real_raw_", 1))


def load_rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fnum(row, key):
    """float(row[key]), or None for a missing/blank cell (older logs will not have the new D columns)."""
    v = row.get(key, "")
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def stats_line(label, vals, unit=""):
    vals = [v for v in vals if v is not None]
    if not vals:
        return f"  {label:<28} n=0 (no data -- older log, or feature was off)"
    mean = statistics.fmean(vals)
    sd = statistics.pstdev(vals) if len(vals) > 1 else 0.0
    return (f"  {label:<28} n={len(vals):<4} mean={mean:7.2f}{unit}  std={sd:6.2f}{unit}  "
            f"max={max(vals):7.2f}{unit}")


def drift_count(rows):
    return sum(row.get("notes", "").count("DRIFT") for row in rows)


def summarize(label, cycles_arg, log_dir):
    cycles_path = resolve(cycles_arg, log_dir)
    rows = load_rows(cycles_path)
    print(f"\n== {label}  ({cycles_path}) ==")
    if not rows:
        print("  no rows found (bad path/stamp, or the run has not written a cycle yet)")
        return None

    n = len(rows)
    ok = sum(1 for r in rows if r["result"] == "OK")
    print(f"  cycles: {n}   OK: {ok}/{n} ({100.0 * ok / n:.0f}%)   DRIFT notes: {drift_count(rows)}")

    fails = [r["result"] for r in rows if r["result"] != "OK"]
    if fails:
        print(f"  failure codes: {dict(Counter(fails))}")

    print(stats_line("cycle seconds (total)", [fnum(r, "seconds") for r in rows]))
    for col, phase_name in (("feed_s", "FEED"), ("transport_s", "TRANSPORT"),
                            ("grip_s", "GRIP"), ("carry_s", "CARRY")):
        print(stats_line(f"{phase_name} phase seconds", [fnum(r, col) for r in rows]))

    # Feature-D monitoring columns added by this task; blank/missing on older logs (pre-dates the change).
    j6_cur = [fnum(r, "j6_carry_cur_max_ma") for r in rows]
    print(stats_line("J6 current during CARRY", j6_cur, " mA"))
    j6_pos_delta = [fnum(r, "j6_carry_pos_delta_deg") for r in rows]
    print(stats_line("J6 position delta in CARRY", j6_pos_delta, " deg"))

    raw_rows = load_rows(raw_path_for(cycles_path))
    if raw_rows:
        j6_temp = [v for v in (fnum(r, "J6_temp") for r in raw_rows) if v is not None]
        if j6_temp:
            print(f"  J6 temperature (whole run)      max {max(j6_temp):.1f} C   "
                  f"(from {raw_path_for(cycles_path)})")
    else:
        print(f"  (no matching raw CSV at {raw_path_for(cycles_path)} -- J6 temperature not available)")

    return {"ok_rate": ok / n, "drifts": drift_count(rows), "n": n}


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("baseline", help="stamp (YYYYMMDD_HHMMSS) or path to a real_cycles_*.csv -- the run BEFORE the change")
    ap.add_argument("after", help="stamp or path to a real_cycles_*.csv -- the run AFTER the change")
    ap.add_argument("--log-dir", default="riff_logs", help="directory a bare stamp is resolved against (default: riff_logs)")
    args = ap.parse_args(argv)

    before = summarize("BASELINE", args.baseline, args.log_dir)
    after = summarize("AFTER", args.after, args.log_dir)

    print()
    if before and after:
        if after["ok_rate"] < before["ok_rate"]:
            print(f"WARNING: OK rate dropped ({before['ok_rate']:.0%} -> {after['ok_rate']:.0%}). "
                  "Per the task's verification rule: stop here and report before trying the next step.")
        if after["drifts"] > before["drifts"]:
            print(f"WARNING: DRIFT notes increased ({before['drifts']} -> {after['drifts']}).")
        if after["ok_rate"] >= before["ok_rate"] and after["drifts"] <= before["drifts"]:
            print("OK rate and DRIFT count did not get worse -- compare the phase-time and J6 current/temp "
                  "numbers above to judge whether the change actually helped.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
