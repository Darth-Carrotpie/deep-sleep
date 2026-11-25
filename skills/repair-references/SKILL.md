---
name: repair-references
description: "Deep Sleep module, stage 5 (error correction): repair broken links and anchors, index rows that drift from page headers, pages missing from every index, and memory index pointers. Invoked by the deep-sleep skill during a sleep run; not a standalone entry point."
---

# Repair references

Input: `python $Helper show --snapshot $Run/before.json --section refs` and the
`memory` section (helper at `../deep-sleep/scripts/sleep.py`).

| Finding | Draft |
|---|---|
| Broken link | Exactly one file of that name elsewhere: fix the path. Otherwise report it |
| Broken anchor | Find the heading it meant (`git log -S"<old heading>"` shows renames): fix the link, or add an `<a id="old-anchor"></a>` stub at the renamed heading when several pages use it |
| Index `Updated` differs from the page | Set the index cell to the page's `Updated` (or `Archived`) |
| Index `Status` differs from a plan header | Set the index row from the plan header, never the reverse |
| Page in no index | Add a row in the right topic or lane; summary drawn from the page's opening |
| Index row to a missing file | Mark it `[MISSING]`; let the human decide |
| Memory: unindexed file, dangling pointer, unknown `[[link]]` | Add or fix the index line or link; describe the exact edit |

Rules:
- Index edits use `index` writes (applied through `wiki_index.py`). Stage the full
  edited index; group all rows for one index into one item per module.
- Links inside `wiki/` stay relative to the current file.
- Fragments are checked with GitHub-style slugs; confirm in the target page before
  changing a link that may render elsewhere.
- Graph freshness and pages missing from the graph belong to `clear-waste`.
