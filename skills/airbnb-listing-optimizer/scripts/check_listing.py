#!/usr/bin/env python3
"""Check a listing's text against its own facts. Standard library only.

  python3 check_listing.py listing.json            see templates/listing.json for the format

Exit code 1 when something must be fixed. It catches contradictions and rule breaks,
not dull writing. Word lists cover English and Spanish; other languages need a human eye.
"""
import json
import re
import sys

import knowledge

SUMMARY_MAX = 500
CLICHES = ["hidden gem", "nestled", "paradise", "unforgettable", "breathtaking", "stunning", "must-visit", "look no further",
           "home away from home", "oasis", "boasts", "one of a kind", "perfect getaway", "joya escondida", "paraíso", "inolvidable",
           "impresionante", "un oasis"]
# words in the text -> the amenity that must be ticked
CLAIMS = {
    "pool": r"\bpools?\b|\bpiscinas?\b", "hot tub": r"\bhot ?tubs?\b|\bjacuzzis?\b", "sauna": r"\bsaunas?\b",
    "wifi": r"\bwi-?fi\b", "air conditioning": r"\bair[- ]con\w*|\ba/c\b|\baire acondicionado\b",
    "parking": r"\bparking\b|\baparcamiento\b", "washing machine": r"\bwashing machine\b|\bwasher\b|\blavadora\b",
    "dishwasher": r"\bdishwasher\b|\blavavajillas\b", "ev charger": r"\bev charg\w+|\bcar charger\b",
    "bbq grill": r"\bbbq\b|\bbarbecue\b|\bbarbacoa\b", "fireplace": r"\bfireplace\b|\bchimenea\b", "gym": r"\bgym\b|\bgimnasio\b",
    "cot": r"\bcots?\b|\btravel crib\b|\bcuna\b", "high chair": r"\bhigh ?chair\b|\btrona\b", "workspace": r"\bdesk\b|\bworkspace\b",
}
# Not allowed since 20 November 2026 (Airbnb's house rules policy)
CHORES = re.compile(r"\bstrip(ping)? (the |your |all )?(beds?|sheets|linen)|\bremove (the |your |all )?(sheets|bed ?linen)|\b(start|run|do|put on) (a |the |your )?(load|laundry|washing machine)"
                    r"|\bwash (and put away |up )?(the |your |all )?dishes|\btake (the |your |all )?(rubbish|trash|garbage) (away|home|to the (tip|dump))", re.I)
NEGATIVE = re.compile(r"\b(no|not|without|isn't|sin|don't|needn't|doesn't have)\b[^.!?]{0,20}$", re.I)
SHARED = re.compile(r"\b(public|municipal|nearby|neighbou?rhood|local|street|pública|municipal)\s*$", re.I)
SLEEPS = {"king": 2, "queen": 2, "double": 2, "single": 1, "sofa bed": 2, "bunk": 2, "floor mattress": 1}
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B50\u2605\u2606\u2022\u25CF]")
NUMBER_CLAIMS = {
    "max_guests": r"\b(?:up to|sleeps|for|hasta)\s+(\d+)\s*(?:guests|people|adults|personas|huéspedes)|\bsleeps\s+(\d+)",
    "bedrooms": r"\b(\d+)[- ](?:bed ?rooms?|bdrm|suites|dormitorios|habitaciones)\b",
    "bathrooms": r"\b(\d+(?:\.5)?)[- ](?:bath ?rooms?|baths?|baños)\b",
}


