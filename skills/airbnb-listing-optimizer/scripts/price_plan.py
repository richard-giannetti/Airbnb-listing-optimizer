#!/usr/bin/env python3
"""Price maths for a listing. Standard library only.

  python3 price_plan.py fee --price 200 --old 3 --new 15.5       new price that keeps your payout
  python3 price_plan.py floor pricing.json --nights 3            lowest price that still pays
  python3 price_plan.py quote pricing.json 2027-07-02 2027-07-09 --guests 6 --today 2027-05-01
  python3 price_plan.py calendar pricing.json 2027-06-01 2027-09-30
  python3 price_plan.py gaps pricing.json 2027-06-01 2027-09-30  free stretches nobody can book
  python3 price_plan.py comps comps.csv --mine 1450 --nights 7   where your total sits

See templates/pricing.json and templates/comps.csv for the inputs.
"""
import argparse
import csv
import json
import statistics
import sys
from datetime import date, timedelta

import knowledge

DAY = timedelta(days=1)
FEE = knowledge.value("host_fee_pct")


def load(path):
    with open(path, encoding="utf-8") as f:
        c = json.load(f)
    if c.get("base_price", 0) <= 0:
        raise ValueError("base_price must be above 0")
    for s in c.get("seasons", []):
        if date.fromisoformat(s["ends"]) < date.fromisoformat(s["starts"]):
            raise ValueError(f"season {s['name']!r} ends before it starts")
    return c


def fee_share(c):
    """The fee as a share of the subtotal, with VAT on the fee where it can't be reclaimed."""
    return c.get("host_fee_pct", FEE) / 100 * (1 + c.get("vat_on_fee_pct", 0) / 100)


def same_payout(price, old_pct, new_pct):
    return price * (1 - old_pct / 100) / (1 - new_pct / 100)


def night(c, d):
    """(price, minimum stay, season name) for one night. The shortest matching season wins."""
    match = [s for s in c.get("seasons", []) if s["starts"] <= d.isoformat() <= s["ends"]]
    s = min(match, key=lambda s: date.fromisoformat(s["ends"]) - date.fromisoformat(s["starts"]), default={})
    price = s.get("price", c["base_price"])
    if d.weekday() in c.get("weekend_nights", [4, 5]):  # Monday is 0, so Friday and Saturday
        price = s.get("weekend_price") or s.get("price") or c.get("weekend_price") or c["base_price"]
    return price, s.get("min_nights", c.get("min_nights", 1)), s.get("name", "base")


def bookings(c):
    return sorted((date.fromisoformat(a), date.fromisoformat(b)) for a, b in c.get("booked", []))


def is_gap(c, start, end):
    """Is this stay inside a short hole between two bookings?"""
    before = [b for _, b in bookings(c) if b <= start]
    after = [a for a, _ in bookings(c) if a >= end]
    limit = c.get("gap", {}).get("max_nights", 0)
    return bool(limit and before and after and (min(after) - max(before)).days <= limit)


def discount(c, nights, ahead):
    """Airbnb applies one of these per booking, so take the largest and never add them up."""
    ok = []
    for d in c.get("discounts", []):
        if (nights >= d.get("min_nights", 0) and ahead >= d.get("min_days_ahead", 0)
                and ahead <= d.get("max_days_ahead", 10 ** 6)):
            ok.append((d["pct"], d["name"]))
    return max(ok, default=(0, None))


def quote(c, start, end, guests, today):
    nights = (end - start).days
    if nights < 1:
        raise ValueError("check-out must be after check-in")
    if not 1 <= guests <= c.get("max_guests", 10 ** 6):
        raise ValueError(f"guests must be between 1 and {c['max_guests']}")
    if any(start < b and end > a for a, b in bookings(c)):
        raise ValueError("those dates overlap a booking")
    days = [night(c, start + DAY * i) for i in range(nights)]
    stay, minimum = sum(d[0] for d in days), max(d[1] for d in days)
    gap = is_gap(c, start, end)
    if gap:
        minimum = min(minimum, c["gap"].get("min_nights", 1))
        stay *= 1 - c["gap"].get("discount_pct", 0) / 100  # set as a price on those nights
    extra = max(0, guests - c.get("included_guests", guests)) * c.get("extra_guest_fee", 0) * nights
    pct, name = discount(c, nights, (start - today).days)
    off = (stay + extra) * pct / 100
    subtotal = stay + extra - off + c.get("cleaning_fee", 0)
    costs = c.get("costs", {})
    cost = costs.get("per_stay", 0) + nights * (costs.get("per_night", 0) + guests * costs.get("per_guest_night", 0))
    payout = subtotal * (1 - fee_share(c))
    return {"nights": nights, "minimum_stay": minimum, "bookable": nights >= minimum, "gap_stay": gap,
            "accommodation": round(stay, 2), "extra_guests": round(extra, 2), "discount": name, "discount_pct": pct,
            "discount_amount": round(off, 2), "cleaning_fee": c.get("cleaning_fee", 0), "guest_total_before_tax": round(subtotal, 2),
            "per_night_all_in": round(subtotal / nights, 2), "per_person_night": round(subtotal / nights / guests, 2),
            "platform_fee": round(subtotal - payout, 2), "payout": round(payout, 2), "costs": round(cost, 2), "left_after_costs": round(payout - cost, 2),
            "below_minimum_profit": payout - cost < c.get("min_profit_per_night", 0) * nights}


