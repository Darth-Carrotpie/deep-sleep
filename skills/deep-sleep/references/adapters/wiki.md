# Wiki adapter (karpathy-llm-wiki)

Read the installed karpathy-llm-wiki `SKILL.md` before proposing wiki changes; its
rules bind every edit Deep Sleep makes to wiki files.

- `raw/` is immutable. Never propose a raw edit, move or deletion.
- One topic level: `wiki/<topic>/<page>.md`. `wiki/sleep/` is a topic folder for
  sleep reports, which are archive pages (`Archived:` metadata) and so outside the
  grounding invariant.
- Plans change only through the wiki's Revise and Close operations, which need the
  human's decision. Deep Sleep may propose "ask the human to Close plan X", never
  close it as cleanup. Delivered code does not imply acceptance.
- Logs: never hand-edit. Append through `wiki_log.py`; rotate only through
  `wiki_log.py --rotate` as an approved item. Sealed `log-sealed-*.md` segments are
  immutable; `wiki_log.py --verify` checks them.
- Indexes: publish through `wiki_index.py --base-file <snapshot> --updated-file <edit>`;
  `sleep.py apply` does this for `index` writes.
- `Updated` dates mean knowledge content changed. A pure move or retirement banner
  does not refresh `Updated`; a changed claim does.
- Superseded claims stay, marked with a `Status: Outdated` block per the wiki's
  article template. Consolidation moves them; it never deletes them.

Native checks to capture before and after (full output; exit code zero carries no
meaning for the evidence checker):

```text
python $Wiki/check_evidence.py <root>
python $Wiki/wiki_log.py <root> --verify
python $Wiki/wiki_log.py <root> --planning --verify
```

Helper sections used: `stale`, `history`, `refs`, `connect`, `logs`, `pages`.
