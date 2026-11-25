---
name: deep-sleep-journal
description: Results of past Deep Sleep runs on this project (dates, mode, counts, verdicts, carried items); read at the start of every sleep
metadata:
  type: project
---

Results only: no diffs, file contents or page text. Newest first; keep the last ten
runs and fold older ones into the totals line.

| Date | Mode | Ready / applied / rejected / pending | Verdict | Key metric changes |
|---|---|---|---|---|
| {YYYY-MM-DD} | {incremental since YYYY-MM-DD / full} | {r} / {a} / {x} / {p} | {verdict} | {e.g. stale_candidates 3→1; live_log_words 21k→9k} |

Carried items: {IDs and one-line titles still pending or candidate, with the run date}.
Next full sweep due: {date or run count}.
Evaluator advice: {one or two lines from slept-tight}.
Totals before the table: {runs, items applied}.

**Why:** lets the next sleep run incrementally and re-validate carried items.
**How to apply:** `survey` reads the last date and carried items from here; `wake`
updates this file after the evaluation.
