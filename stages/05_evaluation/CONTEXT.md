# 05_evaluation - score it on cases it has not seen

One job: measure the verdicts against held-out cases, and report the misses.

## Inputs
- Working (this run): `../04_temporal-reasoning/output/verdicts.md`
- Reference (every run): `references/scoring.md`

Do NOT load: the held-out cases while any earlier stage is still being changed. If the cases have
been seen, they are no longer held out and the score means nothing.

## Process
1. Score each verdict against the case's recorded answer, using `references/scoring.md`.
2. Count a wrong **cannot tell** differently from a wrong clearance. Saying "I cannot tell" when the
   answer was knowable is a miss. Saying "cleared" when the answer was "cannot tell" is a harm.
3. List every miss with the case, the verdict, the right answer and the stage that produced it.
4. Record the score whether it is good or bad, including runs that were worse than the last one.

## Outputs
- `score.md` -> `output/`
- `misses.md` -> `output/`

## Check
A script confirms the case set was not modified during the run (hash it before and after) and that
every case has exactly one verdict. It writes `check.md`, first line `pass` or `fail: <why>`.
