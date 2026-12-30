#!/usr/bin/env python3
"""Keep the homepage Mintlayer summary card in step with the latest published day.

The homepage script fills the "Anchored on Mintlayer" card from the latest
live-tests/day-NN-results.json when JavaScript runs. The static HTML fallback
(shown without JavaScript, and to anything that reads the raw page) used to be
edited by hand each day, and from Day 09 the record date and transaction ID
stopped being updated. This script rewrites every static anchor field from the
latest per-day result file, so the fallback always shows one day's matching
label, date, block height, transaction ID and explorer link.

It also checks that the latest per-day result file agrees with that day's
anchor receipt in the backend evidence repository, when the receipt is present.

Usage (from anywhere):
  python3 scripts/sync_homepage_anchor.py            # update index.html
  python3 scripts/sync_homepage_anchor.py --check    # verify only, exit 1 on drift

scripts/update_live_tests_index.py runs this automatically. Run it again as the
last step before committing a new day, after any manual homepage edits.
"""
import argparse, datetime, glob, json, os, re, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.environ.get("AI_ETHICS_LAB_BACKEND", "/workspace/ai-ethics-lab-backend")
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
EXPLORER = "https://babbage.explorer.mintlayer.org/tx/"


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def latest_day():
    index = json.load(open(os.path.join(REPO, "live-tests", "index.json"), encoding="utf-8"))
    days = sorted(index["days"], key=lambda d: int(d["day"]))
    if not days:
        sys.exit("live-tests/index.json lists no days")
    last = days[-1]
    data = json.load(open(os.path.join(REPO, "live-tests", last["file"]), encoding="utf-8"))
    if int(data["day"]) != int(last["day"]):
        sys.exit(f"{last['file']}: day number does not match the index")
    for k in ("label", "date", "anchor_block", "anchor_tx", "anchor_url", "anchor_network"):
        if data.get(k) in (None, ""):
            sys.exit(f"{last['file']}: missing {k}")
    if data["anchor_url"] != EXPLORER + data["anchor_tx"]:
        sys.exit(f"{last['file']}: anchor_url does not match anchor_tx")
    if not re.fullmatch(r"[0-9a-f]{64}", data["anchor_tx"]):
        sys.exit(f"{last['file']}: anchor_tx is not a 64-character transaction ID")
    return data


def check_receipt(day):
    n = int(day["day"])
    pattern = os.path.join(BACKEND, f"day-{n:02d}-*", "evidence", "anchor_receipt.json")
    hits = glob.glob(pattern)
    if not hits:
        return f"no backend anchor receipt found for Day {n:02d} (checked {pattern}); receipt check skipped"
    r = json.load(open(hits[0], encoding="utf-8"))
    problems = []
    if int(r["block_height"]) != int(day["anchor_block"]):
        problems.append(f"block {day['anchor_block']} on site vs {r['block_height']} in receipt")
    if r["txid"] != day["anchor_tx"]:
        problems.append(f"tx {day['anchor_tx']} on site vs {r['txid']} in receipt")
    if r.get("date") and r["date"] != day["date"]:
        problems.append(f"date {day['date']} on site vs {r['date']} in receipt")
    if problems:
        sys.exit(f"Day {n:02d} result file disagrees with {hits[0]}: " + "; ".join(problems))
    return f"Day {n:02d} result file matches {hits[0]}"


def set_dd(html, elem_id, inner):
    pat = re.compile(r'(<dd[^>]*\bid="' + re.escape(elem_id) + r'"[^>]*>)(.*?)(</dd>)', re.S)
    found = pat.findall(html)
    if len(found) != 1:
        sys.exit(f"expected one <dd id=\"{elem_id}\"> in index.html, found {len(found)}")
    return pat.sub(lambda m: m.group(1) + inner + m.group(3), html, count=1)


def sync(html, day):
    label = day["label"]
    block = str(day["anchor_block"])
    tx = day["anchor_tx"]
    net = day["anchor_network"]
    html = set_dd(html, "a-label", label)
    html = set_dd(html, "a-date", long_date(day["date"]))
    html = set_dd(html, "a-block", block)
    html = set_dd(html, "a-tx", tx)
    html = set_dd(html, "a-url", f'<a href="{EXPLORER}{tx}" target="_blank" rel="noreferrer">Inspect {label} transaction on {net} explorer</a>')
    # Hero panel: "Mintlayer testnet · Block N" and "Latest record: Day NN · date".
    pat = re.compile(r'(<dd id="rp-anchor">)([^<]*?)Block \d+')
    if len(pat.findall(html)) != 1:
        sys.exit("expected one hero anchor line (rp-anchor) in index.html")
    html = pat.sub(lambda m: m.group(1) + m.group(2) + "Block " + block, html, count=1)
    pat = re.compile(r'(<div class="rp-foot" id="rp-foot">Latest record: )Day \d+ · [^<]*(</div>)')
    if len(pat.findall(html)) != 1:
        sys.exit("expected one hero latest-record line (rp-foot) in index.html")
    html = pat.sub(lambda m: m.group(1) + f"{label} · {long_date(day['date'])}" + m.group(2), html, count=1)
    return html


def card_state(html):
    out = {}
    for i in ("a-label", "a-date", "a-block", "a-tx"):
        m = re.search(r'<dd[^>]*\bid="' + i + r'"[^>]*>(.*?)</dd>', html, re.S)
        out[i] = m.group(1).strip() if m else None
    m = re.search(r'<dd id="a-url"><a href="([^"]+)"', html)
    out["a-url"] = m.group(1) if m else None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="verify only; exit 1 if the card is out of step")
    a = ap.parse_args()
    day = latest_day()
    note = check_receipt(day)
    path = os.path.join(REPO, "index.html")
    before = open(path, encoding="utf-8").read()
    after = sync(before, day)
    state = card_state(after)
    expected = {"a-label": day["label"], "a-date": long_date(day["date"]), "a-block": str(day["anchor_block"]),
                "a-tx": day["anchor_tx"], "a-url": EXPLORER + day["anchor_tx"]}
    if state != expected:
        sys.exit(f"card check failed: {state} != {expected}")
    if a.check:
        if before != after:
            print("DRIFT: homepage static anchor card does not match the latest day file", card_state(before))
            sys.exit(1)
        print(f"OK: homepage anchor card shows {day['label']} · {long_date(day['date'])} · block {day['anchor_block']} · {day['anchor_tx']}; {note}")
        return
    if before != after:
        open(path, "w", encoding="utf-8").write(after)
        print(f"updated homepage anchor card to {day['label']} · {long_date(day['date'])} · block {day['anchor_block']} · {day['anchor_tx']}")
    else:
        print(f"homepage anchor card already current: {day['label']} · {long_date(day['date'])} · block {day['anchor_block']}")
    print(note)


if __name__ == "__main__":
    main()

