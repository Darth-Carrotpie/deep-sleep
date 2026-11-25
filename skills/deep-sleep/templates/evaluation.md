# Deep Sleep Evaluation: {YYYY-MM-DD}

> Sources: [Report]({date}-report.md); [Sleep index](index.md)
> Archived: {YYYY-MM-DD}

**Verdict: {Rested | Restless | Nightmare}.** {One sentence why.}

Evaluated `{base}..sleep/{date}` in a separate context, given only the run files
listed below. No knowledge was edited by the evaluation.

## Integrity

| Check | Result |
|---|---|
| Changed files within approved writes (`compare`) | |
| Raw files unchanged | |
| Log entries preserved across live logs and segments | |
| Seals verify (`wiki_log.py --verify`) | |
| Evidence checker: new errors or suspects | |
| New broken links or anchors | |

## Fidelity

`vanished` lines: {count}; each explained by an approved item? {list exceptions}.
Sampled hunks: {n}, meaning changed in: {none / list}.

## Recall test

| # | Question (from the base) | Base answer | Answer after | Same? | Words read before → after |
|---|---|---|---|---|---|

## Efficiency

| Metric | Before | After | Change | Matches the report? |
|---|---:|---:|---:|---|

## Defects and advice

{Defects with the item ID and the fix (revert the commit, or a follow-up item).
Advice for the next sleep, one line each.}
