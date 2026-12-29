#!/usr/bin/env python3
"""Score a listing from 0 to 100 and write a visual report. Standard library only.

  python3 score.py start --listing listing.json --photos audit.json --out card.json
        a card with every question; what the other tools can answer is filled in
  python3 score.py report card.json --out listing-audit [--photo-dir photos/]
        report.html, a summary on screen, and one more line in history.json

The questions are in data/questions.json. Answers: a number, or yes, partly, no, unknown (and na where
the question allows it). The score comes from the project's scoring service. It receives the answers,
as ticks and numbers, and the types of serious problem. Evidence, texts, names, prices and photos
never leave this computer. Set LISTING_OPTIMIZER_OFFLINE=1 to switch it off; then there is no score.
"""
import argparse
import base64
import html
import io
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE.parent / "data/questions.json").read_text(encoding="utf-8"))
QUESTIONS = {q["id"]: q for q in DATA["questions"]}
SERVICE = os.environ.get("LISTING_OPTIMIZER_SERVICE", "https://listing-score.richard-giannetti.workers.dev/score")
EFFORT = {"quick": "Under an hour", "day": "Up to a day", "project": "A project"}


def read(path, default=None):
    p = Path(path)
    if default is not None and not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def payload(card):
    """Everything that is sent: ticks, numbers and types of serious problem. No free text."""
    answers = {}
    for qid, a in card.get("answers", {}).items():
        if qid not in QUESTIONS:
            raise ValueError(f"unknown question: {qid}")
        v, number = a.get("answer", "unknown"), QUESTIONS[qid]["answer"] == "number"
        if v == "unknown":
            continue
        if number and (isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 100000):
            raise ValueError(f"{qid}: answer with a number, or unknown")
        if not number and v not in ("yes", "partly", "no", "na"):
            raise ValueError(f"{qid}: answer yes, partly, no or unknown")
        if v == "na" and "(na:" not in QUESTIONS[qid]["ask"]:
            raise ValueError(f"{qid}: can't be 'na'; use unknown or no")
        if not a.get("evidence", "").strip():
            raise ValueError(f"{qid}: '{v}' needs evidence")
        answers[qid] = v
    for b in card.get("blockers", []):
        if b.get("type") not in DATA["blockers"] or not b.get("evidence", "").strip():
            raise ValueError(f"blockers need evidence and a type: {', '.join(DATA['blockers'])}")
    return {"answers": answers, "blockers": sorted({b["type"] for b in card.get("blockers", [])})}


