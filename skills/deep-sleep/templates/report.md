# Deep Sleep Report: {YYYY-MM-DD}

> Sources: [Sleep index](index.md); {links to the main pages the items touched}
> Archived: {YYYY-MM-DD}

## Outcome

{Two or three sentences: mode (incremental since {date} or full), what was applied,
what stays pending, the slept-tight verdict.}

Branch `sleep/{date}` from `{base commit}`. Applied {n} of {m} ready items; {k}
candidates need decisions. Nothing was merged or pushed.

## Measurements

Same scope before and after: {exclusions}. Structural coverage: {all pages scanned}.
Semantic coverage: {pages read in full / pages read at opening only / not read}.

| Metric | Before | After | Change |
|---|---:|---:|---:|
| current_truth_share | | | |
| stale_candidates | | | |
| history_first_pages | | | |
| broken_links / broken_anchors | | | |
| index_drift / unindexed_pages | | | |
| live_log_words | | | |
| graph_changed_inputs | | | |
| evidence checker: suspects / errors | | | |

## Items

| ID | Module | Item | Decision | Commit |
|---|---|---|---|---|
| DS-01 | prune-stale | {title} | Applied / Rejected: {reason} / Pending / Candidate | `{sha}` |

Approval: "{the human's exact words}" ({local time}).

## Retained on purpose

{Records that looked weak or old but keep their value, with the reason. Age, length
and few links alone are never reasons to remove anything.}

## Not verified

{Checks not run, limits of the heuristics, native checks that failed, anything a
reader must not assume.}

## Next sleep

{Pending and candidate items carried over; when the next full sweep is due; what the
evaluator recommended.}
