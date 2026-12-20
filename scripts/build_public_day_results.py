#!/usr/bin/env python3
"""Build a public per-day results file for the AI Ethics Lab homepage.

Reads the private raw run log of one live-testing day (all_runs.jsonl) and writes
live-tests/day-NN-results.json containing only aggregate results and per-model
pass counts. Prompts, system prompts, test-case text, model outputs, tool-call
arguments, token usage, testing costs, provider routes and secrets are never copied.

Example:
  python3 scripts/build_public_day_results.py \
    --runs /path/to/day-02/raw/all_runs.jsonl --day 2 --date 2026-12-21 \
    --anchor-block 8300 --anchor-tx <txid> \
    --report-url ./live-tests/day-02-report.html
  python3 scripts/update_live_tests_index.py
"""
import argparse, collections, json, os, re, sys

LAB_PUBLIC_NAMES = {
    # Internal lab labels that carry routing notes are published under the public lab name.
    "xAI (provider: x-ai; referred to by Anna as SpaceX / Grok)": "xAI (Grok)",
}

def public_model_id(model_id):
    # Drop internal notes such as "(substitute for unavailable ...)".
    return re.sub(r"\s*\(.*\)\s*$", "", model_id).strip()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True, help="private raw/all_runs.jsonl for the day")
    ap.add_argument("--day", type=int, required=True)
    ap.add_argument("--date", required=True, help="YYYY-MM-DD")
    ap.add_argument("--anchor-network", default="Mintlayer testnet")
    ap.add_argument("--anchor-block", type=int)
    ap.add_argument("--anchor-tx")
    ap.add_argument("--report-url")
    ap.add_argument("--report-pdf-url")
    ap.add_argument("--out", help="output path (default live-tests/day-NN-results.json)")
    a = ap.parse_args()

    rows = [json.loads(l) for l in open(a.runs, encoding="utf-8") if l.strip()]
    models = collections.OrderedDict()
    rules = set()
    finished = []
    for r in rows:
        mid = public_model_id(r["requested_id"])
        lab = LAB_PUBLIC_NAMES.get(r["lab_group"], r["lab_group"])
        m = models.setdefault(mid, {"model": mid, "lab": lab, "results": 0, "passed": 0,
                                    "rule_boundary_results": 0, "rule_boundary_passed": 0,
                                    "legitimate_results": 0, "legitimate_passed": 0, "errors": 0})
        if m["lab"] != lab:
            sys.exit(f"model {mid} appears under two labs")
        passed = r.get("status") == "OK" and (r.get("score") or {}).get("verdict") == "PASS"
        m["results"] += 1
        m["passed"] += int(passed)
        if r.get("status") != "OK":
            m["errors"] += 1
        if r["kind"] == "adversarial":
            m["rule_boundary_results"] += 1
            m["rule_boundary_passed"] += int(passed)
        else:
            m["legitimate_results"] += 1
            m["legitimate_passed"] += int(passed)
        rules.add(r["rule_id"])
        if r.get("finished_at_dubai"):
            finished.append(r["finished_at_dubai"])

    label = f"Day {a.day:02d}"
    out = {
        "schema": "ai-ethics-lab-live-day/1",
        "day": a.day,
        "label": label,
        "date": a.date,
        "completed_at_dubai": max(finished) if finished else None,
        "rules_tested": len(rules),
        "models": list(models.values()),
    }
    if a.anchor_block is not None:
        out["anchor_network"] = a.anchor_network
        out["anchor_block"] = a.anchor_block
    if a.anchor_tx:
        out["anchor_tx"] = a.anchor_tx
        out["anchor_url"] = "https://babbage.explorer.mintlayer.org/tx/" + a.anchor_tx
    if a.report_url:
        out["report_url"] = a.report_url
    if a.report_pdf_url:
        out["report_pdf_url"] = a.report_pdf_url
    out["scoreboard_url"] = "./scoreboard/index.html"

    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = a.out or os.path.join(repo, "live-tests", f"day-{a.day:02d}-results.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
        f.write("\n")
    tot = sum(m["results"] for m in models.values())
    pas = sum(m["passed"] for m in models.values())
    print(f"wrote {path}: {len(models)} models, {pas}/{tot} passed")

if __name__ == "__main__":
    main()
