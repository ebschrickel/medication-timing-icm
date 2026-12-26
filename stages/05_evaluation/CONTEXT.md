# 05_evaluation - prove the reasoning still works, before anyone reads the answer

One job: put every known case through the same code, and damage a throwaway copy of the evidence in each way it can go wrong, and stop the run if one comes back wrong.

## Inputs
- Working (this run): `../04_reasoning/output/RUN/verdicts.json`
- Reference (every run): `references/scoring.md`
- Reference (every run): `cases/`

Do NOT load: the cases themselves, unless one fails.

## Process
1. `python3 _tools/icm.py 05 RUN`.
2. If a case fails, someone changed the code or a clock. Find what changed. Never edit a case to make it pass. The one exception is a rule that a qualified person has changed and signed.

## Outputs
- `score.json` -> `output/RUN/`

## Check
The same command passes only if every case is right and no case changed during the run. These are invented patients with published answers. They show the software does what it says, not that it is right about real people. To test it on cases it has never seen, put them in `cases/own/`, which stays on your machine.
