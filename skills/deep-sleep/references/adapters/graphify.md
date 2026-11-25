# Graphify adapter

A Graphify graph is derived. Inspect it by reading its JSON directly: `graphify
query` can write cache stamps even when it looks read-only. Never run Graphify's
wiki or Obsidian export over a canonical wiki.

The helper's `graphs` section reports, per graph:

- **Freshness:** stored input hashes (`handoff-audit.json`) against current bytes,
  missing inputs, wiki pages never indexed. Without stored hashes freshness is
  `unknown`, never "fresh".
- **Integrity:** duplicate IDs, dangling edges, isolated nodes, loops, edges without
  confidence labels, nodes without a source file. Zero dangling edges in the export
  does not prove nothing was lost during extraction; read `extraction_health`.
- **Labels:** duplicate community names (an unrun or failed labelling step).
- **Weight:** generated files tracked in Git. Report it; untracking is the project's
  decision, never a sleep item unless the human asks.

A refresh is a `native` item: `writes: {"graphify-out/": "native"}` and a `command`
taken from the project's own builder (read it first: an offline builder, or
`/graphify <root> --update`). State the scope and exclusions, whether it calls a
model provider (cost), the expected limits, and that it runs after approved wiki
items so the graph reflects them. After the refresh, run the project's checker and
record its output. A failed refresh leaves the item incomplete and the graph stale.
Never force past Graphify's shrink guard.
