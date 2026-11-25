---
name: wake
description: "Deep Sleep module, stage 8 (waking): record the human's exact approval, apply only the approved items on a sleep branch with one commit each, verify against the baseline, write the sleep report and update the journal. Invoked by the deep-sleep skill after selective approval; not a standalone entry point."
---

# Wake

Run only after the human replied to the frozen proposal in this conversation.
Helper: `../deep-sleep/scripts/sleep.py` (`$Helper`).

1. **Record approval.** Write `$Run/approval.json` from the
   [template](../deep-sleep/templates/approval.json): the human's exact words, local
   time, the SHA-256 printed for the proposal they saw, approved IDs, rejections with
   reasons. Ambiguous reply: ask one plain question naming the items. Never write an
   approval the human did not give.
2. **Preflight.** `python $Helper preflight --root $Root --proposal $Run/proposal.json --approval $Run/approval.json --select <IDs>`.
   On failure (changed source, staged file changed, missing dependency), stop: re-draft
   the affected items, freeze a new proposal and ask again.
3. **Branch.** Note the current branch. `git switch -c sleep/<date>` (add `-2` and so
   on if the name exists). Other people's staged or modified files ride along
   untouched: commit only item paths, always with `-- <paths>`.
4. **Apply each item** in dependency order (rotations before the maintenance append):
   ```text
   python $Helper apply --root $Root --proposal $Run/proposal.json --approval $Run/approval.json --select DS-01 --wiki-scripts $Wiki
   git add -- <written paths>
   git commit -m "sleep(DS-01): <title>" -m "Approved: \"<exact words>\"" -- <written paths>
   ```
   Run any `run_yourself` command it prints (native graph refresh) after the wiki
   items, then commit the builder's tracked outputs as that item's commit. Memory items
   are applied outside the repository, exactly as described. Stop at the first failure;
   report what was applied and what was not.
5. **Verify.** `scan` again into `$Run/after.json` with the same exclusions, then
   `compare --before $Run/before.json --after $Run/after.json --allow <approved writes>`.
   A non-zero exit is a defect to report, not to hide. Re-run the evidence checker and
   `wiki_log.py --verify`; keep pre-existing findings apart from new ones.
6. **Report.** Write `wiki/sleep/<date>-report.md` from the
   [template](../deep-sleep/templates/report.md) and add the run to `wiki/sleep/index.md`
   ([template](../deep-sleep/templates/sleep-index.md)). Commit them as `sleep: report <date>`.
7. **Evaluate.** Hand over to `deep-sleep:slept-tight`. Commit its evaluation file as
   `sleep: evaluation <date>` and set the verdict in the report and sleep index.
8. **Return.** Switch back to the original branch. Update the memory journal
   ([template](../deep-sleep/templates/journal.md)): results only. Tell the human:
   branch, one commit per item, the verdict, and how to take the result:
   `git merge --no-ff sleep/<date>`, or `git cherry-pick <commit>` for chosen items,
   or `git revert <commit>` on the branch. Do not merge, push or delete the branch yourself.
