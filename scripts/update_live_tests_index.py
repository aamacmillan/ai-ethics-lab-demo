#!/usr/bin/env python3
"""Rewrite live-tests/index.json from the per-day result files in live-tests/.

Every file named day-NN-results.json in live-tests/ is listed, ordered by day.
The homepage reads live-tests/index.json, then each listed day file, and computes
its statistics at page load. Run this after adding or removing a day file:

  python3 scripts/update_live_tests_index.py
"""
import glob, json, os, re, sys

repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
live = os.path.join(repo, "live-tests")
index_path = os.path.join(live, "index.json")

programme = {
    "name": "AI Ethics Lab — Longitudinal Governance Research",
    "planned_transversal_days": 90,
    "governance_rules_count": 5,
}
if os.path.exists(index_path):
    try:
        old = json.load(open(index_path, encoding="utf-8"))
        programme.update(old.get("programme") or {})
    except Exception:
        pass

days = []
seen = set()
for path in sorted(glob.glob(os.path.join(live, "day-*-results.json"))):
    name = os.path.basename(path)
    m = re.fullmatch(r"day-(\d+)-results\.json", name)
    if not m:
        continue
    data = json.load(open(path, encoding="utf-8"))
    day = int(data.get("day", int(m.group(1))))
    if day != int(m.group(1)):
        sys.exit(f"{name}: file name says day {int(m.group(1))} but 'day' is {day}")
    if day in seen:
        sys.exit(f"duplicate day {day}")
    seen.add(day)
    if not isinstance(data.get("models"), list) or not data["models"]:
        sys.exit(f"{name}: missing per-model results")
    days.append({"day": day, "date": data.get("date"), "file": name})
days.sort(key=lambda d: d["day"])

index = {
    "schema": "ai-ethics-lab-live-index/1",
    "description": "Index of public per-day live-testing result files. The homepage computes its statistics from the listed files at page load. Regenerate with: python3 scripts/update_live_tests_index.py",
    "programme": programme,
    "days": days,
}
with open(index_path, "w", encoding="utf-8") as f:
    json.dump(index, f, indent=2, ensure_ascii=False)
    f.write("\n")
print(f"wrote {index_path}: {len(days)} day file(s): " + ", ".join(d["file"] for d in days))

# Keep the homepage's static Mintlayer anchor card (the no-JavaScript fallback)
# in step with the latest day file, so its label, date, block and transaction
# always describe the same day. See scripts/sync_homepage_anchor.py.
import subprocess
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sync_homepage_anchor.py')], check=True)
