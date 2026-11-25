# Development notes

Decisions taken while designing Deep Sleep, and what was deliberately left for later.

## Postponed

| Idea | Why later | Trigger to revisit |
|---|---|---|
| External evidence convention (`External-Raw:` with URL and pinned commit) | Changes the llm-wiki contract and its evidence checker | A project keeps external raw links that the checker always reports |
| Per-topic `index.md` sub-indexes | Changes the llm-wiki contract (only planning has its own index) | Index lanes stop being enough: a topic over about 40 rows |
| Wiki forks | No case yet with a second audience or authority | A distinct audience needs a separate truth; needs owner, lineage and a reconciliation policy |
| More adapters: Obsidian vaults, ADR folders, instruction files (CLAUDE.md / AGENTS.md drift), Notion or Confluence through MCP (read-only, proposals as comments), RAG and vector indexes (embeddings against source hashes) | Initial scope is wiki, Graphify and memory | A project asks for one; each is a reference file plus checks |
| Scheduled sleep (routine or cron) | Needs unattended approval handling; the gate needs a human | Sleep pressure proves reliable over several runs |
| Parallel packet fan-out for very large wikis | Not needed below a few hundred pages | A run cannot finish one full sweep in a session |

## To be decided (reported only, no adapter yet)

Found in the first project audited; Deep Sleep reports them and changes nothing:

- Instruction files that disagree, for example an `AGENTS.md` overwritten by a
  vendored kit while `CLAUDE.md` holds the project's rules.
- Binding contracts or evidence kept under `tmp/` instead of `raw/` or the wiki.
- Editor state tracked in Git (`.obsidian/workspace.json`).
- Untracking generated graph caches: the project's decision.

## Discarded

| Idea | Reason |
|---|---|
| "Dreaming": generating hypotheses about knowledge gaps | That is research, not maintenance |
| Auto-applying "safe" fixes without approval | Breaks the gate, which is the point of the skill |
| One global freshness percentage | No honest denominator; replaced by defined metrics |

## Known limits of the helper

- Stale detection is phrase-based on page openings plus later log activity. It
  nominates; the agent reads and decides. One-shot prompts are always nominated once
  later activity exists.
- Related-page similarity uses the 40 highest TF-IDF terms per page. A densely
  linked wiki may produce no suggestions, which is a valid result.
- Anchors use GitHub-style slugs.
- Graph freshness needs `handoff-audit.json` input hashes; without them it is `unknown`.
- Memory staleness is judgement: the helper checks structure only.
- `vanished` misses a removed line whose text survives in another changed file
  (shared boilerplate across pages). Sampled hunk review covers that gap.
- The llm-wiki `wiki_index.py` refuses a global index that holds external URL rows
  ("expected a relative article path"). Such an index needs a hash-checked
  `replace` item instead of `index` mode until the wiki helper accepts them.

## Upstream dependency

Log rotation lives in the llm-wiki fork (`wiki_log.py --rotate`, `--verify`,
rotation-aware merge driver, evidence checker reading sealed segments). Deep Sleep
calls those helpers; it never rewrites a log itself.
