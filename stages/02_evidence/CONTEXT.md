# 02_evidence - get the latest on each drug

One job: find the clocks that bear on this question, and confirm today that their sources still say so.

## Inputs
- Working (this run): `../01_case/output/RUN/case.json`
- Reference (every run): `../../second-brain/_index.md`

Do NOT load: the saved label texts. The script reads them; you need one only if a source changed.

## Process
1. `python3 _tools/icm.py 02 RUN` looks at the live sources behind this case. With no internet it says so and uses what is saved.
2. Read its last line. Drugs it names under "nothing on the shelf" are gaps, not all-clears. To fill one, follow "When a drug is missing" in `../../second-brain/CONTEXT.md`, then run stage 02 again.
3. If a source changed, follow "When a source changes" there. You may carry on meanwhile: it can still warn, and it will not clear.

## Outputs
- `evidence.json` -> `output/RUN/` (each clock, its exact words, its grade, and what was missing)

## Check
The same command confirms every drug from stage 01 is still there, every quoted sentence is in the saved text, and no saved text was altered.