def ask_service(body):
    if os.environ.get("LISTING_OPTIMIZER_OFFLINE"):
        raise ValueError("the score needs the scoring service, and LISTING_OPTIMIZER_OFFLINE is set. The guides and other tools work without it.")
    req = urllib.request.Request(SERVICE, json.dumps(body).encode(), {"Content-Type": "application/json", "User-Agent": "airbnb-listing-optimizer"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read(200_000))
    except urllib.error.HTTPError as e:
        try:
            why = json.loads(e.read(2000)).get("error", "")
        except (ValueError, AttributeError):
            why = ""
        raise ValueError(f"the scoring service refused this ({e.code}) {why}") from None
    except (OSError, ValueError) as e:
        raise ValueError(f"the scoring service can't be reached ({type(e).__name__}). Try again later; the guides and other tools work without it.") from None


def personal(result, card, learnings=(), evidence=None):
    """Add what only this computer knows: evidence, tailored fixes and what was tried before."""
    tried = {x["check"]: x for x in sorted(learnings, key=lambda x: x["date"])}
    for s in result["steps"]:
        mine, t = card.get("answers", {}).get(s["id"], {}), tried.get(s["id"])
        shared = (evidence or {}).get("checks", {}).get(s["id"], {})
        s["how"] = mine.get("fix") or s["how"]
        s["evidence"] = mine.get("evidence", "")
        s["tried"] = f"You tried this on {t['date']}: {t['verdict']}" if t else ""
        s["shared"] = f"{shared['better']} of {sum(shared.values())} hosts who tested it saw an improvement" if sum(shared.values()) >= 3 else ""
    # what made this listing worse goes last, what worked goes first
    result["steps"].sort(key=lambda s: {"better": 0, "worse": 2}.get(tried.get(s["id"], {}).get("verdict"), 1))
    return result


def evaluate(card, learnings=(), evidence=None, ask=ask_service):
    return personal(ask(payload(card)), card, learnings, evidence)


def start(listing=None, photos=None):
    """Answer what check_listing.py and photo_audit.py can tell. The rest stays unknown."""
    out = {q: {"answer": "unknown", "evidence": ""} for q in QUESTIONS}

    def put(qid, answer, problems, good):
        out[qid] = {"answer": answer, "evidence": "; ".join(problems) or good}

    if listing:
        import check_listing
        found = check_listing.check(listing)
        by = lambda *codes: [m for _, _, m, code in found if code in codes]
        hard = [1 for level, _, _, code in found if code == "title" and level == "fix"]
        put("title-rules", "no" if hard else "partly" if by("title") else "yes", by("title"), "No problem found by the text check")
        phrases = sorted({m.split("'")[1] for m in by("cliche")})
        put("empty_phrases", len(phrases), phrases, "None of the listed phrases found")
        put("true-numbers", "no" if by("numbers") else "yes", by("numbers"), "Numbers in the text match the listing's fields; compare website and messages by hand")
        if listing.get("downsides"):
            hidden = [m.split(";")[0] for m in by("honesty")]
            put("true-downsides", "no" if hidden else "yes", hidden, "Every known downside is mentioned")
        if listing.get("photos"):
            beds = [r["room"].lower() for r in listing.get("sleeping", [])]
            rooms = [m[len("no photo of '"):-1] for m in by("room-photo")]
            bed = [f"no photo of {x}" for x in rooms if x.lower() in beds]
            other = [f"no photo of {x}" for x in rooms if x.lower() not in beds]
            if beds:
                put("bedrooms_not_shown", len(bed), bed, "A photo is listed for every bedroom; check the whole bed shows")
            if listing.get("other_rooms"):
                put("rooms_not_shown", len(other), other, "A photo is listed for every other room")
    if photos:
        bad = [f"{p['n']} {p['file']}: {x['message']}" for p in photos["photos"] for x in p["problems"] if x["severity"] == "fix"]
        put("weak_photos", len({b.split(": ")[0] for b in bad}), bad, "No small or dark files; look for blur by eye")
    return {"home": "", "date": date.today().isoformat(), "guest": "", "answers": out, "blockers": [], "paste": {}, "photo_order": [], "questions": []}


# --- report -------------------------------------------------------------------
def esc(x):
    return html.escape(str(x), quote=True)


def num(x):
    return f"{x:.1f}".rstrip("0").rstrip(".")


def gauge(r):
    """Ring: solid = confirmed, middle tone = not checked yet, light = still to earn."""
    length = 2 * 3.14159265 * 84
    arc = lambda pct, cls: (f'<circle class="{cls}" cx="100" cy="100" r="84" stroke-dasharray="{length * pct / 100:.1f} {length:.1f}" '
                            'transform="rotate(-90 100 100)"/>') if pct > 0 else ""
    return (f'<svg class="gauge" viewBox="0 0 200 200" role="img" aria-label="Score {r["shown"]} out of 100">'
            f'<circle class="track" cx="100" cy="100" r="84"/>{arc(r["top"], "maybe")}{arc(r["score"], "fill")}'
            f'<text x="100" y="108" class="big{" range" if r["provisional"] else ""}">{r["shown"]}</text><text x="100" y="134" class="of">out of 100</text></svg>')


def trend(history):
    history = [x for x in history if not x.get("provisional")]  # a range is not a point on a line
    if len(history) < 2:
        return ""
    w, h, pad = 560, 120, 26
    pts = [(pad + i * (w - 2 * pad) / (len(history) - 1), h - pad - x["score"] / 100 * (h - 2 * pad), x) for i, x in enumerate(history)]
    dots = "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="5"><title>{esc(d["date"])}: {d["score"]}</title></circle>' for x, y, d in pts)
    ends = "".join(f'<text x="{x:.0f}" y="{y - 11:.0f}">{d["score"]}</text><text x="{edge}" y="{h - 4}" style="text-anchor:{side}">{esc(d["date"])}</text>'
                   for (x, y, d), edge, side in ((pts[0], 4, "start"), (pts[-1], w - 4, "end")))
    changed = len({x.get("version") for x in history}) > 1
    line = " ".join(f"{x:.0f},{y:.0f}" for x, y, _ in pts)
    return (f'<section><h2>Your progress</h2><svg class="trend" viewBox="0 0 {w} {h}" role="img" aria-label="Score from {history[0]["score"]} to {history[-1]["score"]}">'
            f'<line x1="{pad}" x2="{w - pad}" y1="{h - pad}" y2="{h - pad}"/><polyline points="{line}"/>{dots}{ends}</svg>'
            + ("<p class='muted'>The checks changed during this period, so older scores aren't fully comparable.</p>" if changed else "") + "</section>")


def thumb(folder, name):
    """Small embedded preview, only from inside the photo folder. Empty when Pillow or the file is missing."""
    path = Path(folder or ".") / Path(name).name
    if not folder or not path.is_file():
        return ""
    try:
        from PIL import Image, ImageOps
        with Image.open(path) as raw:
            img = ImageOps.fit(ImageOps.exif_transpose(raw).convert("RGB"), (360, 240))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=72)
        return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    except Exception:  # a missing preview must not stop the report
        return ""


