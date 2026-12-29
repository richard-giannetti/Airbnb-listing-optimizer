# Photos

Photos are the first thing guests judge and the biggest thing a host can change in a day. **The aim is a guest who can walk through
the home in their head**, not a gallery of pretty corners.

## 1. Measure, then look

Run `scripts/photo_audit.py`. It finds small, dark, soft, washed-out and duplicate files, and builds numbered contact sheets. Then view:

1. Every contact sheet
2. At full size: every possible cover, everything flagged, and one photo per room

The flags are hints. A dusk photo is meant to be dark, and a white room is meant to be bright.

**File names lie.** In the gallery this guide grew out of, the file called "kitchen" was a bedroom, "living" was the pool and "hero" was a hallway. Label by
what you see.

## 2. Make an inventory

| # | What it shows | Room | Question it answers | Quality 1-5 | Use |
|---|---|---|---|---|---|
| 7 | Pool, dining table and sea from the terrace | Terrace | What's the view like? | 5 | Cover candidate |
| 12 | Tray with oranges | none | None | 4 | Cut, or last |

Every photo has to answer a guest's question. Trays, cushions, bottles and books usually answer none. Three styled close-ups are plenty.

Then look for what's **missing**. For each room in the fact sheet: is it shown, with the bed and a wide view? Check especially:

- Every bedroom, including the small one. If it's missing, guests assume the worst
- Every bathroom, with the shower or bath visible
- The kitchen, wide enough to see hob, oven and fridge
- The table, seating the full guest count
- The entrance, the parking, and the stairs if there are any
- The outside of the building, and what's next door
- The real view, from the place you claim it's from
- Every amenity you charge for or lead with: pool, hot tub, desk, cot

## 3. Choose the cover

The cover competes at thumbnail size against a grid of similar homes. Score each candidate 0-2 on:

1. **Reads at thumbnail size:** clear at 200 px wide on a phone
2. **Shows what's different here**, not what every home nearby has
3. **Shows a place to be:** foreground (a seat, pool, table) and background (view, garden)
4. **Light:** daylight or a clean dusk, straight horizon
5. **Survives cropping:** nothing vital near an edge
6. **True:** the guest will stand in that spot and see that

Run `--cover N` on the best two or three and look at the crops. They're approximate, since Airbnb's crop varies by screen, so leave space on all sides.

Compare with the covers of 8-10 rivals ([competitors.md](competitors.md)). If they all show a pool from the same angle, yours needs something else in it: the
view beyond, the long table, the building at dusk.

Avoid as cover: a bathroom, a close-up, a view with no home in it, a collage, text or a logo, a portrait photo, or last winter's snow in July.

## 4. The first five

They fill the top of the listing, so together they should answer "is this for us?" without a click:

1. **Cover:** the difference
2. **Main living space**, wide, ideally with the outside visible
3. **Best bedroom**, wide, bed made
4. **Second reason to book:** terrace, table for everyone, hot tub, kitchen
5. **What the main guest doubts most:** second bedroom for groups, bathroom for couples, desk for workers

Five different places. Not three pools.

## 5. The rest of the order

Walk through as a guest would: outside and entrance → living, dining, kitchen → each bedroom followed by its bathroom → outdoor areas → extras → building,
parking, neighbourhood. Best photo of each room first. Two or three per main room, one or two per small one. Cut near-duplicates.

There's no magic number. Stop when every question is answered. For most homes that takes 20-40.

Airbnb sorts photos into rooms itself and gets some wrong, so check each room in the photo tour.

## 6. Captions

Use captions for what a photo can't show. Facts, not mood.

| Weak | Better |
|---|---|
| Beautiful bedroom | Bedroom 2: king bed, blackout blinds, own shower room |
| Relax by the pool | Pool, 8 × 4 m, 1.4 m deep, heated April to October |
| Amazing views | View from the living room; the main road is 300 m below |

Start with the same room name as in the bed set-up. For a photo of the area, say how far away it is and that it isn't the home.

## 7. Shot list for a reshoot

Give the host a list, not "take better photos":

| Priority | Shot | How | When |
|---|---|---|---|
| 1 | Terrace and view, table set for 8 | From the corner, camera at chest height, phone level | An hour before sunset |

**With a phone:** clean the lens. Landscape. 1× lens, or 0.5× only where a room can't be shown otherwise, since it stretches rooms and disappoints on arrival. Camera at
100-120 cm, vertical lines vertical. Stand in a corner or doorway so two or three walls show. Daylight, curtains open. Lamps either all off or all on, not half.
Take each room from two corners.

**Prepare:** beds made and ironed-looking, toilet lids down, bins, cables, detergent, fridge magnets and personal photos away, towels straight, garden
furniture out, cover off the pool, cars moved. Set the table for the full guest count once.

**A professional** is worth it when the home is good and the photos aren't. Compare the quote with the payout from one or two extra bookings. Give them this shot list, ask for
the full-size files and the right to use them everywhere, and ask for natural lenses and no sky swaps.

**Reshoot** after any change a guest would notice, and add another season if you sell one.

## 8. Editing

Fine: straighten, crop, exposure, white balance, removing a bin bag that isn't normally there.

Not fine: swapping skies, greener lawn, a bigger room, removing pylons, neighbours or building work, adding furniture that isn't there. No AI-generated images of the home or
the area, and no stock photo passed off as yours. A guest who feels tricked says so in the review.

`--prepare` writes upright copies without metadata, including GPS coordinates. It doesn't retouch.

## People and privacy

No recognisable guests or children without written permission. Hide number plates, the house number, key safes, alarm panels and anything with a Wi-Fi password.
