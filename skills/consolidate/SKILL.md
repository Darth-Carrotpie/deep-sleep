---
name: consolidate
description: "Deep Sleep module, stage 3 (systems consolidation): restructure history-buried pages to current-first and history-last, add section maps to long pages, propose index lanes and split multi-fact memories. Moves text verbatim; adds no new facts. Invoked by the deep-sleep skill during a sleep run; not a standalone entry point."
---

# Consolidate: from episodes to knowledge

Input: `python $Helper show --snapshot $Run/before.json --section history --limit 5`
(helper at `../deep-sleep/scripts/sleep.py`). Each entry lists the page's H2
sections with word counts, which are history (checkpoint, history, change record,
superseded, outdated), whether history comes first, and the history share.

Draft per page, in priority order (history-first pages, then the largest history
share, then pages over 5,000 words):

1. **Current first, history last** ([layout](../deep-sleep/references/layouts.md#consolidated-article-current-first-history-last)):
   move history sections and stray `Status: Outdated` blocks, verbatim, under a final
   `## History`, demoted one level. Add a two-to-five-sentence opening summary built
   only from sentences already on the page.
2. **Section map** for pages over about 5,000 words: a `## Contents` list of the H2
   anchors.
3. **Index lanes** where a topic or the planning index mixes page kinds or exceeds
   about 15 rows: `##` lane sections inside the existing index, through an `index`
   write. Per-topic sub-index files and wiki forks are postponed (see DEV-NOTES).
4. **Memory:** split a memory file holding several facts into one file per fact, with
   one index line each.

Rules:
- Verbatim moves only. Paraphrasing history, merging checkpoints or "tidying"
  wording is out of scope: that changes evidence.
- Keep heading text so anchors survive. Check inbound anchors
  (`show --section refs` and the page's `inbound`) before touching a heading.
- Do not refresh `Updated` for a pure restructure.
- Keep one item per page, so the human can approve pages selectively.
- Draft at most five pages per run unless the human asks for more: consolidation
  diffs are large to review. List the rest as candidates.
- Before freezing, check the staged page with `git diff --no-index --word-diff`
  against the original: every removed line must reappear.
