# docs/agents — detail files for agents, read on demand

<!-- index-of-record -->

[`AGENTS.md`](../../AGENTS.md), at the repository root, is the entry point: what the repository is, how to build and test it, the invariants, the contribution protocol. [`CLAUDE.md`](../../CLAUDE.md) adds what must be in context before a pipeline gesture — the silent failures — and maps every section title it used to carry to a file of this folder.

**Neither of them carries detail.** The detail is here, one topic per file, and no tool loads it by default: an agent opens the file its task names. `AGENTS.md` §8 says which file for which task.

## Rule for adding

- A fact that changes **what a contributor must do** → one line in `AGENTS.md`, its detail here.
- A pipeline failure that is **silent** → one row in the table of `CLAUDE.md`, its detail here.
- A measure, an incident, a dated finding → `docs/<area>/<issue>-<slug>-<YYYY-MM-DD>.md`, with a one-line pointer from the file here that it qualifies.
- Section titles are **addresses**: issues, pull requests and other files cite them. Rename one only together with **every** pointer to it — the two tables of `CLAUDE.md` (the silent failures, and *Where the former sections went*) and the table of `AGENTS.md` §8. `python tools/test_agent-docs-contract.py` goes red on each pointer left behind.
- A lesson that cost a cycle and belongs to no single pipeline gesture → one paragraph under its theme in `method.md` (how to measure, verify, report, review, dispatch, close) or `hazards.md` (a gesture that destroys or misleads in silence). The rule comes first, in bold; then the incident, with its issue number. It names no person, machine, account or price — the repository is public.
- A folder of dated findings that has been consolidated carries an **index of record** — a `README.md` listing every file with its status. Add a file there, add its line: `consolidation.md`.
- These files describe a state at a date. A count, a status or a "next step" read here is re-measured before it is quoted or acted on (`AGENTS.md` §4 and §5).

`tools/test_agent-docs-contract.py` holds the shape: every relative link of these documents resolves, at the exact case; every section pointer (a file name in backticks, then § and the title in italics) designates **one** heading of that file — the whole title, or its beginning cut at a word boundary, since titles carry issue numbers and dates a pointer need not copy; nothing but `AGENTS.md` is imported, on a line of its own or inside a sentence; and the two files loaded by default stay under a byte budget (61 KB before the move, 23 KB after). What sits in a fenced code block is neither a heading, nor a link, nor an import. Raising the budget is a decision to argue in the pull request that raises it — not a number to bump so that an addition passes.

## The files

Every file of this folder, with what it is worth today. "Dated" is the date of its last commit; a rule stated here has been re-read against that commit, so what it says is the state of the repository at that date — not a guarantee for later.

| File | Dated | Status | What it is |
|---|---|---|---|
| [`build-modes-and-cmyk.md`](build-modes-and-cmyk.md) | 2026-11-13 | `current` | Debug vs Release builds, and the CMYK pass behind `--pdf-cmyk`. Governs any build-mode or colour-profile gesture |
| [`card-templates.md`](card-templates.md) | 2026-11-13 | `current` | Template configuration, expected image counts, CSS classes per family, `CsvType`/`DataSet` and `RowsetNb`. The lessons of the pipeline recovery |
| [`consolidation.md`](consolidation.md) | 2026-11-14 | `current` | The method of consolidating a folder of findings: the three steps, the eight conditions of done, the three statuses an index uses, the anti-patterns |
| [`dependencies.md`](dependencies.md) | 2026-11-18 | `current` | The stable dependency versions and why they are pinned (QuestPDF chief among them) |
| [`hazards.md`](hazards.md) | 2026-11-13 | `current` | Gestures that returned success while destroying work or misleading. Read before a git, `gh`, shell or CSV gesture you have not run here before |
| [`method.md`](method.md) | 2026-11-13 | `current` | How to measure, verify, report, review, dispatch and close here — each rule already cost a wrong conclusion |
| [`move-manifest.tsv`](move-manifest.tsv) | 2026-11-13 | `historical` | The declaration record of the 2026-11-13 move, read by `tools/doc-move-preservation.py` at the commit of the move. Evidence of a closed gesture, not a file to edit |
| [`pipeline.md`](pipeline.md) | 2026-11-13 | `current` | Configuration system, pipeline stages, CardPen fork, output directories — the architecture and its fragile points |
| [`regeneration.md`](regeneration.md) | 2026-11-13 | `current` | How a regeneration is launched, one language or all, and the three levers that decide what it reads (shell, Local CardPen, branch vs `master`) |
| [`status-and-history.md`](status-and-history.md) | 2026-11-17 | `historical` | Dated snapshots of the recovery: card sets, translation, test coverage, next steps. True at its dates — re-measure and read the issue before quoting a figure (§5) |

## The move of 2026-11-13, and how it was proven lossless

Until that date `CLAUDE.md` held all of this — 643 lines at `92076717` — and every Claude Code session loaded it whole. It was split in two steps: the entry-point content went to `AGENTS.md`, then the pipeline detail came here. Sections moved whole; headings and wording were left as they were.

"Nothing was lost" is not something to take on trust. `tools/doc-move-preservation.py` reads the original file at its git ref and requires **every non-blank line** to be found, word for word, in the destination files — or to be declared, with its reason, in [`move-manifest.tsv`](move-manifest.tsv):

```bash
python tools/doc-move-preservation.py --base 92076717 --source CLAUDE.md \
    --into CLAUDE.md --into AGENTS.md --into docs/agents \
    --manifest docs/agents/move-manifest.tsv --head <commit of the move>
```

Exit `0`: preserved. Exit `1`: a line is missing, or a declaration no longer covers anything. Exit `2`: the instrument could not measure (unknown ref, a source that is missing or is a folder, an `--into` that designates no file, an unreadable manifest) — never a green.

The proof holds **at the commit of the move** — `git log --diff-filter=A --format=%H -- docs/agents/move-manifest.tsv` names it. The files evolve afterwards, as they should; a later run against the working tree will rightly list the lines edited since, and that is not a defect.

What the proof does not cover: the order of the lines (the tool prints the runs it found; they are not the verdict), whether the moved text is still *true*, indentation, and markdown structure — a line found inside a code block counts as found. Short lines and pure markup (`---`, a table rule, a closing fence) are found almost anywhere, so finding them proves little: the tool counts them apart, as `FAIBLES`. A line that a destination file already carried at the base ref does not count either — only what a destination has *gained* does. The same tool serves any later move of documentation; its own contract is `tools/test_doc-move-preservation.py`.

---

## Files added from 2026-12-07 on — inserted by slot

From 2026-12-07 on, a file whose name carries a date is indexed **here**, not in the tables
above: the contract `tools/test_458-p24-97-insert.py` goes red otherwise. The row is placed at
the rank of its **slot** — the first two hexadecimal digits of the SHA-256 of its file name —
so that two branches adding two files write to two different lines and merge in either order:

```
python -I tools/458-p24-97-insert.py index-row <this README> --file <name> --date <YYYY-MM-DD> --status <current|historical|superseded> --what "<one sentence>"
```

The first column carries the slot, so the order of the table can be checked by eye. **The
limit**: the rows already here are what cut the table into intervals, so an EMPTY table has a
single one — its first two additions still meet on the same line (measured: 100 % of the
pairs while the table is empty, 14 % after a dozen rows, 3 % after fifty). A conflict is then
resolved by keeping both rows and re-running `check`, which names the one to move. The rows
of the tables above stay where they are.

<!-- grain-fiches:begin -->
| Slot | File | Date | Status | What it is |
|---|---|---|---|---|
<!-- grain-fiches:end -->
