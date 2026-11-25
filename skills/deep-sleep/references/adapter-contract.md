# Adapter contract

Deep Sleep treats every knowledge store as nodes, edges, authority, lifecycle
markers, a journal and native writers. An adapter is a short reference file
answering six questions, plus helper code only when the generic scan cannot answer
one. There is no plugin framework.

| # | Question | Wiki | Graphify | Agent memory |
|---|---|---|---|---|
| 1 | How are nodes listed? | `wiki/**/*.md`, `raw/**` | `graph.json` nodes | `*.md` in the memory folder |
| 2 | How is a node fingerprinted? | SHA-256 of bytes | stored input hashes in `handoff-audit.json` | SHA-256 of bytes |
| 3 | How are edges written? | Markdown links, Raw fields | `links`/`edges` with confidence | `[[name]]` links, `MEMORY.md` pointers |
| 4 | What is canonical, derived, immutable? | wiki canonical; raw immutable; sleep reports archive | entirely derived | canonical, agent-owned |
| 5 | How does a node say it is current or old? | `Updated`, `Plan status`, `Archived`, `Retired`, `Status: Outdated` | input hash freshness | frontmatter, index hook |
| 6 | Which writers must be used? | `wiki_log.py`, `wiki_index.py` | the project's graph builder | the agent's memory rules |

## Rules every adapter keeps

1. Never destroy: move, seal, retire or mark. Delete only regenerable output, or a
   memory the human approved as wrong.
2. Edit the canonical layer; regenerate the derived layer; never touch evidence.
3. Write through the store's native writers and merge helpers.
4. Proposal, selective approval, then the sleep branch, one commit per item.
5. Same-scope measurements before and after.
6. Bounded packets; incremental since the last sleep, full sweep when due.
7. Structural and semantic coverage reported separately.

Adding an adapter: write `references/adapters/<name>.md` answering the six questions
and naming its checks per module. Add scan code only for a check the generic
inventory cannot make. Postponed adapters are listed in the repository's DEV-NOTES.
