# Agent memory adapter

For a file-based agent memory such as Claude Code auto-memory: one fact per file
with `name`/`description`/`type` frontmatter, and `MEMORY.md` holding one pointer
line per file. Pass the folder to `scan --memory <folder>`.

The `memory` section reports unindexed files, dangling index pointers, `[[links]]`
to unknown names, files over 4 KB (likely several facts) and missing frontmatter.
Judge staleness yourself: compare each index hook with the file's description and
body, and each fact with the current project state you surveyed.

Memory edits are sleep items like any other. The memory folder is outside the
repository, so these items are applied directly (not on the sleep branch) after
approval, and the report lists them. Mode `replace`/`create` does not apply outside
`$Root`: describe the exact edit in `change`, keep `writes` empty, set `state:
ready` and `outside_repo: true`. `apply` lists it for manual application; apply it
by hand after approval and quote it in the report.

The Deep Sleep journal lives here too: `deep-sleep-journal.md`, results only. See
[the journal template](../../templates/journal.md).
