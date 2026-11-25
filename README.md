# Deep Sleep

Sleep is when a brain replays the day, consolidates what matters into long-term
memory, weakens what no longer helps, clears waste, and wakes rested. Deep Sleep
does the same for the knowledge a project has already recorded: an LLM wiki
([karpathy-llm-wiki](https://github.com/Darth-Carrotpie/karpathy-llm-wiki)), a
[Graphify](https://github.com/safishamsi/graphify) graph, and agent memory.

It finds records that mislead (consumed session prompts that still give orders,
status lines that later records contradict), articles that bury today's truth under
checkpoint history, broken evidence and references, weakly connected pages, logs
too long to read, and graphs that drifted from their sources. It proposes exact
changes, applies **only the items a human approves**, one commit each on a separate
`sleep/<date>` branch, and then a fresh agent asks: **did you sleep well?**

It does not research missing knowledge. Gaps belong to research skills.

## The sleep cycle

| Stage | Skill | Effect on knowledge |
|---|---|---|
| Master | `deep-sleep:deep-sleep` | Runs one cycle, enforces the gate, writes the report |
| Falling asleep, replay | `deep-sleep:survey` | Baseline snapshot, incremental scope since the last sleep, sleep pressure |
| Synaptic downscaling | `deep-sleep:prune-stale` | Retire consumed entry points; mark superseded claims and memories |
| Systems consolidation | `deep-sleep:consolidate` | Current state first, history last; section maps; index lanes |
| Error correction | `deep-sleep:repair-evidence` | Evidence-checker errors and fidelity suspects |
| Error correction | `deep-sleep:repair-references` | Links, anchors, index drift, unindexed pages, memory pointers |
| REM association | `deep-sleep:make-connections` | Weak links, related-but-unlinked pages, code-doc links |
| Waste clearance | `deep-sleep:clear-waste` | Log rotation into sealed segments, graph refresh, output hygiene |
| Waking | `deep-sleep:wake` | Apply approved items on the sleep branch, verify, report, journal |
| "Did you sleep well?" | `deep-sleep:slept-tight` | Independent, read-only evaluation in a fresh context |

## Guarantees

- **Gated.** Nothing in existing knowledge changes before a human approves item IDs.
  Approval is selective, and bound to the exact proposal by its SHA-256.
- **Reversible.** Approved items land on `sleep/<date>`, one commit per item. Merge
  everything, cherry-pick some, or revert one. Deep Sleep never merges, pushes or
  commits to your working branch.
- **Nothing destroyed.** Raw evidence is immutable. History is moved, sealed,
  retired or marked, never deleted. Log rotation moves entries verbatim into sealed
  segments whose SHA-256 the live log records.
- **Measured.** Same-scope snapshots before and after. Every metric has a stated
  denominator; there is no global "freshness score".
- **Out of the repo.** Run files live in `.git/deep-sleep/<date>/`, never tracked.
  Only the report and evaluation reach `wiki/sleep/`, and only on the sleep branch.

## Install

Claude Code:

```text
/plugin marketplace add Darth-Carrotpie/deep-sleep
/plugin install deep-sleep@deep-sleep
```

Codex:

```bash
codex plugin marketplace add Darth-Carrotpie/deep-sleep
codex plugin add deep-sleep@deep-sleep
```

Requirements: Python 3.9+ (standard library only) and Git. For wiki projects, the
[llm-wiki plugin](https://github.com/Darth-Carrotpie/karpathy-llm-wiki); log
rotation needs a version whose `wiki_log.py --help` lists `--rotate`.

## Use

> "Run deep sleep on this project."

The agent surveys, drafts items, and stops with an approval checklist:

```text
| Approve | ID    | Module       | Item                                   | Writes                                   | State     |
|---------|-------|--------------|----------------------------------------|------------------------------------------|-----------|
| [ ]     | DS-01 | prune-stale  | Retire the consumed S04 session prompt | `wiki/planning/s04-...md` (replace), ... | ready     |
| [ ]     | DS-02 | clear-waste  | Rotate wiki/log.md before 2026-11-01   | `wiki/log.md` (rotate), ...              | ready     |
| n/a     | DS-03 | consolidate  | Restructure hunt-harness.md            | none                                     | candidate |
```

Reply with your selection, for example `Approve DS-01 and DS-02`. The agent applies
them on `sleep/<date>`, verifies, writes `wiki/sleep/<date>-report.md`, has a fresh
agent evaluate it, and tells you how to merge, cherry-pick or revert.

## Helper

`skills/deep-sleep/scripts/sleep.py` is one standard-library script used by every module:

| Command | Purpose |
|---|---|
| `init` | Run folder inside the Git dir |
| `scan` | Snapshot: inventory, links and anchors, lifecycle, history share, stale candidates, index drift, connections, logs and seals, graph freshness and integrity, memory, metrics, sleep pressure |
| `show` | One section of a snapshot, in bounded packets |
| `propose` | Freeze a drafted proposal: hash sources and staged files, print the checklist |
| `diff` | Unified diff of staged changes |
| `preflight` / `apply` | Check the approval binds the exact proposal and nothing drifted, then write the selected items (wiki indexes and logs through the wiki's own helpers) |
| `compare` | Before/after: unexpected writes, log entries preserved across rotation, seals, metric deltas |
| `vanished` | Lines a sleep branch removed that appear nowhere in its result |
| `logview` | Read-only recent view of a wiki log |

## Layout

```text
.claude-plugin/          Claude Code marketplace and plugin manifests
.agents/plugins/         Codex marketplace manifest
plugin.json              Agent-plugins manifest
skills/
  deep-sleep/            master skill
    scripts/sleep.py     helper
    references/          adapter contract, wiki/Graphify/memory adapters, metrics, layouts, proposal format
    templates/           report, sleep index, approval, journal, evaluation, evaluator brief
  survey/ prune-stale/ consolidate/ repair-evidence/
  repair-references/ make-connections/ clear-waste/ wake/ slept-tight/
tests/test_sleep.py      helper tests
DEV-NOTES.md             postponed ideas, future adapters, known limits
```

## Tests

```bash
python -B -m unittest discover -s tests
```

Set `WIKI_SCRIPTS` to an installed karpathy-llm-wiki `scripts/` folder to also run
the integration test that drives its index, append and rotation helpers.

## Extending

Another knowledge store becomes an adapter: one reference file answering the six
questions in `skills/deep-sleep/references/adapter-contract.md`, plus scan code only
for checks the generic inventory cannot make. See [DEV-NOTES](DEV-NOTES.md).
