# Contributing

Useful, in this order:

1. **A platform rule that changed.** Edit `data/rules.json` (value, source, check date) and the text in `references/platform-rules.md`, with a link to Airbnb's own page.
2. **Something that worked, or didn't, on your listing.** Use the "Test result" form; `knowledge.py share` prepares an anonymous summary.
3. **False alarms or misses** in the tools. Add a test.
4. **Word lists for other languages** in `check_listing.py`.

The monthly update follows [maintainer/runbook.md](maintainer/runbook.md).

Please:

- Keep it plain and short. A host should be able to follow it on a phone.
- Separate Airbnb's rules from experience and opinion.
- Never include a real guest's name, message or review, or a listing that isn't yours.
- No tips for getting round Airbnb's rules, scraping, or buying reviews.

```bash
pip install pillow
python3 -m unittest discover -s tests
claude plugin validate .
```
