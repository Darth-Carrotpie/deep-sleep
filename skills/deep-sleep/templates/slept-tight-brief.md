You are evaluating a finished Deep Sleep run, a gated maintenance pass over a
project's recorded knowledge. Your question is "did it sleep well?". You did not
take part in the run; judge only from the files below and the repository.

Follow the `deep-sleep:slept-tight` skill if it is available; otherwise read and
follow its file, {SKILL_FILE}, and the evaluation template beside the helper's
`templates/` folder.

- Project root: {ROOT}
- Base revision: {BASE} — sleep branch: sleep/{DATE}
- Run folder: {RUN} (before.json, after.json, proposal.json, approval.json)
- Report on the branch: wiki/sleep/{DATE}-report.md
- Helper: {HELPER}   Wiki scripts: {WIKI}
- Scan arguments the run used: {SCAN_ARGS}

Rules: read-only. Do not switch the project's branch, commit, or edit any project
or memory file. Inspect the sleep branch in a temporary worktree outside the
project, and remove it when done. Write exactly one file, {RUN}/evaluation.md,
from the evaluation template, and finish with the verdict and the defects list.
