# 06_reporting - write the answer, and what it does not cover

One job: write the answer for the person who asked, with its limits attached.

## Inputs
- Working (this run): `../05_evaluation/output/score.md`
- Working (this run): `../04_temporal-reasoning/output/verdicts.md`
- Reference (every run): `../../00_second-brain/output/validity.md`
- Reference (every run): `../../_shared/categories.md`

Do NOT load: the raw evidence. If a claim needs the raw evidence to be defensible, it belongs in an
earlier stage, not in prose here.

## Process
1. Lead with what can be said, in the words `../04_temporal-reasoning/references/verdict-language.md`
   allows.
2. Carry every `cannot tell` into the answer. An answer that silently omits them reads as more
   certain than the workspace is.
3. Name any conclusion the answer used that `validity.md` graded `contested`, with the open
   assumption or rival in one line. The reader is entitled to know the answer rests on something
   unresolved.
4. State what this answer does not cover: the categories it had no evidence for, and the settings
   the sources cannot speak to.

## Outputs
- `answer.md` -> `output/`

## Check
A person reads it and confirms three things: no clearance is claimed for a non-washout clock, every
`cannot tell` survived into the text, and any contested conclusion is named. A person does this
because the failure being guarded against is a sentence that reads well and claims too much, and no
script has caught one of those yet.
