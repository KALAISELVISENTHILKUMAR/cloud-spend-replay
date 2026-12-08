"""Replay synthetic, dated cloud billing records into robust anomaly incidents."""
import argparse
from collections import defaultdict
from datetime import date, timedelta
from fractions import Fraction
import json
from pathlib import Path
from statistics import median
import sys


def num(v, minimum, maximum, field):
    if type(v) is not int or not minimum <= v <= maximum:
        raise ValueError(f"{field} must be an integer within {minimum}..{maximum}")
    return v


def replay(data):
    if not isinstance(data, dict) or set(data) != {"policy", "charges"}:
        raise ValueError("expected policy and charges")
    p, rows = data["policy"], data["charges"]
    if not isinstance(p, dict) or not isinstance(rows, list):
        raise ValueError("invalid policy or charges")
    window = num(p.get("baseline_days"), 3, 90, "baseline_days")
    minimum = num(p.get("min_increase_cents"), 1, 10**9, "min_increase_cents")
    multiplier = num(p.get("mad_multiplier"), 1, 50, "mad_multiplier")
    if p.get("currency") != "USD":
        raise ValueError("synthetic normalized charges must be USD cents")
    groups, ids = defaultdict(lambda: defaultdict(int)), set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("invalid charge")
        key = tuple(row.get(k) for k in ("account", "service"))
        charge_id, raw = row.get("id"), row.get("day")
        if (any(not isinstance(s, str) or not s.strip() for s in key + (charge_id,))
                or charge_id in ids):
            raise ValueError("blank identifiers or duplicate charge id")
        ids.add(charge_id)
        day = date.fromisoformat(raw)
        if raw != day.isoformat():
            raise ValueError("days must use YYYY-MM-DD")
        groups[key][day] += num(row.get("cents"), 0, 10**12, "cents")
    incidents, unevaluable = [], 0
    for (account, service), days in sorted(groups.items()):
        active = None
        for day in sorted(days):
            history = [days.get(day - timedelta(days=i)) for i in range(1, window + 1)]
            if None in history:
                unevaluable += 1
                active = None
                continue
            base = median([Fraction(x) for x in history])
            mad = median([abs(Fraction(x)-base) for x in history])
            spend, floor = days[day], max(minimum, multiplier * mad)
            delta = spend - base
            if delta <= floor:
                active = None
                continue
            excess = int(delta)
            if active is None or day.isoformat() != (
                    date.fromisoformat(active["last_day"]) + timedelta(days=1)).isoformat():
                active = {"account": account, "service": service, "first_day": day.isoformat(),
                          "last_day": day.isoformat(), "anomaly_days": 0, "peak_spend_cents": 0,
                          "excess_cents_floor": 0, "evidence": []}
                incidents.append(active)
            active["last_day"] = day.isoformat()
            active["anomaly_days"] += 1
            active["peak_spend_cents"] = max(active["peak_spend_cents"], spend)
            active["excess_cents_floor"] += excess
            active["evidence"].append({"day": day.isoformat(), "spend_cents": spend,
                                       "baseline_cents": str(base),
                                       "minimum_signal_cents": str(floor)})
    return {"incident_count": len(incidents), "unevaluable_service_days": unevaluable,
            "incidents": incidents}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("billing")
    args = parser.parse_args()
    try:
        result = replay(json.loads(Path(args.billing).read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError, OverflowError) as exc:
        print(f"Invalid billing evidence: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return int(bool(result["incidents"]))


if __name__ == "__main__":
    sys.exit(main())
