# Pricing

The guest compares **totals**, the host lives on **payouts**, and the two are easy to mix up. Work in this order. Use `scripts/price_plan.py` for all sums, with a
copy of `templates/pricing.json`.

## 1. The fee

Under the single fee, 15.5% comes out of the host's payout. A host who moved from the old 3% and left prices alone lost about 13% of income.

```bash
python3 price_plan.py fee --price 200 --old 3 --new 15.5     # 229.59, a 14.8% rise
```

It's +14.8%, not +12.5%, because the fee is also charged on the increase. The guest pays about the same as before, because their own 14-16% fee is gone. Check which fee the
host really pays, and whether VAT is added to it (`vat_on_fee_pct`).

## 2. The floor

The lowest price worth accepting. Below it, an empty night is better.

- **Per stay:** cleaning, laundry, welcome items, check-in, your own hours
- **Per night:** energy, water, pool heating, wear
- **Per guest and night:** water, linen, supplies, any tax you pay yourself

```bash
python3 price_plan.py floor pricing.json --nights 2
python3 price_plan.py floor pricing.json --nights 7
```

Short stays need a much higher floor, since one cleaning is spread over fewer nights. That's the real argument about minimum stays. Leave out mortgage and insurance:
they're due either way. Use them to judge whether renting pays over a year, not for one night in February.

Lowest is not recommended. It's the line you don't cross.

## 3. Comparable homes

Collect 8-12 as in [competitors.md](competitors.md): same dates, same number of nights, **total before taxes**, same guests.

```bash
python3 price_plan.py comps comps.csv --mine 1450 --nights 7
```

| Your home | Sensible place to start |
|---|---|
| New, or few reviews | Between the lower quarter and the middle, until about 5-10 reviews |
| Good reviews, similar home | Around the middle |
| Clearly better: view, pool, bathrooms, 4.9+ | Middle to upper quarter |
| Weaker photos or rating | Fix those first. A lower price hides the problem |

These are asking prices, and expensive homes may be sitting empty. Look at which ones are **booked** on those dates. Do it for four sets: high season, low season, an ordinary weekend, an
event week.

## 4. Season calendar

Start from demand, not the weather: school holidays **where the guests live**, bank holidays and bridges, local festivals, events, and last year's bookings.

| Tier | Typical use | Against base |
|---|---|---|
| Peak | August, Easter, Christmas, big events | Highest, longer minimum stay |
| High | June, July, September | Above |
| Base | Spring, autumn | Base |
| Low | Winter weekdays | Lower, shorter minimum, monthly discount |

- Set weekends apart. Friday and Saturday for leisure areas; weekdays can be dearer for business cities.
- Where seasons overlap, the shorter one wins (Easter inside spring). The script does this.
- Open the calendar as far ahead as you can commit to, with peak dates priced high **before** opening them. The early booker of a peak week at the base price is the most expensive guest you'll have.

`calendar` prints the result for the host to read back.

## 5. Minimum stay

| Situation | Try |
|---|---|
| Peak | 5-7 nights, but watch for unsellable holes |
| Ordinary weeks | 2-3 nights |
| Low season | 1-2 nights if the floor allows it |
| Big house, costly cleaning | 3+ nearly always |
| Within 2 weeks and still empty | Lower it |

### Gap nights

Three free nights between two bookings with a four-night minimum can't be sold at all. Find them weekly:

```bash
python3 price_plan.py gaps pricing.json 2027-06-01 2027-09-30
```

Lower the minimum on those exact dates, and take a little off if the floor allows. Do the reverse too: avoid accepting a stay that leaves a one-night hole if
you can shift it by a day.

## 6. Discounts

**Airbnb applies one per booking**, so never add them up, and check that each one alone stays above the floor.

| Discount | Use when | Start near |
|---|---|---|
| New listing | First bookings | Airbnb's 20%, built in |
| Weekly | Turnovers are costly | 5-10% |
| Monthly | Low season, remote workers | 15-30%, checked against energy costs |
| Early bird | You want certainty, booked 2+ months ahead | 5-10%, never on peak dates |
| Last minute | Within 7-14 days, still empty | 10-15% |
| Non-refundable | Your guests plan firmly | About 10%; see [settings.md](settings.md) |

The percentages are starting points from experience, not rules. Never raise a price in order to show a discount on it: that's misleading, and illegal in many
places.

## 7. Fees

- **Cleaning fee:** near the real cost. It hits short stays hardest: 120 on two nights is 60 a night. If you want short stays, move part of it into the nightly price.
- **Extra guests:** from the number where costs really rise. If most groups fill the house, include everyone and price for it.
- **Pets:** a modest fee, or none if you want those guests.
- Every mandatory cost goes in the price fields. No cash on arrival.

## 8. Check three real stays

Run `quote` for a weekend in low season, a normal week and a full house in peak. For each, show the total, per person per night, payout, and what's left. Per person is a strong
argument for large homes, so use it when comparing.

```bash
python3 price_plan.py quote pricing.json 2027-07-03 2027-07-10 --guests 8 --today 2027-03-01
```

## 9. Weekly routine (15 minutes)

1. Next 14 days: still empty? Lower the minimum stay first, then the price in steps of 5-10%, down to the floor.
2. Next 15-60 days: compare with last year or with similar homes.
3. 60+ days: filling unusually fast? You're too cheap. Raise what's left.
4. Fix gaps. Add newly announced events.

**Reading it:** everything booked months ahead means too cheap. Views but no bookings means price or listing. No views in open season means price, settings or
demand. 100% occupancy isn't the goal; money left after costs is.

## Automatic pricing

Tools like PriceLabs, Beyond or Wheelhouse, or Airbnb's own, save time once there are several listings or strongly moving demand. Set the floor from step 2 as their minimum, set
a maximum too, and review weekly. A tool that earns more when you book more doesn't share your costs. For one or two homes, this routine usually does the job.

Never agree prices with other hosts. Looking at public prices is fine; coordinating them isn't.
