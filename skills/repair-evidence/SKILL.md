---
name: repair-evidence
description: "Deep Sleep module, stage 4 (error correction): classify wiki evidence-checker errors and fidelity suspects against the cited raw sources, and draft repairs that keep provenance. Never fetches new sources. Invoked by the deep-sleep skill during a sleep run; not a standalone entry point."
---

# Repair evidence: error correction

Input: the full evidence-checker output saved by the survey
(`python $Wiki/check_evidence.py $Root`). Its exit code means nothing; read the report.

| Class | How to recognise it | Draft |
|---|---|---|
| Checker artifact | The literal comes from metadata, quote markup, or a derived value whose parts are in raw | No item; record it under "Retained on purpose" |
| Missing raw link | The value is verbatim in an existing raw file that the Raw field does not list | Add that raw file to the Raw field |
| Real mismatch | Raw says something else | Correct to the exact raw literal; use `Status: Disputed` if raw sources disagree |
| Missing Raw field | Article with existing sources somewhere in `raw/` | Add the Raw field with those files |
| Wrong page kind | A plan, archive or report missing its header line | Add the right header (`Plan status`, `Archived`), only when the page clearly is that kind |
| External raw | Raw link to another repository | No item yet (an external-evidence convention is postponed); report it |
| Unresolvable raw | Link target missing | Same-name search in `raw/`: one match becomes a path fix; otherwise report |
| Unreferenced raw | A raw file no article cites | Report it as ingest backlog for the wiki skill; never a sleep fix |

Rules:
- Locate the literal in raw before writing it (grep). Write it exactly as found.
- Never remove provenance or a claim just to silence the checker.
- Never fetch, create or edit raw files. Missing sources are research, not sleep.
- Re-run the checker on the staged copy (a temporary copy of the project with the
  staged file in place) and record the before and after counts in the item.
