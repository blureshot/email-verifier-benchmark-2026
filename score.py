"""Score every results/<vendor>_<YYYY-MM-DD>.csv against dataset.csv.

Writes results/metrics.json and rewrites the tables between the RESULTS markers in README.md.

Usage: python3 score.py            (score all files, update README.md)
       python3 score.py --no-readme (print metrics only)

A results file needs the columns id (or email) and status, where status is one of:
valid, invalid, catch_all, unknown, disposable. Use import_competitor_csv.py to convert
a vendor export into this format.
"""
import csv
import glob
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STATUSES = ("valid", "invalid", "catch_all", "unknown", "disposable")
VENDOR_ORDER = ["veribulk", "reoon", "millionverifier", "zerobounce"]
DISPLAY = {"veribulk": "VeriBulk", "reoon": "Reoon", "millionverifier": "MillionVerifier", "zerobounce": "ZeroBounce"}
START, END = "<!-- RESULTS:START -->", "<!-- RESULTS:END -->"


def load_dataset():
    with open(os.path.join(HERE, "dataset.csv"), newline="") as f:
        return list(csv.DictReader(f))


def latest_results():
    """Return {vendor: (date, path)} using the newest file per vendor."""
    found = {}
    for path in sorted(glob.glob(os.path.join(HERE, "results", "*.csv"))):
        m = re.match(r"([a-z0-9]+)_(\d{4}-\d{2}-\d{2})\.csv$", os.path.basename(path))
        if m and (m.group(1) not in found or m.group(2) > found[m.group(1)][0]):
            found[m.group(1)] = (m.group(2), path)
    return found


def pct(a, b):
    return {"count": a, "total": b, "pct": round(100 * a / b, 1) if b else None}


def score(dataset, path):
    by_id = {r["id"]: r for r in dataset}
    by_email = {r["email"].strip().lower(): r for r in dataset if r["scored"] == "yes"}
    answers = {}
    seconds = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            ref = by_id.get((row.get("id") or "").strip()) or by_email.get((row.get("email") or "").strip().lower())
            if not ref:
                continue
            status = (row.get("status") or "").strip().lower()
            answers[ref["id"]] = status if status in STATUSES else "unknown"
            if row.get("seconds"):
                seconds.append(float(row["seconds"]))
    hi = [r for r in dataset if r["scored"] == "yes"]
    st = {r["id"]: answers.get(r["id"], "missing") for r in hi}
    inv = [r for r in hi if r["truth"] == "invalid"]
    nonvalid = [r for r in hi if r["truth"] != "valid"]
    val = [r for r in hi if r["truth"] == "valid"]
    ca = [r for r in hi if r["truth"] == "catch_all"]
    disp = [r for r in hi if r["truth"] == "disposable"]
    m365_rand = [r for r in inv if r["group"] == "m365"]
    out = {
        "file": os.path.relpath(path, HERE),
        "rows_scored": len(hi),
        "rows_returned": pct(sum(st[r["id"]] != "missing" for r in hi), len(hi)),
        "false_valid_of_invalid": pct(sum(st[r["id"]] == "valid" for r in inv), len(inv)),
        "false_valid_of_all_non_valid": pct(sum(st[r["id"]] == "valid" for r in nonvalid), len(nonvalid)),
        "false_invalid_of_valid": pct(sum(st[r["id"]] in ("invalid", "disposable") for r in val), len(val)),
        "valid_confirmed_of_valid": pct(sum(st[r["id"]] == "valid" for r in val), len(val)),
        "valid_returned_catch_all": pct(sum(st[r["id"]] == "catch_all" for r in val), len(val)),
        "catch_all_control_detected": pct(sum(st[r["id"]] == "catch_all" for r in ca), len(ca)),
        "disposable_detected": pct(sum(st[r["id"]] == "disposable" for r in disp), len(disp)),
        "m365_random_not_valid": pct(sum(st[r["id"]] in ("invalid", "catch_all") for r in m365_rand), len(m365_rand)),
        "unknown_of_scored": pct(sum(st[r["id"]] == "unknown" for r in hi), len(hi)),
        "median_seconds_per_address": round(statistics.median(seconds), 2) if seconds else None,
    }
    groups = {}
    for r in hi:
        g = groups.setdefault(f"{r['group']} / {r['truth']}", {})
        g[st[r["id"]]] = g.get(st[r["id"]], 0) + 1
    out["by_group"] = dict(sorted(groups.items()))
    return out


