# Worked example: Casa Limón

A made-up house in a made-up town. No real listing, guest or price is behind it. Run the commands from the top of the repository.

```bash
S=skills/airbnb-listing-optimizer/scripts; E=examples/casa-limon
python3 $S/check_listing.py $E/before.json     # 15 to fix, 11 to check
python3 $S/check_listing.py $E/after.json      # 0 and 0
python3 $S/price_plan.py quote $E/pricing.json 2027-06-19 2027-06-26 --guests 8 --today 2027-03-01
python3 $S/price_plan.py comps $E/comps.csv --mine 2206 --nights 7
python3 $S/price_plan.py gaps $E/pricing.json 2027-06-01 2027-09-30
python3 $S/score.py report $E/card-january.json --out /tmp/casa-limon   # 21/100
python3 $S/score.py report $E/card-march.json --out /tmp/casa-limon     # 80/100, with the progress line
```

## Score

**January: 21, "Losing bookings".** Two problems come first: the text promises 10 places in a house for 8, and it links to an outside website. Many of the missing points cost under an hour each.

**March: 80, "Strong".** Same house, better photos, honest text, one gap filled.

## Title

| | |
|---|---|
| Before | ★ STUNNING Villa Paradise in Puerto Claro!! NEW |
| After | Hillside villa with heated pool, table for 8 |

## Summary

**Before**

> Nestled in the hills, our stunning villa is a hidden gem for up to 10 guests. Unforgettable views, amazing pool, sauna and fast wifi. Visit www.casalimon.example.com for the best price!

It promises 10 places in a home for 8, breaks the rule on outside links, and could describe any villa anywhere.

**After**

> A hillside house with a heated pool and a terrace looking down to the bay. Four bedrooms and three bathrooms, so two families can share easily. One long table outside seats all 8. There's a sauna for cooler months, and Wi-Fi measured at 85 Mbps in the living room. You'll need a car: the beach and shops are about 10 minutes' drive. The pool isn't fenced.

## Price

A June week for 8 comes to 2,206 before taxes: 39 per person per night. After Airbnb's fee the host receives 1,864, and about 1,516 is left after costs. Eight comparable homes ask 1,760 to 2,480,
with 2,090 in the middle, so this one sits 5.6% above. That's defensible with three bathrooms and good reviews, but not with the old photos.

There are three free nights from 10 to 13 July behind a five-night minimum. Nobody can book them until the minimum is lowered for those dates.

## Photos

The file called `kitchen.jpg` shows a bedroom. Only three photos were online: no kitchen, living room or bathroom. The new cover shows the terrace, the table and the bay together: four of the eight comparable
homes lead with a pool, so a pool alone wouldn't stand out.
