---
name: make-connections
description: "Deep Sleep module, stage 6 (REM association): connect weakly linked current pages, related pages that never link each other, wiki concepts and the code that implements them, and related memories, each link justified by a shared fact. Invoked by the deep-sleep skill during a sleep run; not a standalone entry point."
---

# Make connections: REM association

Input: `python $Helper show --snapshot $Run/before.json --section connect`
(helper at `../deep-sleep/scripts/sleep.py`):

- `below_expected`: current pages with fewer content links in than expected.
- `related_unlinked`: page pairs sharing many distinctive terms with no link either way.
- `code_mentions`: code symbols named in a page (from the graph's code nodes) whose
  source file the page never links.
- `orphans`, `unreachable_from_index`: pages nothing reaches.

For each, read both ends and draft a link only when a reader of one page would need
the other. State the shared fact in the item's `reason` and quote it from both pages.

| Finding | Draft |
|---|---|
| Weakly linked current page | One or two links from the pages that discuss its subject, in their See Also or at the sentence that names it |
| Related pair, no link | See Also links, one or both directions |
| Concept with unlinked code | An "Implemented in" line with relative links to the source files (current articles only, at most five per page) |
| Orphan or unreachable page | An index row (see repair-references) plus one contextual link |
| Related memories | `[[name]]` links between them |

Rules:
- Similarity and link counts nominate; they never justify a link alone.
- Never invent a relationship, and never add edges to the graph: the graph picks up
  wiki links at its next refresh.
- Historical pages need only their index entry. Do not wire them into current pages
  unless a current claim depends on them.
- One item per source page, so the human can approve pages selectively.