def check(d):
    out = []
    # the last item says which kind of finding it is, so score.py can use it
    fix = lambda where, msg, code="": out.append(("fix", where, msg, code or where))
    look = lambda where, msg, code="": out.append(("check", where, msg, code or where))
    title_max = knowledge.value("title_limit") - 1
    title, sections = d.get("title", ""), d.get("sections", {})
    amenities = " | ".join(d.get("amenities", [])).lower()

    # Title
    if not title.strip():
        fix("title", "missing")
    if len(title) > title_max:
        fix("title", f"{len(title)} characters; keep it under {title_max + 1} or search results cut it")
    if EMOJI.search(title) or re.search(r"([!*~|.])\1", title):
        fix("title", "no emojis, symbols or repeated punctuation")
    caps = [w for w in re.findall(r"[^\W\d_]{4,}", title) if w.isupper()]
    if caps:
        fix("title", f"all capitals: {', '.join(caps)}")
    proper = {w.lower() for name in [d.get("city", ""), *d.get("proper_names", [])] for w in name.split()}
    raised = [w for w in re.findall(r"[^\W\d_]{3,}", title)[1:] if w.istitle() and w.lower() not in proper]
    if len(raised) >= 2:
        look("title", f"use sentence case; capitals on {', '.join(raised)} (add real names to proper_names)")
    if d.get("city") and re.search(rf"\b{re.escape(d['city'])}\b", title, re.I):
        look("title", f"'{d['city']}' already shows in search results; use the space for something else")
    if re.search(r"\bnew\b", title, re.I):
        look("title", "'new' already shows on new listings")
    if re.search(r"\b\d+\s*(beds?|camas?)\b", title, re.I):
        look("title", "the bed count already shows in search results")

    # Text
    if not sections.get("summary", "").strip():
        fix("summary", "missing")
    if len(sections.get("summary", "")) > SUMMARY_MAX:
        look("summary", f"{len(sections['summary'])} characters; check it still fits in the listing editor (usually {SUMMARY_MAX})")
    for where, text in {"title": title, **sections}.items():
        for c in CLICHES:
            if re.search(rf"\b{re.escape(c)}\b", text, re.I):
                look(where, f"'{c}': say what it actually is instead", "cliche")
        if re.search(r"https?://|\bwww\.|[\w.+-]+@[\w-]+\.\w+|\b[\w-]+\.(com|net|org|es|co\.uk|fr|de|it)\b", text, re.I):
            fix(where, "links and email addresses that lead off Airbnb aren't allowed", "contact")
        if re.search(r"(?<![\w-])\+?\d(?:[ ().-]?\d){8,}(?![\w-])", text) or re.search(r"\bwhats ?app\b", text, re.I):
            fix(where, "looks like a phone number or WhatsApp contact; not allowed before booking", "contact")
        m = CHORES.search(text)
        if m and not NEGATIVE.search(text[:m.start()]):
            fix(where, f"'{m.group(0)}': Airbnb no longer lets hosts ask guests for this", "chore")
        for field, pattern in NUMBER_CLAIMS.items():
            for m in re.finditer(pattern, text, re.I):
                n = float(next(g for g in m.groups() if g))
                if field in d and n != d[field]:
                    (fix if n > d[field] else look)(where, f"says '{m.group(0)}' but {field} is {d[field]}", "numbers")
        for amenity, pattern in CLAIMS.items():
            hits = [m for m in re.finditer(pattern, text, re.I)
                    if not NEGATIVE.search(text[:m.start()]) and not SHARED.search(text[:m.start()])]
            if hits and amenity not in amenities:
                look(where, f"mentions '{hits[0].group(0)}' but '{amenity}' isn't in the amenities list", "amenity")

    # Beds and photos
    rooms = d.get("sleeping", [])
    unknown = {b for r in rooms for b in r["beds"] if b not in SLEEPS}
    if unknown:
        look("sleeping", f"unknown bed types {sorted(unknown)}; use {', '.join(SLEEPS)}")
    places = sum(SLEEPS.get(b, 0) * n for r in rooms for b, n in r["beds"].items())
    if rooms and not unknown and places < d.get("max_guests", 0):
        fix("sleeping", f"beds for {places} but max_guests is {d['max_guests']}", "numbers")
    photos = d.get("photos", [])
    if photos:
        shown = {p.get("room", "").lower() for p in photos}
        for room in [r["room"] for r in rooms] + d.get("other_rooms", []):
            if room.lower() not in shown:
                fix("photos", f"no photo of '{room}'", "room-photo")
        bare = [str(i + 1) for i, p in enumerate(photos) if not p.get("caption", "").strip()]
        if bare:
            look("photos", f"no caption on {', '.join(bare)}")
        if len(photos) < 5:
            fix("photos", "fewer than 5; the first five fill the top of the listing")
    else:
        look("photos", "none listed, so coverage wasn't checked")

    # Known downsides must be said somewhere a guest reads before booking
    everything = " ".join(sections.values()).lower()
    for x in d.get("downsides", []):
        if not any(k.lower() in everything for k in x["mention"]):
            fix("honesty", f"'{x['issue']}' isn't mentioned; surprises cost accuracy stars")
    return out


def main():
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    try:
        with open(sys.argv[1], encoding="utf-8") as f:
            data = json.load(f)
        results = check(data)
    except (OSError, ValueError, KeyError, AttributeError, TypeError) as e:
        sys.exit(f"Can't check this file ({type(e).__name__}: {e}). Compare it with templates/listing.json.")
    for level, where, msg, _ in sorted(results, key=lambda r: r[0] == "check"):
        print(f"{level:<5} {where:<16} {msg}")
    fixes = sum(r[0] == "fix" for r in results)
    print(f"{fixes} to fix, {len(results) - fixes} to check.")
    sys.exit(1 if fixes else 0)


if __name__ == "__main__":
    main()
