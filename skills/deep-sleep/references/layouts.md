# Layouts

## Consolidated article: current first, history last

```markdown
# Title

> Sources: ...
> Raw: ...
> Updated: YYYY-MM-DD

Two to five sentences: what is true now, taken only from text already on this page.

## Contents            <- only for pages over ~5,000 words: links to the H2 anchors

## <current sections, unchanged>

## History

### S05 Implementation Checkpoint     <- moved verbatim, one level down
> **Status: Outdated** (2026-11-11) ...   <- moved verbatim with its claim
```

Moving a section keeps its heading text, so its GitHub anchor survives. Demoting
`##` to `###` keeps the anchor too. Never rename a heading other pages link to
without a link fix or an anchor stub (`<a id="old-anchor"></a>`) in the same item.
The opening summary adds no fact absent from the page; it is navigation, not new
knowledge, and does not change `Updated`.

## Retired page

```markdown
# S04 Next-Session Prompt

> Sources: ... (unchanged)
> Updated: ... (unchanged)

> **Status: Retired** (2026-11-25). Consumed: S04 is accepted and closed, see its
> [outcome](2026-11-03-s04-workbook-authoring.md#outcome). Do not follow this prompt;
> start from the [planning index](index.md).

<original body, unchanged>
```

Use one `Status:` block, not a new header field or a separate banner: the wiki
evidence checker skips `> **Status:` lines, while other blockquote text and dates
become fidelity suspects. The helper recognises `Status: Retired` in a page's
opening. Keep the index row in place (or move it to a historical lane) and prefix
its summary with `[Retired]`.

## Index lanes

When a topic or the planning index mixes several kinds of pages (plans, reports,
prompts, requirements) or exceeds about 15 rows, propose lanes as `##` sections in
the existing index, each with a one-line description. Per-topic sub-index files and
wiki forks are postponed: see the repository's DEV-NOTES.

## Sleep sub-index

`wiki/sleep/index.md` lists every run: date, scope, items applied/rejected/pending,
verdict, links to the report and evaluation. See the [template](../templates/sleep-index.md).
