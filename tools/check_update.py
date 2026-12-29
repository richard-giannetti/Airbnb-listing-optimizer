#!/usr/bin/env python3
"""Decide whether a change is safe to merge without a person reading it.

  python3 tools/check_update.py origin/main

Safe means: the only changed file is data/rules.json, and in it only the value, source or check date of rules
that already exist, inside their limits, sourced from airbnb.com. Everything else is text or code
that runs on other people's computers, so a person reads it first. Exit code 0 = safe, 1 = needs a person.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = "skills/airbnb-listing-optimizer/data/rules.json"
sys.path.insert(0, str(ROOT / "skills/airbnb-listing-optimizer/scripts"))
import knowledge  # noqa: E402

OPEN = {"value", "source", "checked"}


def reasons(files, old, new):
    out = [f"{f} changed" for f in files if f != RULES]
    if {k: v for k, v in old.items() if k != "rules"} != {k: v for k, v in new.items() if k != "rules"}:
        out.append("something outside the rules changed")
    if set(old["rules"]) != set(new["rules"]):
        out.append("a rule was added or removed")
    for k in set(old["rules"]) & set(new["rules"]):
        a, b = old["rules"][k], new["rules"][k]
        if {x: v for x, v in a.items() if x not in OPEN} != {x: v for x, v in b.items() if x not in OPEN}:
            out.append(f"{k}: limits or label changed")
        why = knowledge.problem(a, b)
        if why:
            out.append(f"{k}: {why}")
        elif b["checked"] < a["checked"]:
            out.append(f"{k}: check date went backwards")
        elif a["value"] != b["value"] and b["checked"] == a["checked"]:
            out.append(f"{k}: new value without a new check date")
    return out


def main():
    base = sys.argv[1] if len(sys.argv) == 2 else sys.exit(__doc__)
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    start = git("merge-base", base, "HEAD").strip()
    if git("status", "--porcelain").strip():
        sys.exit("Commit everything first.")
    files = git("diff", "--name-only", "--no-renames", start, "HEAD").split("\n")[:-1]
    if not files:
        sys.exit("Nothing changed.")
    out = reasons(files, json.loads(git("show", f"{start}:{RULES}")), json.loads(git("show", f"HEAD:{RULES}")))
    print("Needs a person:\n  " + "\n  ".join(out) if out else "Safe: only checked values, sources and dates changed.")
    sys.exit(1 if out else 0)


if __name__ == "__main__":
    main()
