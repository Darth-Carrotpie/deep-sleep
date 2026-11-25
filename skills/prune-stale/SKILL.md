---
name: prune-stale
description: "Deep Sleep module, stage 2 (synaptic downscaling): find entry points, status openings, claims and memories that newer records have superseded, and draft retire or mark items without deleting history. Invoked by the deep-sleep skill during a sleep run; not a standalone entry point."
---

# Prune stale: synaptic downscaling

Weaken what misleads; keep what records. Input: `python $Helper show --snapshot $Run/before.json --section stale`
(helper at `../deep-sleep/scripts/sleep.py`) plus pages the survey flagged.

Each candidate shows stale-status phrases from the page opening, the later log
events that mention it (any later activity for one-shot prompts), and newer prompts.
These are nominations. For each, read the opening and the cited later events, then
decide:

| Finding | Draft |
|---|---|
| False positive: the page is the current entry point | No item; note why in the report's "Retained on purpose" |
| Consumed prompt or handoff that still instructs | Retire it ([layout](../deep-sleep/references/layouts.md#retired-page)) and move its index row to a historical lane |
| Opening states a status a later record contradicts | Add a dated status note under the title naming the superseding record; body unchanged |
| A claim superseded by a newer source | Mark it with the wiki's `Status: Outdated` block, in place |
| Plan delivered but still Approved | Candidate only: "ask the human to Close", with evidence. Never close it |
| Memory fact contradicted by the current state | Update the memory file; delete only when it is wrong, never merely old |
| Memory index hook disagrees with the file | Rewrite the hook line |

Rules:
- Cite both sides: the stale words (path:line) and the superseding record.
- Implementation, verification, human acceptance and closure are different states.
  Never upgrade one into another.
- Age, length and few links are not evidence of staleness.
- Retirement keeps the body and the file path, so links keep working.
- Stage the full new file content for each `replace`, and the edited index for each
  `index` write, under `$Run/staged/<ID>/`.
