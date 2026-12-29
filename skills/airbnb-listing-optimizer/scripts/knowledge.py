#!/usr/bin/env python3
"""Keep the platform rules current, and remember what worked for this listing. Standard library only.

  python3 knowledge.py refresh                      get newer rules from the project's GitHub, at most once a week
  python3 knowledge.py show                         rules in force, where each came from and its age
  python3 knowledge.py apply findings.json          save rules a researcher has just checked on Airbnb's own pages
  python3 knowledge.py learn DIR --check photo-cover --metric "views/impressions" --before 2.1 --after 2.9 \\
                             --weeks 4 --verdict better --change "Terrace as cover"
  python3 knowledge.py share DIR                    an anonymous summary the host may choose to post

What can change by itself is deliberately narrow: the value, source and check date of rules this version already
knows, inside fixed limits, sourced from airbnb.com. Never text, instructions or code: those arrive only
with a new version of the skill. Set LISTING_OPTIMIZER_OFFLINE=1 to switch downloads off.
"""
import argparse
import json
import os
import re
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlparse

DATA = Path(__file__).resolve().parent.parent / "data"
HOME = Path(os.environ.get("LISTING_OPTIMIZER_HOME", Path.home() / ".airbnb-listing-optimizer"))
URL = "https://raw.githubusercontent.com/richard-giannetti/Airbnb-listing-optimizer/main/skills/airbnb-listing-optimizer/data/rules.json"
FRESH_DAYS = 30
VERDICTS = ("better", "worse", "unclear")


def shipped():
    return json.loads((DATA / "rules.json").read_text(encoding="utf-8"))


def problem(rule, new, today=None):
    """Why this new value can't be accepted, or None. `rule` is the shipped rule with its limits."""
    v = new.get("value")
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return "value must be a number"
    if not rule["min"] <= v <= rule["max"]:
        return f"{v} is outside {rule['min']}-{rule['max']}"
    try:
        u = urlparse(new.get("source", ""))
        host_ok = u.scheme == "https" and u.port is None and not u.username and u.hostname in ("www.airbnb.com", "airbnb.com", "news.airbnb.com")
    except (ValueError, AttributeError):
        host_ok = False
    if not host_ok or not re.fullmatch(r"[\x21-\x7e]{1,300}", new["source"]):
        return "source must be a page on airbnb.com"
    try:
        checked = date.fromisoformat(new.get("checked", ""))
    except (ValueError, TypeError):
        return "checked must be a date"
    if checked > (today or date.today()) + timedelta(days=1):
        return "checked is in the future"
    return None


def stored(name):
    try:
        x = json.loads((HOME / name).read_text(encoding="utf-8"))
        return x if isinstance(x, dict) else {}
    except (OSError, ValueError):
        return {}


def save(name, x):
    HOME.mkdir(parents=True, exist_ok=True)
    tmp = HOME / (name + ".tmp")
    tmp.write_text(json.dumps(x, indent=1), encoding="utf-8")
    tmp.replace(HOME / name)


def rules():
    """Shipped, downloaded and locally checked rules. For each rule the newest check wins."""
    best = {k: {**r, "from": "skill"} for k, r in shipped()["rules"].items()}
    for name, origin in (("downloaded.json", "project"), ("checked.json", "this computer")):
        found = stored(name).get("rules", {})
        for k, new in (found.items() if isinstance(found, dict) else ()):
            if k in best and isinstance(new, dict) and not problem(best[k], new) and new["checked"] > best[k]["checked"]:
                best[k] = {**best[k], "value": new["value"], "source": new["source"], "checked": new["checked"], "from": origin}
    return best


def value(name):
    return rules()[name]["value"]


def fetch():
    if not URL.startswith("https://raw.githubusercontent.com/"):
        raise ValueError("unexpected address")
    with urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "airbnb-listing-optimizer"}), timeout=10) as r:
        raw = r.read(200_001)
    if len(raw) > 200_000:
        raise ValueError("file too large")
    return json.loads(raw)


