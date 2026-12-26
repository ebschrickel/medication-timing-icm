# 04_reasoning - what does the elapsed time allow us to say?

One job: give each drug the verdict its kind of clock allows, and the question the worst of them.

## Inputs
- Working (this run): `../03_graph/output/RUN/graph.jsonld`
- Reference (every run): `../../_shared/categories.md`
- Reference (every run): `references/verdict-language.md`

Do NOT load: the known cases. They belong to the next stage.

## Process
1. `python3 _tools/icm.py 04 RUN`.
2. Read `verdicts.json`. Each clock carries one plain sentence and, when a date would settle it, which date.
3. Never add, average or combine clocks. There is no single countdown.
4. If the verdict surprises you, check the case. Do not touch the verdict.

## Outputs
- `verdicts.json` -> `output/RUN/`

## Check
The same command works out every clock a second way, one possible last day at a time, and fails if the two disagree, if washout words land on anything else, or if a washout is called met without a review.
