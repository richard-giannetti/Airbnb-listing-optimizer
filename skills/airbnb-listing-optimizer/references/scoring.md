# The score

0 to 100, like a website checker: a number, what's holding it down, and the fastest way up.

| Score | Means |
|---|---|
| 0-39 | Losing bookings |
| 40-59 | Getting there |
| 60-74 | Solid |
| 75-84 | Strong |
| 85-94 | Outstanding |
| 95-100 | Exceptional |

You answer the questions; the project's scoring service turns the answers into a score and this listing's next steps. How the points work isn't published. If a host asks, say so plainly, and give them their next three steps.
Don't guess at weights, and don't comment on how hard 100 is.

Some points only come with reviews and time. The report lists those separately, so new hosts don't chase them.

It isn't Airbnb's score. Never say it predicts ranking or bookings.

## What is sent

Only the answers below, as ticks and numbers, and the types of serious problem. **Not sent:** evidence, texts, names, addresses, prices, photos or links. The service keeps nothing.
Tell the host this once, before the first score. If they'd rather not, skip the score: everything else works without it. If the service can't be reached, say so and hand over the rest; never make up a score.

## Fill in the card

```bash
python3 SKILL_DIR/scripts/score.py start --listing listing-audit/listing.json --photos listing-audit/photos/audit.json --out listing-audit/card.json
```

This answers what the tools can tell. Answer the rest of the questions in `data/questions.json`:

| Answer | When |
|---|---|
| a number | The question asks for one. Use the number shown on Airbnb, or one you counted |
| `yes` | You saw proof, and it's completely true |
| `partly` | True in part |
| `no` | You looked, and it isn't so |
| `unknown` | You couldn't see. Not a fail: the report shows what's still to win |
| `na` | Only where the question offers it |

**Be strict and consistent:**

- Every answer except `unknown` needs `evidence`: what you saw, with a number, photo or quote. "Looks good" isn't evidence.
- When torn between two, take the lower. A host who gains points later is happy; one who loses them stops trusting the score.
- Never fill in from what the host hopes.
- Confirm what `start` filled in. It read file lists and words, not the photos: open them.
- **Always write your own `fix` where the answer is `no` or `partly`**: "Move photo 14 (terrace, table for 8) to first", not "improve the cover". It replaces the standard advice in the report.

## When much is unknown

The report then shows a **range** and no verdict. Say it the same way: a host who sent only photos hasn't earned the lower number. Lead with what the quick fixes bring and the questions that unlock most. The first
full score comes after the answers.

## Serious problems

Some problems hold the score down whatever else is good. Add them to `blockers` with evidence and a fix:

| `type` | Example |
|---|---|
| `false-claim` | Says 10 guests, sleeps 8. Sauna that doesn't work |
| `safety` | No smoke alarm. An indoor camera |
| `platform-rule` | Website link in the text. Cash fee on arrival. Guests told to do laundry |
| `permit` | Host says a required registration is missing |

Only with evidence. A suspicion goes in `questions`, not here.

## Make the report

Also fill in:

- `home`, `guest` (the main guest)
- `paste`: finished texts, for example `"Title"`, `"Summary"`, `"The space"`. Confirmed facts only
- `photo_order`: `file`, `room`, `caption`, in the new order
- `questions`: what would turn an `unknown` into an answer, most useful first, at most eight

```bash
python3 SKILL_DIR/scripts/score.py report listing-audit/card.json --out listing-audit --photo-dir photos/
```

Open `report.html` or give it to the host. It has the score, the fastest way up with points, texts with a copy button, the photo order with previews, badges and progress. In the chat, say only: the score (or range) and
its band, where the quick fixes lead, any blocker, the top three with their points, and the questions that unlock most.

## Next time

Copy the last `card.json` under a new name, change the `date`, and check **what changed**, plus anything about reviews, prices or rivals. The report draws the progress. Praise real gains ("+11 since March, mostly bedrooms"),
and don't soften a drop: say what caused it.

If the scoring changed in between, the report says older scores aren't fully comparable.