def floor(c, nights, guests=None):
    """Lowest nightly price that covers costs and the minimum profit, after the fee and the biggest discount."""
    if nights < 1:
        raise ValueError("nights must be at least 1")
    costs = c.get("costs", {})
    guests = guests or c.get("included_guests", 1)
    need = costs.get("per_stay", 0) + nights * (costs.get("per_night", 0) + guests * costs.get("per_guest_night", 0) + c.get("min_profit_per_night", 0))
    worst = max([d["pct"] for d in c.get("discounts", []) if nights >= d.get("min_nights", 0)], default=0)
    return max(0, (need / (1 - fee_share(c)) - c.get("cleaning_fee", 0)) / nights / (1 - worst / 100))


def calendar(c, start, end):
    """Merge equal days into ranges. Weekend prices are shown beside weekday ones."""
    rows, d = [], start
    while d <= end:
        _, minimum, season = night(c, d)
        if not rows or (rows[-1]["season"], rows[-1]["min_nights"]) != (season, minimum):
            rows.append({"from": d.isoformat(), "season": season, "min_nights": minimum, "weekday": None, "weekend": None})
        kind = "weekend" if d.weekday() in c.get("weekend_nights", [4, 5]) else "weekday"
        rows[-1][kind], rows[-1]["to"] = night(c, d)[0], d.isoformat()
        d += DAY
    return rows


def gaps(c, start, end):
    """Holes between two bookings that are shorter than the minimum stay."""
    out, book = [], bookings(c)
    for (_, a), (b, _) in zip(book, book[1:]):
        length = (b - a).days
        if length < 1 or a < start or b > end:
            continue
        need = max(night(c, a + DAY * i)[1] for i in range(length))
        if length < need:
            out.append({"from": a.isoformat(), "to": b.isoformat(), "nights": length, "minimum_now": need,
                        "covered_by_gap_rule": is_gap(c, a, b) and c["gap"].get("min_nights", 1) <= length})
    return out


def comps(path, mine, nights):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("total") or "").strip()]
    lengths = {int(r["nights"]) for r in rows}
    if lengths - {nights}:
        raise ValueError(f"every total must be for the same {nights}-night stay; the file has {sorted(lengths)}")
    used = [r for r in rows if int(r.get("similarity") or 0) >= 2]
    if len(used) < 3:
        raise ValueError("need at least 3 listings with similarity 2 or 3 (aim for 8-12)")
    totals = sorted(float(r["total"]) for r in used)
    q = statistics.quantiles(totals, n=4, method="inclusive")
    below = sum(t < mine for t in totals)
    return {"used": len(used), "left_out": len(rows) - len(used), "low": totals[0], "quarter": q[0], "median": q[1],
            "three_quarters": q[2], "high": totals[-1], "mine": mine, "cheaper_than_me": below,
            "vs_median_pct": round(100 * (mine / q[1] - 1), 1), "enough_data": len(used) >= 8}


def show(x):
    print(json.dumps(x, indent=2, ensure_ascii=False))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("fee")
    p.add_argument("--price", type=float, required=True)
    p.add_argument("--old", type=float, default=3)
    p.add_argument("--new", type=float, default=FEE)
    p = sub.add_parser("floor")
    p.add_argument("config")
    p.add_argument("--nights", type=int, required=True)
    p.add_argument("--guests", type=int)
    p = sub.add_parser("quote")
    p.add_argument("config")
    p.add_argument("check_in", type=date.fromisoformat)
    p.add_argument("check_out", type=date.fromisoformat)
    p.add_argument("--guests", type=int, required=True)
    p.add_argument("--today", type=date.fromisoformat, default=date.today())
    for name in ("calendar", "gaps"):
        p = sub.add_parser(name)
        p.add_argument("config")
        p.add_argument("start", type=date.fromisoformat)
        p.add_argument("end", type=date.fromisoformat)
    p = sub.add_parser("comps")
    p.add_argument("csv")
    p.add_argument("--mine", type=float, required=True)
    p.add_argument("--nights", type=int, required=True)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "fee":
            new = same_payout(a.price, a.old, a.new)
            show({"old_price": a.price, "new_price": round(new, 2), "raise_pct": round(100 * (new / a.price - 1), 1),
                  "payout_either_way": round(a.price * (1 - a.old / 100), 2), "payout_if_unchanged": round(a.price * (1 - a.new / 100), 2)})
        elif a.cmd == "floor":
            show({"nights": a.nights, "lowest_nightly_price": round(floor(load(a.config), a.nights, a.guests), 2)})
        elif a.cmd == "quote":
            show(quote(load(a.config), a.check_in, a.check_out, a.guests, a.today))
        elif a.cmd == "calendar":
            show(calendar(load(a.config), a.start, a.end))
        elif a.cmd == "gaps":
            show(gaps(load(a.config), a.start, a.end))
        else:
            show(comps(a.csv, a.mine, a.nights))
    except (ValueError, KeyError, OSError) as e:
        sys.exit(f"Problem with the input: {e}")


if __name__ == "__main__":
    main()