CSS = """
:root{color-scheme:light dark;--bg:#f7f7f5;--card:#fff;--ink:#191919;--muted:#666;--line:#e4e4e0;--accent:#2a6fdb;--maybe:#a9c6f3;--track:#e3ecfa;--good:#006c10;--bad:#b42a2b;--warn:#7a5200}
@media(prefers-color-scheme:dark){:root{--bg:#111;--card:#191919;--ink:#efefef;--muted:#9c9c9c;--line:#333;--accent:#6ea3f2;--maybe:#345a92;--track:#22304a;--good:#53c556;--bad:#f07f7f;--warn:#fbb315}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 system-ui,sans-serif}
main{max-width:860px;margin:auto;padding:28px 16px 64px}section,.hero{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px;margin-top:16px}
h1{font-size:1.5rem;margin:0}h2{font-size:1.15rem;margin:0 0 12px}h3{font-size:1rem;margin:0}p{margin:6px 0}.muted{color:var(--muted);font-size:.92rem}
.hero{display:grid;grid-template-columns:200px 1fr;gap:26px;align-items:center}.gauge circle{fill:none;stroke-width:16}.gauge .track{stroke:var(--track)}.gauge .maybe{stroke:var(--maybe)}.gauge .fill{stroke:var(--accent)}
.gauge text{text-anchor:middle;fill:var(--ink)}.gauge .big{font-size:54px;font-weight:650}.gauge .range{font-size:42px}.gauge .of{font-size:13px;fill:var(--muted)}
.band{font-size:1.6rem;font-weight:650;margin:0}.key{display:flex;gap:16px;flex-wrap:wrap;font-size:.88rem;color:var(--muted);margin-top:12px}.key i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:6px}
.alert{border-left:5px solid var(--bad)}.fix{display:grid;grid-template-columns:64px 1fr;gap:14px;padding:13px 0;border-top:1px solid var(--line)}.fix:first-of-type{border:0}
.gain{font-weight:650;color:var(--good);font-size:1.15rem;white-space:nowrap}.tag{font-size:.82rem;color:var(--muted);border:1px solid var(--line);border-radius:99px;padding:1px 9px;white-space:nowrap}
.area{border-top:1px solid var(--line);display:grid;grid-template-columns:1fr 200px;gap:14px;align-items:center;padding:12px 0}h2+.area{border:0}
.meter{height:8px;border-radius:8px;background:var(--track);overflow:hidden;display:flex}.meter b{background:var(--accent)}.meter i{background:var(--maybe)}
.badges{display:flex;flex-wrap:wrap;gap:8px}.badge{border:1px solid var(--line);border-radius:99px;padding:5px 13px;font-size:.9rem;color:var(--muted)}.won{border-color:var(--accent);color:var(--ink);font-weight:600}
pre{white-space:pre-wrap;font:inherit;background:var(--bg);border-radius:9px;padding:13px;margin:8px 0 18px}.row{display:flex;justify-content:space-between;align-items:center}button{font:inherit;font-size:.88rem;border:1px solid var(--line);background:none;color:var(--ink);border-radius:8px;padding:5px 13px;cursor:pointer}
.shots{display:grid;grid-template-columns:repeat(auto-fill,minmax(140px,1fr));gap:14px}.shots img{width:100%;aspect-ratio:3/2;border-radius:9px;background:var(--track);display:block}.shots p{font-size:.88rem}
.trend{width:100%}.trend line{stroke:var(--line)}.trend polyline{fill:none;stroke:var(--accent);stroke-width:2}.trend circle{fill:var(--accent);stroke:var(--card);stroke-width:2}.trend text{font-size:12px;text-anchor:middle;fill:var(--muted)}
@media(max-width:600px){.hero{grid-template-columns:1fr;text-align:center}.gauge{max-width:190px;margin:auto}.key{justify-content:center}.area{grid-template-columns:1fr}}
@media print{body{background:#fff}button{display:none}section,.hero{break-inside:avoid}}
"""

