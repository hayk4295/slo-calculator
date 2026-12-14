"""Calculate a request-based SLO from timestamped count intervals."""
import argparse
import csv
import json
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

def calculate(source, target, start=None, end=None):
    if not target.is_finite() or not 0 < target < 100:
        raise ValueError("target must be greater than 0 and less than 100")
    if start and end and start >= end:
        raise ValueError("start must be earlier than end")
    total = good = intervals = 0
    seen = set()
    reader = csv.DictReader(source)
    if reader.fieldnames != ["timestamp", "good", "total"]:
        raise ValueError("expected timestamp,good,total CSV header")
    for line, row in enumerate(reader, 2):
        try:
            stamp = parse_time(row["timestamp"])
            successes, requests = int(row["good"]), int(row["total"])
            if None in row or not 0 <= successes <= requests or stamp in seen:
                raise ValueError
        except (TypeError, ValueError):
            raise ValueError(f"line {line}: invalid or duplicate interval") from None
        seen.add(stamp)
        if (start is not None and stamp < start) or (end is not None and stamp >= end):
            continue
        total += requests
        good += successes
        intervals += 1
    allowed_bad = (Fraction(100 - target) * total) // 100
    bad = total - good
    return {
        "target_pct": str(target), "intervals": intervals, "good": good,
        "total": total, "bad": bad, "budget_requests": allowed_bad,
        "remaining_requests": allowed_bad - bad,
        "actual_pct": round(100 * good / total, 6) if total else None,
        "burn_ratio": round(float(Fraction(bad * 100, total) / Fraction(100 - target)), 6) if total else None,
        "status": "no_data" if not total else "breach" if bad > allowed_bad else "met",
    }

def parse_time(value):
    result = datetime.fromisoformat(value)
    if result.tzinfo is None:
        raise ValueError("timestamp must include a timezone")
    return result.astimezone(timezone.utc)

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("csv_file", type=Path)
    cli.add_argument("--target", default="99.9")
    cli.add_argument("--start", type=parse_time)
    cli.add_argument("--end", type=parse_time)
    args = cli.parse_args()
    try:
        with args.csv_file.open(newline="", encoding="utf-8") as source:
            report = calculate(source, Decimal(args.target), args.start, args.end)
    except (OSError, ValueError, InvalidOperation) as exc:
        cli.error(str(exc))
    print(json.dumps(report, indent=2))
    return {"met": 0, "breach": 1, "no_data": 3}[report["status"]]

if __name__ == "__main__":
    raise SystemExit(main())