METRIC_ROWS = [
    ("false_valid_of_invalid", "False valid on known-invalid rows (lower is better)"),
    ("false_valid_of_all_non_valid", "False valid on all non-valid rows (lower is better)"),
    ("false_invalid_of_valid", "False invalid on known-valid rows (lower is better)"),
    ("valid_confirmed_of_valid", "Known-valid rows confirmed as valid"),
    ("valid_returned_catch_all", "Known-valid rows returned as catch_all"),
    ("m365_random_not_valid", "Random mailboxes at Microsoft 365 tenants: invalid or catch_all"),
    ("catch_all_control_detected", "Accept-all control domains detected as catch_all"),
    ("disposable_detected", "Disposable inboxes detected"),
    ("unknown_of_scored", "Unknown answers"),
    ("rows_returned", "Rows returned by the tool"),
]


def fmt(m):
    return f"{m['count']}/{m['total']} ({m['pct']:.1f}%)" if m["total"] else "n/a"


def render(dataset, metrics, dates):
    vendors = [v for v in VENDOR_ORDER] + sorted(v for v in metrics if v not in VENDOR_ORDER)
    head = ["Metric"] + [f"{DISPLAY.get(v, v)} ({dates[v]})" if v in metrics else f"{DISPLAY.get(v, v)}" for v in vendors]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for key, label in METRIC_ROWS:
        cells = [fmt(metrics[v][key]) if v in metrics else "pending" for v in vendors]
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    lines += ["", "Results by group (scored rows only):", ""]
    ghead = ["Group / truth", "Rows"] + [DISPLAY.get(v, v) for v in vendors]
    lines += ["| " + " | ".join(ghead) + " |", "|" + "---|" * len(ghead)]
    hi = [r for r in dataset if r["scored"] == "yes"]
    for g in sorted({f"{r['group']} / {r['truth']}" for r in hi}):
        n = sum(f"{r['group']} / {r['truth']}" == g for r in hi)
        cells = []
        for v in vendors:
            if v not in metrics:
                cells.append("pending")
                continue
            dist = metrics[v]["by_group"].get(g, {})
            cells.append(", ".join(f"{c} {s}" for s, c in sorted(dist.items(), key=lambda x: -x[1])))
        lines.append(f"| {g} | {n} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main():
    dataset = load_dataset()
    files = latest_results()
    metrics = {v: score(dataset, p) for v, (_, p) in files.items()}
    dates = {v: d for v, (d, _) in files.items()}
    with open(os.path.join(HERE, "results", "metrics.json"), "w") as f:
        json.dump({v: dict(metrics[v], run_date=dates[v]) for v in metrics}, f, indent=1)
        f.write("\n")
    if "--no-readme" in sys.argv:
        print(json.dumps(metrics, indent=1))
        return
    readme = os.path.join(HERE, "README.md")
    text = open(readme).read()
    if START not in text or END not in text:
        sys.exit("README.md has no RESULTS markers")
    table = render(dataset, metrics, dates)
    text = text.split(START)[0] + START + "\n" + table + "\n" + END + text.split(END, 1)[1]
    open(readme, "w").write(text)
    print("Scored:", ", ".join(f"{DISPLAY.get(v, v)} {dates[v]}" for v in metrics), "| README.md and results/metrics.json updated")


if __name__ == "__main__":
    main()