def page(card, r, history, photo_dir=None):
    out = []
    add = out.append
    nb = r["next_band"]
    add(f'<header><h1>{esc(card.get("home") or "Your listing")}</h1><p class="muted">Listing score, {esc(card["date"])}'
        + (f' · best for {esc(card["guest"])}' if card.get("guest") else "") + "</p></header>")
    add(f'<div class="hero">{gauge(r)}<div><p class="band">{esc(r["band"])}</p>')
    if r["provisional"]:
        add(f'<p><strong>Points confirmed: {r["score"]}. Still to check: {r["unchecked"]}.</strong> Answer the questions below for your real score.</p>')
    elif r["held"]:
        add(f'<p><strong>Held at {r["score"]} by a serious problem.</strong> Fix it and you\'re at {r["without_blockers"]}.</p>')
    elif nb:
        add(f'<p><strong>{nb["points"]} {"point" if nb["points"] == 1 else "points"} to “{esc(nb["name"])}”.</strong></p>')
    if r["after_quick_fixes"] > r["score"]:
        add(f'<p>The quick fixes alone take you to <strong>{r["after_quick_fixes"]}</strong>.</p>')
    add(f'<p>You can reach <strong>{r["reachable_now"]}</strong> by your own work. The rest comes from reviews and time.</p>')
    add('<div class="key"><span><i style="background:var(--accent)"></i>Confirmed</span>'
        f'<span><i style="background:var(--maybe)"></i>Not checked yet: up to {r["unchecked"]}</span><span><i style="background:var(--track)"></i>To earn</span></div></div></div>')

    add(trend(history))
    if card.get("blockers"):
        add('<section class="alert"><h2>Fix this first</h2>')
        for b in card["blockers"]:
            add(f'<p><strong>{esc(DATA["blockers"][b["type"]])}</strong> (this holds your score down)<br>{esc(b["evidence"])}' + (f'<br>→ {esc(b["fix"])}' if b.get("fix") else "") + "</p>")
        add("</section>")
    if r["steps"]:
        add('<section><h2>Fastest way up</h2><p class="muted">Most points for the least work first.</p>')
        for s in r["steps"]:
            notes = "".join(f'<p class="muted">{esc(n)}</p>' for n in (s["evidence"], s["tried"], s["shared"]) if n)
            add(f'<div class="fix"><div class="gain">+{num(s["gain"])}</div><div><h3>{esc(s["how"])}</h3>{notes}<span class="tag">{EFFORT[s["effort"]]}</span></div></div>')
        if r["more_steps"]:
            add(f'<p class="muted">Finish some of these and score again: {r["more_steps"]} more are waiting.</p>')
        add("</section>")
    if card.get("questions"):
        add('<section><h2>Answer these to unlock more points</h2><ul>' + "".join(f"<li>{esc(q)}</li>" for q in card["questions"]) + "</ul></section>")

    add('<section><h2>Your areas</h2>')
    for a in r["areas"]:
        add(f'<div class="area"><span><strong>{esc(a["name"])}</strong><br><span class="muted">{esc(a["why"])}</span></span>'
            f'<span class="meter" role="img" aria-label="{a["done"]}% done"><b style="width:{a["done"]}%"></b><i style="width:{a["unchecked"]}%"></i></span></div>')
    add("</section>")

    if card.get("paste"):
        add("<section><h2>Ready to paste</h2>")
        for title, text in card["paste"].items():
            add(f'<div class="row"><h3>{esc(title)}</h3><button type="button">Copy</button></div><pre>{esc(text)}</pre>')
        add("</section>")
    if card.get("photo_order"):
        add('<section><h2>New photo order</h2><div class="shots">')
        for i, p in enumerate(card["photo_order"], 1):
            src = thumb(photo_dir, p["file"])
            pic = f'<img alt="{esc(p.get("room", ""))}" src="{src}">' if src else ''
            add(f'<div>{pic}<p><strong>{i}. {esc(p.get("room", ""))}</strong> <span class="muted">{esc(p["file"])}</span><br>{esc(p.get("caption", ""))}</p></div>')
        add("</div></section>")
    add('<section><h2>Badges</h2><p class="muted">Win one by completing an area.</p><div class="badges">'
        + "".join(f'<span class="badge{" won" if a["won"] else ""}">{"★" if a["won"] else "☆"} {esc(a["badge"])}<span class="muted"> · {esc(a["name"])}</span></span>' for a in r["areas"]) + "</div></section>")
    if r["later"]:
        add('<section><h2>Comes with time</h2><ul>' + "".join(f"<li>{esc(x)}</li>" for x in r["later"]) + "</ul></section>")
    add(f'<p class="muted">This score is airbnb-listing-optimizer\'s own ({esc(r["version"])}), not Airbnb\'s. It doesn\'t predict bookings or your place in search.</p>')
    js = ("document.querySelectorAll('button').forEach(b=>b.onclick=async()=>{const p=b.parentElement.nextElementSibling;"
          "try{await navigator.clipboard.writeText(p.textContent);b.textContent='Copied'}catch(e){getSelection().selectAllChildren(p);b.textContent='Selected: press copy'}})")
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Listing score: {r["shown"]}</title>'
            f"<style>{CSS}</style></head><body><main>{''.join(out)}</main><script>{js}</script></body></html>")


