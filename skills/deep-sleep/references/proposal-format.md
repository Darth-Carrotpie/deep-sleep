# Proposal format

Every module drafts items into one `$Run/draft.json`. The master freezes it with
`sleep.py propose`, which hashes preconditions and staged files and refuses
malformed items. A frozen proposal is never edited: revise the draft and freeze a
new proposal file, which invalidates any approval of the old one.

```json
{
  "schema": "deep-sleep/proposal@1",
  "as_of": "2026-11-25",
  "baseline": {"head": "<git HEAD>", "snapshot": "before.json"},
  "items": [
    {
      "id": "DS-01",
      "module": "prune-stale",
      "state": "ready",
      "title": "Retire the consumed S04 session prompt",
      "reason": "Says to start S04; S04 was accepted and closed on 2026-11-05.",
      "evidence": ["wiki/planning/s04-next-session-prompt.md:5", "wiki/planning/log.md: 2026-11-05 closed | S04"],
      "evidence_files": ["wiki/planning/2026-11-03-s04-workbook-authoring.md"],
      "change": "Add a Retired header and banner naming the closed S04 plan; body unchanged.",
      "writes": {"wiki/planning/s04-next-session-prompt.md": "replace", "wiki/planning/index.md": "index"},
      "validation": "Evidence checker: no new errors. Scan: stale_candidates -1.",
      "rollback": "git revert the item's commit on the sleep branch",
      "depends_on": []
    }
  ]
}
```

## Fields

- `id`: `DS-NN`, unique in the proposal. Carried-over items keep their old ID with a
  `carried_from` field naming the earlier run date.
- `state`: `ready` (exact, staged, approvable) or `candidate` (needs a decision or a
  concrete revision; never approvable). Candidates still list a `reason` and `change`.
- `writes`: exact project-relative path to mode:

| Mode | Applies to | Staged file | Applied by |
|---|---|---|---|
| `replace` | existing file | full new content | `sleep.py apply` (hash-checked) |
| `create` | new file | full content | `sleep.py apply` |
| `index` | `wiki/index.md`, `wiki/planning/index.md` | full updated index | `wiki_index.py --base-file --updated-file` (three-way) |
| `append` | a canonical log | one entry | `wiki_log.py --entry-file` |
| `rotate` | a canonical log and its new `log-sealed-<date>.md` | none; add `rotate_before` | `wiki_log.py --rotate` |
| `native` | a generated-output folder (ends with `/`) | none; add `command` | the human-visible native command |
| `remove` | superseded tooling or files the human asked to remove; never raw, logs, indexes or segments | none | `sleep.py apply` (hash-checked) |

- `evidence` (text) and `evidence_files` (hashed sources): a frozen item fails the
  gate if any evidence file changes before approval is applied.
- `depends_on`: IDs that must be approved and applied first.
- `rollback`: name any commit that must be reverted together with this one, such as
  a removal of a path the report later recreates (`wiki/sleep/index.md`).
- Two selected items may not `replace` the same file: combine them.

## Approval

The human's reply selects IDs: `Approve DS-01, DS-03`, `Approve all ready`,
`Reject DS-02`, `Revise DS-04: keep the old heading`. Record it in
`$Run/approval.json` from [the template](../templates/approval.json) with the exact
words, local time and the proposal's SHA-256. "All ready" expands to the ready IDs
listed in the checklist shown. The helper checks consistency only: the agent must
see the approval in the conversation. Never write an approval the human did not give.
