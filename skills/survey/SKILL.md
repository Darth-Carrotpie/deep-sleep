---
name: survey
description: "Deep Sleep module, stage 1 (falling asleep and replay): create the run folder, choose incremental or full mode, snapshot the knowledge base, read the sleep journal and carried items, record authority and sleep pressure. Invoked by the deep-sleep skill during a sleep run; not a standalone entry point."
---

# Survey: falling asleep, replay

The helper is `../deep-sleep/scripts/sleep.py` relative to this file (`$Helper`).
Nothing here changes knowledge.

1. **Run folder.** `python $Helper init --root $Root --as-of <human-local date>` prints
   `$Run`, inside the Git dir, and records HEAD, branch and dirty wiki/raw paths.
   Dirty knowledge files cannot be written by sleep items; tell the human which.
   Also note anything else staged or modified by others: never touch it.
2. **Journal.** Read the memory file `deep-sleep-journal` if it exists, otherwise the
   newest row of `wiki/sleep/index.md`. Take the last sleep date, carried items and
   the evaluator's advice.
3. **Mode.** Full sweep on the first run, every fourth run, after a restructure, or
   when asked; otherwise incremental with `--since <last sleep date>`.
4. **Snapshot.**
   ```text
   python $Helper scan --root $Root --as-of <date> [--since <last>] [--memory <memory folder>] --out $Run/before.json
   ```
   Use the same `--exclude` list for every snapshot of this run. Read
   `show --section pressure`: if no sleep is recommended and the human did not ask
   for one regardless, report the pressure and stop.
5. **Native checks.** Save full outputs in `$Run`: the wiki evidence checker, both
   log `--verify` runs when the installed helper supports them, and the project's
   graph checker if one exists. A non-zero exit is a finding, not a skip.
6. **Authority.** Read `wiki/index.md`, the planning index and the current roadmap
   or equivalent. Note in `$Run/survey.md` which plans are open, which are awaiting
   human acceptance, and what counts as current. Modules classify against this.
7. **Carried items.** Re-validate each pending item from the journal against the new
   snapshot: still true, already fixed, or changed. Re-draft valid ones with their old
   ID and `carried_from`.
8. **Packets.** `python $Helper show --snapshot $Run/before.json --section pages --limit 8`
   lists changed pages first. In a full sweep, keep a ledger in `$Run/ledger.md`
   with one line per page: disposition (current, historical/useful, superseded
   guidance, mixed, uncertain, not semantically reviewed) and the scope read.

Write `$Run/survey.md` with: date, HEAD, mode, scope and exclusions, pressure,
native-check results, authority summary, carried items. Then return to the master.