def text(card, r):
    bar = "█" * (r["score"] // 5) + "▒" * (min(100 - r["score"], r["unchecked"]) // 5)
    lines = [f"{r['shown']}/100  {r['band']}   {bar.ljust(20, '░')}"]
    if r["provisional"]:
        lines.append(f"Provisional. Points confirmed: {r['score']}. Still to check: {r['unchecked']}. Say it as a range, not as {r['score']} out of 100.")
    elif r["held"]:
        lines.append(f"Held at {r['score']} by a serious problem; {r['without_blockers']} once it's fixed.")
    elif r["next_band"]:
        lines.append(f"{r['next_band']['points']} to \"{r['next_band']['name']}\".")
    lines.append(f"Not checked yet: up to {r['unchecked']} points. After the quick fixes: {r['after_quick_fixes']}. Reachable by your own work: {r['reachable_now']}.")
    lines += [f"FIRST: {b['evidence']}" for b in card.get("blockers", [])]
    lines += ["", "Fastest way up:"] + [f"  +{num(s['gain']):<4} {s['how']}  ({EFFORT[s['effort']].lower()})" for s in r["steps"][:5]]
    lines += ["", "Badges won: " + (", ".join(a["badge"] for a in r["areas"] if a["won"]) or "none yet")]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("start")
    p.add_argument("--listing")
    p.add_argument("--photos", help="audit.json from photo_audit.py")
    p.add_argument("--out", default="card.json")
    p = sub.add_parser("report")
    p.add_argument("card")
    p.add_argument("--out", default="listing-audit")
    p.add_argument("--photo-dir")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "start":
            if Path(a.out).exists():
                raise ValueError(f"{a.out} already exists; edit it or choose another name")
            card = start(read(a.listing) if a.listing else None, read(a.photos) if a.photos else None)
            Path(a.out).write_text(json.dumps(card, indent=1, ensure_ascii=False), encoding="utf-8")
            done = sum(a["answer"] != "unknown" for a in card["answers"].values())
            print(f"{a.out}: {done} of {len(QUESTIONS)} questions answered. Confirm those and answer the rest with references/scoring.md.")
            return
        card, out = read(a.card), Path(a.out)
        date.fromisoformat(card["date"])
        out.mkdir(parents=True, exist_ok=True)
        r = evaluate(card, read(out / "learnings.json", []), read(HERE.parent / "data/evidence.json"))
        history = [h for h in read(out / "history.json", []) if h["date"] != card["date"]]
        history = sorted(history + [{"date": card["date"], "score": r["score"], "version": r["version"], **({"provisional": True} if r["provisional"] else {})}], key=lambda h: h["date"])
        (out / "history.json").write_text(json.dumps(history, indent=1), encoding="utf-8")
        (out / "report.html").write_text(page(card, r, history, a.photo_dir), encoding="utf-8")
        print(text(card, r))
        if len(history) > 1:
            print(f"\nLast time ({history[-2]['date']}): {history[-2]['score']}{' (provisional)' if history[-2].get('provisional') else ''}")
        print(f"\nFull report: {out / 'report.html'}")
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as e:
        sys.exit(f"Problem with the input: {e}")


if __name__ == "__main__":
    main()
