# Staying current and learning

The skill improves in four ways. The first three need nothing from the host.

| What | When | How far it reaches |
|---|---|---|
| **Rules download** | Start of an audit, at most weekly | Numbers in `data/rules.json`, from the project on GitHub |
| **Rules research** | When a rule is over 30 days old | Checked on Airbnb's pages, saved on this computer |
| **Learning from this listing** | After every test | Changes the order of advice for this listing |
| **New version of the skill** | When the project publishes one | Guides, checks, tools |

## At the start of an audit

```bash
python3 SKILL_DIR/scripts/knowledge.py refresh
```

It downloads one public file and sends nothing about the host. Offline, it says so and the audit goes on.

If it answers **"Research needed"** and you can browse: run the `listing-researcher` agent (`airbnb-listing-optimizer:listing-researcher` when installed as a plugin) with the rule ids it lists and the output of
`show`. No agents available? Read `agents/listing-researcher.md` in the project, or do the same yourself: open each source page and note the exact sentence. Save the findings as JSON and run:

```bash
python3 SKILL_DIR/scripts/knowledge.py apply listing-audit/findings.json
```

It refuses anything that isn't a known rule, a sensible number, on airbnb.com, with a quote that contains the number. Don't work around a refusal: tell the host what you found and that the
tool didn't accept it. One research round per audit is enough. The tools use the new numbers straight away.

Findings that aren't numbers, such as a new feature or changed wording, go in the report under "New since last time", with a link and whether they're official. Never edit the skill's own files.

If it says a newer version of the skill exists, tell the host once, at the end.

## Learn from this listing

Kept in the host's own audit folder, so it stays with them:

- `history.json`: score by date
- `learnings.json`: what was tried and what happened

**Before advising**, read both, and the last report. Ask what was changed since, and what happened to the numbers. When a test is finished:

```bash
python3 SKILL_DIR/scripts/knowledge.py learn listing-audit --check photo-cover --change "Terrace as cover" \
  --metric "views/impressions" --before 2.1 --after 2.9 --weeks 4 --verdict better
```

Use `better` or `worse` only if the comparison is fair ([measuring.md](measuring.md)); otherwise `unclear`. The next report shows the result beside the advice, moves what failed down and what worked up.
Don't recommend again something that made this listing worse, unless you can say what's different.

**Compare again.** The neighbours change too. Collect comparable homes again when the last set is over 90 days old. Checks about rivals go back to `unknown` until then.

## Learn from other hosts

Only if the host wants to. `knowledge.py share listing-audit` prints check names, verdicts, weeks and rounded percentages: no text, names, prices or dates. Show it to them. **They** post it, using the project's
"Test result" form. Never post it for them unasked. When three or more hosts have tested the same check, the count appears in everyone's report after the next version.

## Files the host should keep

In the Claude app, files may not survive between conversations. Give the host `card.json`, `history.json` and `learnings.json`, and ask them to upload the three next time.
