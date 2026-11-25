# Metrics

Every metric has a stated denominator and comes from `sleep.py scan`. Never report a
single "freshness score". A metric that cannot be measured is reported as not measured.

| Metric | Definition | Better |
|---|---|---|
| `current_truth_share` | Words of non-historical pages minus their marked history, over all wiki words (sleep pages excluded) | Up |
| `marked_history_words_in_current_pages` | `Status: Outdated` blocks outside history sections, plus history/checkpoint/change sections, in non-historical pages | Down, or moved to the end |
| `history_first_pages` | Pages whose first H2 section is history while current sections follow | Down |
| `stale_candidates` | Entry points with stale-status phrases or one-shot prompts, followed by later log activity. Nominations, not confirmed | Down |
| `broken_links`, `broken_anchors` | Inline and reference links outside code fences; GitHub-style anchors | 0 |
| `index_drift` | Index `Updated` or `Status` cells disagreeing with the page header | 0 |
| `unindexed_pages`, `orphans` | Content pages in no index; with no inbound link | 0 |
| `below_expected_links` | Current pages with fewer content-page inbound links than expected (2; 1 for plans) | Down |
| `live_log_words` | Words in the live canonical logs (sealed segments excluded) | Down after rotation |
| `bad_seals` | Seal lines whose segment is missing or changed | 0 |
| `graph_changed_inputs`, `graph_wiki_not_indexed` | Stored graph input hashes that differ; wiki pages absent from the graph | 0 |

Historical pages are closed plans, archives, retired pages, logs and segments,
plus pages listed under an index lane named like Closed, Reports, History, Retired
or Archive. Lane membership is invisible on the page, so it does not exempt a page
from the stale check.

**Recall cost** (slept-tight only): for each recall question, the words of the pages
an agent had to open to reach the answer, before and after. Report the per-question
pairs, not an average without them.