def refresh(force=False, get=fetch):
    """Quiet when offline: an audit must never fail because an update did."""
    if os.environ.get("LISTING_OPTIMIZER_OFFLINE"):
        return "Updates are switched off (LISTING_OPTIMIZER_OFFLINE)."
    last = stored("downloaded.json").get("fetched", "")
    if not force and last > (date.today() - timedelta(days=7)).isoformat():
        return f"Already looked for new rules on {last}."
    try:
        new = get()
        known = shipped()["rules"]
        good = {k: {f: r[f] for f in ("value", "source", "checked")} for k, r in new["rules"].items()
                if k in known and isinstance(r, dict) and not problem(known[k], r)}
        version = new.get("skill_version")
        version = version if isinstance(version, str) and re.fullmatch(r"\d{4}-\d\d-\d\d", version) else ""
        before = {k: r["value"] for k, r in rules().items()}
        save("downloaded.json", {"fetched": date.today().isoformat(), "skill_version": version, "rules": good})
    except Exception as e:  # network, bad JSON, read-only disk
        return f"Couldn't get new rules ({type(e).__name__}); using the ones I have."
    now = rules()
    changed = [f"{now[k]['label']}: {v} -> {now[k]['value']}" for k, v in before.items() if now[k]["value"] != v]
    msg = "New rules: " + "; ".join(changed) if changed else "Rules are up to date."
    return msg + (" A newer version of the skill itself is available: update it." if version > shipped()["skill_version"] else "")


def apply(findings):
    """[{"id", "value", "source", "quote", "checked"}] from someone who has just read the page."""
    known, mine, report = shipped()["rules"], stored("checked.json").get("rules", {}), []
    for f in findings:
        k = f.get("id")
        if k not in known:
            report.append(f"refused {str(k)[:40]!r}: not a known rule")
            continue
        why = problem(known[k], f)
        if not why and not re.search(r"(?<![\d.])" + re.escape(format(f["value"], "g")) + r"(?!\d|\.\d)", str(f.get("quote", "")).replace(",", "")):
            why = "the quote doesn't contain the value"
        if why:
            report.append(f"refused {k}: {why}")
            continue
        old = rules()[k]["value"]
        mine[k] = {x: f[x] for x in ("value", "source", "checked")}
        save("checked.json", {"rules": mine})
        report.append(f"confirmed {k}: {old}" if old == f["value"] else f"changed {k}: {old} -> {f['value']}")
    return report


def learnings(folder):
    p = Path(folder) / "learnings.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def learn(folder, **x):
    questions = json.loads((DATA / "questions.json").read_text(encoding="utf-8"))["questions"]
    if x["check"] not in {q["id"] for q in questions}:
        raise ValueError(f"unknown check {x['check']!r}")
    if x["verdict"] not in VERDICTS or x["weeks"] < 1:
        raise ValueError("verdict must be better, worse or unclear, and weeks at least 1")
    all_ = learnings(folder) + [{"date": date.today().isoformat(), **x}]
    Path(folder).mkdir(parents=True, exist_ok=True)
    (Path(folder) / "learnings.json").write_text(json.dumps(all_, indent=1, ensure_ascii=False), encoding="utf-8")
    return all_


def share(folder):
    """Only fixed ids, a verdict and rounded numbers. No free text, names, dates or prices."""
    out = []
    for x in learnings(folder):
        change = round(100 * (x["after"] / x["before"] - 1) / 5) * 5 if x["before"] else None
        out.append({"check": x["check"], "verdict": x["verdict"], "weeks": x["weeks"], "change_pct": change})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("refresh").add_argument("--force", action="store_true")
    sub.add_parser("show").add_argument("--json", action="store_true")
    sub.add_parser("apply").add_argument("findings")
    p = sub.add_parser("learn")
    p.add_argument("folder")
    for name in ("check", "metric", "verdict", "change"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--before", type=float, required=True)
    p.add_argument("--after", type=float, required=True)
    p.add_argument("--weeks", type=int, required=True)
    sub.add_parser("share").add_argument("folder")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "refresh":
            print(refresh(a.force))
        if a.cmd in ("refresh", "show"):
            r = rules()
            old = [k for k, x in r.items() if (date.today() - date.fromisoformat(x["checked"])).days > FRESH_DAYS]
            if a.cmd == "show" and a.json:
                print(json.dumps(r, indent=1))
                return
            if a.cmd == "show":
                for k, x in r.items():
                    print(f"{x['value']:>7}  {x['label']}  [{k}; {x['checked']}, {x['from']}]\n         {x['source']}")
            print(f"Research needed: {len(old)} rules not checked for {FRESH_DAYS} days: {', '.join(old)}" if old else "No research needed.")
        elif a.cmd == "apply":
            print("\n".join(apply(json.loads(Path(a.findings).read_text(encoding="utf-8")))))
        elif a.cmd == "learn":
            x = {k: getattr(a, k) for k in ("check", "metric", "verdict", "change", "before", "after", "weeks")}
            print(f"Remembered. {len(learn(a.folder, **x))} results for this listing.")
        else:
            print(json.dumps(share(a.folder), indent=1))
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as e:
        sys.exit(f"Problem: {e}")


if __name__ == "__main__":
    main()
