"""Turn Part B timing records into the results table. Reports only what's in the files.

Usage:  python scripts/summarize_part_b.py            (reads volunteer/timing_*.csv)
        python scripts/summarize_part_b.py FILE.csv ...

Columns come from volunteer/timing_template.csv (the kit's page 7). An attempt counts as a
timeout when seconds is 600 or more, or the notes say "stopped" (the kit's 10-minute rule).
"""
import csv
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
METHODS = {"official": "Official pages", "dropday": "OneTrip"}


def read_rows(paths):
    rows = []
    for path in paths:
        with open(path, newline="", encoding="utf-8") as f:
            rows += [r for r in csv.DictReader(f) if (r.get("participant_code") or "").strip()]
    return rows


def summarize(rows):
    """One dict per method that has at least one attempt."""
    out = []
    for key, name in METHODS.items():
        group = [r for r in rows if r["method"].strip().lower() == key]
        if not group:
            continue
        secs = [float(r["seconds"]) for r in group]
        out.append({
            "method": name,
            "people": len({r["participant_code"].strip() for r in group}),
            "places": sum(int(r["places_right_of_3"]) for r in group),
            "places_max": 3 * len(group),
            "time_ok": sum(r["shared_time_right"].strip().lower() == "yes" for r in group),
            "attempts": len(group),
            "median": statistics.median(secs),
            "timeouts": sum(s >= 600 or "stopped" in (r.get("notes") or "").lower() for s, r in zip(secs, group)),
        })
    return out


def table(summary):
    lines = ["| Method | People (n) | Correct destinations | Valid visit time | Median time | Timeouts (10 min) |",
             "|---|---|---|---|---|---|"]
    for s in summary:
        m, sec = divmod(round(s["median"]), 60)
        lines.append(f"| {s['method']} | {s['people']} | {s['places']} of {s['places_max']} | "
                     f"{s['time_ok']} of {s['attempts']} | {m}:{sec:02d} | {s['timeouts']} of {s['attempts']} |")
    return "\n".join(lines)


def main(args):
    paths = [Path(a) for a in args] or sorted((ROOT / "volunteer").glob("timing_2*.csv"))
    rows = read_rows(paths)
    if not rows:
        print("No Part B results yet. Nothing to report.")
        return
    print(f"From {len(rows)} attempts in: " + ", ".join(p.name for p in paths))
    print(table(summarize(rows)))


if __name__ == "__main__":
    main(sys.argv[1:])
