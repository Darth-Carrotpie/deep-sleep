---
name: deep-sleep
description: "Gated maintenance of a project's recorded knowledge: an LLM wiki (karpathy-llm-wiki), a Graphify graph and agent memory. Audits for stale or misleading entry points, history-buried articles, evidence and reference errors, weak connections and log/graph clutter; proposes exact changes; applies only human-approved items, one commit each, on a separate sleep branch; then an independent evaluator judges the result. Use when the user asks to run deep sleep, audit, tidy or consolidate the knowledge base, prune stale wiki or memory records, rotate wiki logs, or check knowledge health. Not for researching missing knowledge."
---

# Deep Sleep

Sleep consolidates what was learned during the day, prunes what is no longer
needed, clears waste, and wakes rested. Deep Sleep does the same for knowledge a
project has already recorded. It never researches missing knowledge: gaps go to
research skills.

| Sleep stage | Module | What it does to knowledge |
|---|---|---|
| Falling asleep, replay | `deep-sleep:survey` | Baseline, scope, what changed since the last sleep, sleep pressure |
| Synaptic downscaling | `deep-sleep:prune-stale` | Retire consumed entry points, mark superseded claims and memories |
| Systems consolidation | `deep-sleep:consolidate` | Current state first, history last; section maps, index lanes |
| Error correction | `deep-sleep:repair-evidence` | Evidence-checker errors and fidelity suspects |
| Error correction | `deep-sleep:repair-references` | Links, anchors, index drift, unindexed pages, memory pointers |
| REM association | `deep-sleep:make-connections` | Weakly linked pages, related-but-unlinked pages, code-doc links |
| Waste clearance | `deep-sleep:clear-waste` | Log rotation, graph freshness and refresh, generated-output hygiene |
| Waking | `deep-sleep:wake` | Apply approved items on the sleep branch, verify, report, journal |
| "Did you sleep well?" | `deep-sleep:slept-tight` | Independent evaluation in a fresh context |

## Hard rules

1. **Gate.** A sleep request authorizes inspection, run files and a proposal. Every
   change to existing knowledge, including index rows, log entries, rotation, graph
   refresh and memory edits, waits for the human's explicit approval of item IDs.
   Silence, a good score or an upstream skill's auto-fix permission is not approval.
   Accept selective approval; unselected items stay pending in the journal.
2. **Never destroy.** Move, seal, retire or mark. Raw evidence is immutable. Only
   derived output may be regenerated. Wrong memories may be deleted when approved.
3. **Authority.** Edit canonical sources, regenerate derived ones, write through
   native helpers (`wiki_log.py`, `wiki_index.py`, the graph builder).
4. **Separate branch.** Approved items land on `sleep/<date>`, one commit per item,
   so the human can still merge all, cherry-pick some or revert one. Never commit to
   the working branch, merge, push or publish unless the human asks.
5. **Measured and honest.** Same scope before and after. Report structural and
   semantic coverage separately. Never claim a number you did not measure; never
   claim an unverified refresh, seal or check passed.
6. **Bounded.** Work in packets (`show --limit`). Never load a whole wiki or graph
   into one prompt. Incremental by default; full sweep when due.
7. **No gap research.** A missing concept is not an issue here; a broken reference
   to an existing record is.

## Paths

- `$Helper` = `scripts/sleep.py` in this skill's folder (Python 3.9+, stdlib only).
  Modules call the same helper. Run `python $Helper -h` for commands.
- `$Root` = the project. `$Run` = the run folder from `init`, inside the Git dir, so
  run files are never tracked. Keep every snapshot, draft and proposal there.
- `$Wiki` = the installed karpathy-llm-wiki skill's `scripts/` folder, found through
  the session's skill catalog or plugin install path. Rotation needs a version whose
  `wiki_log.py --help` lists `--rotate`; otherwise rotation items stay `candidate`.
- Memory: the project's agent memory folder when one exists (Claude Code auto-memory).

## The cycle

1. **Survey.** Load `deep-sleep:survey`. It creates `$Run`, picks incremental or
   full mode, snapshots `before.json`, reads the journal and carried-over items, and
   records authority (index, planning index, roadmap). If pressure is low and the
   human did not insist, report that and stop.
2. **NREM modules,** in this order, each drafting items into `$Run/draft.json`
   following [proposal format](references/proposal-format.md): `prune-stale`,
   `consolidate`, `repair-evidence`, `repair-references`, `make-connections`,
   `clear-waste`. Skip a module whose findings are empty and say so. Later modules
   must not redo an earlier module's item; add `depends_on` instead.
3. **Close the draft.** When any item will change wiki pages, add a final item that
   appends one `maintenance` entry to `wiki/log.md` (mode `append`), depending on the
   others, and naming the item IDs so the log reads without the report. Stage every ready item's new content under `$Run/staged/<ID>/<path>`.
4. **Freeze and present.** `python $Helper propose --root $Root --draft $Run/draft.json --out $Run/proposal.json`
   prints the proposal hash and an approval checklist. Show the human: measured
   scope, key findings, the checklist, and diffs (`python $Helper diff ...`) for the
   items they will judge. Ask for selective approval in one plain question and stop.
5. **Wake.** After a real human reply, load `deep-sleep:wake`. It records the exact
   approval, applies the selection on `sleep/<date>`, verifies and writes the report.
6. **Evaluate.** Load `deep-sleep:slept-tight` and follow it: a fresh agent, which does
   not inherit this conversation, judges the sleep. Add its evaluation to the branch.
7. **Journal.** Save results only (no diffs, no file contents) to the memory journal:
   see [journal template](templates/journal.md). Tell the human the branch, the commit
   per item, the verdict, and the merge/cherry-pick/revert commands.

## Modes

- **Incremental (default):** `--since <last sleep date>`. Review pages changed since
  then first (`show --section pages` orders them first), plus every finding the
  helper raises anywhere. Carried-over pending items are re-validated.
- **Full sweep:** first run, every fourth run, after a major restructure, or when the
  human asks. Every page gets a ledger disposition, including "not semantically reviewed".

## Outputs

| Output | Where | Tracked |
|---|---|---|
| Snapshots, draft, proposal, staged files, approval, evaluation draft | `$Run` | Never |
| Report and evaluation | `wiki/sleep/<date>-report.md`, `-evaluation.md` on the sleep branch | Only if merged |
| Sleep sub-index | `wiki/sleep/index.md` (registering it in `wiki/index.md` is itself an item) | Only if merged |
| Journal | Agent memory, `deep-sleep-journal` | Memory |

References: [adapter contract](references/adapter-contract.md) · adapters for
[wiki](references/adapters/wiki.md), [Graphify](references/adapters/graphify.md),
[memory](references/adapters/memory.md) · [metrics](references/metrics.md) ·
[layouts](references/layouts.md) · [proposal format](references/proposal-format.md).
