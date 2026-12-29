# Airbnb listing optimizer

**What does your Airbnb listing score out of 100?** Give this your photos, text and numbers. You get a score, the fastest way to raise it, and texts, photo order and prices ready to paste.

<img src="docs/report.png" alt="Report for a made-up house: 21 out of 100, two problems to fix first, and a list of improvements with the points each one earns" width="640">

It's a [Claude skill](https://code.claude.com/docs/en/skills) that keeps its own rules current and learns from your results.

## The score

Your photos, price, reviews, text, details and settings, in one number. The report shows your own next steps, starting with the ones that gain the most for the least work.

| Score | |
|---|---|
| 0-39 | Losing bookings |
| 40-59 | Getting there |
| 60-74 | Solid |
| 75-84 | Strong |
| 85-94 | Outstanding |
| 95-100 | Exceptional |

Win a badge for each area you complete, and watch your progress from one review to the next. How high can you get?

It isn't Airbnb's score, and it doesn't predict your place in search.

## It stays current

| | How | Needs you? |
|---|---|---|
| **Rules** | Downloads newer Airbnb numbers (fees, limits, badge requirements) from this repository, at most weekly | No |
| **Research** | When a rule hasn't been checked for 30 days, an agent reads Airbnb's own page again | No |
| **Your results** | Remembers what you tried. What worked moves up, what failed moves down | Tell it what happened |
| **Guides and tools** | Improved here, and sent to everyone who installed it | Turn on auto-update once |

Automatic changes are limited on purpose to numbers it already knows, within set limits, from airbnb.com. New instructions or code never arrive that way: a person reads those first. The download sends nothing about you or your listing.
`LISTING_OPTIMIZER_OFFLINE=1` turns off everything online, including the score. [How it works](skills/airbnb-listing-optimizer/references/self-update.md)

Tested something? You can [share the result](https://github.com/richard-giannetti/Airbnb-listing-optimizer/issues/new?template=test-result.yml) without names or prices, and help the next host.

## Why I built it

My family rents out holiday villas in Spain. We built our own website and management system ([open-villa](https://github.com/richard-giannetti/open-villa)), and learned along the way that the simple things cost
the most: two different guest limits on two pages, distances that were too kind, three free nights nobody could book, a photo called "kitchen" that showed a bedroom.

This puts those lessons, and Airbnb's published rules, into something any host can use. I'm a product person: I decided what it should do, and Claude Code wrote most of it. The example home is made up.

## What it covers

| Area | What you get |
|---|---|
| **Photos** | Technical check of every file, an inventory by room, cover choice with crop previews, first five, full order, captions, a shot list |
| **Title** | Three options under Airbnb's 50-character guidance, and one recommendation |
| **Description** | Summary, space, access, notes, area. Specific, honest, easy to skim |
| **Details** | Missing or wrong amenities, beds, guest limit, house rules, safety, map |
| **Price** | Lowest sensible price, comparable homes, seasons, weekends, discounts, fees, minimum stays, gap nights, the 15.5% fee |
| **Settings** | Calendar, notice, Instant Book, cancellation policy |
| **Reviews** | Patterns, what to fix, reply drafts, asking within the rules |
| **Messages** | Six messages in English and Spanish, house guide |
| **Search** | What Airbnb says matters, AI search, myths to ignore |
| **Measuring** | Where bookings are lost, testing one change at a time |

## Install

**Claude Code**

```
/plugin marketplace add richard-giannetti/Airbnb-listing-optimizer
/plugin install airbnb-listing-optimizer@airbnb-listing-optimizer
```

Then turn on updates, once: `/plugin` → **Marketplaces** → **airbnb-listing-optimizer** → enable auto-update. Claude Code leaves it off for projects like this one.

**Claude app:** download this repository, zip the folder `skills/airbnb-listing-optimizer`, and upload the zip where your Claude settings list skills. Rules refresh by themselves when Claude has internet access; for new guides, upload it again.

**Another AI:** give it `SKILL.md` and the guides in `references/`, plus your material. If it can't run Python, it can still follow the guides.

The tools need Python 3.9 or newer. The photo tool also needs Pillow (`pip install pillow`).

## Use

Put your photos in a folder, copy your listing text into a file, and ask:

> Score my Airbnb listing. Photos are in `photos/`, the text is in `listing.txt`. I want more bookings outside summer.

Or ask for one thing:

> Which of these photos should come first?
>
> Give me a better title.
>
> I pay the 15.5% fee now. What should I charge to earn what I did before?
>
> A guest left three stars because of noise. Draft a reply.

## The tools on their own

```bash
S=skills/airbnb-listing-optimizer/scripts
python3 $S/photo_audit.py photos/ --out photo-audit --cover 7       # sizes, light, blur, duplicates, contact sheets, crops
python3 $S/check_listing.py examples/casa-limon/before.json         # contradictions, rule breaks, missing photos
python3 $S/price_plan.py quote examples/casa-limon/pricing.json 2027-06-19 2027-06-26 --guests 8
python3 $S/score.py report examples/casa-limon/card-january.json    # the score and the visual report
python3 $S/knowledge.py show                                        # Airbnb's numbers, with source and date
```

They run on your computer. Two go online: `knowledge.py refresh` downloads the rules, and `score.py report` gets the score. Only ticks and numbers are sent for the score, never your texts, names, prices or photos, and nothing is kept. See the [worked example](examples/casa-limon).

## What it doesn't do

- **Promise results.** I haven't measured what this toolkit does for bookings. It tells you how to measure it on your own listing.
- **Know Airbnb's algorithm.** Airbnb names the main factors, not their weights. The points are my judgement.
- **Log in, scrape or publish.** You paste things in, and you decide what goes live.
- **Replace local advice** on permits, tax or safety.
- **Catch every change.** It rechecks numbers by itself. Wording and new features wait for a person here. Each rule has its [source and date](skills/airbnb-listing-optimizer/references/platform-rules.md).

Your photos, prices and guest reviews are private. Keep your audit out of public repositories: `listing-audit/` and `photo-audit/` are already ignored by git here.

## Contributing

Corrections to platform rules are the most useful thing you can send. See [CONTRIBUTING.md](CONTRIBUTING.md). [MIT licence](LICENSE).

Not affiliated with or endorsed by Airbnb. Airbnb is a trademark of Airbnb, Inc.
