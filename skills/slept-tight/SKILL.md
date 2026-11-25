---
name: slept-tight
description: "Deep Sleep evaluator (\"did you sleep well?\"): in a fresh context, independently judge a finished sleep branch for integrity, fidelity, recall and efficiency, and return a verdict with defects. Read-only. Invoked by the deep-sleep skill after waking, or when the user asks to evaluate a sleep run."
---

# Slept tight? Independent evaluation

The evaluator must not share the sleeper's context. The master (or wake) starts a
fresh general-purpose agent with the [brief](../deep-sleep/templates/slept-tight-brief.md)
filled in, and nothing else from the conversation. If no subagent tool exists, tell
the human and offer to run this skill in a new session instead of evaluating in place.

Evaluator steps (read-only; one output file, `$Run/evaluation.md`):

1. **Worktree.** `git worktree add <temp dir outside the project> sleep/<date>`.
   Remove it with `git worktree remove` at the end. Never switch the project's branch.
2. **Integrity.**
   - `git diff --name-only <base>..sleep/<date>`: every path is an approved write or a
     `wiki/sleep/` report file.
   - `python $Helper scan` in the worktree into `$Run/eval-after.json` (same
     exclusions as the run), then `compare --before $Run/before.json --after $Run/eval-after.json --allow <approved writes and wiki/sleep/ files>`:
     no unexpected files, no lost log entries, no bad seals. If the run's working
     tree held uncommitted files or line-ending conversion, also scan a clean
     worktree at `<base>` and compare the two worktrees; judge only `git diff` paths.
   - Evidence checker and `wiki_log.py --verify` in the worktree: no new errors.
3. **Fidelity.** `python $Helper vanished --root $Root --base <base> --head sleep/<date>`
   lists removed lines found nowhere in the result. Each must be explained by an
   approved item's `change`. Then sample at least five diff hunks across items, more
   for consolidation, and check that the meaning did not change.
4. **Recall test.** Before reading the branch, write 8 to 12 questions an agent would
   ask this knowledge base (current status, owners, decisions, where to start), and
   answer each from the base revision (`git show <base>:<path>`), noting the pages
   opened. Then answer the same questions from the worktree. Report per question:
   same answer, and words read before and after (page `words` from the snapshots).
   A changed answer is a regression unless an approved item intended it.
5. **Efficiency and honesty.** Compare the metrics with the report's table. Any number
   the report states that you cannot reproduce is a defect.
6. **Verdict.**
   - **Rested:** integrity and fidelity clean, recall unchanged or cheaper, at least one metric improved.
   - **Restless:** safe, but little gain, or minor defects with a follow-up fix.
   - **Nightmare:** any integrity or fidelity failure. Name the commit(s) to revert.

Write `$Run/evaluation.md` from the [template](../deep-sleep/templates/evaluation.md)
and end your reply with the verdict and the defect list. Never fix anything yourself.
