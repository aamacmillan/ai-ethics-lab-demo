# Live-testing results used by the homepage

The homepage (`index.html`) computes its headline statistics at page load:

1. It fetches `live-tests/index.json`, which lists the public per-day result files.
2. It fetches each listed `day-NN-results.json`.
3. It adds up the per-model counts in those files: models tested (distinct models),
   labs (distinct labs), total live test results, passed results, and days of testing.

No homepage file needs editing when a new day is added.

## Adding a new day (for example Day 02)

1. Build the public day file from that day's private raw run log:

   ```bash
   python3 scripts/build_public_day_results.py \
     --runs /path/to/day-02/raw/all_runs.jsonl --day 2 --date 2026-12-21 \
     --anchor-block <block> --anchor-tx <transaction id> \
     --report-url ./live-tests/day-02-report.html \
     --report-pdf-url ./live-tests/day-02-report.pdf
   ```

   This writes `live-tests/day-02-results.json` with aggregate and per-model pass
   counts only. It does not copy prompts, system prompts, test-case text, model
   outputs, token usage, testing costs, provider routes or secrets.
   The file can also be written directly, as long as it follows the same structure
   as `day-01-results.json` (`day`, `label`, `date`, `models` list with `model`,
   `lab`, `results`, `passed`, `rule_boundary_*`, `legitimate_*`).

2. Update the index from the day files present in `live-tests/`:

   ```bash
   python3 scripts/update_live_tests_index.py
   ```

3. Commit and push `live-tests/day-02-results.json` and `live-tests/index.json`.
   After GitHub Pages publishes, the homepage shows the new totals.

This is not fully automatic yet: the daily test run does not write the public day
file or update the index by itself. Steps 1 and 2 are two commands, and step 3 is
the publish.

`live-tests/summary.json` is an earlier hand-maintained summary. The homepage no
longer reads it.
