---
name: clear-waste
description: "Deep Sleep module, stage 7 (waste clearance): rotate large wiki logs into sealed segments, propose a native graph refresh when the graph is stale, and report generated-output weight. Invoked by the deep-sleep skill during a sleep run; not a standalone entry point."
---

# Clear waste: glymphatic clearance

Inputs: `show --section logs` and `show --section graphs` (helper at
`../deep-sleep/scripts/sleep.py`).

## Logs

Each live log shows entries, words, months, operations, seals and a rotation
suggestion: the cutoff is the first day of the month `--keep-days` (default 30)
before the run date, and rotation is called worthwhile when the live log exceeds
5,000 words and at least 20 entries would move.

Draft one `rotate` item per worthwhile log:

```json
{"writes": {"wiki/log.md": "rotate", "wiki/log-sealed-2026-11-01.md": "rotate"},
 "rotate_before": "2026-11-01"}
```

- Requires an installed karpathy-llm-wiki whose `wiki_log.py --help` lists
  `--rotate`. Otherwise keep the item `candidate` and say why.
- Rotation moves entries verbatim into an immutable segment and records its SHA-256
  in the live log's header. Nothing is summarised or deleted.
- The cutoff must be later than the log's newest seal. Prefer month or quarter
  boundaries. Keep at least the current month live.
- Order: rotate before the run's own `maintenance` append, so that entry stays live.
- `bad_seals` above zero is an integrity finding: report it and stop rotating that log.

## Graph

When `freshness` is `stale` or wiki pages are missing from the graph, draft one
`native` refresh item following the [Graphify adapter](../deep-sleep/references/adapters/graphify.md):
the project's own build command, scope, whether it calls a model provider, and
`depends_on` every approved wiki item. Duplicate community labels, extraction
losses and tracked generated output are report lines, not items, unless the human
asks for a change.

## Other waste

Stray temporary files in knowledge folders, editor state or caches committed by
mistake: report them with their paths. Untracking or deleting them is the
project's decision.
