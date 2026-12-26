# The pipeline, and what each stage owes the next

Run `python -I _tools/validity.py` first, always. It grades every conclusion in
`00_second-brain/conclusions/` and writes `00_second-brain/output/worklist.md`, which names the
stages that have to run. A conclusion graded **current** needs no stage at all: answer from it.

| Stage | Reads | Writes |
|---|---|---|
| [01 evidence acquisition](stages/01_evidence-acquisition/CONTEXT.md) | the worklist, the sources shelf | fetched evidence, unverified |
| [02 evidence verification](stages/02_evidence-verification/CONTEXT.md) | 01's output | the same evidence, each piece verified against its source or marked unverified |
| [03 knowledge graph](stages/03_knowledge-graph/CONTEXT.md) | 02's output | triples with their two dates |
| [04 temporal reasoning](stages/04_temporal-reasoning/CONTEXT.md) | 03's output | per-drug verdicts by category |
| [05 evaluation](stages/05_evaluation/CONTEXT.md) | 04's output, the held-out cases | a score and the cases it got wrong |
| [06 reporting](stages/06_reporting/CONTEXT.md) | 05's output | the answer, and what it does not cover |

A stage never keeps a private copy of a conclusion. One home per fact: the conclusions shelf. A
private copy is a conclusion nobody can check.

**Budget.** Read the `CONTEXT.md` you are standing in, its own `references/`, and the previous
stage's `output/`. Nothing else. Past about 8,000 tokens the stage is too big and should be split.

## Grades a conclusion can have

| Grade | Meaning | What it costs you |
|---|---|---|
| `current` | every source rechecked inside its own interval, nothing superseded | nothing; answer from it |
| `stale` | a source passed its recheck date, or was superseded | re-run the stages it names |
| `cannot tell` | a source could not be reached or verified | say so in the answer; do not guess |
| `contested` | the evidence is current and an assumption or rival explanation is unresolved | say so in the answer, and name the open item |

`contested` exists because a conclusion can rest on current, accurate evidence and still be wrong.
Refreshing tells you when to re-ask. It does not tell you when to doubt.
