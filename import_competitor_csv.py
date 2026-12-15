"""Convert a vendor CSV export into results/<vendor>_<date>.csv and rescore everything.

Usage:
  python3 import_competitor_csv.py reoon           ~/Downloads/reoon_export.csv
  python3 import_competitor_csv.py millionverifier ~/Downloads/mv_export.csv  --date 2026-12-20
  python3 import_competitor_csv.py zerobounce      ~/Downloads/zb_export.csv

Upload dataset_upload.csv to the vendor, run a bulk check with default settings,
download the full export (all rows, all columns) and pass it here.
Columns are detected automatically. Override with --email-col and --status-col if needed.
Statuses are mapped to: valid, invalid, catch_all, unknown, disposable.
"""
import argparse
import csv
import datetime
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# Column names seen in each vendor's bulk export (matched case-insensitively).
VENDORS = {
    "reoon": {
        "email": ["email", "email address"],
        "status": ["status", "result"],
        "sub": [],
        "map": {
            "safe": "valid", "valid": "valid", "role_account": "valid",
            "invalid": "invalid", "disabled": "invalid", "inbox_full": "invalid", "spamtrap": "invalid",
            "catch_all": "catch_all", "catch-all": "catch_all", "catchall": "catch_all",
            "disposable": "disposable", "unknown": "unknown",
        },
    },
    "millionverifier": {
        "email": ["email", "email address"],
        "status": ["result", "mv_result", "status"],
        "sub": ["subresult", "mv_subresult"],
        "map": {
            "ok": "valid", "good": "valid", "valid": "valid",
            "invalid": "invalid", "bad": "invalid",
            "catch_all": "catch_all", "catch-all": "catch_all", "catchall": "catch_all",
            "disposable": "disposable", "unknown": "unknown", "error": "unknown",
        },
    },
    "zerobounce": {
        "email": ["email address", "email", "emailaddress"],
        "status": ["zb status", "zb_status", "status"],
        "sub": ["zb sub status", "zb_sub_status", "sub_status", "sub status"],
        "map": {
            "valid": "valid", "abuse": "valid",
            "invalid": "invalid", "spamtrap": "invalid",
            "catch-all": "catch_all", "catch_all": "catch_all",
            "unknown": "unknown",
            "do_not_mail": "invalid",
        },
        # ZeroBounce reports disposable and role addresses as do_not_mail with a sub status.
        "sub_map": {"disposable": "disposable", "role_based": "valid", "role_based_catch_all": "catch_all"},
    },
}


def pick(header, candidates, override):
    lower = {h.strip().lower(): h for h in header}
    if override:
        if override.strip().lower() not in lower:
            sys.exit(f"column {override!r} not found in {header}")
        return lower[override.strip().lower()]
    for c in candidates:
        if c in lower:
            return lower[c]
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("vendor", choices=sorted(VENDORS))
    ap.add_argument("export_csv")
    ap.add_argument("--date", default=datetime.date.today().isoformat(), help="run date, YYYY-MM-DD (default today)")
    ap.add_argument("--email-col")
    ap.add_argument("--status-col")
    ap.add_argument("--no-score", action="store_true", help="only write the results file")
    a = ap.parse_args()
    datetime.date.fromisoformat(a.date)
    spec = VENDORS[a.vendor]

    with open(os.path.join(HERE, "dataset.csv"), newline="") as f:
        dataset = {r["email"].strip().lower(): r for r in csv.DictReader(f) if r["scored"] == "yes"}

    with open(os.path.expanduser(a.export_csv), newline="", encoding="utf-8-sig") as f:
        sample = f.read(4096)
        f.seek(0)
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t") if sample else csv.excel
        reader = csv.DictReader(f, dialect=dialect)
        header = reader.fieldnames or []
        ecol = pick(header, spec["email"], a.email_col)
        scol = pick(header, spec["status"], a.status_col)
        subcol = pick(header, spec["sub"], None) if spec["sub"] else None
        if not ecol or not scol:
            sys.exit(f"cannot find email/status columns in {header}; pass --email-col and --status-col")
        out, unmapped, seen = [], {}, set()
        for row in reader:
            email = (row.get(ecol) or "").strip().lower()
            ref = dataset.get(email)
            if not ref or ref["id"] in seen:
                continue
            seen.add(ref["id"])
            raw = (row.get(scol) or "").strip().lower()
            sub = (row.get(subcol) or "").strip().lower() if subcol else ""
            status = spec.get("sub_map", {}).get(sub) if raw == "do_not_mail" else None
            status = status or spec["map"].get(raw)
            if status is None:
                unmapped[raw] = unmapped.get(raw, 0) + 1
                status = "unknown"
            out.append([ref["id"], ref["email"], status, raw + (f"/{sub}" if sub else ""), sub])

    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    dest = os.path.join(HERE, "results", f"{a.vendor}_{a.date}.csv")
    out.sort()
    with open(dest, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "email", "status", "raw_status", "reason"])
        w.writerows(out)
    print(f"{len(out)}/{len(dataset)} scored rows matched, written to {os.path.relpath(dest, HERE)}")
    if unmapped:
        print("statuses not in the mapping, counted as unknown:", unmapped)
    if len(out) < len(dataset):
        print(f"{len(dataset) - len(out)} rows were not in the export (often syntax errors dropped at upload); "
              "they are reported as missing, never as valid")
    if not a.no_score:
        subprocess.run([sys.executable, os.path.join(HERE, "score.py")], check=True)


if __name__ == "__main__":
    main()
